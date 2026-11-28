# -*- coding: utf-8 -*-
"""N42: candidate reranking on teacher-fitted real clauses over fragment addresses (learned, 0.1M-class).
Trains a logistic ranker on the same grouped split; at test time it scores every
(fact, span, operator) candidate for a role and takes the argmax."""
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression

from render_frames_v2 import PATTERNS, render
from train_frame_model import char_f1
import frames_filler_v1 as F

HERE = Path(__file__).resolve().parent
F.HERE = HERE


def load_rows():
    raw = [json.loads(l) for l in open(HERE / 'frames-v2-all.jsonl', encoding='utf8') if l.strip()]
    return [{'id': r['id'], 'text': '；'.join(r['facts']), 'facts': r['facts'],
             'pattern': r['pattern'], 'roles': PATTERNS[r['pattern']][1],
             'slots': r['slots'], 'ref': r.get('ref')} for r in raw]


def feats(role, pattern, cand, span, cls, pred, fi, fact):
    pos = fact.find(span)
    return {
        'role': role, 'cls': cls, 'pat': pattern,
        'role_cls': role + '|' + cls,
        'len': str(min(len(span) // 3, 6)),
        'pos': str(min(pos // 6, 6)),
        'fi': str(min(fi, 3)),
        'at_start': str(pos == 0),
        'factlen': str(min(len(fact) // 10, 6)),
        'pat_cls': pattern + '|' + cls,
    }


def main():
    real = [json.loads(l) for l in open(HERE / 'frames-real-fitted.jsonl', encoding='utf8') if l.strip()]
    points = sorted({r['point'] for r in real})
    rng = random.Random(0)
    rng.shuffle(points)
    hold = set(points[:8])
    test = [{'id': f'R{i}', 'facts': r['facts'], 'pattern': r['pattern'], 'roles': PATTERNS[r['pattern']][1],
             'slots': r['slots'], 'ref': r['gold']} for i, r in enumerate(real) if r['point'] in hold]
    train = [{'id': f'T{i}', 'facts': r['facts'], 'pattern': r['pattern'], 'roles': PATTERNS[r['pattern']][1],
              'slots': r['slots'], 'ref': r['gold']} for i, r in enumerate(real) if r['point'] not in hold]
    train += [r for r in load_rows()]
    groups = defaultdict(list)
    for r in train:
        groups[r['text'] if 'text' in r else '；'.join(r['facts'])].append(r)
    train = [r for k in groups for r in groups[k]]

    X, y = [], []
    for r in train:
        for role in r['roles']:
            gold = r['slots'].get(role, '')
            for fi, fact in enumerate(r['facts']):
                for span, cls, pred, idx in F.candidates(fact, fi):
                    X.append(feats(role, r['pattern'], None, span, cls, pred, fi, fact))
                    y.append(1 if span == gold else 0)
    vec = DictVectorizer(sparse=True)
    Xv = vec.fit_transform(X)
    model = LogisticRegression(max_iter=3000, C=1.0, class_weight='balanced').fit(Xv, np.array(y))
    print('train candidates', Xv.shape, 'pos', sum(y))

    def fill(row):
        pools = []
        for fi, fact in enumerate(row['facts']):
            pools.extend((span, cls, pred, fi, fact) for span, cls, pred, idx in F.candidates(fact, fi))
        used, slots = set(), {}
        for role in row['roles']:
            feats_list = [feats(role, row['pattern'], None, span, cls, pred, fi, fact)
                          for span, cls, pred, fi, fact in pools if span not in used]
            if not feats_list:
                slots[role] = '□'
                continue
            scores = model.decision_function(vec.transform(feats_list))
            best = int(np.argmax(scores))
            span = [p for p in pools if p[0] not in used][best][0]
            used.add(span)
            slots[role] = span
        return slots

    stats = Counter()
    f1s, ratios, detail = [], [], []
    for r in test:
        slots = fill(r)
        text = render({'pattern': r['pattern'], 'slots': slots})
        f1 = char_f1(text, r['ref']) if r.get('ref') else None
        if f1 is not None:
            f1s.append(f1)
            ratios.append(len(text) / max(1, len(r['ref'])))
        exact = sum(1 for role in r['roles'] if slots.get(role) == r['slots'].get(role))
        stats['roles'] += len(r['roles'])
        stats['exact'] += exact
        stats['rows'] += 1
        if exact == len(r['roles']):
            stats['rowExact'] += 1
        detail.append({'id': r['id'], 'ref': r.get('ref'), 'pred': text,
                       'slots': slots, 'gold': r['slots'], 'f1': round(f1 or 0, 3)})
    summary = {
        'arm': 'fragment-ranker', 'train': len(train), 'test': len(test),
        'candidatesTrain': int(Xv.shape[0]),
        'slotExact': round(stats['exact'] / max(1, stats['roles']), 3),
        'rowExact': stats['rowExact'],
        'charF1': round(sum(f1s) / max(1, len(f1s)), 3),
        'lenRatio': round(sum(ratios) / max(1, len(ratios)), 2),
    }
    print(json.dumps(summary, ensure_ascii=False))
    (HERE / 'frames-ranker-real-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    (HERE / 'frames-ranker-real-detail.json').write_text(json.dumps(detail, ensure_ascii=False, indent=1), encoding='utf8')
    for d in detail[:6]:
        print(d['id'], round(d['f1'], 2), '|', d['pred'][:56], '| REF', (d['ref'] or '')[:36])


if __name__ == '__main__':
    main()
