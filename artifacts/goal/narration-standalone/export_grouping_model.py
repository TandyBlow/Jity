# -*- coding: utf-8 -*-
"""N23: export the N21 gold-clause grouping model as a hashed-weight asset and
check a dependency-free scorer reproduces sklearn."""
import json
from pathlib import Path

import numpy as np
from sklearn.feature_extraction import FeatureHasher
from sklearn.linear_model import LogisticRegression
from sklearn.utils import murmurhash3_32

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
    pairs = []
    for ref in refs:
        frags = rd.fragments(rows[ref['id']])
        clause_of = {i: ci for ci, clause in enumerate(ref['clauses']) for i in clause['sources']}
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
    hasher = FeatureHasher(n_features=HASH_DIM, input_type='string', alternate_sign=False)
    X = hasher.transform([features(p) for p in pairs])
    y = np.array([p['join'] for p in pairs])
    model = LogisticRegression(max_iter=2000, C=0.5, class_weight='balanced').fit(X, y)
    coef = model.coef_[0]
    weights = np.zeros(HASH_DIM, dtype=np.float32)
    weights[coef.nonzero()[0]] = coef[coef.nonzero()[0]]
    asset = {
        'version': 'n21-grouping-v1',
        'hashDim': HASH_DIM,
        'intercept': float(model.intercept_[0]),
        'weights': [round(float(w), 6) for w in weights],
        'features': 'same as n10-boundary-v1 (char bigrams, kinds, prev/next)',
        'trainedPairs': len(pairs),
    }
    out = HERE / 'renderer-grouping-model.json'
    out.write_text(json.dumps(asset), encoding='utf8')

    def bucket(feature):
        return abs(murmurhash3_32(feature)) % HASH_DIM

    agree = 0
    for p in pairs:
        total = asset['intercept']
        for feature in features(p):
            total += asset['weights'][bucket(feature)]
        pred = 1 if total > 0 else 0
        agree += pred == model.predict(hasher.transform([features(p)]))[0]
    print(json.dumps({'assetBytes': out.stat().st_size, 'nonZero': int((weights != 0).sum()),
                      'parity': f'{agree}/{len(pairs)}'}, ensure_ascii=False))
    # TS 测试用的夹具
    fixture = []
    for p in pairs[:20]:
        total = asset['intercept'] + sum(asset['weights'][bucket(f)] for f in features(p))
        fixture.append({**{k: p[k] for k in ('textA', 'kindA', 'textB', 'kindB', 'prev', 'next', 'join')},
                        'score': round(total, 4), 'pred': 1 if total > 0 else 0})
    (HERE / 'grouping-model-fixture.json').write_text(json.dumps(fixture, ensure_ascii=False, indent=1), encoding='utf8')


if __name__ == '__main__':
    main()
