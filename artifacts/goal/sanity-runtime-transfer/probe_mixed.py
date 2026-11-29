# -*- coding: utf-8 -*-
"""T88: can runtime negatives (T60 train-run) make the sanity gate runtime-safe
without losing event detection? Test on T60 test-scenario and T64."""
import json
from pathlib import Path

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
    return [{'text': r['input'], 'y': 1 if r['label']['update'] == 'yes' else 0, 'split': r['split']}
            for r in rows]


def load64():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/psyche-crossworld/rows.jsonl',
                                        encoding='utf8') if l.strip()]
    return [{'text': r['event'] + '。' + str(r['baseline'].get('personality', '')),
             'y': 1 if r['judgment']['update'] == 'yes' else 0} for r in rows]


def arm(train_texts, train_y):
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=4000)
    x = vec.fit_transform(train_texts)
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(x, train_y)
    return vec, clf


def evaluate(vec, clf, rows):
    p = clf.predict(vec.transform([r['text'] for r in rows]))
    acc = sum(int(v) == r['y'] for v, r in zip(p, rows)) / len(rows)
    return {'n': len(rows), 'trueYes': sum(r['y'] for r in rows), 'predYes': int(sum(p)),
            'acc': round(acc, 3)}


def main():
    t56, t60, t64 = load56(), load60(), load64()
    train56 = [r for r in t56 if r['split'] == 'train']
    test56 = [r for r in t56 if r['split'] == 'test']
    t60_train = [r for r in t60 if r['split'] == 'train-run']
    t60_test = [r for r in t60 if r['split'] == 'test-scenario']
    out = {}
    for name, extra in (('t56Only', []), ('t56PlusRuntimeNeg', t60_train)):
        rows = train56 + extra
        vec, clf = arm([r['text'] for r in rows], [r['y'] for r in rows])
        out[name] = {'train': len(rows), 't56Test': evaluate(vec, clf, test56),
                     't60Test': evaluate(vec, clf, t60_test), 't64': evaluate(vec, clf, t64)}
    (HERE / 'probe-mixed.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
