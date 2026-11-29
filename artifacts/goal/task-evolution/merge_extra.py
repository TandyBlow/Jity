# -*- coding: utf-8 -*-
"""Append the 8 new sessions to task-evolution rows.jsonl (64 -> 128)."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    base = [json.loads(l) for l in open(HERE / 'rows.jsonl', encoding='utf8') if l.strip()]
    extra = [json.loads(l) for l in open(HERE / 'rows-extra.jsonl', encoding='utf8') if l.strip()]
    ids = {r['id'] for r in base}
    if ids & {r['id'] for r in extra}:
        raise SystemExit('duplicate ids')
    if {r['session'] for r in base} & {r['session'] for r in extra}:
        raise SystemExit('duplicate sessions')
    rows = base + extra
    rows.sort(key=lambda r: (r['session'], r['turn']))
    (HERE / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows),
                                     encoding='utf8')
    print(len(rows))


if __name__ == '__main__':
    main()
