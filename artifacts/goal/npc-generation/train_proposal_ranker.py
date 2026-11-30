# -*- coding: utf-8 -*-
"""Leave-one-session-out proposal ranker (MiniRBT pair, BCE).

Positives: the row's own proposals; negatives: 8 proposals from other actors in
the same session. Metrics per held-out session: AUC, top-1-is-positive vs random,
first-proposal-top-1. Pre-registered bar: AUC >= 0.7 and top-1 >= random + 0.15.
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
MAXLEN = 192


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


def projection(row):
    inp = row['input']
    def names(entries):
        return ','.join(entry.get('name') or entry.get('id', '') for entry in entries)
    events = '；'.join(inp.get('recentEvents') or [])
    tasks = '；'.join(task.get('goal', '') for task in (inp.get('tasks') or []))
    personality = (inp.get('personality') or [''])[0][:40]
    return (f"{inp.get('actorName')} 人格={personality} 理智={inp.get('sanity')} "
            f"任务={tasks} 可见={names(inp.get('visible') or [])} "
            f"持有={names(inp.get('held') or [])} 事件={events}")


def pair_text(row, proposal):
    return projection(row), f"{proposal.get('verb', '')} {proposal['text']}"


def build_folds(rows):
    rng = random.Random(SEED)
    sessions = sorted({session_of(r) for r in rows})
    folds = {}
    for held in sessions:
        train, test = [], []
        for row in rows:
            candidates = [(row, p, 1.0) for p in row['proposals']]
            pool = [other for other in rows if other is not row and session_of(other) == session_of(row)
                    and other['input']['actorId'] != row['input']['actorId']]
            rng.shuffle(pool)
            negatives = [(other, p, 0.0) for other in pool for p in other['proposals']][:8]
            group = candidates + negatives
            (test if session_of(row) == held else train).extend(group)
        folds[held] = (train, test)
    return folds


def encode(tok, pairs):
    a = [p[0] for p in pairs]
    b = [p[1] for p in pairs]
    return tok(a, b, padding=True, truncation=True, max_length=MAXLEN, return_tensors='pt')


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
            enc = encode(tok, [pair_text(r, p) for r, p, _ in chunk])
            labels = torch.tensor([label for _, _, label in chunk])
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
    report = {'rows': len(rows), 'sessions': sorted(folds), 'folds': {}}
    for held, (train_pairs, test_pairs) in folds.items():
        model = train(tok, train_pairs)
        scores = {}
        with torch.no_grad():
            for i in range(0, len(test_pairs), 16):
                chunk = test_pairs[i:i + 16]
                enc = encode(tok, [pair_text(r, p) for r, p, _ in chunk])
                out = model(enc['input_ids'], enc['attention_mask']).sigmoid().tolist()
                for (row, proposal, label), score in zip(chunk, out):
                    scores.setdefault(row['id'], []).append((score, label, proposal['text'], row['proposals'][0]['text'] == proposal['text']))
        pos = [s for row_scores in scores.values() for s, label, _, _ in row_scores if label == 1.0]
        neg = [s for row_scores in scores.values() for s, label, _, _ in row_scores if label == 0.0]
        random_top1 = np.mean([sum(1 for _, label, _, _ in v if label == 1.0) / len(v) for v in scores.values()])
        top1 = np.mean([1.0 if max(v)[1] == 1.0 else 0.0 for v in scores.values()])
        first_top1 = np.mean([1.0 if max(v, key=lambda t: t[0])[3] else 0.0 for v in scores.values()])
        report['folds'][held] = {'testRows': len(scores), 'auc': round(auc(pos, neg), 3),
                                 'top1': round(float(top1), 3), 'randomTop1': round(float(random_top1), 3),
                                 'firstProposalTop1': round(float(first_top1), 3)}
        print(json.dumps({held: report['folds'][held]}, ensure_ascii=False), flush=True)
    (HERE / 'ranking-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
