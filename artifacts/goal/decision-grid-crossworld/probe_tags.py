# -*- coding: utf-8 -*-
"""T69: does a coarse condition-tag representation transfer better than
free-text conditions? Train T49-train + T68 space/siege, test T68 rig."""
import json
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.sparse import hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TAGS = ROOT / '.local' / 'decision-tags' / 'tags.jsonl'
FIELDS = ('personality', 'sanity', 'tasks', 'knowledge', 'experience')
PERS = ['duty', 'caution', 'empathy', 'ambition', 'distrust', 'impulse', 'pragmatism']
SAN = ['stable', 'strained', 'impaired']
TASK = ['life_safety', 'deadline', 'resource', 'role_duty', 'none']
KNOW = ['certain', 'uncertain', 'conflicting', 'missing']
EXP = ['success', 'failure', 'none']
LABELS = ['accept', 'adjust', 'hesitate', 'refuse', 'delay']


def onehot(tag):
    v = [1.0 if p in tag['personality'] else 0.0 for p in PERS]
    v += [1.0 if tag['sanity'] == x else 0.0 for x in SAN]
    v += [1.0 if tag['task'] == x else 0.0 for x in TASK]
    v += [1.0 if tag['knowledge'] == x else 0.0 for x in KNOW]
    v += [1.0 if tag['experience'] == x else 0.0 for x in EXP]
    return v


def text(r):
    return r['input'] + '。' + '；'.join(r['condition'][k] for k in FIELDS)


def evaluate(train, test, arm, tags):
    if arm == 'text':
        vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=3000)
        x = vec.fit_transform([text(r) for r in train])
        xt = vec.transform([text(r) for r in test])
    else:
        v = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=2000)
        xi = v.fit_transform([r['input'] for r in train])
        xti = v.transform([r['input'] for r in test])
        x = hstack([xi, np.array([onehot(tags[r['id']]) for r in train])]).tocsr()
        xt = hstack([xti, np.array([onehot(tags[r['id']]) for r in test])]).tocsr()
        if arm == 'tagsOnly':
            x = np.array([onehot(tags[r['id']]) for r in train])
            xt = np.array([onehot(tags[r['id']]) for r in test])
    clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(x, [r['decision'] for r in train])
    pred = clf.predict(xt).tolist()
    return {'acc': round(accuracy_score([r['decision'] for r in test], pred), 3),
            'f1macro': round(f1_score([r['decision'] for r in test], pred, average='macro', labels=LABELS), 3),
            'pred': dict(Counter(pred))}


def main():
    t49 = [json.loads(l) for l in open(ROOT / 'artifacts/goal/decision-grid/rows.jsonl', encoding='utf8')
           if l.strip()]
    t68 = [json.loads(l) for l in open(ROOT / 'artifacts/goal/decision-grid-crossworld/rows.jsonl', encoding='utf8')
           if l.strip()]
    tags = {}
    for path in (TAGS, TAGS.parent / 'tags-rig.jsonl'):
        if path.exists():
            for line in open(path, encoding='utf8'):
                r = json.loads(line)
                tags[r['id']] = r
    base = [r for r in t49 if r['split'] == 'train']
    out = {}
    for held in ('space', 'siege', 'rig'):
        train = base + [r for r in t68 if r['world'] != held]
        test = [r for r in t68 if r['world'] == held]
        out[held] = {arm: evaluate(train, test, arm, tags)
                     for arm in ('text', 'tagsOnly', 'tagsPlusInput')}
        out[held]['trainRows'] = len(train)
        out[held]['testRows'] = len(test)
    (HERE / 'probe-tags.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
