# -*- coding: utf-8 -*-
"""T46 review model: (facts, prose) -> accept/reject.

Controlled pairs are split by pointId into 5 folds; the real arm outputs are an
out-of-distribution test. Class imbalance and defect-type recall are reported.
"""
import argparse
import json
import random
import statistics
from collections import defaultdict
from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F

MAX_LEN = 520
CONFIGS = {
    '0.1M': {'d': 64, 'layers': 1, 'ff': 128, 'epochs': 40, 'lr': 2e-3},
    '1M': {'d': 160, 'layers': 2, 'ff': 384, 'epochs': 30, 'lr': 1e-3},
}
BASE = Path(__file__).resolve().parents[2] / 'artifacts' / 'goal' / 'review-runtime'


class Reviewer(nn.Module):
    def __init__(self, vocab_size, cfg):
        super().__init__()
        d = cfg['d']
        self.emb = nn.Embedding(vocab_size, d, padding_idx=0)
        self.pos = nn.Parameter(torch.zeros(1, MAX_LEN, d))
        layer = nn.TransformerEncoderLayer(d, 4, cfg['ff'], batch_first=True, dropout=0.1)
        self.enc = nn.TransformerEncoder(layer, cfg['layers'])
        self.head = nn.Linear(d, 1)

    def forward(self, src, mask):
        h = self.enc(self.emb(src) + self.pos[:, :src.size(1)], src_key_padding_mask=~mask)
        pooled = (h * mask.unsqueeze(-1)).sum(1) / mask.sum(1, keepdim=True).clamp_min(1)
        return self.head(pooled).squeeze(-1)


def text_of(row):
    facts = row['facts'] if isinstance(row['facts'], str) else '；'.join(item['text'] for item in row['facts'])
    return facts + '。正文：' + row['prose']


def encode(rows, vocab, device):
    xs = torch.zeros(len(rows), MAX_LEN, dtype=torch.long)
    xm = torch.zeros(len(rows), MAX_LEN, dtype=torch.bool)
    ys = torch.zeros(len(rows))
    for i, row in enumerate(rows):
        ids = [vocab.get(c, 0) for c in text_of(row)[:MAX_LEN]]
        if not ids:
            ids = [3]
        xs[i, :len(ids)] = torch.tensor(ids)
        xm[i, :len(ids)] = True
        ys[i] = 1.0 if row['label'] == 'reject' else 0.0
    return xs.to(device), xm.to(device), ys.to(device)


def train_model(rows, vocab, cfg, device, seed=0):
    torch.manual_seed(seed)
    net = Reviewer(len(vocab) + 3, cfg).to(device)
    opt = torch.optim.AdamW(net.parameters(), lr=cfg['lr'], weight_decay=0.01)
    xs, xm, ys = encode(rows, vocab, device)
    pos_weight = torch.tensor((ys == 0).sum().item() / max(1, (ys == 1).sum().item()),
                              device=device)
    for _ in range(cfg['epochs']):
        logits = net(xs, xm)
        loss = F.binary_cross_entropy_with_logits(logits, ys, pos_weight=pos_weight)
        opt.zero_grad(); loss.backward(); opt.step()
    net.eval()
    return net


def predict(net, rows, vocab, device):
    xs, xm, ys = encode(rows, vocab, device)
    with torch.no_grad():
        probs = net(xs, xm).sigmoid().tolist()
    return probs, ys.tolist()


def metrics(probs, ys):
    preds = [1.0 if p > 0.5 else 0.0 for p in probs]
    tp = sum(1 for p, y in zip(preds, ys) if p == 1 and y == 1)
    fp = sum(1 for p, y in zip(preds, ys) if p == 1 and y == 0)
    fn = sum(1 for p, y in zip(preds, ys) if p == 0 and y == 1)
    tn = sum(1 for p, y in zip(preds, ys) if p == 0 and y == 0)
    acc = (tp + tn) / max(1, len(ys))
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    f1 = 2 * prec * rec / max(1e-9, prec + rec)
    return {'n': len(ys), 'acc': round(acc, 3), 'rejectP': round(prec, 3),
            'rejectR': round(rec, 3), 'rejectF1': round(f1, 3),
            'acceptR': round(tn / max(1, tn + fp), 3)}


def group_of(row):
    return row['source_id']


def run(size, cfg, rows, device):
    groups = sorted({group_of(r) for r in rows})
    folds = [set(groups[i::5]) for i in range(5)]
    fold_metrics = []
    type_hits = defaultdict(lambda: [0, 0])
    for held in folds:
        train = [r for r in rows if group_of(r) not in held]
        test = [r for r in rows if group_of(r) in held]
        vocab = {c: i + 3 for i, c in enumerate(sorted({ch for r in train for ch in text_of(r)}))}
        net = train_model(train, vocab, cfg, device)
        probs, ys = predict(net, test, vocab, device)
        fold_metrics.append(metrics(probs, ys))
        for row, prob in zip(test, probs):
            if row['label'] != 'reject':
                continue
            for kind in row.get('types') or ['unknown']:
                type_hits[kind][1] += 1
                type_hits[kind][0] += 1 if prob > 0.5 else 0
    type_recall = {k: round(v[0] / max(1, v[1]), 2) for k, v in type_hits.items()}
    return {'size': size, 'params': sum(p.numel() for p in net.parameters()),
            'folds': fold_metrics,
            'foldMean': {k: round(statistics.mean(m[k] for m in fold_metrics), 3)
                         for k in ('acc', 'rejectP', 'rejectR', 'rejectF1', 'acceptR')},
            'typeRecall': type_recall}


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
    out = {'rows': len(rows), 'runs': []}
    for name in args.sizes.split(','):
        res = run(name, CONFIGS[name], rows, device)
        out['runs'].append(res)
        print(json.dumps({k: v for k, v in res.items() if k != 'folds'}, ensure_ascii=False), flush=True)
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
