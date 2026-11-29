# -*- coding: utf-8 -*-
"""Cross-world decision transfer: train on T49 decision-grid, test on the three
new worlds. Text+condition vs input-only."""
import json
from collections import Counter
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FIELDS = ('personality', 'sanity', 'tasks', 'knowledge', 'experience')
LABELS = ['accept', 'adjust', 'hesitate', 'refuse', 'delay']


def text(r, with_condition):
    if not with_condition:
        return r['input']
    return r['input'] + '。' + '；'.join(r['condition'][k] for k in FIELDS)


def main():
    t49 = [json.loads(l) for l in open(ROOT / 'artifacts/goal/decision-grid/rows.jsonl', encoding='utf8')
           if l.strip()]
    train = [r for r in t49 if r['split'] == 'train']
    test = [json.loads(l) for l in open(HERE / 'rows.jsonl', encoding='utf8') if l.strip()]
    out = {'trainRows': len(train), 'testRows': len(test),
           'testDecisions': dict(Counter(r['decision'] for r in test))}
    for name, with_cond in (('inputOnly', False), ('textPlusCondition', True)):
        vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1, max_features=3000)
        x = vec.fit_transform([text(r, with_cond) for r in train])
        y = [r['decision'] for r in train]
        clf = LogisticRegression(max_iter=3000, class_weight='balanced').fit(x, y)
        xt = vec.transform([text(r, with_cond) for r in test])
        pred = clf.predict(xt).tolist()
        out[name] = {'acc': round(accuracy_score([r['decision'] for r in test], pred), 3),
                     'f1macro': round(f1_score([r['decision'] for r in test], pred,
                                               average='macro', labels=LABELS), 3),
                     'pred': dict(Counter(pred))}
        for world in ('space', 'siege', 'rig'):
            idx = [i for i, r in enumerate(test) if r['world'] == world]
            out[name][world] = round(accuracy_score([test[i]['decision'] for i in idx],
                                                    [pred[i] for i in idx]), 3)
    (HERE / 'probe-transfer.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
