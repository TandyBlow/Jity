# -*- coding: utf-8 -*-
"""5-fold session CV for the gradient-boosted selection probe."""
import hashlib
import json
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import f1_score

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

    all_rows = rows(turns)
    folds = {}
    for row in all_rows:
        folds.setdefault(int(hashlib.sha256(row[2].encode()).hexdigest(), 16) % 5, []).append(row)
    scores = []
    for k in range(5):
        te = folds[k]
        tr = [r for j in range(5) if j != k for r in folds[j]]
        clf = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_depth=3, random_state=k)
        clf.fit([r[0] for r in tr], [r[1] for r in tr])
        pred = clf.predict([r[0] for r in te]).tolist()
        y = [r[1] for r in te]
        per_turn = []
        for turn_id in {r[2] for r in te}:
            gold = {r[3] for r in te if r[2] == turn_id and r[1]}
            got = {r[3] for i, r in enumerate(te) if r[2] == turn_id and pred[i]}
            tp = len(gold & got)
            p = tp / len(got) if got else 0.0
            r = tp / len(gold) if gold else 0.0
            per_turn.append(2 * p * r / (p + r) if p + r else 0.0)
        scores.append({'fold': k, 'unitF1': round(f1_score(y, pred), 3),
                       'turnF1': round(float(np.mean(per_turn)), 3)})
    out = {'folds': scores,
           'mean': {'unitF1': round(float(np.mean([s['unitF1'] for s in scores])), 3),
                    'turnF1': round(float(np.mean([s['turnF1'] for s in scores])), 3)}}
    (HERE / 'probe-gbm-cv.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
