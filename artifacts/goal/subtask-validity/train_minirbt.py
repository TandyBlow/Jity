"""S52: MiniRBT subtask-validity probe on the data Agent's T59 set.

120 rows / 92 train / 28 test, four balanced labels (valid, restatement,
wrong_owner, parent_conflict), assistant labels. The char n-gram control is
0.750 accuracy / 0.752 macro-F1. Three seeds; no tuning on the test rows.
"""
import json
import random
from collections import Counter
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from transformers import BertModel, BertTokenizer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SNAP = ROOT / 'artifacts/benchmark/minirbt-h256-snapshot'
ROWS = Path('D:/others/Jity/artifacts/goal/subtask-validity/rows.jsonl')
OUT = HERE / 'minirbt.json'
MAXLEN = 160
LABELS = ['valid', 'restatement', 'wrong_owner', 'parent_conflict']
SEEDS = [20261129, 20261130, 20261131]


def text_of(row):
    proposal = row['proposal']
    return (f"父任务：{row['parentGoal']} 状态：{row['state']} 事件：{row['event']}"
            f" 提议：{proposal['subtask']} 执行者：{proposal['owner']}")


class Head(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        self.out = nn.Linear(self.bert.config.hidden_size, len(LABELS))

    def forward(self, ids, mask):
        return self.out(self.bert(input_ids=ids, attention_mask=mask).last_hidden_state[:, 0])


def metrics(true, pred):
    acc = sum(1 for a, b in zip(true, pred) if a == b) / len(true)
    f1 = []
    for c in range(len(LABELS)):
        tp = sum(1 for a, b in zip(true, pred) if a == c and b == c)
        fp = sum(1 for a, b in zip(true, pred) if a != c and b == c)
        fn = sum(1 for a, b in zip(true, pred) if a == c and b != c)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1.append(2 * precision * recall / (precision + recall) if precision + recall else 0.0)
    confusion = [[sum(1 for a, b in zip(true, pred) if a == i and b == j) for j in range(len(LABELS))]
                 for i in range(len(LABELS))]
    return {'acc': round(acc, 3), 'macro_f1': round(sum(f1) / len(f1), 3),
            'pred': dict(Counter(LABELS[i] for i in pred)), 'true': dict(Counter(LABELS[i] for i in true)),
            'confusion': confusion}


def main():
    rows = [json.loads(line) for line in ROWS.read_text(encoding='utf-8').splitlines() if line.strip()]
    tok = BertTokenizer(vocab_file=str(SNAP / 'vocab.txt'))
    for row in rows:
        enc = tok(text_of(row), truncation=True, padding='max_length', max_length=MAXLEN)
        row['ids'] = enc['input_ids']
        row['mask'] = enc['attention_mask']
        row['y'] = LABELS.index(row['judgment']['label'])
    train = [row for row in rows if row['split'] == 'train']
    test = [row for row in rows if row['split'] == 'test']
    weights = torch.tensor([len(train) / (len(LABELS) * sum(1 for row in train if row['y'] == c))
                            for c in range(len(LABELS))])
    results = []
    for seed in SEEDS:
        random.seed(seed)
        torch.manual_seed(seed)
        model = Head()
        opt = torch.optim.AdamW(model.parameters(), lr=3e-5)
        lossfn = nn.CrossEntropyLoss(weight=weights)
        for _ in range(40):
            random.shuffle(train)
            model.train()
            for start in range(0, len(train), 16):
                chunk = train[start:start + 16]
                ids = torch.tensor([row['ids'] for row in chunk])
                mask = torch.tensor([row['mask'] for row in chunk])
                y = torch.tensor([row['y'] for row in chunk])
                opt.zero_grad()
                lossfn(model(ids, mask), y).backward()
                opt.step()
        model.eval()
        with torch.no_grad():
            logits = model(torch.tensor([row['ids'] for row in test]), torch.tensor([row['mask'] for row in test]))
        results.append(metrics([row['y'] for row in test], logits.argmax(1).tolist()))
        if seed == SEEDS[0]:
            torch.save(model.state_dict(), ROOT / '.local/micro-heads/subtask-validity.pt')
    summary = {key: {'mean': round(float(np.mean([row[key] for row in results])), 3),
                     'sd': round(float(np.std([row[key] for row in results])), 3),
                     'values': [row[key] for row in results]}
               for key in ('acc', 'macro_f1')}
    report = {'rows': {'train': len(train), 'test': len(test)}, 'labels': LABELS,
              'majority': round(max(Counter(row['y'] for row in test).values()) / len(test), 3),
              'summary': summary, 'runs': results}
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({'majority': report['majority'], 'summary': summary,
                      'confusion0': results[0]['confusion']}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
