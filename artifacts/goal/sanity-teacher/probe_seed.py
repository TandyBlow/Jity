# -*- coding: utf-8 -*-
"""T24: is the teacher sanity signal learnable from the prompt context?
Ridge probe on hashed bigrams, trained on train-run rows, tested on the 6
test-scenario rows; baselines are identity (current sanity) and the train mean
delta. Small-sample quality check, not a product model."""
import json
import statistics
from pathlib import Path

import numpy as np
from sklearn.feature_extraction import FeatureHasher
from sklearn.linear_model import Ridge

HERE = Path(__file__).resolve().parent


def feats(r):
    out = ['char:' + r['characterId'], 'sanity:%d' % r['currentSanity']]
    for text in r['personality']:
        out += ['p:' + text[i:i + 2] for i in range(len(text) - 1)]
    out += ['task:' + t for t in r['tasksAchieved']]
    return out


def mae(a, b):
    return round(float(np.mean(np.abs(np.asarray(a) - np.asarray(b)))), 2)


def main():
    rows = [json.loads(line) for line in open(HERE / 'seed.jsonl', encoding='utf8') if line.strip()]
    train = [r for r in rows if r['split'] == 'train-run']
    test = [r for r in rows if r['split'] == 'test-scenario']
    hasher = FeatureHasher(n_features=256, input_type='string', alternate_sign=False)
    X = hasher.transform([feats(r) for r in train])
    y = np.array([r['teacherValue'] for r in train])
    model = Ridge(alpha=1.0).fit(X, y)
    Xt = hasher.transform([feats(r) for r in test])
    pred = [int(round(v)) for v in model.predict(Xt)]
    true = [r['teacherValue'] for r in test]
    cur = [r['currentSanity'] for r in test]
    deltas = [r['delta'] for r in train]
    mean_delta = statistics.mean(deltas)
    mean_pred = [int(round(r['currentSanity'] + mean_delta)) for r in test]
    summary = {
        'trainRows': len(train), 'testRows': len(test),
        'probe': {'mae': mae(pred, true), 'exact': sum(1 for a, b in zip(pred, true) if a == b)},
        'identity': {'mae': mae(cur, true), 'exact': sum(1 for a, b in zip(cur, true) if a == b)},
        'meanDelta': {'value': round(mean_delta, 2), 'mae': mae(mean_pred, true),
                      'exact': sum(1 for a, b in zip(mean_pred, true) if a == b)},
        'pred': pred, 'true': true, 'current': cur,
    }
    (HERE / 'probe-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
