# -*- coding: utf-8 -*-
"""T91: which condition field carries the cross-world decision signal?
Train T49 with input + one field, test T68."""
import json
from collections import defaultdict
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FIELDS = ['personality', 'sanity', 'tasks', 'knowledge', 'experience']


def row_text(r, field):
    cond = r['condition']
    if field == 'INPUT':
        return r['input']
    if field == 'ALL':
        return r['input'] + '。' + '。'.join(cond.values())
    return r['input'] + '。' + cond.get(field, '')


def run(train_rows, test_rows, field):
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=6000)
    x = vec.fit_transform([row_text(r, field) for r in train_rows])
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(
        x, [r['decision'] for r in train_rows])
    pred = clf.predict(vec.transform([row_text(r, field) for r in test_rows]))
    acc = sum(p == r['decision'] for p, r in zip(pred, test_rows)) / len(test_rows)
    by = defaultdict(list)
    for r, p in zip(test_rows, pred):
        by[r['scenario']].append((r['decision'], p))
    varied = [s for s, v in by.items() if len({p for _, p in v}) > 1]
    return {'acc': round(acc, 3), 'predictedVariable': f'{len(varied)}/{len(by)}'}


def main():
    train_all = [json.loads(l) for l in open(ROOT / 'artifacts/goal/decision-grid/rows.jsonl',
                                             encoding='utf8') if l.strip()]
    train = [r for r in train_all if r['split'] == 'train']
    test = [json.loads(l) for l in open(ROOT / 'artifacts/goal/decision-grid-crossworld/rows.jsonl',
                                        encoding='utf8') if l.strip()]
    out = {f: run(train, test, f) for f in ['ALL'] + FIELDS + ['INPUT']}
    (HERE / 'probe-fields.json').write_text(json.dumps(out, ensure_ascii=False, indent=1),
                                            encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
