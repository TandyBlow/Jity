# -*- coding: utf-8 -*-
"""Describe the program's own parse beside the independent parse (baseline only,
not gold). Counts coverage gaps on the same real inputs."""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOCAL = ROOT / '.local' / 'open-action-real'


def main():
    rows = [json.loads(l) for l in open(HERE / 'rows.jsonl', encoding='utf8') if l.strip()]
    prog = {r['id']: r['program'] for l in open(LOCAL / 'program.jsonl', encoding='utf8')
            for r in [json.loads(l)]}
    stats = Counter()
    gaps = []
    for r in rows:
        p = prog.get(r['id']) or []
        a = r['actions']
        stats['rows'] += 1
        stats['programActions'] += len(p)
        stats['authoredActions'] += len(a)
        stats['noProgramParse'] += not p
        stats['programOtherOnly'] += bool(p) and all(x['category'] == 'other' for x in p)
        stats['compoundAuthored'] += r['compound']
        stats['compoundProgramMissed'] += r['compound'] and len(p) <= 1
        if any(x['negated'] for x in a):
            stats['negatedAuthored'] += 1
        move = [x for x in a if x['location'] not in ('', '空') or x['verb'] in ('走', '去', '回', '进', '退')]
        if move and p and all((x['destination'] is None) for x in p):
            stats['moveWithoutProgramDestination'] += 1
            gaps.append(r['id'])
        if any(x['target'] not in ('', '空') for x in a) and p and all(not x['targetIds'] for x in p):
            stats['targetWithoutProgramTarget'] += 1
    summary = {'stats': dict(stats), 'moveWithoutProgramDestinationIds': gaps[:20],
               'note': 'program parse is a baseline, not gold; counts describe coverage gaps only'}
    (HERE / 'program-baseline.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
