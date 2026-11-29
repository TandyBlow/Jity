# -*- coding: utf-8 -*-
"""Gradient-boosted selection over structured + session-context features.
Held-out sessions; compare with keep-all."""
import hashlib
import json
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import f1_score, precision_score, recall_score

from probe_struct2 import features

HERE = Path(__file__).resolve().parent


def main():
    turns = [json.loads(line) for line in open(HERE / 'turns.jsonl', encoding='utf8') if line.strip()]
    sessions = {}
    for turn in turns:
        sessions.setdefault(turn['session'], []).append(turn)
    for items in sessions.values():
        items.sort(key=lambda t: str(t['turn']))
        for i, turn in enumerate(items):
            turn['index'] = i
    test_sessions = {s for s in sessions if int(hashlib.sha256(s.encode()).hexdigest(), 16) % 5 == 0}
    train = [t for t in turns if t['session'] not in test_sessions]
    test = [t for t in turns if t['session'] in test_sessions]

    def rows(items):
        out = []
        for turn in items:
            pos = turn['index']
            prev = None
            if pos > 0:
                prior = sessions[turn['session']][pos - 1]
                prev = {'prose': prior.get('prose') or '',
                        'selected': ' '.join(prior.get('new') or []),
                        'kinds': {u['kind'] for u in prior['units'] if u['id'] in set(prior['selected'])}}
            picked = set(turn['selected'])
            for i, unit in enumerate(turn['units']):
                out.append((features(turn, i, unit, prev), int(unit['id'] in picked), turn['id'], unit['id']))
        return out

    tr, te = rows(train), rows(test)
    clf = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_depth=3, random_state=0)
    clf.fit([r[0] for r in tr], [r[1] for r in tr])
    pred = clf.predict([r[0] for r in te]).tolist()
    y = [r[1] for r in te]
    per_turn = []
    for turn in test:
        gold = set(turn['selected'])
        got = {te[i][3] for i in range(len(te)) if te[i][2] == turn['id'] and pred[i]}
        tp = len(gold & got)
        p = tp / len(got) if got else 0.0
        r = tp / len(gold) if gold else 0.0
        per_turn.append((p, r, 2 * p * r / (p + r) if p + r else 0.0))
    keep_all = []
    for turn in test:
        p = len(turn['selected']) / len(turn['units'])
        keep_all.append((p, 1.0, 2 * p / (p + 1)))
    out = {'sessions': {'train': len({t['session'] for t in train}), 'test': len({t['session'] for t in test})},
           'unit': {'precision': round(precision_score(y, pred), 3), 'recall': round(recall_score(y, pred), 3),
                    'f1': round(f1_score(y, pred), 3)},
           'turnMean': {'modelP': round(float(np.mean([x[0] for x in per_turn])), 3),
                        'modelR': round(float(np.mean([x[1] for x in per_turn])), 3),
                        'modelF': round(float(np.mean([x[2] for x in per_turn])), 3),
                        'keepAllP': round(float(np.mean([x[0] for x in keep_all])), 3),
                        'keepAllR': 1.0,
                        'keepAllF': round(float(np.mean([x[2] for x in keep_all])), 3)}}
    (HERE / 'probe-gbm.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
