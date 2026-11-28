# -*- coding: utf-8 -*-
"""N21: a feasibility study for predicting the human gold's clause grouping.
Adjacent fragments are labelled same-clause / new-clause from natural-reference
and evaluated leave-one-point-out. Not a deployed model."""
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.feature_extraction import FeatureHasher
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

import renderer_dataset as rd
from train_renderer_boundary import HASH_DIM, features

HERE = Path(__file__).resolve().parent


def main():
    rows = {}
    for name in ('pairs.jsonl', 'inputs.jsonl'):
        for line in open(HERE / name, encoding='utf8'):
            if line.strip():
                row = json.loads(line)
                rows[row['id']] = row
    refs = [r for r in json.load(open(HERE / 'natural-reference.json', encoding='utf8'))
            if not r['note'].startswith('策略 B')]
    data = []
    for ref in refs:
        frags = rd.fragments(rows[ref['id']])
        clause_of = {}
        for ci, clause in enumerate(ref['clauses']):
            for i in clause['sources']:
                clause_of[i] = ci
        pairs = []
        for i in range(len(frags) - 1):
            if i not in clause_of or i + 1 not in clause_of:
                continue
            pairs.append({
                'textA': frags[i][1], 'kindA': frags[i][0],
                'textB': frags[i + 1][1], 'kindB': frags[i + 1][0],
                'prev': frags[i - 1][1] if i > 0 else '',
                'next': frags[i + 2][1] if i + 2 < len(frags) else '',
                'join': int(clause_of[i] == clause_of[i + 1]),
            })
        data.append({'id': ref['id'], 'pairs': pairs})

    all_pairs = [p for d in data for p in d['pairs']]
    print('points', len(data), 'pairs', len(all_pairs), 'joinRate',
          round(sum(p['join'] for p in all_pairs) / max(1, len(all_pairs)), 3))
    by_kind = defaultdict(lambda: [0, 0])
    for p in all_pairs:
        key = f"{p['kindA']}->{p['kindB']}"
        by_kind[key][0] += p['join']
        by_kind[key][1] += 1
    for key, (j, n) in sorted(by_kind.items()):
        print(' ', key, f'join {j}/{n}', round(j / n, 2))

    hasher = FeatureHasher(n_features=HASH_DIM, input_type='string', alternate_sign=False)
    X = hasher.transform([features(p) for p in all_pairs])
    y = np.array([p['join'] for p in all_pairs])
    groups = np.array([d['id'] for d in data for _ in d['pairs']])
    preds = np.zeros(len(all_pairs), dtype=int)
    for g in sorted(set(groups)):
        test = groups == g
        train = ~test
        if train.sum() < 20:
            preds[test] = 1
            continue
        model = LogisticRegression(max_iter=2000, C=0.5, class_weight='balanced')
        model.fit(X[train], y[train])
        preds[test] = model.predict(X[test])
    print('gold always-join acc', round(accuracy_score(y, np.ones_like(y)), 3),
          'f1', round(f1_score(y, np.ones_like(y)), 3))
    print('gold model acc', round(accuracy_score(y, preds), 3),
          'f1', round(f1_score(y, preds), 3), 'joinPred', int((preds == 1).sum()))
    out = {
        'points': len(data), 'pairs': len(all_pairs),
        'joinRate': round(sum(p['join'] for p in all_pairs) / max(1, len(all_pairs)), 3),
        'alwaysJoinAcc': round(accuracy_score(y, np.ones_like(y)), 3),
        'modelAcc': round(accuracy_score(y, preds), 3),
        'modelF1': round(f1_score(y, preds), 3),
        'joinPred': int((preds == 1).sum()),
        'byKind': {k: {'join': v[0], 'n': v[1]} for k, v in by_kind.items()},
    }
    (HERE / 'gold-grouping-summary.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False))


if __name__ == '__main__':
    main()
