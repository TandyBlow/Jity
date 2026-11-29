# -*- coding: utf-8 -*-
"""T05: how much does a second reasonable reference move the world-1 gold
labels and surface scores? Uses 3 points with an A (existing N16 gold) and a
B (written here with different grouping/order)."""
import difflib
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SA = ROOT / 'artifacts/goal/narration-standalone'
sys.path.insert(0, str(SA))

import check_natural as cn
import renderer_dataset as rd

NAMES = ['路明非', '诺诺', '芬格尔', '秦越', '林亦舟', '楚子航', '凯撒', '顾岚', '唐骁', '夏弥', '绘梨衣',
         '曼施坦因', '苏茜', '沈澄', '周映', '富山雅史', '阿豹', '对方']


def load_rows():
    rows = {}
    for name in ('pairs.jsonl', 'inputs.jsonl'):
        for line in open(SA / name, encoding='utf8'):
            if line.strip():
                row = json.loads(line)
                rows[row['id']] = row
    return rows


def ref_labels(ref, frags):
    clause_of = {}
    for ci, clause in enumerate(ref['clauses']):
        for i in clause['sources']:
            clause_of[i] = ci
    labels = {}
    for i in range(len(frags) - 1):
        if i in clause_of and i + 1 in clause_of:
            labels[(i, i + 1)] = int(clause_of[i] == clause_of[i + 1])
    return labels


def verbatim(ref, frags):
    scores = []
    for clause in ref['clauses']:
        src = '，'.join(frags[i][1] for i in clause['sources'])
        scores.append(difflib.SequenceMatcher(None, src, clause['text'].rstrip('。')).ratio())
    return scores


def main():
    cn.NAMES = NAMES
    rows = load_rows()
    refs_a = [r for r in json.load(open(SA / 'natural-reference.json', encoding='utf8'))
              if not r['note'].startswith('策略 B')]
    refs_a = {r['id']: r for r in refs_a}
    refs_b = json.load(open(HERE / 'w1_refs_b.json', encoding='utf8'))
    points, problems = [], []
    for ref_b in refs_b:
        point_id = ref_b['id']
        a, b = refs_a[point_id], ref_b
        frags = rd.fragments(rows[point_id])
        chk = cn.check_ref(b, rows)
        if chk['problems']:
            problems.append({'id': point_id, 'problems': chk['problems']})
        la, lb = ref_labels(a, frags), ref_labels(b, frags)
        common = set(la) & set(lb)
        agree = sum(1 for key in common if la[key] == lb[key])
        va, vb = verbatim(a, frags), verbatim(b, frags)
        full_a = '。'.join(c['text'].rstrip('。') for c in a['clauses']) + '。'
        full_b = '。'.join(c['text'].rstrip('。') for c in b['clauses']) + '。'
        points.append({
            'id': point_id,
            'clausesA': len(a['clauses']), 'clausesB': len(b['clauses']),
            'joinsA': sum(la.values()), 'joinsB': sum(lb.values()),
            'commonPairs': len(common), 'labelAgree': f'{agree}/{len(common)}',
            'verbatimA': round(statistics.mean(va), 3), 'verbatimB': round(statistics.mean(vb), 3),
            'fullTextRatio': round(difflib.SequenceMatcher(None, full_a, full_b).ratio(), 3),
        })
    common = sum(p['commonPairs'] for p in points)
    agree = sum(int(p['labelAgree'].split('/')[0]) for p in points)
    deltas = [abs(p['verbatimA'] - p['verbatimB']) for p in points]
    summary = {
        'points': len(points), 'bCheckProblems': problems,
        'commonPairs': common, 'labelAgreement': round(agree / max(1, common), 3),
        'meanAbsVerbatimDelta': round(statistics.mean(deltas), 3),
        'maxAbsVerbatimDelta': round(max(deltas), 3),
        'detail': points,
    }
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
