# -*- coding: utf-8 -*-
"""Deterministic checks for cross-world psyche rows: event-type bands, update
coherence, sanity bounds, world balance, unique events."""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / 'rows.jsonl'


def main():
    rows = [json.loads(l) for l in open(ROWS, encoding='utf8') if l.strip()]
    problems = []
    for r in rows:
        j, rid = r['judgment'], r['id']
        d, up, et = j['sanityDelta'], j['update'], r['eventType']
        if not 0 <= r['baseline']['sanity'] + d <= 100:
            problems.append(f'{rid}:sanity-out-of-range')
        if d != 0 and up != 'yes':
            problems.append(f'{rid}:delta-nonzero-update-{up}')
        if up == 'no' and d != 0:
            problems.append(f'{rid}:update-no-delta-{d}')
        if et in ('relief', 'recovery') and d <= 0:
            problems.append(f'{rid}:{et}-delta-{d}')
        if et == 'death' and d > -10:
            problems.append(f'{rid}:death-delta-{d}')
        if et == 'severe_threat' and not -8 <= d <= -3:
            problems.append(f'{rid}:severe_threat-delta-{d}')
        if et == 'expected_danger' and not -2 <= d <= 0:
            problems.append(f'{rid}:expected_danger-delta-{d}')
        if et == 'neutral' and d != 0:
            problems.append(f'{rid}:neutral-delta-{d}')
        if et == 'failure' and d != 0:
            problems.append(f'{rid}:failure-delta-{d}')
        if d > 0 and et not in ('relief', 'recovery'):
            problems.append(f'{rid}:positive-delta-{et}')
    summary = {
        'rows': len(rows),
        'worlds': dict(Counter(r['world'] for r in rows)),
        'eventType': dict(Counter(r['eventType'] for r in rows)),
        'update': dict(Counter(r['judgment']['update'] for r in rows)),
        'delta': dict(sorted(Counter(r['judgment']['sanityDelta'] for r in rows).items())),
        'uniqueEvents': len({r['event'] for r in rows}),
        'problemCount': len(problems),
        'problems': problems[:40],
    }
    (HERE / 'rows.check.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
