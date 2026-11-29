# -*- coding: utf-8 -*-
"""T20: does adding second-reference grouping labels (T05 + T18 batch2) improve
the N21 clause-grouping model on held-out gold points?
Arms: base = gold labels only; augment = gold + second-reference labels.
Leave-one-point-out; the 6 points that own a second reference are reported
separately so the clean comparison is the 14 points without one."""
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction import FeatureHasher
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SA = ROOT / 'artifacts/goal/narration-standalone'
sys.path.insert(0, str(SA))

import renderer_dataset as rd
from train_renderer_boundary import HASH_DIM, features


def load_rows():
    rows = {}
    for name in ('pairs.jsonl', 'inputs.jsonl'):
        for line in open(SA / name, encoding='utf8'):
            if line.strip():
                row = json.loads(line)
                rows[row['id']] = row
    return rows


def pair_labels(ref, frags):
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
    return pairs


def fit_predict(train_pairs, test_pairs):
    hasher = FeatureHasher(n_features=HASH_DIM, input_type='string', alternate_sign=False)
    X = hasher.transform([features(p) for p in train_pairs])
    y = np.array([p['join'] for p in train_pairs])
    Xt = hasher.transform([features(p) for p in test_pairs])
    yt = np.array([p['join'] for p in test_pairs])
    if len(train_pairs) < 20:
        return yt, np.ones_like(yt)
    model = LogisticRegression(max_iter=2000, C=0.5, class_weight='balanced')
    model.fit(X, y)
    return yt, model.predict(Xt)


def score(pairs_true, pairs_pred):
    return {'acc': round(accuracy_score(pairs_true, pairs_pred), 3),
            'f1': round(f1_score(pairs_true, pairs_pred, zero_division=0), 3),
            'n': len(pairs_true)}


def main():
    rows = load_rows()
    gold_refs = {r['id']: r for r in json.load(open(SA / 'natural-reference.json', encoding='utf8'))
                 if not r['note'].startswith('策略 B')}
    second_refs = []
    for rel in ('artifacts/goal/multi-reference/w1_refs_b.json',
                'artifacts/goal/narration-expansion/batch2.json'):
        second_refs += json.load(open(ROOT / rel, encoding='utf8'))
    second_ids = {r['id'] for r in second_refs}
    assert second_ids <= set(gold_refs), second_ids - set(gold_refs)
    gold_pairs, second_pairs = {}, {}
    for pid, ref in gold_refs.items():
        gold_pairs[pid] = pair_labels(ref, rd.fragments(rows[pid]))
    for ref in second_refs:
        second_pairs[ref['id']] = pair_labels(ref, rd.fragments(rows[ref['id']]))

    per_point = []
    for pid in sorted(gold_pairs):
        base_train = [p for g, ps in gold_pairs.items() if g != pid for p in ps]
        aug_train = base_train + [p for g, ps in second_pairs.items() if g != pid for p in ps]
        yt, pb = fit_predict(base_train, gold_pairs[pid])
        _, pa = fit_predict(aug_train, gold_pairs[pid])
        per_point.append({
            'id': pid, 'hasSecond': pid in second_ids,
            'base': score(yt, pb), 'augment': score(yt, pa),
            'deltaAcc': round(float((pa == yt).mean() - (pb == yt).mean()), 3),
        })
    all_true = np.array([p['join'] for g in sorted(gold_pairs) for p in gold_pairs[g]])
    # 两个 arm 的预测按点拼接，顺序与 all_true 相同
    base_pred, aug_pred = [], []
    for row in per_point:
        pid = row['id']
        base_train = [p for g, ps in gold_pairs.items() if g != pid for p in ps]
        aug_train = base_train + [p for g, ps in second_pairs.items() if g != pid for p in ps]
        yt, pb = fit_predict(base_train, gold_pairs[pid])
        _, pa = fit_predict(aug_train, gold_pairs[pid])
        base_pred.extend(pb)
        aug_pred.extend(pa)
    clean = [r for r in per_point if not r['hasSecond']]
    clean_true = np.array([p['join'] for r in clean for p in gold_pairs[r['id']]])
    clean_base = [p for r in clean for p in fit_predict(
        [q for g, ps in gold_pairs.items() if g != r['id'] for q in ps], gold_pairs[r['id']])[1]]
    clean_aug = [p for r in clean for p in fit_predict(
        [q for g, ps in gold_pairs.items() if g != r['id'] for q in ps]
        + [q for g, ps in second_pairs.items() if g != r['id'] for q in ps], gold_pairs[r['id']])[1]]
    summary = {
        'points': len(gold_pairs), 'secondRefPoints': sorted(second_ids),
        'all20': {'base': score(all_true, base_pred), 'augment': score(all_true, aug_pred)},
        'clean14': {'base': score(clean_true, clean_base), 'augment': score(clean_true, clean_aug)},
        'perPoint': per_point,
    }
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
