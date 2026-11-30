# -*- coding: utf-8 -*-
"""T108: can a char n-gram probe detect compound open actions, and does authored
data (T81) transfer to real inputs (T63)? Labels are assistant parses."""
import json
from collections import Counter
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
T81 = ROOT / 'artifacts/goal/open-action-condref/rows.jsonl'
T63 = ROOT / 'artifacts/goal/open-action-real/rows.jsonl'


def load(p):
    return [json.loads(l) for l in open(p, encoding='utf8') if l.strip()]


def fit(train, test):
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1)
    x = vec.fit_transform([r['text'] for r in train])
    y = [r['compound'] for r in train]
    clf = LogisticRegression(max_iter=2000, class_weight='balanced')
    clf.fit(x, y)
    pred = clf.predict(vec.transform([r['text'] for r in test]))
    gold = [r['compound'] for r in test]
    acc = sum(p == g for p, g in zip(pred, gold)) / len(gold)
    f1 = f1_score(gold, pred, pos_label=True, zero_division=0)
    return {'n': len(gold), 'acc': round(acc, 3), 'compoundF1': round(f1, 3),
            'predPos': int(sum(pred)), 'goldPos': int(sum(gold))}


def main():
    a = load(T81)
    r = load(T63)
    rt = [x for x in r if x['split'] == 'test']
    rr = [x for x in r if x['split'] == 'train']
    from sklearn.model_selection import StratifiedKFold
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
    folds = []
    for tr_idx, te_idx in skf.split([x['text'] for x in r], [x['compound'] for x in r]):
        folds.append(fit([r[i] for i in tr_idx], [r[i] for i in te_idx]))
    cv = {k: round(sum(f[k] for f in folds) / len(folds), 3) for k in ('acc', 'compoundF1')}
    out = {
        'majority': round(max(sum(x['compound'] for x in rt), len(rt) - sum(x['compound'] for x in rt)) / len(rt), 3),
        'authored-to-real': fit(a, rt),
        'real-to-real': fit(rr, rt),
        'both-to-real': fit(a + rr, rt),
        'authored-dev': fit([x for x in a if x['split'] == 'train'],
                            [x for x in a if x['split'] == 'dev']),
        'authored-to-real50': fit(a, r),
        'real-to-authored': fit(rr, [x for x in a if x['split'] == 'dev']),
        'real50-to-authored': fit(r, [x for x in a if x['split'] == 'dev']),
        'real-5fold': cv,
    }
    (HERE / 'probe.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
