# -*- coding: utf-8 -*-
"""Score a blinded mixed-arm judge set: per-arm accepts, length, joint, agreement."""
import argparse
import json
from collections import Counter


def load_jsonl(path):
    return [json.loads(l) for l in open(path, encoding='utf8') if l.strip()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--judge', required=True)
    ap.add_argument('--map', required=True)
    ap.add_argument('--out1', required=True)
    ap.add_argument('--out2', default=None)
    args = ap.parse_args()
    items = {r['id']: r for r in load_jsonl(args.judge)}
    mapping = {m['jid']: m for m in json.load(open(args.map, encoding='utf8'))}
    v1 = {r['id']: r for r in load_jsonl(args.out1)}
    v2 = {r['id']: r for r in load_jsonl(args.out2)} if args.out2 else dict(v1)
    agree = sum(1 for k in v1 if k in v2 and v1[k]['verdict'] == v2[k]['verdict'])
    both = [k for k in v1 if k in v2]
    stats = {}
    for arm in sorted({m['arm'] for m in mapping.values()}):
        ids = [k for k, m in mapping.items() if m['arm'] == arm and k in v1 and k in v2]
        accept1 = [k for k in ids if v1[k]['verdict'] == 'accept']
        accept2 = [k for k in ids if v2[k]['verdict'] == 'accept']
        cons = [k for k in ids if v1[k]['verdict'] == v2[k]['verdict'] == 'accept']
        in_len = [k for k in ids if 85 <= len(items[k]['output']) <= 100]
        joint1 = [k for k in accept1 if k in in_len]
        jointc = [k for k in cons if k in in_len]
        types = Counter(t for k in ids if v1[k]['verdict'] == 'reject' for t in v1[k]['types'])
        disagree = [[k, v1[k]['verdict'], v2[k]['verdict']] for k in ids if v1[k]['verdict'] != v2[k]['verdict']]
        stats[arm] = {'n': len(ids), 'accept1': len(accept1), 'accept2': len(accept2),
                      'consensus': len(cons), 'len_in_range': len(in_len),
                      'joint1': len(joint1), 'joint_consensus': len(jointc),
                      'reject_types': dict(types), 'disagree': disagree}
    print(json.dumps({'agreement': f'{agree}/{len(both)}', 'arms': stats}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
