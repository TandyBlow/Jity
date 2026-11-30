# -*- coding: utf-8 -*-
"""S55 two-stage probe: item move gate + container pointer, vs the joint pair head.

Hypothesis: with tiny data the joint pair model cannot hold abstention and
container choice at once (dev row top-1 fell 0.647 -> 0.300 after hard
negatives). Split the task:
  gate:    (fact, item) -> did this item move?   rows = every (row, item)
  pointer: (fact, item, container) -> which one? only rows whose target moves
Evaluate on scene B dev and the three real turns; report gate accuracy /
abstention and pointer row top-1 on gate-passed rows.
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
SEED = 20261130


class Head(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        self.out = nn.Linear(self.bert.config.hidden_size, 2)

    def forward(self, ids, mask):
        cls = self.bert(input_ids=ids, attention_mask=mask).last_hidden_state[:, 0]
        return self.out(cls)


def encode(tok, texts):
    enc = tok(texts, padding=True, truncation=True, max_length=MAXLEN, return_tensors='pt')
    return enc['input_ids'], enc['attention_mask']


def train(tok, rows, text_of, label_of, name):
    random.seed(SEED)
    torch.manual_seed(SEED)
    model = Head()
    opt = torch.optim.AdamW(model.parameters(), lr=2e-5)
    lossf = nn.CrossEntropyLoss()
    for epoch in range(EPOCHS):
        random.shuffle(rows)
        total = 0.0
        for start in range(0, len(rows), 16):
            chunk = rows[start:start + 16]
            ids, mask = encode(tok, [text_of(r) for r in chunk])
            labels = torch.tensor([label_of(r) for r in chunk])
            opt.zero_grad()
            loss = lossf(model(ids, mask), labels)
            loss.backward()
            opt.step()
            total += float(loss) * len(chunk)
        if epoch % 5 == 0 or epoch == EPOCHS - 1:
            print(json.dumps({'model': name, 'epoch': epoch + 1, 'loss': round(total / len(rows), 4)}), flush=True)
    model.eval()
    return model


def main():
    rows = [json.loads(line) for line in (HERE / 'rows.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    pairs = [json.loads(line) for line in (HERE / 'pairs.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    by_row = defaultdict(list)
    for pair in pairs:
        by_row[pair['rowId']].append(pair)
    tok = BertTokenizer.from_pretrained(SNAP)
    gate_rows, pointer_pairs = [], []
    for row in rows:
        targets = {t['entityId'] for t in row['target']}
        for item in row['items']:
            gate_rows.append({'row': row, 'item': item, 'moved': int(item['id'] in targets)})
            if item['id'] in targets:
                pointer_pairs.extend(p for p in by_row[row['id']] if p['item']['id'] == item['id'])
    gate_train = [r for r in gate_rows if r['row']['split'] == 'train']
    pointer_train = [p for p in pointer_pairs if p['split'] == 'train']
    print(json.dumps({'gateTrain': len(gate_train), 'gatePositive': sum(r['moved'] for r in gate_train),
                      'pointerTrain': len(pointer_train),
                      'pointerPositive': sum(p['label'] for p in pointer_train)}), flush=True)
    gate = train(tok, gate_train,
                 lambda r: f"事实：{r['row']['facts'][0]}\n物品：{r['item']['name']}",
                 lambda r: r['moved'], 'gate')
    pointer = train(tok, pointer_train,
                    lambda p: f"事实：{p['fact']}\n物品：{p['item']['name']}\n容器：{p['container']['name']}（{p['container']['kind']}）",
                    lambda p: p['label'], 'pointer')
    report = {'splits': {}}
    for split in ('train', 'dev', 'test-only'):
        subset = [r for r in gate_rows if r['row']['split'] == split]
        if not subset:
            continue
        gate_correct = gate_moves = 0
        pointer_correct = pointer_rows = 0
        abstain_ok = abstain = 0
        for chunk_start in range(0, len(subset), 16):
            chunk = subset[chunk_start:chunk_start + 16]
            ids, mask = encode(tok, [f"事实：{r['row']['facts'][0]}\n物品：{r['item']['name']}" for r in chunk])
            with torch.no_grad():
                probs = torch.softmax(gate(ids, mask), dim=1)[:, 1].numpy()
            for r, prob in zip(chunk, probs):
                fired = prob >= 0.5
                gate_correct += int(fired == bool(r['moved']))
                if r['moved']:
                    gate_moves += int(fired)
                    if not fired:
                        continue
                    candidates = [p for p in by_row[r['row']['id']] if p['item']['id'] == r['item']['id']]
                    cids, cmask = encode(tok, [f"事实：{p['fact']}\n物品：{p['item']['name']}\n容器：{p['container']['name']}（{p['container']['kind']}）" for p in candidates])
                    with torch.no_grad():
                        scores = torch.softmax(pointer(cids, cmask), dim=1)[:, 1].numpy()
                    target = [t['containerId'] for t in r['row']['target'] if t['entityId'] == r['item']['id']][0]
                    best = candidates[int(np.argmax(scores))]['container']['id']
                    pointer_correct += int(best == target)
                    pointer_rows += 1
                else:
                    abstain += 1
                    abstain_ok += int(not fired)
        positives = sum(1 for r in subset if r['moved'])
        report['splits'][split] = {
            'gateRows': len(subset), 'moveItems': positives, 'negativeItems': len(subset) - positives,
            'gateAccuracy': round(gate_correct / len(subset), 3),
            'gateRecall': round(gate_moves / positives, 3) if positives else None,
            'abstainedNegatives': f'{abstain_ok}/{abstain}',
            'pointerRowTop1': round(pointer_correct / pointer_rows, 3) if pointer_rows else None,
            'pointerEvaluated': pointer_rows,
        }
    OUT.mkdir(parents=True, exist_ok=True)
    torch.save(gate.cpu(), OUT / 'item-gate-minirbt.pt')
    torch.save(pointer.cpu(), OUT / 'item-pointer-minirbt.pt')
    (HERE / 'gate-pointer-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
