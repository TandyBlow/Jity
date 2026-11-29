# -*- coding: utf-8 -*-
"""Merge and check the cross-world decision rows: 8 scenarios x 5 conditions per
world, identical input within a scenario, all five decisions exactly once."""
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOCAL = ROOT / '.local' / 'decision-grid-crossworld'


def main():
    rows = []
    for world in ('space', 'siege', 'rig'):
        part = [json.loads(l) for l in open(LOCAL / f'{world}.jsonl', encoding='utf8') if l.strip()]
        if len(part) != 40:
            raise SystemExit(f'{world}:{len(part)}')
        rows += part
    rows.sort(key=lambda r: hashlib.sha256(r['id'].encode()).hexdigest())
    (HERE / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows),
                                     encoding='utf8')
    problems = []
    by_scenario = defaultdict(list)
    for r in rows:
        by_scenario[r['scenario']].append(r)
        if not all(r['condition'][k].strip() for k in
                   ('personality', 'sanity', 'tasks', 'knowledge', 'experience')):
            problems.append(f'{r["id"]}:empty-condition')
    for scenario, group in by_scenario.items():
        if len(group) != 5:
            problems.append(f'{scenario}:rows-{len(group)}')
            continue
        if len({r['input'] for r in group}) != 1:
            problems.append(f'{scenario}:input-differs')
        dec = sorted(r['decision'] for r in group)
        if dec != ['accept', 'adjust', 'delay', 'hesitate', 'refuse']:
            problems.append(f'{scenario}:decisions-{dec}')
        if len({json.dumps(r['condition'], sort_keys=True, ensure_ascii=False) for r in group}) != 5:
            problems.append(f'{scenario}:conditions-not-distinct')
    summary = {
        'rows': len(rows), 'worlds': dict(Counter(r['world'] for r in rows)),
        'scenarios': len(by_scenario), 'decisions': dict(Counter(r['decision'] for r in rows)),
        'problemCount': len(problems), 'problems': problems[:40],
    }
    (HERE / 'rows.check.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
