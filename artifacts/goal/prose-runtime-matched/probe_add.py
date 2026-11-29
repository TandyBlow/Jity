# -*- coding: utf-8 -*-
"""Does adding T62 train pairs improve runtime-pair review over T50 alone?
Arms: T50-train; T50-train + T62-train; T62-train. Test on T62-test pairs."""
import json
import re
from collections import defaultdict
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def load_t50():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/prose-complex/rows.jsonl', encoding='utf8')
            if l.strip()]
    groups = defaultdict(dict)
    for r in rows:
        groups[r['pairId']][r['label']] = r['prose']
        groups[r['pairId']]['split'] = r['split']
    return [g for g in groups.values() if 'accept' in g and 'reject' in g]


def load_t62():
    rows = [json.loads(l) for l in open(HERE / 'rows.jsonl', encoding='utf8') if l.strip()]
    return [{'accept': r['accept'], 'reject': r['reject'], 'split': r['split']} for r in rows]


def train(rows, pairs, with_cond=False):
    xs, ys = [], []
    for p in rows:
        xs += [p['accept'], p['reject']]
        ys += [0, 1]
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=5000)
    x = vec.fit_transform(xs)
    clf = LogisticRegression(C=2.0, max_iter=2000).fit(x, ys)
    return lambda text: clf.decision_function(vec.transform([text]))[0]


def pair_acc(score, pairs):
    if not pairs:
        return None
    ok = sum(1 for p in pairs if score(p['reject']) > score(p['accept']))
    return round(ok / len(pairs), 3), len(pairs)


def main():
    t50, t62 = load_t50(), load_t62()
    t62_train = [p for p in t62 if p['split'] == 'train']
    t62_test = [p for p in t62 if p['split'] == 'test']
    t50_train = [p for p in t50 if p['split'] == 'train']
    t50_test = [p for p in t50 if p['split'] == 'test']
    arms = {
        't50Only': t50_train,
        't50PlusT62': t50_train + t62_train,
        't62Only': t62_train,
    }
    out = {}
    for name, train_rows in arms.items():
        score = train(train_rows, None)
        out[name] = {'t62Test': pair_acc(score, t62_test), 't50Test': pair_acc(score, t50_test),
                     'trainPairs': len(train_rows)}
    out['note'] = ('pair accuracy = P(score_reject > score_accept); T62 train 17 pairs, '
                   'T62 test 13 pairs; T50 train 47 pairs, T50 test 13 pairs.')
    (HERE / 'probe-add.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
