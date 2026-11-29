# -*- coding: utf-8 -*-
"""T07: does upweighting the failure class (other_fact_set negatives) fix the
support-info head's false positives? Same Head/encode as train_support_head.py;
arms differ only in per-row loss weight. Holdout sm10- (info) / sm6- (env)."""
import argparse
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


def weight_for(row, arm, pos_ratio):
    if arm in ('baseline', 'contrastive'):
        return 1.0
    if arm == 'balanced':
        return pos_ratio if row['label'] else 1.0
    if arm in ('hard2', 'hard3'):
        factor = 2.0 if arm == 'hard2' else 3.0
        return factor if (row.get('reason') == 'other_fact_set' and not row['label']) else 1.0
    raise ValueError(arm)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--field', choices=['info', 'env'], default='info')
    parser.add_argument('--holdout', default='sm10-')
    parser.add_argument('--epochs', type=int, default=20)
    parser.add_argument('--seeds', default='20261127,20261128,20261129')
    parser.add_argument('--arms', default='baseline,balanced,hard2,hard3,contrastive')
    args = parser.parse_args()
    rows = [json.loads(l) for l in open(DATA, encoding='utf8') if l.strip()]
    rows = [r for r in rows if r['field'] == args.field]
    holdout = [r for r in rows if str(r['rowId']).startswith(args.holdout)]
    train = [r for r in rows if not str(r['rowId']).startswith(args.holdout)]
    counts = Counter(r['label'] for r in train)
    pos_ratio = counts[False] / max(1, counts[True])
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    tok = BertTokenizer.from_pretrained(SNAP)
    lossf = nn.CrossEntropyLoss(reduction='none')
    pair_map = {r['claim']: r for r in train if not r['label'] and r.get('reason') == 'other_fact_set'}
    result = {'field': args.field, 'holdout': len(holdout), 'train': len(train),
              'pairs': sum(1 for r in train if r['label'] and r['claim'] in pair_map), 'arms': {}}
    for arm in args.arms.split(','):
        runs = []
        for seed in [int(x) for x in args.seeds.split(',')]:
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
                    loss = lossf(logits, torch.tensor([int(row['label'])], device=device))
                    loss = loss * weight_for(row, arm, pos_ratio)
                    loss = loss.mean()
                    if arm == 'contrastive' and row['label'] and row['claim'] in pair_map:
                        neg_row = pair_map[row['claim']]
                        nids, nmask = encode(tok, f"主张：{neg_row['claim']}\n结算事实：{neg_row['facts']}")
                        neg_logits = model(nids.to(device), nmask.to(device))
                        pos_score = logits[0, 1] - logits[0, 0]
                        neg_score = neg_logits[0, 1] - neg_logits[0, 0]
                        loss = loss + torch.nn.functional.softplus(-(pos_score - neg_score))
                    loss.backward()
                    opt.step()
            model.eval()
            confusion, hard = Counter(), Counter()
            with torch.no_grad():
                for row in holdout:
                    ids, mask = encode(tok, f"主张：{row['claim']}\n结算事实：{row['facts']}")
                    pred = int(model(ids.to(device), mask.to(device))[0].argmax().item())
                    confusion[f"{int(row['label'])}->{pred}"] += 1
                    if row.get('reason') == 'other_fact_set':
                        hard[f"{int(row['label'])}->{pred}"] += 1
            tp = confusion['1->1']
            fp = confusion['0->1']
            fn = confusion['1->0']
            acc = (tp + confusion['0->0']) / max(1, len(holdout))
            f1 = 2 * tp / max(1, 2 * tp + fp + fn)
            runs.append({'seed': seed, 'confusion': dict(confusion), 'hard': dict(hard),
                         'acc': round(acc, 3), 'f1': round(f1, 3)})
        result['arms'][arm] = runs
    summary = {'field': args.field, 'holdout': len(holdout), 'train': len(train)}
    for arm, runs in result['arms'].items():
        summary[arm] = {'acc': round(sum(r['acc'] for r in runs) / len(runs), 3),
                        'f1': round(sum(r['f1'] for r in runs) / len(runs), 3),
                        'hardNegRecall': round(sum(r['hard'].get('0->0', 0) for r in runs) /
                                               max(1, sum(sum(r['hard'].values()) for r in runs)), 3),
                        'confusions': [r['confusion'] for r in runs]}
    (HERE / f'summary-{args.field}.json').write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
