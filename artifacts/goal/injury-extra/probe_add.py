# -*- coding: utf-8 -*-
"""T103: does the new attribution/temporal injury batch improve cross-world
injury labels? Train char probes on T47 (+ new data), test on T55."""
import json
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LABELS = ['self_injured', 'other_injured', 'certainty', 'temporal', 'negated',
          'hypothetical', 'severity']


def load(path, split_key='split'):
    return [json.loads(l) for l in open(path, encoding='utf8') if l.strip()]


def fit(rows):
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=4000)
    x = vec.fit_transform([r['text'] for r in rows])
    clfs = {}
    for lab in LABELS:
        y = [str(r['labels'][lab]) for r in rows]
        clfs[lab] = LogisticRegression(max_iter=2000, class_weight='balanced').fit(x, y)
    return vec, clfs


def ev(vec, clfs, rows):
    x = vec.transform([r['text'] for r in rows])
    return {lab: round(sum(c == str(r['labels'][lab]) for c, r in zip(clfs[lab].predict(x), rows)) / len(rows), 3)
            for lab in LABELS}


def main():
    t47 = load(ROOT / 'artifacts/goal/injury-v1/injury-v1.jsonl')
    t55 = load(ROOT / 'artifacts/goal/injury-crossworld/rows.jsonl')
    extra = []
    for name in ('t103-a', 't103-b'):
        extra += [json.loads(l) for l in open(ROOT / f'.local/model-eval/{name}.jsonl', encoding='utf8')
                  if l.strip()]
    extra_train = [r for r in extra if r['split'] == 'train']
    base = [r for r in t47 if r['split'] == 'train']
    arms = {'base': base, 'basePlusExtra': base + extra_train}
    out = {'extraTrain': len(extra_train), 'extraDev': len(extra) - len(extra_train), 't55': len(t55)}
    for name, rows in arms.items():
        vec, clfs = fit(rows)
        out[name] = {'t47Test': ev(vec, clfs, [r for r in t47 if r['split'] == 'test']),
                     't55': ev(vec, clfs, t55)}
    (HERE / 'probe-add.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
