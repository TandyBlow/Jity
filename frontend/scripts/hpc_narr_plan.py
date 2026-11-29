# -*- coding: utf-8 -*-
"""Discourse order model: pairwise comparator over selected units (planning corpus)."""
import argparse
import json
import statistics
from itertools import combinations
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

MAX_SEQ = 480
KINDS = ['action', 'result', 'fact', 'environment', 'time', 'item', 'task', 'presence', 'place']
KIND_ID = {k: i + 1 for i, k in enumerate(KINDS)}
CONFIGS = {
    '0.1M': {'d': 64, 'layers': 1, 'ff': 128, 'epochs': 80, 'lr': 3e-3},
    '1M': {'d': 128, 'layers': 3, 'ff': 256, 'epochs': 60, 'lr': 1.5e-3},
}


class PairPlanner(nn.Module):
    def __init__(self, vocab_size, cfg):
        super().__init__()
        d = cfg['d']
        self.emb = nn.Embedding(vocab_size, d, padding_idx=0)
        self.pos = nn.Parameter(torch.zeros(1, MAX_SEQ, d))
        layer = nn.TransformerEncoderLayer(d, 4, cfg['ff'], batch_first=True, dropout=0.1)
        self.enc = nn.TransformerEncoder(layer, cfg['layers'])
        self.kind = nn.Embedding(len(KINDS) + 1, d)
        self.rank = nn.Embedding(24, d)
        self.pair = nn.Sequential(nn.Linear(d * 3, d), nn.GELU(), nn.Linear(d, 1))

    def unit_vectors(self, src, mask, spans, kinds, ranks):
        h = self.enc(self.emb(src) + self.pos[:, :src.size(1)], src_key_padding_mask=~mask)
        out = []
        for i, sp in enumerate(spans):
            vecs = []
            for k, (s, e) in enumerate(sp):
                s = min(s, h.size(1) - 1)
                e = min(max(e, s + 1), h.size(1))
                vecs.append(h[i, s:e].mean(0))
            vec = torch.stack(vecs) if vecs else h[i, 0].unsqueeze(0)
            kid = torch.tensor(kinds[i][:len(vec)], device=vec.device)
            rid = torch.tensor(ranks[i][:len(vec)], device=vec.device)
            out.append(vec + self.kind(kid) + self.rank(rid))
        return out

    def forward(self, vecs):
        return [self.pair(torch.cat([v.unsqueeze(1).expand(-1, v.size(0), -1),
                                     v.unsqueeze(0).expand(v.size(0), -1, -1),
                                     v.unsqueeze(1) * v.unsqueeze(0)], dim=-1)) for v in vecs]


def annotate(rows, vocab):
    for row in rows:
        parts = [row['action']] + [u['text'] for u in row['units']]
        cursor = 0
        spans = []
        for i, part in enumerate(parts):
            if i:
                cursor += 1
            spans.append((cursor, cursor + len(part)))
            cursor += len(part)
        row['_spans'] = spans[1:]


def encode(rows, vocab):
    xs = torch.zeros(len(rows), MAX_SEQ, dtype=torch.long)
    xm = torch.zeros(len(rows), MAX_SEQ, dtype=torch.bool)
    spans, kinds, ranks = [], [], []
    for i, row in enumerate(rows):
        text = row['action'] + '｜' + '｜'.join(u['text'] for u in row['units'])
        ids = [vocab.get(c, 0) for c in text[:MAX_SEQ]]
        if not ids:
            ids = [3]
        xs[i, :len(ids)] = torch.tensor(ids)
        xm[i, :len(ids)] = True
        spans.append(row['_spans'])
        kinds.append([KIND_ID.get(u['kind'], 0) for u in row['units']])
        ranks.append(list(range(len(row['units']))))
    return xs, xm, spans, kinds, ranks


def selected_ids(row):
    return [u['id'] for u in row['units'] if u['keep']]


def order_loss(net, vec, row):
    pos = {uid: idx for idx, uid in enumerate(row['order'])}
    units = row['units']
    index = {u['id']: i for i, u in enumerate(units)}
    loss = torch.zeros((), device=vec.device)
    count = 0
    for a, b in combinations(row['order'], 2):
        i, j = index[a], index[b]
        logit = net.pair(torch.cat([vec[i], vec[j], vec[i] * vec[j]]).unsqueeze(0)).squeeze(-1)
        target = torch.tensor([1.0 if pos[a] < pos[b] else 0.0], device=logit.device)
        loss = loss + F.binary_cross_entropy_with_logits(logit, target)
        count += 1
    return loss / max(1, count)


def train(rows, cfg, device, seed=0):
    torch.manual_seed(seed)
    chars = sorted({c for r in rows for c in r['action'] + ''.join(u['text'] for u in r['units'])})
    vocab = {c: i + 3 for i, c in enumerate(chars)}
    annotate(rows, vocab)
    xs, xm, spans, kinds, ranks = encode(rows, vocab)
    net = PairPlanner(len(chars) + 3, cfg).to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=cfg['lr'], weight_decay=0.01)
    xs, xm = xs.to(device), xm.to(device)
    for _ in range(cfg['epochs']):
        vecs = net.unit_vectors(xs, xm, spans, kinds, ranks)
        losses = [order_loss(net, v, row) for v, row in zip(vecs, rows)]
        loss = torch.stack(losses).mean()
        opt.zero_grad(); loss.backward(); opt.step()
    net.eval()
    return net, vocab


def tau(order, gold):
    index = {u: i for i, u in enumerate(gold)}
    pairs = list(combinations(order, 2))
    if not pairs:
        return 1.0
    concordant = sum(1 for a, b in pairs if (index[a] < index[b]) == (order.index(a) < order.index(b)))
    return 2 * concordant / len(pairs) - 1


def evaluate(net, rows, vocab, device):
    annotate(rows, vocab)
    xs, xm, spans, kinds, ranks = encode(rows, vocab)
    xs, xm = xs.to(device), xm.to(device)
    taus, exact = [], 0
    baseline_taus = []
    with torch.no_grad():
        vecs = net.unit_vectors(xs, xm, spans, kinds, ranks)
        for v, row in zip(vecs, rows):
            chosen = [i for i, u in enumerate(row['units']) if u['id'] in set(selected_ids(row))]
            v = v[chosen]
            k = v.size(0)
            scores = torch.zeros(k, device=v.device)
            pair_scores = net.pair(torch.cat([v.unsqueeze(1).expand(-1, k, -1),
                                               v.unsqueeze(0).expand(k, -1, -1),
                                               v.unsqueeze(1) * v.unsqueeze(0)], dim=-1)).squeeze(-1)
            for i in range(k):
                scores[i] = pair_scores[i].sigmoid().sum() - pair_scores[i, i].sigmoid()
            order = [row['units'][chosen[i]]['id'] for i in torch.argsort(scores, descending=True).tolist()]
            taus.append(tau(order, row['order']))
            exact += 1 if order == row['order'] else 0
            base = [u['id'] for u in row['units'] if u['keep']]
            baseline_taus.append(tau(base, row['order']))
    return {'n': len(rows), 'tau': round(statistics.mean(taus), 3),
            'exact': round(exact / len(rows), 3),
            'baselineTau': round(statistics.mean(baseline_taus), 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--data', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--sizes', default='0.1M,1M')
    args = ap.parse_args()
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    rows = [json.loads(line) for line in open(args.data, encoding='utf8') if line.strip()]
    train_rows = [r for r in rows if r['split'] == 'train']
    test_rows = [r for r in rows if r['split'] == 'test']
    out = {'train': len(train_rows), 'test': len(test_rows), 'runs': []}
    for name in args.sizes.split(','):
        net, vocab = train(train_rows, CONFIGS[name], device)
        res = evaluate(net, test_rows, vocab, device)
        res['size'] = name
        res['params'] = sum(p.numel() for p in net.parameters())
        out['runs'].append(res)
        print(json.dumps(res, ensure_ascii=False), flush=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
