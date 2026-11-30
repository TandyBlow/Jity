# -*- coding: utf-8 -*-
"""Agreement report for two independent annotators per task (batch 1)."""
import argparse
import json
from pathlib import Path


def load(path):
    return [json.loads(line) for line in open(path, encoding='utf8') if line.strip()]


def by_id(rows):
    return {row['id']: row for row in rows}


def jaccard(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if (a | b) else 1.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', default='.local/real-runs/annotation/out')
    ap.add_argument('--out', default='.local/real-runs/annotation/agreement.json')
    args = ap.parse_args()
    base = Path(args.dir)
    report = {}

    a1 = by_id(load(base / 'parse-a1.jsonl'))
    a2 = by_id(load(base / 'parse-a2.jsonl'))
    parse = []
    for tid in a1:
        if tid not in a2:
            continue
        left, right = a1[tid], a2[tid]
        parse.append({
            'id': tid, 'n1': len(left['actions']), 'n2': len(right['actions']),
            'countMatch': len(left['actions']) == len(right['actions']),
            'verbJaccard': round(jaccard([x.get('verb') for x in left['actions']],
                                         [x.get('verb') for x in right['actions']]), 3),
            'bindingJaccard': round(jaccard([x.get('entityId') for x in left.get('bindings', [])],
                                            [x.get('entityId') for x in right.get('bindings', [])]), 3),
        })
    report['parse'] = {'turns': parse,
                       'countMatchRate': round(sum(p['countMatch'] for p in parse) / max(1, len(parse)), 3),
                       'meanVerbJaccard': round(sum(p['verbJaccard'] for p in parse) / max(1, len(parse)), 3)}

    b1 = by_id(load(base / 'npcgen-b1.jsonl'))
    b2 = by_id(load(base / 'npcgen-b2.jsonl'))
    npc = []
    for tid in b1:
        if tid not in b2:
            continue
        s1 = {x['npcId']: len(x['actions']) for x in b1[tid]['npcActions']}
        s2 = {x['npcId']: len(x['actions']) for x in b2[tid]['npcActions']}
        npc.append({'id': tid, 'npcSetMatch': set(s1) == set(s2), 'counts1': s1, 'counts2': s2})
    report['npcgen'] = {'turns': npc,
                        'npcsSetMatchRate': round(sum(n['npcSetMatch'] for n in npc) / max(1, len(npc)), 3)}

    c1 = by_id(load(base / 'settle-c1.jsonl'))
    c2 = by_id(load(base / 'settle-c2.jsonl'))
    settle = []
    for tid in c1:
        if tid not in c2:
            continue
        left, right = c1[tid], c2[tid]
        settle.append({
            'id': tid, 'labelMatch': left.get('expected') == right.get('expected'),
            'expected1': left.get('expected'), 'expected2': right.get('expected'),
            'changeJaccard': round(jaccard([(x.get('entity'), x.get('kind')) for x in left.get('changes', [])],
                                           [(x.get('entity'), x.get('kind')) for x in right.get('changes', [])]), 3),
        })
    report['settle'] = {'turns': settle,
                        'labelMatchRate': round(sum(s['labelMatch'] for s in settle) / max(1, len(settle)), 3),
                        'meanChangeJaccard': round(sum(s['changeJaccard'] for s in settle) / max(1, len(settle)), 3)}

    d1 = by_id(load(base / 'narr-d1.jsonl'))
    d2_path = base / 'narr-d2.jsonl'
    d2 = by_id(load(d2_path)) if d2_path.exists() else {}
    narr = []
    for tid in d1:
        if tid not in d2:
            continue
        narr.append({'id': tid, 'v1': d1[tid].get('verdict'), 'v2': d2[tid].get('verdict'),
                     'agree': d1[tid].get('verdict') == d2[tid].get('verdict')})
    report['narration'] = {'turns': narr,
                           'accept1': sum(1 for r in d1.values() if r.get('verdict') == 'accept'),
                           'accept2': sum(1 for r in d2.values() if r.get('verdict') == 'accept') if d2 else None,
                           'agreeRate': round(sum(n['agree'] for n in narr) / len(narr), 3) if narr else None}

    e1 = by_id(load(base / 'settlejudge-e1.jsonl'))
    e2_path = base / 'settlejudge-e2.jsonl'
    e2 = by_id(load(e2_path)) if e2_path.exists() else {}
    judge = []
    for tid in e1:
        if tid not in e2:
            continue
        judge.append({'id': tid, 'v1': e1[tid].get('verdict'), 'v2': e2[tid].get('verdict'),
                      'agree': e1[tid].get('verdict') == e2[tid].get('verdict')})
    report['settlementJudge'] = {'turns': judge,
                                 'accept1': sum(1 for r in e1.values() if r.get('verdict') == 'accept'),
                                 'accept2': sum(1 for r in e2.values() if r.get('verdict') == 'accept') if e2 else None,
                                 'agreeRate': round(sum(j['agree'] for j in judge) / len(judge), 3) if judge else None}

    Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps({key: {k: v for k, v in report[key].items() if k != 'turns'}
                      for key in report}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
