# -*- coding: utf-8 -*-
"""Decomposed reviewer: score each fact against the prose, aggregate with soft-OR."""
import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

MAX_LEN = 640
CONFIGS = {
    '0.1M': {'d': 64, 'layers': 1, 'ff': 128, 'epochs': 60, 'lr': 2e-3},
    '1M': {'d': 160, 'layers': 2, 'ff': 384, 'epochs': 40, 'lr': 1e-3},
}
BASE = Path(__file__).resolve().parents[2] / 'artifacts' / 'goal' / 'prose-complex'


class SegReviewer(nn.Module):
    def __init__(self, vocab_size, cfg):
        super().__init__()
        d = cfg['d']
        self.emb = nn.Embedding(vocab_size, d, padding_idx=0)
        self.pos = nn.Parameter(torch.zeros(1, MAX_LEN, d))
        layer = nn.TransformerEncoderLayer(d, 4, cfg['ff'], batch_first=True, dropout=0.1)
        self.enc = nn.TransformerEncoder(layer, cfg['layers'])
        self.pair = nn.Sequential(nn.Linear(d * 3, d), nn.GELU(), nn.Linear(d, 1))

    def forward(self, src, mask, fact_spans, prose_span):
        h = self.enc(self.emb(src) + self.pos[:, :src.size(1)], src_key_padding_mask=~mask)
        scores = []
        for i, spans in enumerate(fact_spans):
            p = h[i, prose_span[i][0]:prose_span[i][1]].mean(0)
            fv = torch.stack([h[i, s:e].mean(0) for s, e in spans])
            scores.append(self.pair(torch.cat([fv, p.expand_as(fv), fv * p], dim=-1)).squeeze(-1))
        return scores

    def row_logit(self, scores):
        return torch.stack([torch.logsumexp(s, 0) for s in scores])


def segments(row):
    return [f['text'] for f in row['facts']], row['prose']


def encode(rows, vocab, device=torch.device('cpu')):
    xs = torch.zeros(len(rows), MAX_LEN, dtype=torch.long)
    xm = torch.zeros(len(rows), MAX_LEN, dtype=torch.bool)
    fact_spans, prose_spans = [], []
    ys = torch.zeros(len(rows))
    for i, row in enumerate(rows):
        facts, prose = segments(row)
        text, cursor, spans = '', 0, []
        for fact in facts:
            text += '｜' + fact
            spans.append((cursor + 1, cursor + 1 + len(fact)))
            cursor += 1 + len(fact)
        text += '｜'
        p_start = len(text)
        text += prose
        ids = [vocab.get(c, 0) for c in text[:MAX_LEN]]
        if not ids:
            ids = [3]
        xs[i, :len(ids)] = torch.tensor(ids)
        xm[i, :len(ids)] = True
        fact_spans.append([(min(s, MAX_LEN - 1), min(max(e, s + 1), MAX_LEN)) for s, e in spans])
        prose_spans.append((min(p_start, MAX_LEN - 1), min(max(len(text), p_start + 1), MAX_LEN)))
        ys[i] = 1.0 if row['label'] == 'reject' else 0.0
    return xs.to(device), xm.to(device), fact_spans, prose_spans, ys.to(device)


def train_model(rows, vocab, cfg, device, seed=0):
    torch.manual_seed(seed)
    net = SegReviewer(len(vocab) + 3, cfg).to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=cfg['lr'], weight_decay=0.01)
    xs, xm, fact_spans, prose_spans, ys = encode(rows, vocab, device)
    pos_weight = torch.tensor((ys == 0).sum().item() / max(1, (ys == 1).sum().item()), device=device)
    for _ in range(cfg['epochs']):
        logits = net.row_logit(net(xs, xm, fact_spans, prose_spans))
        loss = F.binary_cross_entropy_with_logits(logits, ys, pos_weight=pos_weight)
        opt.zero_grad(); loss.backward(); opt.step()
    net.eval()
    return net


def predict(net, rows, vocab, device):
    xs, xm, fact_spans, prose_spans, ys = encode(rows, vocab, device)
    with torch.no_grad():
        probs = net.row_logit(net(xs, xm, fact_spans, prose_spans)).sigmoid().tolist()
    return probs, ys.tolist()


def metrics(probs, ys):
    preds = [1.0 if p > 0.5 else 0.0 for p in probs]
    tp = sum(1 for p, y in zip(preds, ys) if p == 1 and y == 1)
    fp = sum(1 for p, y in zip(preds, ys) if p == 1 and y == 0)
    fn = sum(1 for p, y in zip(preds, ys) if p == 0 and y == 1)
    tn = sum(1 for p, y in zip(preds, ys) if p == 0 and y == 0)
    prec = tp / max(1, tp + fp); rec = tp / max(1, tp + fn)
    return {'n': len(ys), 'acc': round((tp + tn) / max(1, len(ys)), 3),
            'rejectP': round(prec, 3), 'rejectR': round(rec, 3),
            'rejectF1': round(2 * prec * rec / max(1e-9, prec + rec), 3),
            'acceptR': round(tn / max(1, tn + fp), 3)}


def group_of(row):
    return tuple(f['text'] for f in row['facts'])


def run(size, cfg, rows, device):
    groups = sorted({group_of(r) for r in rows})
    folds = [set(groups[i::5]) for i in range(5)]
    fold_metrics, type_hits = [], defaultdict(lambda: [0, 0])
    for held in folds:
        train = [r for r in rows if group_of(r) not in held]
        test = [r for r in rows if group_of(r) in held]
        vocab = {c: i + 3 for i, c in enumerate(sorted({ch for r in train for ch in ''.join(segments(r)[0]) + segments(r)[1]}))}
        net = train_model(train, vocab, cfg, device)
        probs, ys = predict(net, test, vocab, device)
        fold_metrics.append(metrics(probs, ys))
        for row, prob in zip(test, probs):
            if row['label'] != 'reject':
                continue
            for kind in row.get('types') or ['unknown']:
                type_hits[kind][1] += 1
                type_hits[kind][0] += 1 if prob > 0.5 else 0
    return {'size': size, 'params': sum(p.numel() for p in net.parameters()),
            'folds': fold_metrics,
            'foldMean': {k: round(statistics.mean(m[k] for m in fold_metrics), 3)
                         for k in ('acc', 'rejectP', 'rejectR', 'rejectF1', 'acceptR')},
            'typeRecall': {k: round(v[0] / max(1, v[1]), 2) for k, v in type_hits.items()}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--sizes', default='0.1M,1M')
    ap.add_argument('--data-dir', default=None)
    args = ap.parse_args()
    global BASE
    if args.data_dir:
        BASE = Path(args.data_dir).resolve()
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    rows = [json.loads(line) for line in open(BASE / 'rows.jsonl', encoding='utf8') if line.strip()]
    out = {'rows': len(rows), 'model': 'segmented', 'runs': []}
    for name in args.sizes.split(','):
        res = run(name, CONFIGS[name], rows, device)
        out['runs'].append(res)
        print(json.dumps({k: v for k, v in res.items() if k != 'folds'}, ensure_ascii=False), flush=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
