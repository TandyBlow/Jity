# -*- coding: utf-8 -*-
"""Structured selection probe with session context: unit kind, position,
action overlap, overlap with previous prose/selected units, turn index."""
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


def features(turn, index, unit, prev):
    total = len(turn['units'])
    vec = [1.0 if unit['kind'] == k else 0.0 for k in KINDS]
    vec += [index / max(1, total - 1), 1.0 if index == 0 else 0.0,
            1.0 if index == total - 1 else 0.0, len(unit['text']) / 50.0,
            overlap(unit['text'], turn['action'])]
    vec += [overlap(unit['text'], prev['prose']) if prev else 0.0,
            overlap(unit['text'], prev['selected']) if prev else 0.0,
            1.0 if prev and unit['kind'] in prev['kinds'] else 0.0,
            min(turn['index'], 8) / 8.0]
    return vec


def main():
    turns = [json.loads(line) for line in open(HERE / 'turns.jsonl', encoding='utf8') if line.strip()]
    sessions = {}
    for turn in turns:
        sessions.setdefault(turn['session'], []).append(turn)
    for items in sessions.values():
        items.sort(key=lambda t: str(t['turn']))
        for i, turn in enumerate(items):
            turn['index'] = i
    test_sessions = {s for s in sessions if int(hashlib.sha256(s.encode()).hexdigest(), 16) % 5 == 0}
    train = [t for t in turns if t['session'] not in test_sessions]
    test = [t for t in turns if t['session'] in test_sessions]

    def rows(items):
        out = []
        for turn in items:
            pos = turn['index']
            prev = None
            if pos > 0:
                prior = sessions[turn['session']][pos - 1]
                prev = {'prose': prior.get('prose') or '',
                        'selected': ' '.join(prior.get('new') or []),
                        'kinds': {u['kind'] for u in prior['units'] if u['id'] in set(prior['selected'])}}
            picked = set(turn['selected'])
            for i, unit in enumerate(turn['units']):
                out.append((features(turn, i, unit, prev), int(unit['id'] in picked), turn['id'], unit['id']))
        return out

    tr, te = rows(train), rows(test)
    clf = LogisticRegression(max_iter=3000, class_weight='balanced')
    clf.fit([r[0] for r in tr], [r[1] for r in tr])
    pred = clf.predict([r[0] for r in te]).tolist()
    y = [r[1] for r in te]
    out = {'unit': {'precision': round(precision_score(y, pred), 3), 'recall': round(recall_score(y, pred), 3),
                    'f1': round(f1_score(y, pred), 3)}}
    (HERE / 'probe-struct2.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
