# -*- coding: utf-8 -*-
"""Can the independent selection labels be learned from (action, unit) without
the reference prose? Group split by session. Reports unit-level P/R/F1 and the
keep-all baseline."""
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score

HERE = Path(__file__).resolve().parent


def main():
    turns = [json.loads(line) for line in open(HERE / 'turns.jsonl', encoding='utf8') if line.strip()]
    sessions = sorted({r['session'] for r in turns})
    test_sessions = {s for s in sessions if int(__import__('hashlib').sha256(s.encode()).hexdigest(), 16) % 5 == 0}
    train = [r for r in turns if r['session'] not in test_sessions]
    test = [r for r in turns if r['session'] in test_sessions]

    def rows_of(items):
        out = []
        for turn in items:
            picked = set(turn['selected'])
            for unit in turn['units']:
                out.append((f"{turn['action']} {unit['text']}", unit['kind'], int(unit['id'] in picked), turn['id'], unit['id']))
        return out

    tr, te = rows_of(train), rows_of(test)
    vec = TfidfVectorizer(analyzer='char', ngram_range=(1, 3), min_df=1)
    x_tr = vec.fit_transform([r[0] for r in tr])
    x_te = vec.transform([r[0] for r in te])
    clf = LogisticRegression(max_iter=2000, class_weight='balanced')
    clf.fit(x_tr, [r[2] for r in tr])
    pred = clf.predict(x_te).tolist()
    y = [r[2] for r in te]

    per_turn = []
    for turn in test:
        gold = set(turn['selected'])
        got = {te[i][4] for i in range(len(te)) if te[i][3] == turn['id'] and pred[i]}
        tp = len(gold & got)
        p = tp / len(got) if got else 0.0
        r = tp / len(gold) if gold else 0.0
        per_turn.append({'id': turn['id'], 'p': p, 'r': r, 'f': 2 * p * r / (p + r) if p + r else 0.0})

    keep_all = []
    for t in test:
        p = len(t['selected']) / len(t['units'])
        keep_all.append({'id': t['id'], 'p': p, 'r': 1.0, 'f': 2 * p / (p + 1)})
    out = {'sessions': {'train': len({r['session'] for r in train}), 'test': len({r['session'] for r in test})},
           'turns': {'train': len(train), 'test': len(test)},
           'units': {'train': len(tr), 'test': len(te), 'keepRate': sum(y) / len(y)},
           'unit': {'precision': round(precision_score(y, pred), 3),
                    'recall': round(recall_score(y, pred), 3),
                    'f1': round(f1_score(y, pred), 3)},
           'turn_mean': {'modelP': round(float(np.mean([x['p'] for x in per_turn])), 3),
                         'modelR': round(float(np.mean([x['r'] for x in per_turn])), 3),
                         'modelF': round(float(np.mean([x['f'] for x in per_turn])), 3),
                         'keepAllP': round(float(np.mean([x['p'] for x in keep_all])), 3),
                         'keepAllR': 1.0,
                         'keepAllF': round(float(np.mean([x['f'] for x in keep_all])), 3)}}
    (HERE / 'probe.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
