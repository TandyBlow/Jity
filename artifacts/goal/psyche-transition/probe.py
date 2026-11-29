# -*- coding: utf-8 -*-
"""Can 'should update' be predicted from baseline+event? Group split by
character; compare with the majority baseline. Also delta MAE vs mean."""
import json
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import accuracy_score, f1_score

HERE = Path(__file__).resolve().parent


def text_of(row):
    b = row['baseline']
    return f"{b['personality']} {b['sanity']} {b['relationships']} {row['event']}"


def main():
    rows = [json.loads(line) for line in open(HERE / 'rows.jsonl', encoding='utf8') if line.strip()]
    train = [r for r in rows if r['split'] == 'train']
    test = [r for r in rows if r['split'] == 'test']
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1)
    x_train = vec.fit_transform([text_of(r) for r in train])
    x_test = vec.transform([text_of(r) for r in test])
    clf = LogisticRegression(max_iter=2000, class_weight='balanced')
    clf.fit(x_train, [r['judgment']['update'] for r in train])
    pred = clf.predict(x_test).tolist()
    y = [r['judgment']['update'] for r in test]
    majority = Counter(r['judgment']['update'] for r in train).most_common(1)[0][0]
    ridge = Ridge(alpha=1.0)
    ridge.fit(x_train, [r['judgment']['sanityDelta'] for r in train])
    dpred = ridge.predict(x_test).tolist()
    dy = [r['judgment']['sanityDelta'] for r in test]
    out = {'rows': {'train': len(train), 'test': len(test)},
           'update': {'majority': majority, 'majorityAcc': round(sum(1 for v in y if v == majority) / len(y), 3),
                      'modelAcc': round(accuracy_score(y, pred), 3),
                      'modelF1': round(f1_score(y, pred, pos_label='yes'), 3),
                      'pred': dict(Counter(pred))},
           'delta': {'meanAbsError': round(float(np.mean([abs(a - b) for a, b in zip(dy, dpred)])), 2),
                     'meanBaselineMAE': round(float(np.mean([abs(a - np.mean(dy)) for a in dy])), 2)}}
    (HERE / 'probe.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
