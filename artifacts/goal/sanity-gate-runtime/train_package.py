# -*- coding: utf-8 -*-
"""T93: train and package the runtime-safe sanity gate (T56 positives + T60
train-run negatives). Saves gate.joblib, metrics.json and fixtures.json."""
import json
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def load56():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/psyche-transition/rows.jsonl',
                                        encoding='utf8') if l.strip()]
    return [{'text': r['event'] + '。' + r['baseline']['personality'],
             'y': 1 if r['judgment']['update'] == 'yes' else 0, 'split': r['split']} for r in rows]


def load60():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/sanity-runtime/rows.jsonl',
                                        encoding='utf8') if l.strip()]
    return [{'text': r['input'], 'y': 1 if r['label']['update'] == 'yes' else 0, 'split': r['split'],
             'id': r['id']} for r in rows]


def load64():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/psyche-crossworld/rows.jsonl',
                                        encoding='utf8') if l.strip()]
    return [{'text': r['event'] + '。' + str(r['baseline'].get('personality', '')),
             'y': 1 if r['judgment']['update'] == 'yes' else 0} for r in rows]


def evaluate(vec, clf, rows):
    p = clf.predict(vec.transform([r['text'] for r in rows]))
    return {'n': len(rows), 'trueYes': sum(r['y'] for r in rows), 'predYes': int(sum(p)),
            'acc': round(sum(int(v) == r['y'] for v, r in zip(p, rows)) / len(rows), 3)}


def main():
    t56 = load56()
    t60 = load60()
    t64 = load64()
    train = [r for r in t56 if r['split'] == 'train'] + [r for r in t60 if r['split'] == 'train-run']
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=4000)
    x = vec.fit_transform([r['text'] for r in train])
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(x, [r['y'] for r in train])
    joblib.dump({'vectorizer': vec, 'clf': clf}, HERE / 'gate.joblib')
    metrics = {
        'trainRows': len(train),
        't56Test': evaluate(vec, clf, [r for r in t56 if r['split'] == 'test']),
        't60Test': evaluate(vec, clf, [r for r in t60 if r['split'] == 'test-scenario']),
        't64': evaluate(vec, clf, t64),
        'note': 'runtime gate trained with T60 train-run negatives; silence is not event detection',
    }
    (HERE / 'metrics.json').write_text(json.dumps(metrics, ensure_ascii=False, indent=1), encoding='utf8')
    fixtures = []
    for r in [r for r in t60 if r['split'] == 'test-scenario'][:5]:
        fixtures.append({'id': r['id'], 'text': r['text'],
                         'pred': int(clf.predict(vec.transform([r['text']]))[0])})
    (HERE / 'fixtures.json').write_text(json.dumps(fixtures, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(metrics, ensure_ascii=False, indent=1))
    print('fixtures', len(fixtures))


if __name__ == '__main__':
    main()
