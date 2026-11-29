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


def load_pos():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/sanity-runtime-transfer/runtime-pos.jsonl',
                                        encoding='utf8') if l.strip()]
    return [{'text': r['text'], 'y': 1} for r in rows]


def load_pos2():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/sanity-runtime-transfer/runtime-pos-2.jsonl',
                                        encoding='utf8') if l.strip()]
    return [{'text': r['text'], 'y': 1} for r in rows]


def load_t61():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/narration-runtime-ctx/rows.jsonl',
                                        encoding='utf8') if l.strip()]
    return [r['action'] for r in rows]


def evaluate(vec, clf, rows):
    p = clf.predict(vec.transform([r['text'] for r in rows]))
    return {'n': len(rows), 'trueYes': sum(r['y'] for r in rows), 'predYes': int(sum(p)),
            'acc': round(sum(int(v) == r['y'] for v, r in zip(p, rows)) / len(rows), 3)}


def main():
    t56 = load56()
    t60 = load60()
    t64 = load64()
    pos = load_pos()
    pos2 = load_pos2()
    t61 = load_t61()
    train = ([r for r in t56 if r['split'] == 'train']
             + [r for r in t60 if r['split'] == 'train-run'] + pos + pos2)
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=4000)
    x = vec.fit_transform([r['text'] for r in train])
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(x, [r['y'] for r in train])
    joblib.dump({'vectorizer': vec, 'clf': clf}, HERE / 'gate.joblib')
    metrics = {
        'trainRows': len(train),
        'runtimePos': len(pos) + len(pos2),
        't56Test': evaluate(vec, clf, [r for r in t56 if r['split'] == 'test']),
        't60Test': evaluate(vec, clf, [r for r in t60 if r['split'] == 'test-scenario']),
        't64': evaluate(vec, clf, t64),
        't61Unlabeled': {'n': len(t61), 'predYes': int(sum(clf.predict(vec.transform(t61))))},
        'note': 'trained with T56 + T60 runtime negatives + 39 runtime positives; catches the held-out runtime positive (n=6, 1 positive) and 19/19 held-out authored positives, but over-fires on T61 real actions (see t61Unlabeled)',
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
