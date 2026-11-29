# -*- coding: utf-8 -*-
"""Unit-level fact selection model (T48/T49 data): action + units -> keep/drop."""
import argparse
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

MAX_SEQ = 480
KINDS = ['action', 'result', 'fact', 'environment', 'time', 'item', 'task', 'presence', 'place']
KIND_ID = {k: i + 1 for i, k in enumerate(KINDS)}
CONFIGS = {
    '0.1M': {'d': 64, 'layers': 1, 'ff': 128, 'epochs': 120, 'lr': 3e-3},
    '1M': {'d': 128, 'layers': 3, 'ff': 256, 'epochs': 100, 'lr': 1.5e-3},
}


class UnitSelector(nn.Module):
    def __init__(self, vocab_size, cfg, use_kind=True, use_pos=True):
        super().__init__()
        d = cfg['d']
        self.emb = nn.Embedding(vocab_size, d, padding_idx=0)
        self.pos = nn.Parameter(torch.zeros(1, MAX_SEQ, d))
        layer = nn.TransformerEncoderLayer(d, 4, cfg['ff'], batch_first=True, dropout=0.1)
        self.enc = nn.TransformerEncoder(layer, cfg['layers'])
        self.kind = nn.Embedding(len(KINDS) + 1, d) if use_kind else None
        self.unit_pos = nn.Embedding(24, d) if use_pos else None
        self.head = nn.Linear(d, 1)

    def forward(self, src, mask, spans, kinds, positions):
        h = self.enc(self.emb(src) + self.pos[:, :src.size(1)], src_key_padding_mask=~mask)
        vecs = []
        limit = h.size(1)
        for i, sp in enumerate(spans):
            parts = []
            for s, e in sp:
                s = min(s, limit - 1)
                e = min(max(e, s + 1), limit)
                parts.append(h[i, s:e].mean(0))
            if not parts:
                parts = [h[i, 0]]
            vec = torch.stack(parts)
            if self.kind is not None:
                kid = torch.tensor(kinds[i][:len(vec)], device=vec.device)
                vec = vec + self.kind(kid)
            if self.unit_pos is not None:
                pid = torch.tensor(positions[i][:len(vec)], device=vec.device)
                vec = vec + self.unit_pos(pid)
            vecs.append(vec)
        return vecs


def load_rows(path, exclude_sessions):
    rows = []
    for line in open(path, encoding='utf8'):
        if not line.strip():
            continue
        row = json.loads(line)
        if row['session'] in exclude_sessions:
            continue
        rows.append(row)
    return rows


def encode(rows, vocab):
    seqs, masks, spans, kinds, positions, labels, weights = [], [], [], [], [], [], []
    for row in rows:
        text = row['action'] + '｜' + '｜'.join(u['text'] for u in row['units'])
        ids = [vocab.get(c, 0) for c in text[:MAX_SEQ]]
        seqs.append(ids)
        spans.append([(s, e) for s, e in row['_spans']])
        kinds.append([KIND_ID.get(u['kind'], 0) for u in row['units']])
        positions.append(list(range(len(row['units']))))
        labels.append([1.0 if u['keep'] else 0.0 for u in row['units']])
        weights.append(0.5 if row['source'].startswith('teacher') else 1.0)
    n = len(rows)
    xs = torch.zeros(n, MAX_SEQ, dtype=torch.long)
    xm = torch.zeros(n, MAX_SEQ, dtype=torch.bool)
    for i, ids in enumerate(seqs):
        if not ids:
            ids = [3]
        xs[i, :len(ids)] = torch.tensor(ids)
        xm[i, :len(ids)] = True
    return xs, xm, spans, kinds, positions, labels, weights


def annotate_spans(rows, vocab):
    for row in rows:
        parts = [row['action']] + [u['text'] for u in row['units']]
        cursor, spans = 0, []
        for i, part in enumerate(parts):
            if i:
                cursor += 1  # separator
            spans.append((cursor, cursor + len(part)))
            cursor += len(part)
        row['_spans'] = spans[1:]


def train(rows, cfg, device, use_kind=True, use_pos=True, seed=0):
    torch.manual_seed(seed)
    chars = sorted({c for r in rows for c in r['action'] + ''.join(u['text'] for u in r['units'])})
    vocab = {c: i + 3 for i, c in enumerate(chars)}
    annotate_spans(rows, vocab)
    xs, xm, spans, kinds, positions, labels, weights = encode(rows, vocab)
    net = UnitSelector(len(chars) + 3, cfg, use_kind, use_pos).to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=cfg['lr'], weight_decay=0.01)
    xs, xm = xs.to(device), xm.to(device)
    for _ in range(cfg['epochs']):
        vecs = net(xs, xm, spans, kinds, positions)
        loss = torch.zeros((), device=device)
        count = 0
        for i, vec in enumerate(vecs):
            logits = net.head(vec).squeeze(-1)
            target = torch.tensor(labels[i], device=device)
            loss = loss + F.binary_cross_entropy_with_logits(logits, target) * weights[i]
            count += 1
        loss = loss / max(1, count)
        opt.zero_grad(); loss.backward(); opt.step()
    net.eval()
    return net, vocab


def evaluate(net, rows, vocab, device):
    annotate_spans(rows, vocab)
    xs, xm, spans, kinds, positions, labels, _ = encode(rows, vocab)
    xs, xm = xs.to(device), xm.to(device)
    with torch.no_grad():
        vecs = net(xs, xm, spans, kinds, positions)
        preds = [ (net.head(v).squeeze(-1).sigmoid() > 0.5).tolist() for v in vecs ]
    tp = fp = fn = 0
    exact = 0
    jaccards = []
    per_source = defaultdict(lambda: [0, 0, 0])
    for row, pred, gold in zip(rows, preds, labels):
        pset = {i for i, p in enumerate(pred) if p}
        gset = {i for i, g in enumerate(gold) if g}
        tp += len(pset & gset); fp += len(pset - gset); fn += len(gset - pset)
        exact += 1 if pset == gset else 0
        union = pset | gset
        jaccards.append(len(pset & gset) / len(union) if union else 1.0)
        key = row['source']
        per_source[key][0] += len(pset & gset); per_source[key][1] += len(pset - gset)
        per_source[key][2] += len(gset - pset)
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    f1 = 2 * precision * recall / max(1e-9, precision + recall)
    keep_rate = sum(sum(1 for g in gold if g) for gold in labels) / max(1, sum(len(g) for g in labels))
    keep_all_f1 = 2 * keep_rate / (1 + keep_rate) if keep_rate else 0.0
    return {'n': len(rows), 'unitP': round(precision, 3), 'unitR': round(recall, 3),
            'unitF1': round(f1, 3), 'exact': round(exact / len(rows), 3),
            'jaccard': round(statistics.mean(jaccards), 3),
            'keepAllF1': round(keep_all_f1, 3),
            'perSource': {k: {'P': round(v[0] / max(1, v[0] + v[1]), 3),
                              'R': round(v[0] / max(1, v[0] + v[2]), 3)} for k, v in per_source.items()}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--sizes', default='0.1M,1M')
    args = ap.parse_args()
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    rows = [json.loads(line) for line in open(args.data, encoding='utf8') if line.strip()]
    test_sessions = {'n1', 'n2', 'w2', 'c1', 'c2'}
    exclude = {s for s in {r['session'] for r in rows} if s.startswith('sc')}
    train_rows = [r for r in rows if r['session'] not in test_sessions and r['session'] not in exclude]
    test_rows = [r for r in rows if r['session'] in test_sessions]
    out = {'train': len(train_rows), 'test': len(test_rows),
           'trainSessions': sorted({r['session'] for r in train_rows}),
           'testSessions': sorted({r['session'] for r in test_rows}), 'runs': []}
    for name in args.sizes.split(','):
        cfg = CONFIGS[name]
        net, vocab = train(train_rows, cfg, device)
        full = evaluate(net, test_rows, vocab, device)
        no_kind_net, vocab2 = train(train_rows, cfg, device, use_kind=False)
        no_kind = evaluate(no_kind_net, test_rows, vocab2, device)
        out['runs'].append({'size': name, 'params': sum(p.numel() for p in net.parameters()),
                            'full': full, 'noKind': no_kind})
        print(json.dumps({'size': name, 'full': full, 'noKind': no_kind}, ensure_ascii=False), flush=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
