# -*- coding: utf-8 -*-
"""T07 grouped CV: baseline CE vs matched-pair contrastive training for the
support head. Folds are whole rowId prefix groups; test fold never trains."""
import argparse
import hashlib
import json
import os
import random
from collections import Counter
from pathlib import Path

import torch
import torch.nn as nn
from transformers import BertModel, BertTokenizer

ROOT = Path(os.environ.get('JITY_ROOT', 'D:/others/Jity'))
HERE = Path(__file__).resolve().parent
DATA = ROOT / 'artifacts/goal/micro-workflow/semantic-support.jsonl'
SNAP = ROOT / 'artifacts/benchmark/minirbt-h256-snapshot'
FOLDS = 3


class Head(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        self.out = nn.Linear(self.bert.config.hidden_size, 2)

    def forward(self, ids, mask):
        cls = self.bert(input_ids=ids, attention_mask=mask).last_hidden_state[:, 0]
        return self.out(cls)


def encode(tok, text):
    enc = tok(text, truncation=True, max_length=256)
    return torch.tensor([enc['input_ids']]), torch.tensor([enc['attention_mask']])


def prefix(row):
    return '-'.join(str(row['rowId']).split('-')[:2])


def fold_of(row):
    return int(hashlib.md5(prefix(row).encode()).hexdigest(), 16) % FOLDS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--field', choices=['info', 'env'], default='info')
    parser.add_argument('--seeds', default='20261127,20261128')
    parser.add_argument('--epochs', type=int, default=20)
    parser.add_argument('--fractions', default='1.0')
    args = parser.parse_args()
    rows = [json.loads(l) for l in open(DATA, encoding='utf8') if l.strip()]
    rows = [r for r in rows if r['field'] == args.field]
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    tok = BertTokenizer.from_pretrained(SNAP)
    lossf = nn.CrossEntropyLoss(reduction='none')
    report = {'field': args.field, 'rows': len(rows), 'folds': FOLDS, 'arms': {}}
    fractions = [float(x) for x in args.fractions.split(',')]
    arms = ['baseline'] + [f'contrastive@{f}' for f in fractions]
    for arm in arms:
        confusion, hard, per_fold = Counter(), Counter(), []
        for seed in [int(x) for x in args.seeds.split(',')]:
            for fold in range(FOLDS):
                train = [r for r in rows if fold_of(r) != fold]
                test = [r for r in rows if fold_of(r) == fold]
                fraction = 1.0 if arm == 'baseline' else float(arm.split('@')[1])
                pair_map = {r['claim']: r for r in train
                            if not r['label'] and r.get('reason') == 'other_fact_set'
                            and int(hashlib.md5(r['claim'].encode()).hexdigest(), 16) % 100 < fraction * 100}
                random.seed(seed)
                torch.manual_seed(seed)
                model = Head().to(device)
                opt = torch.optim.AdamW(model.parameters(), lr=2e-5)
                data = [(r, *encode(tok, f"主张：{r['claim']}\n结算事实：{r['facts']}")) for r in train]
                for _ in range(args.epochs):
                    random.shuffle(data)
                    model.train()
                    for row, ids, mask in data:
                        opt.zero_grad()
                        logits = model(ids.to(device), mask.to(device))
                        loss = lossf(logits, torch.tensor([int(row['label'])], device=device)).mean()
                        if arm.startswith('contrastive') and row['label'] and row['claim'] in pair_map:
                            neg = pair_map[row['claim']]
                            nids, nmask = encode(tok, f"主张：{neg['claim']}\n结算事实：{neg['facts']}")
                            nlogits = model(nids.to(device), nmask.to(device))
                            loss = loss + torch.nn.functional.softplus(-(logits[0, 1] - logits[0, 0]
                                                                         - (nlogits[0, 1] - nlogits[0, 0])))
                        loss.backward()
                        opt.step()
                model.eval()
                fold_confusion = Counter()
                with torch.no_grad():
                    for row in test:
                        ids, mask = encode(tok, f"主张：{row['claim']}\n结算事实：{row['facts']}")
                        pred = int(model(ids.to(device), mask.to(device))[0].argmax().item())
                        fold_confusion[f"{int(row['label'])}->{pred}"] += 1
                        confusion[f"{int(row['label'])}->{pred}"] += 1
                        if row.get('reason') == 'other_fact_set':
                            hard[f"{int(row['label'])}->{pred}"] += 1
                per_fold.append({'seed': seed, 'fold': fold, 'n': len(test), 'confusion': dict(fold_confusion)})
        tp, fp, fn = confusion['1->1'], confusion['0->1'], confusion['1->0']
        report['arms'][arm] = {
            'acc': round((tp + confusion['0->0']) / max(1, sum(confusion.values())), 3),
            'f1': round(2 * tp / max(1, 2 * tp + fp + fn), 3),
            'posRecall': round(tp / max(1, tp + fn), 3),
            'negRecall': round(confusion['0->0'] / max(1, confusion['0->0'] + fp), 3),
            'hardNegRecall': round(hard.get('0->0', 0) / max(1, sum(hard.values())), 3),
            'confusion': dict(confusion), 'perFold': per_fold,
        }
    (HERE / f'cv-{args.field}.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps({k: v for k, v in report.items() if k != 'arms'}, ensure_ascii=False))
    for arm, data in report['arms'].items():
        print(arm, json.dumps({k: v for k, v in data.items() if k != 'perFold'}, ensure_ascii=False))


if __name__ == '__main__':
    main()
