# -*- coding: utf-8 -*-
"""S55 pairwise MiniRBT probe: pretrained encoder vs the char-ngram floor.

Same splits and metrics as train_pairs.py: scene A train, scene B dev, three
real turns test-only. Input: 事实 / 物品 / 容器. Reports pair accuracy,
row top-1, echo-current rate and negative abstention. Small data on purpose:
the question is whether the representation or the data volume is the blocker.
"""
import json
import os
import random
from collections import defaultdict
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from transformers import BertModel, BertTokenizer

ROOT = Path(os.environ.get('JITY_ROOT', 'D:/others/Jity'))
HERE = ROOT / 'artifacts/goal/item-positions'
SNAP = ROOT / 'artifacts/benchmark/minirbt-h256-snapshot'
OUT = ROOT / '.local/item-positions'
MAXLEN = 192
EPOCHS = 20
BATCH = 16
SEED = 20261130


class Head(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        self.out = nn.Linear(self.bert.config.hidden_size, 2)

    def forward(self, ids, mask):
        cls = self.bert(input_ids=ids, attention_mask=mask).last_hidden_state[:, 0]
        return self.out(cls)


def pair_text(pair):
    return f"事实：{pair['fact']}\n物品：{pair['item']['name']}\n容器：{pair['container']['name']}（{pair['container']['kind']}）"


def encode(tok, text):
    enc = tok([text], truncation=True, max_length=MAXLEN, return_tensors='pt')
    return enc['input_ids'], enc['attention_mask']


def main():
    random.seed(SEED)
    torch.manual_seed(SEED)
    rows = [json.loads(line) for line in (HERE / 'rows.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    pairs = [json.loads(line) for line in (HERE / 'pairs.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    by_row = defaultdict(list)
    for pair in pairs:
        by_row[pair['rowId']].append(pair)
    train_pairs = [p for p in pairs if p['split'] == 'train']
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    tok = BertTokenizer.from_pretrained(SNAP)
    model = Head().to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=2e-5)
    lossf = nn.CrossEntropyLoss()
    print(json.dumps({'trainPairs': len(train_pairs), 'positive': sum(p['label'] for p in train_pairs),
                      'device': device}), flush=True)
    for epoch in range(EPOCHS):
        random.shuffle(train_pairs)
        model.train()
        total = 0.0
        for start in range(0, len(train_pairs), BATCH):
            chunk = train_pairs[start:start + BATCH]
            texts = [pair_text(p) for p in chunk]
            enc = tok(texts, padding=True, truncation=True, max_length=MAXLEN, return_tensors='pt')
            labels = torch.tensor([p['label'] for p in chunk], device=device)
            opt.zero_grad()
            logits = model(enc['input_ids'].to(device), enc['attention_mask'].to(device))
            loss = lossf(logits, labels)
            loss.backward()
            opt.step()
            total += float(loss) * len(chunk)
        print(json.dumps({'epoch': epoch + 1, 'loss': round(total / max(1, len(train_pairs)), 4)}), flush=True)
    model.eval()
    report = {'trainPairs': len(train_pairs), 'positive': int(sum(p['label'] for p in train_pairs)), 'splits': {}}
    views = []
    for row in rows:
        for item in row['items']:
            candidates = [p for p in by_row[row['id']] if p['item']['id'] == item['id']]
            target = [t['containerId'] for t in row['target'] if t['entityId'] == item['id']]
            views.append({'row': row, 'item': item, 'candidates': candidates,
                          'current': (item.get('position') or {}).get('containerId'),
                          'target': target[0] if target else None})
    with torch.no_grad():
        for split in ('train', 'dev', 'test-only'):
            subset = [v for v in views if v['row']['split'] == split and v['candidates']]
            if not subset:
                continue
            pair_hits = pair_total = 0
            row_hits = echo_hits = abstain_ok = negatives = 0
            for view in subset:
                texts = [pair_text(p) for p in view['candidates']]
                enc = tok(texts, padding=True, truncation=True, max_length=MAXLEN, return_tensors='pt')
                probs = torch.softmax(model(enc['input_ids'].to(device), enc['attention_mask'].to(device)), dim=1)[:, 1].cpu().numpy()
                labels = [p['label'] for p in view['candidates']]
                pair_hits += sum(1 for s, l in zip(probs, labels) if (s >= 0.5) == bool(l))
                pair_total += len(labels)
                if view['target'] is None:
                    negatives += 1
                    abstain_ok += int(float(np.max(probs)) < 0.5)
                    continue
                best = view['candidates'][int(np.argmax(probs))]['container']['id']
                row_hits += int(best == view['target'])
                echo_hits += int(best == view['current'])
            positives = len(subset) - negatives
            report['splits'][split] = {
                'rows': len(subset), 'moveRows': positives, 'negativeRows': negatives,
                'pairAccuracy': round(pair_hits / pair_total, 3) if pair_total else None,
                'rowTop1': round(row_hits / positives, 3) if positives else None,
                'echoCurrentRate': round(echo_hits / positives, 3) if positives else None,
                'negativesAbstained': f'{abstain_ok}/{negatives}',
            }
    for split in ('dev', 'test-only'):
        subset = [v for v in views if v['row']['split'] == split and v['candidates'] and v['target']]
        if subset:
            hits = sum(1 for v in subset if v['target'] == v['current'])
            report['splits'].setdefault(split, {})['alwaysCurrentRowTop1'] = round(hits / len(subset), 3)
    OUT.mkdir(parents=True, exist_ok=True)
    torch.save(model.cpu(), OUT / 'item-pair-minirbt.pt')
    (HERE / 'minirbt-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
