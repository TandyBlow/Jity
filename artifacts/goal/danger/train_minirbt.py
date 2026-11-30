"""S53: MiniRBT danger/target probe on the data Agent's T51 set.

120 split rows (96 train / 24 test), five danger levels and four target
classes, assistant labels. The char n-gram control was 0.375 exact / 0.708
adjacent, so this checks whether a small semantic encoder changes the picture
before any sanity-severity wiring.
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
ROWS = Path('D:/others/Jity/artifacts/goal/danger/rows.jsonl')
OUT = HERE / 'minirbt.json'
DANGER = ['none', 'low', 'moderate', 'high', 'imminent']
TARGET = ['self', 'other', 'both', 'none']
SEEDS = [20261129, 20261130, 20261131]
MAXLEN = 96


class Heads(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        hidden = self.bert.config.hidden_size
        self.danger = nn.Linear(hidden, len(DANGER))
        self.target = nn.Linear(hidden, len(TARGET))

    def forward(self, ids, mask):
        cls = self.bert(input_ids=ids, attention_mask=mask).last_hidden_state[:, 0]
        return self.danger(cls), self.target(cls)


def metrics(true, pred, labels):
    acc = sum(1 for a, b in zip(true, pred) if a == b) / len(true)
    f1 = []
    for c in range(len(labels)):
        tp = sum(1 for a, b in zip(true, pred) if a == c and b == c)
        fp = sum(1 for a, b in zip(true, pred) if a != c and b == c)
        fn = sum(1 for a, b in zip(true, pred) if a == c and b != c)
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        f1.append(2 * p * r / (p + r) if p + r else 0.0)
    return {'acc': round(acc, 3), 'macro_f1': round(sum(f1) / len(f1), 3),
            'pred': dict(Counter(labels[i] for i in pred)), 'true': dict(Counter(labels[i] for i in true))}


def main():
    rows = [json.loads(line) for line in ROWS.read_text(encoding='utf-8').splitlines() if line.strip()]
    tok = BertTokenizer(vocab_file=str(SNAP / 'vocab.txt'))
    for row in rows:
        enc = tok(row['text'], truncation=True, padding='max_length', max_length=MAXLEN)
        row['ids'] = enc['input_ids']
        row['mask'] = enc['attention_mask']
        row['d'] = DANGER.index(row['danger'])
        row['t'] = TARGET.index(row['target'])
    train = [row for row in rows if row['split'] == 'train']
    test = [row for row in rows if row['split'] == 'test']
    dw = torch.tensor([len(train) / (len(DANGER) * sum(1 for row in train if row['d'] == c)) for c in range(len(DANGER))])
    tw = torch.tensor([len(train) / (len(TARGET) * sum(1 for row in train if row['t'] == c)) for c in range(len(TARGET))])
    runs = []
    for seed in SEEDS:
        random.seed(seed)
        torch.manual_seed(seed)
        model = Heads()
        opt = torch.optim.AdamW(model.parameters(), lr=3e-5)
        ld, lt = nn.CrossEntropyLoss(weight=dw), nn.CrossEntropyLoss(weight=tw)
        for _ in range(40):
            random.shuffle(train)
            model.train()
            for start in range(0, len(train), 16):
                chunk = train[start:start + 16]
                ids = torch.tensor([row['ids'] for row in chunk])
                mask = torch.tensor([row['mask'] for row in chunk])
                d = torch.tensor([row['d'] for row in chunk])
                t = torch.tensor([row['t'] for row in chunk])
                opt.zero_grad()
                pd, pt = model(ids, mask)
                (ld(pd, d) + lt(pt, t)).backward()
                opt.step()
        model.eval()
        with torch.no_grad():
            pd, pt = model(torch.tensor([row['ids'] for row in test]), torch.tensor([row['mask'] for row in test]))
        danger_pred = pd.argmax(1).tolist()
        true_d = [row['d'] for row in test]
        runs.append({
            'seed': seed,
            'danger': metrics(true_d, danger_pred, DANGER),
            'adjacent': round(sum(1 for a, b in zip(true_d, danger_pred) if abs(a - b) <= 1) / len(test), 3),
            'target': metrics([row['t'] for row in test], pt.argmax(1).tolist(), TARGET),
        })
        if seed == SEEDS[0]:
            torch.save(model.state_dict(), ROOT / '.local/micro-heads/danger.pt')
    summary = {}
    for key in ('danger', 'target'):
        for metric in ('acc', 'macro_f1'):
            values = [run[key][metric] for run in runs]
            summary[f'{key}_{metric}'] = {'mean': round(float(np.mean(values)), 3),
                                           'sd': round(float(np.std(values)), 3), 'values': values}
    summary['adjacent'] = {'mean': round(float(np.mean([run['adjacent'] for run in runs])), 3),
                           'values': [run['adjacent'] for run in runs]}
    report = {'rows': {'train': len(train), 'test': len(test)},
              'majority_danger': round(max(Counter(row['d'] for row in train).values()) / len(train), 3),
              'summary': summary, 'runs': runs}
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({'rows': report['rows'], 'summary': summary}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
