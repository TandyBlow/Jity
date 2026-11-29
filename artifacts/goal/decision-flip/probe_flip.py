# -*- coding: utf-8 -*-
"""T89: does the decision model actually use the condition? Train T49 decision
rows, then measure (a) row accuracy and (b) whether predictions vary across
conditions of the same scenario when the gold does."""
import json
from collections import defaultdict
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def load():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/decision-grid/rows.jsonl',
                                        encoding='utf8') if l.strip()]
    out = []
    for r in rows:
        cond = r['condition']
        out.append({'scenario': r['scenario'], 'input': r['input'],
                    'full': r['input'] + '。' + '。'.join(cond.values()),
                    'decision': r['decision'], 'split': r['split']})
    return out


def fit(rows, key):
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=6000)
    x = vec.fit_transform([r[key] for r in rows])
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(x, [r['decision'] for r in rows])
    return vec, clf


def evaluate(rows, key):
    train = [r for r in rows if r['split'] == 'train']
    test = [r for r in rows if r['split'] == 'test']
    vec, clf = fit(train, key)
    pred = clf.predict(vec.transform([r[key] for r in test]))
    acc = sum(p == r['decision'] for p, r in zip(pred, test)) / len(test)
    by = defaultdict(list)
    for r, p in zip(test, pred):
        by[r['scenario']].append((r['decision'], p))
    variable = {s: v for s, v in by.items() if len({d for d, _ in v}) > 1}
    varied = [s for s, v in variable.items() if len({p for _, p in v}) > 1]
    return {'testRows': len(test), 'testScenarios': len(by), 'acc': round(acc, 3),
            'variableScenarios': len(variable),
            'predictedVariable': len(varied),
            'variableIds': sorted(variable)}


def main():
    rows = load()
    out = {'rows': len(rows),
           'full': evaluate(rows, 'full'), 'inputOnly': evaluate(rows, 'input')}
    (HERE / 'probe-flip.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
