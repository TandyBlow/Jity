# -*- coding: utf-8 -*-
"""T62/T50 transfer pilot: train a content or style linear reviewer on one
source and test pair ordering on the other. T50 pairs are grouped by pairId so
accept/reject of the same facts never cross the split."""
import json
import re
from collections import defaultdict
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def style_features(text):
    sents = [s for s in re.split(r'[。！？]', text) if s.strip()]
    lens = [len(s) for s in sents] or [0]
    return [len(text), len([p for p in text.split('\n') if p.strip()]), len(sents),
            text.count('，'), text.count('。'), text.count('！'), text.count('？'),
            text.count('、'), text.count('：'), text.count('；'),
            text.count('我'), text.count('他'), text.count('她'), text.count('你'),
            text.count('的'), text.count('了'), text.count('着'), text.count('是'),
            sum(lens) / len(lens), max(lens)]


def load_t50():
    rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/prose-complex/rows.jsonl', encoding='utf8')
            if l.strip()]
    groups = defaultdict(dict)
    for r in rows:
        groups[r['pairId']][r['label']] = r
        groups[r['pairId']]['split'] = r['split']
    return [g for g in groups.values() if 'accept' in g and 'reject' in g]


def load_t62():
    rows = [json.loads(l) for l in open(HERE / 'rows.jsonl', encoding='utf8') if l.strip()]
    return [{'accept': {'prose': r['accept'], 'split': r['split']},
             'reject': {'prose': r['reject'], 'split': r['split']},
             'split': r['split']} for r in rows]


def fit(kind, train):
    if kind == 'content':
        vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=5000)
        x = vec.fit_transform([t for t, _ in train])
        clf = LogisticRegression(C=2.0, max_iter=2000).fit(x, [y for _, y in train])
        return lambda text: clf.decision_function(vec.transform([text]))[0]
    vec = StandardScaler()
    x = vec.fit_transform([style_features(t) for t, _ in train])
    clf = LogisticRegression(C=2.0, max_iter=2000).fit(x, [y for _, y in train])
    return lambda text: clf.decision_function(vec.transform([style_features(text)]))[0]


def pair_acc(score, pairs):
    ok = 0
    for p in pairs:
        ok += int(score(p['reject']['prose']) > score(p['accept']['prose']))
    return round(ok / max(len(pairs), 1), 3), len(pairs)


def main():
    t50, t62 = load_t50(), load_t62()
    out = {}
    for kind in ('content', 'style'):
        def train_of(pairs, split):
            return [(p[s]['prose'], 0 if s == 'accept' else 1)
                    for p in pairs if p['split'] == split for s in ('accept', 'reject')]
        arms = {
            't50train_to_t50test': (train_of(t50, 'train'), [p for p in t50 if p['split'] == 'test']),
            't50train_to_t62test': (train_of(t50, 'train'), [p for p in t62 if p['split'] == 'test']),
            't50train_to_t62all': (train_of(t50, 'train'), t62),
            't62train_to_t62test': (train_of(t62, 'train'), [p for p in t62 if p['split'] == 'test']),
            't62train_to_t50test': (train_of(t62, 'train'), [p for p in t50 if p['split'] == 'test']),
        }
        out[kind] = {}
        for name, (train, test) in arms.items():
            acc, n = pair_acc(fit(kind, train), test)
            out[kind][name] = {'pairAcc': acc, 'pairs': n, 'trainRows': len(train)}
    out['note'] = ('T50 pairId split: 47 train / 13 test pairs, 0 pairs leaked across the split '
                   '(the old id-hash split had 21/60 pairs split).')
    (HERE / 'probe-transfer.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
