"""S49: MiniRBT sanity/personality update probe on the data Agent's T56 set.

170 rows (110 train / 60 character-held-out test). Two heads on one encoder:
update yes/no and a five-way sanity-severity class derived from the user's
ranges (zero / small -1..-2 / severe -3..-8 / death <=-9 / positive). Three
seeds; the char-ngram control (train_psyche_lr.py) stays the baseline.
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
ROWS = Path('D:/others/Jity/artifacts/goal/psyche-transition/rows.jsonl')
OUT = HERE / 'psyche-minirbt.json'
MAXLEN = 128
SEVERITY = ['zero', 'small', 'severe', 'death', 'positive']
SEEDS = [20261129, 20261130, 20261131]


def severity(delta):
    if delta == 0:
        return 'zero'
    if delta > 0:
        return 'positive'
    if delta >= -2:
        return 'small'
    if delta >= -8:
        return 'severe'
    return 'death'


def text_of(row):
    base = row['baseline']
    return (f"人格：{base['personality']} 理智：{base['sanity']}"
            f" 关系：{base.get('relationships', '')} 事件：{row['event']}")


class Heads(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        hidden = self.bert.config.hidden_size
        self.update = nn.Linear(hidden, 2)
        self.severity = nn.Linear(hidden, len(SEVERITY))

    def forward(self, ids, mask):
        cls = self.bert(input_ids=ids, attention_mask=mask).last_hidden_state[:, 0]
        return self.update(cls), self.severity(cls)


def metrics(true, pred, labels):
    acc = sum(1 for a, b in zip(true, pred) if a == b) / len(true)
    f1 = []
    for c in range(len(labels)):
        tp = sum(1 for a, b in zip(true, pred) if a == c and b == c)
        fp = sum(1 for a, b in zip(true, pred) if a != c and b == c)
        fn = sum(1 for a, b in zip(true, pred) if a == c and b != c)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1.append(2 * precision * recall / (precision + recall) if precision + recall else 0.0)
    confusion = [[sum(1 for a, b in zip(true, pred) if a == i and b == j) for j in range(len(labels))]
                 for i in range(len(labels))]
    return {'acc': round(acc, 3), 'macro_f1': round(sum(f1) / len(f1), 3),
            'pred': dict(Counter(labels[i] for i in pred)),
            'true': dict(Counter(labels[i] for i in true)),
            'confusion_labels': labels, 'confusion': confusion}


def main():
    rows = [json.loads(line) for line in ROWS.read_text(encoding='utf-8').splitlines() if line.strip()]
    tok = BertTokenizer(vocab_file=str(SNAP / 'vocab.txt'))
    for row in rows:
        enc = tok(text_of(row), truncation=True, padding='max_length', max_length=MAXLEN)
        row['ids'] = enc['input_ids']
        row['mask'] = enc['attention_mask']
        row['u'] = 0 if row['judgment']['update'] == 'yes' else 1
        row['s'] = SEVERITY.index(severity(row['judgment']['sanityDelta']))
    train = [row for row in rows if row['split'] == 'train']
    test = [row for row in rows if row['split'] == 'test']
    uw = torch.tensor([len(train) / (2 * sum(1 for row in train if row['u'] == c)) for c in (0, 1)])
    sw = torch.tensor([len(train) / (len(SEVERITY) * sum(1 for row in train if row['s'] == c)) for c in range(len(SEVERITY))])
    results = []
    for seed in SEEDS:
        random.seed(seed)
        torch.manual_seed(seed)
        model = Heads()
        opt = torch.optim.AdamW(model.parameters(), lr=3e-5)
        lu, ls = nn.CrossEntropyLoss(weight=uw), nn.CrossEntropyLoss(weight=sw)
        batch = 16
        for _ in range(40):
            random.shuffle(train)
            model.train()
            for start in range(0, len(train), batch):
                chunk = train[start:start + batch]
                ids = torch.tensor([row['ids'] for row in chunk])
                mask = torch.tensor([row['mask'] for row in chunk])
                u = torch.tensor([row['u'] for row in chunk])
                s = torch.tensor([row['s'] for row in chunk])
                opt.zero_grad()
                pu, ps = model(ids, mask)
                (lu(pu, u) + ls(ps, s)).backward()
                opt.step()
        model.eval()
        if seed == SEEDS[0]:
            weights = ROOT / '.local/micro-heads/psyche-update.pt'
            weights.parent.mkdir(parents=True, exist_ok=True)
            torch.save(model.state_dict(), weights)
        with torch.no_grad():
            pu, ps = model(torch.tensor([row['ids'] for row in test]), torch.tensor([row['mask'] for row in test]))
        results.append({
            'seed': seed,
            'update': metrics([row['u'] for row in test], pu.argmax(1).tolist(), ['yes', 'no']),
            'severity': metrics([row['s'] for row in test], ps.argmax(1).tolist(), SEVERITY),
        })
    summary = {}
    for key in ('update', 'severity'):
        for metric in ('acc', 'macro_f1'):
            values = [row[key][metric] for row in results]
            summary[f'{key}_{metric}'] = {'mean': round(float(np.mean(values)), 3),
                                           'sd': round(float(np.std(values)), 3),
                                           'values': values}
    report = {
        'rows': {'train': len(train), 'test': len(test)},
        'test_majority_update': round(max(Counter(row['u'] for row in test).values()) / len(test), 3),
        'test_majority_severity': round(max(Counter(row['s'] for row in test).values()) / len(test), 3),
        'summary': summary,
        'runs': results,
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report['summary'], ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
