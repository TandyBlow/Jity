# -*- coding: utf-8 -*-
"""T64 transfer: train the T56 interval probe on psyche-transition and test on
the three new worlds. Text-only vs text+eventType, with the T56 train split."""
import json
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LABELS = ['zero', 'positive', 'neg_small', 'neg_large']
TYPES = ['death', 'severe_threat', 'injury', 'expected_danger', 'failure', 'loss',
         'relief', 'recovery', 'isolation', 'neutral', 'other']


def label(delta):
    return 'zero' if delta == 0 else ('positive' if delta > 0 else ('neg_small' if delta >= -4 else 'neg_large'))


def main():
    t56 = [json.loads(l) for l in open(ROOT / 'artifacts/goal/psyche-transition/rows.jsonl', encoding='utf8')
           if l.strip()]
    types = {r['id']: r['eventType'] for r in
             (json.loads(l) for l in open(ROOT / 'artifacts/goal/psyche-transition/event-types.jsonl', encoding='utf8')
              if l.strip())}
    train = [r for r in t56 if r['split'] == 'train' and r['id'] in types]
    test = [json.loads(l) for l in open(HERE / 'rows.jsonl', encoding='utf8') if l.strip()]
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=2000)
    x_train = vec.fit_transform([r['event'] for r in train]).toarray()
    x_test = vec.transform([r['event'] for r in test]).toarray()
    onehot = lambda r, t: [1.0 if t == k else 0.0 for k in TYPES] + [r['baseline']['sanity'] / 100.0]
    xt_train = np.hstack([x_train, np.array([onehot(r, types[r['id']]) for r in train])])
    xt_test = np.hstack([x_test, np.array([onehot(r, r['eventType']) for r in test])])
    y = [label(r['judgment']['sanityDelta']) for r in train]
    yt = [label(r['judgment']['sanityDelta']) for r in test]
    out = {'trainRows': len(train), 'testRows': len(test),
           'testEvents': dict(Counter(r['eventType'] for r in test))}
    for name, a, b in (('textOnly', x_train, x_test), ('textPlusType', xt_train, xt_test)):
        clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(a, y)
        pred = clf.predict(b).tolist()
        out[name] = {'acc': round(accuracy_score(yt, pred), 3),
                     'f1macro': round(f1_score(yt, pred, average='macro', labels=LABELS), 3),
                     'pred': dict(Counter(pred))}
    (HERE / 'probe-transfer.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
