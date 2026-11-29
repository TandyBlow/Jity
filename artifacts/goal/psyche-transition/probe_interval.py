# -*- coding: utf-8 -*-
"""Interval labels instead of exact delta: zero / small negative / large
negative / positive. Group split by character."""
import json
from collections import Counter
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

HERE = Path(__file__).resolve().parent
LABELS = ['zero', 'neg_small', 'neg_large', 'positive']


def label(delta):
    if delta == 0:
        return 'zero'
    if delta > 0:
        return 'positive'
    return 'neg_small' if delta >= -4 else 'neg_large'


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
    clf = LogisticRegression(max_iter=3000, class_weight='balanced')
    clf.fit(x_train, [label(r['judgment']['sanityDelta']) for r in train])
    pred = clf.predict(x_test).tolist()
    y = [label(r['judgment']['sanityDelta']) for r in test]
    majority = Counter(label(r['judgment']['sanityDelta']) for r in train).most_common(1)[0][0]
    out = {'rows': {'train': len(train), 'test': len(test)},
           'distribution': dict(Counter(label(r['judgment']['sanityDelta']) for r in rows)),
           'majority': {'label': majority, 'acc': round(sum(1 for v in y if v == majority) / len(y), 3)},
           'model': {'acc': round(accuracy_score(y, pred), 3),
                     'f1macro': round(f1_score(y, pred, average='macro', labels=LABELS), 3),
                     'pred': dict(Counter(pred))}}
    (HERE / 'probe-interval.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
