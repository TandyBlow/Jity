# -*- coding: utf-8 -*-
"""Leave-one-session-out proposal matching ranker (MiniRBT pair, BCE), task v2.

Pair = (projection text, proposal text) with label. Positives pair a row's own
proposal with its own projection; hard negatives pair the same proposal with
another actor's projection; easy negatives pair another actor's proposal with
this projection. Metrics per held-out session: AUC, top-1 positive, first
proposal top-1. Bar: AUC >= 0.7 and top-1 >= random + 0.15.
"""
import json
import os
import random
from collections import Counter
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from transformers import BertModel, BertTokenizerFast

ROOT = Path(os.environ.get('JITY_ROOT', 'D:/others/Jity'))
HERE = ROOT / 'artifacts/goal/npc-generation'
SNAP = ROOT / 'artifacts/benchmark/minirbt-h256-snapshot'
EPOCHS = 10
SEED = 20261201
MAXLEN = 256


class Ranker(nn.Module):
    def __init__(self):
        super().__init__()
        self.bert = BertModel.from_pretrained(SNAP)
        self.out = nn.Linear(self.bert.config.hidden_size, 1)

    def forward(self, ids, mask):
        states = self.bert(input_ids=ids, attention_mask=mask).last_hidden_state
        maskf = mask.unsqueeze(-1).float()
        pooled = (states * maskf).sum(1) / maskf.sum(1).clamp(min=1)
        return self.out(pooled).squeeze(-1)


def session_of(row):
    turn = (row.get('input') or {}).get('sourceTurn') or ''
    if turn.startswith('nb2'):
        return 'nb2'
    if turn.startswith('nb3'):
        return 'nb3'
    return 'uk'


def projection_of(inp):
    def names(entries):
        return ','.join(entry.get('name') or entry.get('id', '') for entry in entries)
    events = '；'.join(inp.get('recentEvents') or [])
    tasks = '；'.join(task.get('goal', '') for task in (inp.get('tasks') or []))
    personality = (inp.get('personality') or [''])[0][:40]
    return (f"{inp.get('actorName')} 人格={personality} 理智={inp.get('sanity')} "
            f"任务={tasks} 可见={names(inp.get('visible') or [])} "
            f"持有={names(inp.get('held') or [])} 事件={events}")


def prop_text(proposal):
    return f"{proposal.get('verb', '')} {proposal['text']}"


def build_folds(rows):
    rng = random.Random(SEED)
    sessions = sorted({session_of(r) for r in rows})
    folds = {}
    for held in sessions:
        train, test = [], []
        for row in rows:
            group = row['id']
            pairs = [{'a': projection_of(row['input']), 'b': prop_text(p), 'y': 1.0, 'kind': 'pos',
                      'group': group, 'first': p is row['proposals'][0]} for p in row['proposals']]
            pool = [other for other in rows if other is not row and session_of(other) == session_of(row)
                    and other['input']['actorId'] != row['input']['actorId']]
            rng.shuffle(pool)
            if pool:
                wrong = projection_of(pool[0]['input'])
                pairs += [{'a': wrong, 'b': prop_text(p), 'y': 0.0, 'kind': 'hard', 'group': group, 'first': False}
                          for p in row['proposals']]
                pairs += [{'a': projection_of(row['input']), 'b': prop_text(p), 'y': 0.0, 'kind': 'easy',
                           'group': group, 'first': False}
                          for other in pool[:3] for p in other['proposals']][:6]
            (test if session_of(row) == held else train).extend(pairs)
        folds[held] = (train, test)
    return folds


def encode(tok, pairs):
    return tok([p['a'] for p in pairs], [p['b'] for p in pairs], padding=True,
               truncation=True, max_length=MAXLEN, return_tensors='pt')


def train(tok, pairs):
    random.seed(SEED)
    torch.manual_seed(SEED)
    model = Ranker()
    opt = torch.optim.AdamW(model.parameters(), lr=5e-5)
    bce = nn.BCEWithLogitsLoss()
    for _epoch in range(EPOCHS):
        random.shuffle(pairs)
        for start in range(0, len(pairs), 8):
            chunk = pairs[start:start + 8]
            enc = encode(tok, chunk)
            labels = torch.tensor([p['y'] for p in chunk])
            loss = bce(model(enc['input_ids'], enc['attention_mask']), labels)
            opt.zero_grad()
            loss.backward()
            opt.step()
    model.eval()
    return model


def auc(pos, neg):
    if not pos or not neg:
        return None
    wins = sum(1.0 if p > n else 0.5 if p == n else 0.0 for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


def main():
    rows = [json.loads(l) for l in (HERE / 'runtime-proposals.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
    tok = BertTokenizerFast.from_pretrained(SNAP)
    folds = build_folds(rows)
    report = {'rows': len(rows), 'task': 'v2 hard-negative matching', 'sessions': sorted(folds), 'folds': {}}
    for held, (train_pairs, test_pairs) in folds.items():
        model = train(tok, train_pairs)
        scored = []
        with torch.no_grad():
            for i in range(0, len(test_pairs), 16):
                chunk = test_pairs[i:i + 16]
                enc = encode(tok, chunk)
                out = model(enc['input_ids'], enc['attention_mask']).sigmoid().tolist()
                for pair, score in zip(chunk, out):
                    scored.append((pair['group'], pair['y'], pair['first'], score, pair['kind']))
        groups = {}
        for group, y, first, score, _kind in scored:
            groups.setdefault(group, []).append((score, y, first))
        pos = [item[3] for item in scored if item[1] == 1.0]
        neg = [item[3] for item in scored if item[1] == 0.0]
        hard = [item[3] for item in scored if item[4] == 'hard']
        easy = [item[3] for item in scored if item[4] == 'easy']
        random_top1 = np.mean([sum(1 for _, y, _ in v if y == 1.0) / len(v) for v in groups.values()])
        best = [max(v, key=lambda t: (t[0], t[2])) for v in groups.values()]
        top1 = np.mean([1.0 if b[1] == 1.0 else 0.0 for b in best])
        first_top1 = np.mean([1.0 if b[2] else 0.0 for b in best])
        report['folds'][held] = {'testRows': len(groups), 'positives': len(pos), 'negatives': len(neg),
                                 'auc': round(auc(pos, neg), 3),
                                 'aucHard': round(auc(pos, hard), 3), 'aucEasy': round(auc(pos, easy), 3),
                                 'top1': round(float(top1), 3), 'randomTop1': round(float(random_top1), 3),
                                 'firstProposalTop1': round(float(first_top1), 3)}
        print(json.dumps({held: report['folds'][held]}, ensure_ascii=False), flush=True)
    (HERE / 'ranking-report-v2.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
