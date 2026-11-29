# -*- coding: utf-8 -*-
"""Structured selection probe: unit kind, position, action overlap. Tests
whether the independent labels are learnable with a representation that knows
what a unit is, unlike a flat bag of characters."""
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score

HERE = Path(__file__).resolve().parent
KINDS = ['action', 'result', 'time', 'place', 'presence', 'item', 'environment', 'task']


def grams(text):
    return {text[i:i + 2] for i in range(len(text) - 1)}


def overlap(a, b):
    ga, gb = grams(a), grams(b)
    return len(ga & gb) / len(ga | gb) if ga | gb else 0.0


def features(turn, index, unit):
    total = len(turn['units'])
    vec = [1.0 if unit['kind'] == k else 0.0 for k in KINDS]
    vec += [index / max(1, total - 1), 1.0 if index == 0 else 0.0,
            1.0 if index == total - 1 else 0.0, len(unit['text']) / 50.0,
            overlap(unit['text'], turn['action'])]
    return vec


def main():
    turns = [json.loads(line) for line in open(HERE / 'turns.jsonl', encoding='utf8') if line.strip()]
    test_sessions = {s for s in {t['session'] for t in turns}
                     if int(hashlib.sha256(s.encode()).hexdigest(), 16) % 5 == 0}
    train = [t for t in turns if t['session'] not in test_sessions]
    test = [t for t in turns if t['session'] in test_sessions]

    def rows(items):
        out = []
        for turn in items:
            picked = set(turn['selected'])
            for i, unit in enumerate(turn['units']):
                out.append((features(turn, i, unit), int(unit['id'] in picked), turn['id'], unit['id']))
        return out

    tr, te = rows(train), rows(test)
    clf = LogisticRegression(max_iter=3000, class_weight='balanced')
    clf.fit([r[0] for r in tr], [r[1] for r in tr])
    pred = clf.predict([r[0] for r in te]).tolist()
    y = [r[1] for r in te]
    per_turn = []
    for turn in test:
        gold = set(turn['selected'])
        got = {te[i][3] for i in range(len(te)) if te[i][2] == turn['id'] and pred[i]}
        tp = len(gold & got)
        p = tp / len(got) if got else 0.0
        r = tp / len(gold) if gold else 0.0
        per_turn.append((p, r, 2 * p * r / (p + r) if p + r else 0.0))
    keep_all = []
    for turn in test:
        p = len(turn['selected']) / len(turn['units'])
        keep_all.append((p, 1.0, 2 * p / (p + 1)))
    out = {'sessions': {'train': len({t['session'] for t in train}), 'test': len({t['session'] for t in test})},
           'unit': {'precision': round(precision_score(y, pred), 3), 'recall': round(recall_score(y, pred), 3),
                    'f1': round(f1_score(y, pred), 3)},
           'turnMean': {'modelP': round(float(np.mean([x[0] for x in per_turn])), 3),
                        'modelR': round(float(np.mean([x[1] for x in per_turn])), 3),
                        'modelF': round(float(np.mean([x[2] for x in per_turn])), 3),
                        'keepAllP': round(float(np.mean([x[0] for x in keep_all])), 3),
                        'keepAllR': 1.0,
                        'keepAllF': round(float(np.mean([x[2] for x in keep_all])), 3)}}
    (HERE / 'probe-struct.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
