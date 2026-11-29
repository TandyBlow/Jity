# -*- coding: utf-8 -*-
"""T08: cross-world support eval. Train the support-info head on the drill
world and test on the hand-authored mistport claims/facts; baseline vs the
matched-pair contrastive term."""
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
TEST = HERE / 'mistport-support.jsonl'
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


def main():
    rows = [json.loads(l) for l in open(DATA, encoding='utf8') if l.strip()]
    train = [r for r in rows if r['field'] == 'info' and not str(r['rowId']).startswith('sm10-')]
    test = [json.loads(l) for l in open(TEST, encoding='utf8') if l.strip()]
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    tok = BertTokenizer.from_pretrained(SNAP)
    lossf = nn.CrossEntropyLoss(reduction='none')
    pair_map = {r['claim']: r for r in train if not r['label'] and r.get('reason') == 'other_fact_set'}
    report = {'train': len(train), 'test': len(test), 'arms': {}}
    for arm in ('baseline', 'contrastive'):
        runs = []
        for seed in SEEDS:
            random.seed(seed)
            torch.manual_seed(seed)
            model = Head().to(device)
            opt = torch.optim.AdamW(model.parameters(), lr=2e-5)
            data = [(r, *encode(tok, f"主张：{r['claim']}\n结算事实：{r['facts']}")) for r in train]
            for _ in range(20):
                random.shuffle(data)
                model.train()
                for row, ids, mask in data:
                    opt.zero_grad()
                    logits = model(ids.to(device), mask.to(device))
                    loss = lossf(logits, torch.tensor([int(row['label'])], device=device)).mean()
                    if arm == 'contrastive' and row['label'] and row['claim'] in pair_map:
                        neg = pair_map[row['claim']]
                        nids, nmask = encode(tok, f"主张：{neg['claim']}\n结算事实：{neg['facts']}")
                        nlogits = model(nids.to(device), nmask.to(device))
                        loss = loss + torch.nn.functional.softplus(-(logits[0, 1] - logits[0, 0]
                                                                     - (nlogits[0, 1] - nlogits[0, 0])))
                    loss.backward()
                    opt.step()
            model.eval()
            confusion = Counter()
            with torch.no_grad():
                for row in test:
                    ids, mask = encode(tok, f"主张：{row['claim']}\n结算事实：{row['facts']}")
                    pred = int(model(ids.to(device), mask.to(device))[0].argmax().item())
                    confusion[f"{int(row['label'])}->{pred}"] += 1
            tp, fp, fn = confusion['1->1'], confusion['0->1'], confusion['1->0']
            runs.append({'seed': seed, 'confusion': dict(confusion),
                         'acc': round((tp + confusion['0->0']) / max(1, len(test)), 3),
                         'f1': round(2 * tp / max(1, 2 * tp + fp + fn), 3)})
        report['arms'][arm] = runs
    summary = {arm: {'acc': round(sum(r['acc'] for r in runs) / len(runs), 3),
                     'f1': round(sum(r['f1'] for r in runs) / len(runs), 3),
                     'confusions': [r['confusion'] for r in runs]}
               for arm, runs in report['arms'].items()}
    (HERE / 'mistport-summary.json').write_text(json.dumps({'report': report, 'summary': summary},
                                                           ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
