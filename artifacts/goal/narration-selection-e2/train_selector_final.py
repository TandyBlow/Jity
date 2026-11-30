# -*- coding: utf-8 -*-
"""Train the E2 fact selector on all segments for export (no CV, no eval).

Same architecture/data as train_selector.py; saves a path-free state_dict plus
a small report. Cross-session CV numbers remain the evidence; this run only
produces the deployable checkpoint.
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
            for fact in rec['facts']:
                rows.append({'input': rec['input'], 'text': fact['text'], 'label': fact['select']})
    return rows


def main():
    random.seed(SEED)
    torch.manual_seed(SEED)
    rows = load_rows()
    tok = BertTokenizerFast.from_pretrained(SNAP)
    model = Selector()
    opt = torch.optim.AdamW(model.parameters(), lr=5e-5)
    ce = nn.CrossEntropyLoss()
    for _epoch in range(EPOCHS):
        random.shuffle(rows)
        for start in range(0, len(rows), 16):
            chunk = rows[start:start + 16]
            texts = [f"玩家输入：{row['input']}\n片段：{row['text']}" for row in chunk]
            enc = tok(texts, padding=True, truncation=True, max_length=192, return_tensors='pt')
            labels = torch.tensor([LABELS.index(row['label']) for row in chunk])
            loss = ce(model(enc['input_ids'], enc['attention_mask']), labels)
            opt.zero_grad()
            loss.backward()
            opt.step()
    model.eval()
    with torch.no_grad():
        texts = [f"玩家输入：{row['input']}\n片段：{row['text']}" for row in rows]
        enc = tok(texts, padding=True, truncation=True, max_length=192, return_tensors='pt')
        preds = model(enc['input_ids'], enc['attention_mask']).argmax(-1).tolist()
    acc = sum(1 for row, pred in zip(rows, preds) if LABELS[pred] == row['label']) / len(rows)
    torch.save({key: value.clone() for key, value in model.state_dict().items()},
               HERE / 'selector-final-state.pt')
    report = {'segments': len(rows), 'labelCounts': dict(Counter(row['label'] for row in rows)),
              'trainAccuracy': round(acc, 3), 'epochs': EPOCHS}
    (HERE / 'selector-final-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
