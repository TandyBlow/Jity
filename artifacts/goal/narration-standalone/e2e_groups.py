# -*- coding: utf-8 -*-
"""N54 data: predicted clause grouping over program sentences (LOPO), plus the
gold paragraph for the end-to-end generation test."""
import json
import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction import FeatureHasher
from sklearn.linear_model import LogisticRegression

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import renderer_dataset as rd
from train_renderer_boundary import HASH_DIM, features


def main():
    rows = {r['id']: r for name in ('pairs.jsonl', 'inputs.jsonl')
            for r in (json.loads(l) for l in open(HERE / name, encoding='utf8') if l.strip())}
    refs = [r for r in json.load(open(HERE / 'natural-reference.json', encoding='utf8'))
            if not r['note'].startswith('策略 B')]
    data = []
    for ref in refs:
        frags = rd.fragments(rows[ref['id']])
        clause_of = {i: ci for ci, c in enumerate(ref['clauses']) for i in c['sources']}
        pairs, all_pairs = [], []
        for i in range(len(frags) - 1):
            item = {'textA': frags[i][1], 'kindA': frags[i][0],
                    'textB': frags[i + 1][1], 'kindB': frags[i + 1][0],
                    'prev': frags[i - 1][1] if i > 0 else '',
                    'next': frags[i + 2][1] if i + 2 < len(frags) else ''}
            all_pairs.append(item)
            if i in clause_of and i + 1 in clause_of:
                pairs.append(dict(item, join=int(clause_of[i] == clause_of[i + 1])))
        data.append({'id': ref['id'], 'frags': frags, 'pairs': pairs, 'all': all_pairs,
                     'gold': '。'.join(c['text'].rstrip('。') for c in ref['clauses']) + '。'})
    hasher = FeatureHasher(n_features=HASH_DIM, input_type='string', alternate_sign=False)
    X = hasher.transform([features(p) for d in data for p in d['pairs']])
    y = np.array([p['join'] for d in data for p in d['pairs']])
    groups = np.array([d['id'] for d in data for _ in d['pairs']])
    preds = np.zeros(len(y), dtype=int)
    for g in sorted(set(groups)):
        test = groups == g
        train = ~test
        if train.sum() < 20:
            preds[test] = 1
            continue
        model = LogisticRegression(max_iter=2000, C=0.5, class_weight='balanced').fit(X[train], y[train])
        preds[test] = model.predict(X[test])
    bounds = {}
    k = 0
    for d in data:
        for _ in d['pairs']:
            bounds.setdefault(d['id'], []).append(int(preds[k]))
            k += 1
    out = []
    for d in data:
        joins = bounds.get(d['id'], [])
        # 未被引用的相邻对默认不拆（模型只在被引用对上训练）
        joins_all = []
        ji = 0
        for i in range(len(d['frags']) - 1):
            if i in {k for k, p in enumerate(d['pairs'])}:
                joins_all.append(joins[ji] if ji < len(joins) else 1)
                ji += 1
            else:
                joins_all.append(1)
        groups_list, cur = [], [d['frags'][0][1]]
        for frag, join in zip(d['frags'][1:], joins_all):
            if join:
                cur.append(frag[1])
            else:
                groups_list.append('，'.join(cur))
                cur = [frag[1]]
        groups_list.append('，'.join(cur))
        out.append({'point': d['id'], 'groups': groups_list, 'gold': d['gold']})
    (HERE / 'e2e-groups.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps({'points': len(out), 'groupsMean': round(sum(len(o['groups']) for o in out) / len(out), 2),
                      'groups': [len(o['groups']) for o in out]}, ensure_ascii=False))


if __name__ == '__main__':
    main()
