# -*- coding: utf-8 -*-
"""E2 fact selector: 3-class segment classifier (must / optional / forbidden).

Input per segment: player input + the segment text. Turn-grouped leave-one-
session-out CV (abn/ops/plan/push/talk/smoke), MiniRBT CLS. Reports must
recall/precision and forbidden precision per held-out session, plus the
majority baseline (everything optional).
"""
import json
import os
import random
from collections import Counter
from pathlib import Path

import torch
import torch.nn as nn
from transformers import BertModel, BertTokenizerFast

ROOT = Path(os.environ.get('JITY_ROOT', 'D:/others/Jity'))
HERE = ROOT / 'artifacts/goal/narration-selection-e2'
SNAP = ROOT / 'artifacts/benchmark/minirbt-h256-snapshot'
EPOCHS = 12
SEED = 20261130
LABELS = ['must', 'optional', 'forbidden']


class Selector(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        self.out = nn.Linear(self.bert.config.hidden_size, 3)

    def forward(self, ids, mask):
        states = self.bert(input_ids=ids, attention_mask=mask).last_hidden_state
        maskf = mask.unsqueeze(-1).float()
        pooled = (states * maskf).sum(1) / maskf.sum(1).clamp(min=1)
        return self.out(pooled)


def load_rows():
    rows = []
    for name in ('labels-abn.jsonl', 'labels-abn2.jsonl', 'labels-abn3.jsonl'):
        path = HERE / name
        if not path.exists():
            continue
        for line in path.read_text(encoding='utf-8').splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            session = rec['turn'].split('-')[0]
            for fact in rec['facts']:
                rows.append({'turn': rec['turn'], 'session': session, 'input': rec['input'],
                             'text': fact['text'], 'label': fact['select'],
                             'role': fact['role'], 'action_exists': fact.get('action_exists'),
                             'goal_outcome': fact.get('goal_outcome')})
    return rows


def text_of(row):
    return f"玩家输入：{row['input']}\n片段：{row['text']}"


def train(tok, rows, epochs=EPOCHS):
    random.seed(SEED)
    torch.manual_seed(SEED)
    model = Selector()
    opt = torch.optim.AdamW(model.parameters(), lr=5e-5)
    ce = nn.CrossEntropyLoss()
    for epoch in range(epochs):
        random.shuffle(rows)
        for start in range(0, len(rows), 16):
            chunk = rows[start:start + 16]
            enc = tok([text_of(r) for r in chunk], padding=True, truncation=True, max_length=192, return_tensors='pt')
            labels = torch.tensor([LABELS.index(r['label']) for r in chunk])
            logits = model(enc['input_ids'], enc['attention_mask'])
            loss = ce(logits, labels)
            opt.zero_grad()
            loss.backward()
            opt.step()
    model.eval()
    return model


def main():
    rows = load_rows()
    tok = BertTokenizerFast.from_pretrained(SNAP)
    sessions = sorted({r['session'] for r in rows})
    report = {'segments': len(rows), 'labelCounts': dict(Counter(r['label'] for r in rows)), 'folds': {}}
    totals = Counter()
    for held in sessions:
        train_rows = [r for r in rows if r['session'] != held]
        test_rows = [r for r in rows if r['session'] == held]
        if not test_rows or not train_rows:
            continue
        model = train(tok, train_rows)
        tp = fp = fn = fp_forbidden = forbidden_total = 0
        exact = 0
        predictions = []
        with torch.no_grad():
            for start in range(0, len(test_rows), 16):
                chunk = test_rows[start:start + 16]
                enc = tok([text_of(r) for r in chunk], padding=True, truncation=True, max_length=192, return_tensors='pt')
                pred = model(enc['input_ids'], enc['attention_mask']).argmax(-1).tolist()
                for r, p in zip(chunk, pred):
                    label = LABELS[p]
                    predictions.append({'fold': held, 'turn': r['turn'], 'role': r['role'],
                                        'label': r['label'], 'pred': label, 'text': r['text'], 'input': r['input']})
                    if r['label'] == 'must':
                        if label == 'must':
                            tp += 1
                        else:
                            fn += 1
                    elif label == 'must':
                        fp += 1
                    if r['label'] == 'forbidden':
                        forbidden_total += 1
                        if label == 'must':
                            fp_forbidden += 1
                    exact += int(label == r['label'])
        report['folds'][held] = {
            'rows': len(test_rows),
            'mustRecall': round(tp / (tp + fn), 3) if tp + fn else None,
            'mustPrecision': round(tp / (tp + fp), 3) if tp + fp else None,
            'forbiddenAssertedRate': round(fp_forbidden / forbidden_total, 3) if forbidden_total else None,
            'allLabelAccuracy': round(exact / len(test_rows), 3),
            'majorityOptional': round(sum(1 for r in test_rows if r['label'] == 'optional') / len(test_rows), 3),
            'predictions': predictions,
        }
        totals['tp'] += tp
        totals['fp'] += fp
        totals['fn'] += fn
        totals['fb'] += fp_forbidden
        totals['ft'] += forbidden_total
        totals['n'] += len(test_rows)
        (HERE / 'selector-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    report['overall'] = {
        'mustRecall': round(totals['tp'] / (totals['tp'] + totals['fn']), 3) if totals['tp'] + totals['fn'] else None,
        'mustPrecision': round(totals['tp'] / (totals['tp'] + totals['fp']), 3) if totals['tp'] + totals['fp'] else None,
        'forbiddenAssertedRate': round(totals['fb'] / totals['ft'], 3) if totals['ft'] else None,
    }
    (HERE / 'selector-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
