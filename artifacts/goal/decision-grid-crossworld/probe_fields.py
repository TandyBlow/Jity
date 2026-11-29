# -*- coding: utf-8 -*-
"""Representation test for cross-world decisions: concatenated condition text vs
field-separated TF-IDF blocks, with and without a parsed sanity value."""
import json
import re
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FIELDS = ('personality', 'sanity', 'tasks', 'knowledge', 'experience')
LABELS = ['accept', 'adjust', 'hesitate', 'refuse', 'delay']


def sanity_value(text):
    m = re.search(r'(\d{1,3})', text)
    return min(max(int(m.group(1)), 0), 100) / 100 if m else 0.5


def concat(r):
    return r['input'] + '。' + '；'.join(r['condition'][k] for k in FIELDS)


def eval_arm(train, test, arm):
    if arm == 'concat':
        vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=3000)
        x = vec.fit_transform([concat(r) for r in train])
        xt = vec.transform([concat(r) for r in test])
    else:
        blocks, blocks_t = [], []
        for k in FIELDS:
            v = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=1000)
            blocks.append(v.fit_transform([r['condition'][k] for r in train]))
            blocks_t.append(v.transform([r['condition'][k] for r in test]))
        if arm == 'fields+sanity':
            blocks.append(np.array([[sanity_value(r['condition']['sanity'])] for r in train]))
            blocks_t.append(np.array([[sanity_value(r['condition']['sanity'])] for r in test]))
        from scipy.sparse import hstack
        x = hstack(blocks).tocsr()
        xt = hstack(blocks_t).tocsr()
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(x, [r['decision'] for r in train])
    pred = clf.predict(xt).tolist()
    out = {'acc': round(accuracy_score([r['decision'] for r in test], pred), 3),
           'f1macro': round(f1_score([r['decision'] for r in test], pred, average='macro', labels=LABELS), 3)}
    for w in ('space', 'siege', 'rig'):
        idx = [i for i, r in enumerate(test) if r['world'] == w]
        out[w] = round(accuracy_score([test[i]['decision'] for i in idx], [pred[i] for i in idx]), 3)
    return out


def main():
    t49 = [json.loads(l) for l in open(ROOT / 'artifacts/goal/decision-grid/rows.jsonl', encoding='utf8')
           if l.strip()]
    train = [r for r in t49 if r['split'] == 'train']
    test = [json.loads(l) for l in open(HERE / 'rows.jsonl', encoding='utf8') if l.strip()]
    out = {arm: eval_arm(train, test, arm) for arm in ('concat', 'fields', 'fields+sanity')}
    (HERE / 'probe-fields.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
