# -*- coding: utf-8 -*-
"""Assign A/B sides deterministically and write the blind file plus truth map."""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOCAL = ROOT / '.local' / 'prose-runtime-matched'


def main():
    rows = [json.loads(l) for l in open(HERE / 'rows.jsonl', encoding='utf8') if l.strip()]
    blind, truth = [], {}
    for r in rows:
        flip = int(hashlib.sha256(r['pairId'].encode()).hexdigest(), 16) % 2
        a, b = (r['reject'], r['accept']) if flip else (r['accept'], r['reject'])
        blind.append({'pairId': r['pairId'], 'action': r['action'], 'facts': r['facts'],
                      'A': a, 'B': b})
        truth[r['pairId']] = {'side': 'A' if flip else 'B', 'type': r['defectType']}
    (LOCAL / 'blind.jsonl').write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in blind),
                                       encoding='utf8')
    (LOCAL / 'blind-truth.json').write_text(json.dumps(truth, ensure_ascii=False, indent=1), encoding='utf8')
    print(len(blind), sum(1 for v in truth.values() if v['side'] == 'A'), 'defective side A')


if __name__ == '__main__':
    main()
