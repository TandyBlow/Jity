# -*- coding: utf-8 -*-
"""T11: env_partial seed. Train the env existence head on the drill world,
test on the mistport partial-state seed; then add the first 8 seed rows to
training and test on the last 8 (data-addition probe)."""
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
DATA = ROOT / 'artifacts/goal/micro-workflow/semantic-existence.jsonl'
SEED = HERE / 'seed.jsonl'
SNAP = ROOT / 'artifacts/benchmark/minirbt-h256-snapshot'
SEEDS = [20261127, 20261128]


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


def train(tok, rows, seed, device):
    random.seed(seed)
    torch.manual_seed(seed)
    model = Head().to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=2e-5)
    lossf = nn.CrossEntropyLoss()
    data = [(r, *encode(tok, r['text'])) for r in rows]
    for _ in range(20):
        random.shuffle(data)
        model.train()
        for row, ids, mask in data:
            opt.zero_grad()
            loss = lossf(model(ids.to(device), mask.to(device)), torch.tensor([int(row['label'])], device=device))
            loss.backward()
            opt.step()
    return model


@torch.no_grad()
def predict(tok, model, rows, device):
    model.eval()
    out = []
    for row in rows:
        ids, mask = encode(tok, row['text'])
        out.append(int(model(ids.to(device), mask.to(device))[0].argmax().item()))
    return out


def stats(rows, preds):
    c = Counter((int(r['label']), p) for r, p in zip(rows, preds))
    tp, fp, fn = c[(1, 1)], c[(0, 1)], c[(1, 0)]
    partial = [i for i, r in enumerate(rows) if r['class'] == 'env_partial']
    return {'n': len(rows), 'acc': round((tp + c[(0, 0)]) / len(rows), 3),
            'f1': round(2 * tp / max(1, 2 * tp + fp + fn), 3),
            'posRecall': round(tp / max(1, tp + fn), 3),
            'negRecall': round(c[(0, 0)] / max(1, c[(0, 0)] + fp), 3),
            'partialRecall': round(sum(preds[i] for i in partial) / max(1, len(partial)), 3),
            'confusion': {f'{y}->{p}': n for (y, p), n in sorted(c.items())}}


def main():
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    tok = BertTokenizer.from_pretrained(SNAP)
    rows = [json.loads(l) for l in open(DATA, encoding='utf8') if l.strip()]
    w1 = [r for r in rows if r['field'] == 'env']
    seed_rows = [json.loads(l) for l in open(SEED, encoding='utf8') if l.strip()]
    add, test = seed_rows[:8], seed_rows[8:]
    report = {'w1Env': len(w1), 'seed': len(seed_rows), 'add': len(add), 'test': len(test), 'arms': {}}
    for arm in ('w1', 'w1+seed'):
        runs = []
        for seed in SEEDS:
            train_rows = w1 if arm == 'w1' else w1 + add
            model = train(tok, train_rows, seed, device)
            all_preds = predict(tok, model, seed_rows, device)
            test_preds = predict(tok, model, test, device)
            runs.append({'seed': seed, 'all16': stats(seed_rows, all_preds),
                         'heldout8': stats(test, test_preds)})
        report['arms'][arm] = runs
    (HERE / 'partial-summary.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps({arm: [{'seed': r['seed'], 'all16': r['all16'], 'heldout8': r['heldout8']} for r in runs]
                      for arm, runs in report['arms'].items()}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
