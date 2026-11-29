# -*- coding: utf-8 -*-
"""Copy the source split (train-run/test-scenario) into the runtime sanity rows."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ROWS = Path(__file__).resolve().parent / 'rows.jsonl'
SRC = ROOT / 'artifacts' / 'goal' / 'sanity-recalc' / 'events.jsonl'


def main():
    src = {r['id']: r for r in (json.loads(l) for l in open(SRC, encoding='utf8') if l.strip())}
    rows = [json.loads(l) for l in open(ROWS, encoding='utf8') if l.strip()]
    for r in rows:
        r['split'] = src[r['id']]['split']
    ROWS.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf8')
    print(len(rows), {r['split'] for r in rows})


if __name__ == '__main__':
    main()
