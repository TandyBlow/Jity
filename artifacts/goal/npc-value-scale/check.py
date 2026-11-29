# -*- coding: utf-8 -*-
"""Deterministic checks for scaled real-action NPC candidate sets."""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    rows = [json.loads(l) for l in open(HERE / 'rows.jsonl', encoding='utf8') if l.strip()]
    problems = []
    for r in rows:
        cands = r['candidates']
        acts = [c['action'] for c in cands]
        if len(cands) != 3:
            problems.append(f'{r["id"]}:candidates-{len(cands)}')
        if r['realAction'] not in acts:
            problems.append(f'{r["id"]}:real-action-missing')
        if r['choice'] not in acts:
            problems.append(f'{r["id"]}:choice-not-in-candidates')
        if not any(c['reasonable'] == 1 for c in cands):
            problems.append(f'{r["id"]}:no-reasonable-1')
        if not any(c['reasonable'] >= 3 for c in cands):
            problems.append(f'{r["id"]}:no-plausible')
        if len(set(acts)) != len(acts):
            problems.append(f'{r["id"]}:duplicate-candidates')
    summary = {
        'rows': len(rows),
        'candidates': sum(len(r['candidates']) for r in rows),
        'realChosen': sum(1 for r in rows if r['choice'] == r['realAction']),
        'reasonable1': sum(1 for r in rows for c in r['candidates'] if c['reasonable'] == 1),
        'splits': dict(Counter(r.get('split') for r in rows)),
        'problemCount': len(problems),
        'problems': problems[:40],
    }
    (HERE / 'rows.check.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
