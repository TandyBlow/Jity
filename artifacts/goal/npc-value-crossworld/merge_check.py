# -*- coding: utf-8 -*-
"""Merge and check the cross-world NPC candidate sets (3 worlds x 20)."""
import hashlib
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOCAL = ROOT / '.local' / 'npc-value-crossworld'


def main():
    rows = []
    for world in ('polar', 'inn', 'ship'):
        part = [json.loads(l) for l in open(LOCAL / f'{world}.jsonl', encoding='utf8') if l.strip()]
        if len(part) != 20:
            raise SystemExit(f'{world}:{len(part)}')
        rows += part
    rows.sort(key=lambda r: hashlib.sha256(r['id'].encode()).hexdigest())
    (HERE / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows),
                                     encoding='utf8')
    problems = []
    for r in rows:
        cands = r['candidates']
        acts = [c['action'] for c in cands]
        if len(cands) != 3:
            problems.append(f'{r["id"]}:candidates-{len(cands)}')
        if r['choice'] not in acts:
            problems.append(f'{r["id"]}:choice-not-in-candidates')
        if not any(c['reasonable'] == 1 for c in cands):
            problems.append(f'{r["id"]}:no-reasonable-1')
        if not any(c['reasonable'] >= 3 for c in cands):
            problems.append(f'{r["id"]}:no-plausible')
        if len(set(acts)) != len(acts):
            problems.append(f'{r["id"]}:duplicate-candidates')
    summary = {
        'rows': len(rows), 'worlds': dict(Counter(r['world'] for r in rows)),
        'candidates': sum(len(r['candidates']) for r in rows),
        'reasonable1': sum(1 for r in rows for c in r['candidates'] if c['reasonable'] == 1),
        'problemCount': len(problems), 'problems': problems[:40],
    }
    (HERE / 'rows.check.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
