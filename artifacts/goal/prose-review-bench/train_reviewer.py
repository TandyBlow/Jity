# -*- coding: utf-8 -*-
"""E5 reviewer: sentence-level supported/defect classifier on MiniRBT-H256.

Two input arms:
  joint      - one encoding of (sentence, full facts cut at max_length)
  clause-max - encode (sentence, clause) per fact clause, MIL max over clauses
Reports defectRecall / supportedAccept / balancedAcc per source and split.
T62 train rows (34) are the only training data; E1v3 is test-only.
"""
import json
import os
import random
from pathlib import Path

import torch
import torch.nn as nn
from transformers import BertModel, BertTokenizerFast

ROOT = Path(os.environ.get('JITY_ROOT', 'D:/others/Jity'))
HERE = ROOT / 'artifacts/goal/prose-review-bench'
SNAP = ROOT / 'artifacts/benchmark/minirbt-h256-snapshot'
MAXLEN = 256
EPOCHS = 12
SEED = 20261130
LABELS = ['supported', 'defect']


class Reviewer(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        self.out = nn.Linear(self.bert.config.hidden_size, 2)

    def forward(self, ids, mask):
        states = self.bert(input_ids=ids, attention_mask=mask).last_hidden_state
        maskf = mask.unsqueeze(-1).float()
        pooled = (states * maskf).sum(1) / maskf.sum(1).clamp(min=1)
        return self.out(pooled)


def load_rows():
    rows = []
    for line in (HERE / 'rows.jsonl').read_text(encoding='utf-8').splitlines():
        if line.strip():
            rows.append(json.loads(line))
    extra = HERE / 'extra-real-v3.jsonl'
    if extra.exists():
        for line in extra.read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            rows.append({'id': row['id'], 'source': 'E1v3-extra', 'split': 'train',
                         'facts': row['facts'], 'sentence': row['sentence'],
                         'label': row['label'], 'type': row['type']})
    return rows


def clauses_of(facts):
    parts = []
    for chunk in facts.replace('\n', '；').split('；'):
        chunk = chunk.strip(' 。')
        if chunk:
            parts.append(chunk)
    return parts[:32]


def instances(row, arm):
    if arm == 'joint':
        return [(row['sentence'], row['facts'])]
    parts = clauses_of(row['facts'])
    if not parts:
        parts = ['']
    return [(row['sentence'], p) for p in parts]


def encode(tok, pairs):
    a = [p[0] for p in pairs]
    b = [p[1] for p in pairs]
    return tok(a, b, padding=True, truncation=True, max_length=MAXLEN, return_tensors='pt')


def defect_margin(tok, model, row, arm):
    enc = encode(tok, instances(row, arm))
    logits = model(enc['input_ids'], enc['attention_mask'])
    return (logits[:, 1] - logits[:, 0]).max()


def train(tok, rows, arm):
    random.seed(SEED)
    torch.manual_seed(SEED)
    model = Reviewer()
    opt = torch.optim.AdamW(model.parameters(), lr=5e-5)
    bce = nn.BCEWithLogitsLoss()
    for _epoch in range(EPOCHS):
        random.shuffle(rows)
        for start in range(0, len(rows), 8):
            chunk = rows[start:start + 8]
            losses = []
            for row in chunk:
                margin = defect_margin(tok, model, row, arm)
                target = torch.tensor([1.0 if row['label'] == 'defect' else 0.0])
                losses.append(bce(margin.unsqueeze(0), target))
            loss = torch.stack(losses).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
    model.eval()
    return model


def predict(tok, model, row, arm):
    with torch.no_grad():
        return int(defect_margin(tok, model, row, arm).item() > 0)


def metrics(rows, preds):
    tp = fn = fp = tn = 0
    for row, pred in zip(rows, preds):
        truth = LABELS.index(row['label'])
        if truth == 1:
            tp += int(pred == 1)
            fn += int(pred == 0)
        else:
            fp += int(pred == 1)
            tn += int(pred == 0)
    return {
        'rows': len(rows),
        'defects': tp + fn,
        'supported': tn + fp,
        'defectRecall': round(tp / (tp + fn), 3) if tp + fn else None,
        'supportedAccept': round(tn / (tn + fp), 3) if tn + fp else None,
        'balancedAcc': round((tp / (tp + fn) + tn / (tn + fp)) / 2, 3) if (tp + fn) and (tn + fp) else None,
    }


def main():
    rows = load_rows()
    tok = BertTokenizerFast.from_pretrained(SNAP)
    train_rows = [r for r in rows if r['split'] == 'train' and r['source'] in ('T62', 'E1v3-extra')]
    groups = {
        'T62_train': [r for r in rows if r['source'] == 'T62' and r['split'] == 'train'],
        'T62_test': [r for r in rows if r['source'] == 'T62' and r['split'] == 'test'],
        'E1v3_testonly': [r for r in rows if r['source'] == 'E1v3'],
        'E1v3_extra_train': [r for r in rows if r['source'] == 'E1v3-extra'],
    }
    report = {'trainRows': len(train_rows), 'arms': {}, 'baselines': {'random_balancedAcc': 0.5, 'acceptAll': {'defectRecall': 0.0, 'supportedAccept': 1.0}}}
    for arm in ('joint', 'clause-max'):
        model = train(tok, train_rows, arm)
        report['arms'][arm] = {}
        for name, group in groups.items():
            preds = [predict(tok, model, r, arm) for r in group]
            report['arms'][arm][name] = metrics(group, preds)
            wrong = [r['id'] for r, p in zip(group, preds) if p != LABELS.index(r['label'])]
            report['arms'][arm][name]['errors'] = wrong[:20]
        print(json.dumps(report['arms'][arm], ensure_ascii=False, indent=1))
        (HERE / 'review-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
