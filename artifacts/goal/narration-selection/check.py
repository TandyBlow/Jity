# -*- coding: utf-8 -*-
"""Structural checks for T48 selection rows."""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    rows = [json.loads(line) for line in open(HERE / 'rows.jsonl', encoding='utf8') if line.strip()]
    turns = [json.loads(line) for line in open(HERE / 'turns.jsonl', encoding='utf8') if line.strip()]
    bad = []
    ids = set()
    for row in rows:
        if row['id'] in ids:
            bad.append(f'duplicate-id:{row["id"]}')
        ids.add(row['id'])
        uids = [u['id'] for u in row['units']]
        if len(uids) != len(set(uids)):
            bad.append(f'duplicate-unit:{row["id"]}')
        if not row['selected']:
            bad.append(f'empty-selection:{row["id"]}')
        if len(row['selected']) != len(row['new']):
            bad.append(f'new-mismatch:{row["id"]}')
        if not set(row['selected']) <= set(uids):
            bad.append(f'unknown-selected:{row["id"]}')
        if len(set(row['selected'])) != len(row['selected']):
            bad.append(f'duplicate-selected:{row["id"]}')
    keys = [(t['session'], t['turn']) for t in turns]
    if len(keys) != len(set(keys)):
        bad.append('duplicate-turn')
    summary = {'rows': len(rows), 'uniqueTurns': len(turns), 'points': len({r['turn'] for r in turns}),
               'bySource': dict(Counter(r['source'] for r in rows)),
               'sessions': len({r['session'] for r in rows}),
               'labelSources': dict(Counter(r.get('labelSource') for r in rows)),
               'units': sum(len(r['units']) for r in rows),
               'selected': sum(len(r['selected']) for r in rows),
               'problems': bad[:20], 'problemCount': len(bad)}
    (HERE / 'check.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
