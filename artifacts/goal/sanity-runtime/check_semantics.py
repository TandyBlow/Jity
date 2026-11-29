# -*- coding: utf-8 -*-
"""Deterministic checks for sanity-runtime rows: update/delta/eventType coherence."""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / 'rows.jsonl'


def main():
    rows = [json.loads(line) for line in open(ROWS, encoding='utf8') if line.strip()]
    problems = []
    for r in rows:
        lab, rid = r['label'], r['id']
        d, up, et = lab['delta'], lab['update'], lab['eventType']
        if d != 0 and up != 'yes':
            problems.append(f'{rid}:delta-nonzero-update-{up}')
        if up == 'yes' and d == 0 and et in ('death', 'severe_threat', 'relief', 'recovery'):
            problems.append(f'{rid}:update-yes-delta-0-{et}')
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
        if d > 0 and et not in ('relief', 'recovery'):
            problems.append(f'{rid}:positive-delta-{et}')
    summary = {
        'rows': len(rows),
        'update': dict(Counter(r['label']['update'] for r in rows)),
        'eventType': dict(Counter(r['label']['eventType'] for r in rows)),
        'delta': dict(sorted(Counter(r['label']['delta'] for r in rows).items())),
        'problemCount': len(problems),
        'problems': problems[:40],
    }
    (HERE / 'rows.semantic-check.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 1 if problems else 0


if __name__ == '__main__':
    raise SystemExit(main())
