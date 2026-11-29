# -*- coding: utf-8 -*-
"""T92: does field-dropout augmentation of T49 improve cross-world decisions?
Train on T49 (optionally with one condition field dropped per copy), test T68."""
import json
from collections import defaultdict
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FIELDS = ['personality', 'sanity', 'tasks', 'knowledge', 'experience']


def text(r, drop=None):
    cond = [v for k, v in r['condition'].items() if k != drop]
    return r['input'] + '。' + '。'.join(cond)


def run(train_rows, drop_aug):
    xs, ys = [], []
    for r in train_rows:
        xs.append(text(r)); ys.append(r['decision'])
        if drop_aug:
            for f in FIELDS:
                xs.append(text(r, f)); ys.append(r['decision'])
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=6000)
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(vec.fit_transform(xs), ys)
    return vec, clf


def evaluate(vec, clf, test):
    pred = clf.predict(vec.transform([text(r) for r in test]))
    acc = sum(p == r['decision'] for p, r in zip(pred, test)) / len(test)
    by = defaultdict(list)
    for r, p in zip(test, pred):
        by[r['scenario']].append((r['decision'], p))
    varied = [s for s, v in by.items() if len({p for _, p in v}) > 1]
    return {'acc': round(acc, 3), 'predictedVariable': f'{len(varied)}/{len(by)}'}


def main():
    train_all = [json.loads(l) for l in open(ROOT / 'artifacts/goal/decision-grid/rows.jsonl',
                                             encoding='utf8') if l.strip()]
    train = [r for r in train_all if r['split'] == 'train']
    test = [json.loads(l) for l in open(ROOT / 'artifacts/goal/decision-grid-crossworld/rows.jsonl',
                                        encoding='utf8') if l.strip()]
    out = {}
    for name, aug in (('baseline', False), ('fieldDropout', True)):
        vec, clf = run(train, aug)
        out[name] = evaluate(vec, clf, test)
    (HERE / 'probe-dropout.json').write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                             encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
