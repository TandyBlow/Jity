# -*- coding: utf-8 -*-
"""T90: train T49 decision model, test on T68 cross-world; measure accuracy and
condition-flip behavior on the new worlds."""
import json
from collections import defaultdict
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def load49():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/decision-grid/rows.jsonl',
                                        encoding='utf8') if l.strip()]
    return [{'scenario': r['scenario'], 'input': r['input'],
             'full': r['input'] + '。' + '。'.join(r['condition'].values()),
             'decision': r['decision'], 'split': r['split']} for r in rows]


def load68():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/decision-grid-crossworld/rows.jsonl',
                                        encoding='utf8') if l.strip()]
    return [{'scenario': r['scenario'], 'input': r['input'],
             'full': r['input'] + '。' + '。'.join(r['condition'].values()),
             'decision': r['decision']} for r in rows]


def fit(train, key):
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=6000)
    x = vec.fit_transform([r[key] for r in train])
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(x, [r['decision'] for r in train])
    return vec, clf


def report(train, test, key):
    vec, clf = fit(train, key)
    pred = clf.predict(vec.transform([r[key] for r in test]))
    acc = sum(p == r['decision'] for p, r in zip(pred, test)) / len(test)
    by = defaultdict(list)
    for r, p in zip(test, pred):
        by[r['scenario']].append((r['decision'], p))
    variable = {s: v for s, v in by.items() if len({d for d, _ in v}) > 1}
    varied = [s for s, v in variable.items() if len({p for _, p in v}) > 1]
    return {'testRows': len(test), 'scenarios': len(by), 'acc': round(acc, 3),
            'variableScenarios': len(variable), 'predictedVariable': len(varied),
            'variableIds': sorted(variable)}


def main():
    train = [r for r in load49() if r['split'] == 'train']
    test = load68()
    out = {'trainRows': len(train), 'rows': len(test),
           'full': report(train, test, 'full'), 'inputOnly': report(train, test, 'input')}
    (HERE / 'probe-flip-cross.json').write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                                encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
