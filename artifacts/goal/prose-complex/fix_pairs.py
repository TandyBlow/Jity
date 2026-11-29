# -*- coding: utf-8 -*-
"""T50: add a pair id and stop splitting accept/reject of the same facts across
train/test. Pairs are consecutive ids (cx-001/cx-002, ...)."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / 'rows.jsonl'


def main():
    rows = [json.loads(l) for l in open(ROWS, encoding='utf8') if l.strip()]
    for r in rows:
        n = int(r['id'].split('-')[1])
        r['pairId'] = 'cxp-%03d' % ((n + 1) // 2)
    ROWS.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf8')
    print(len(rows), len({r['pairId'] for r in rows}))


if __name__ == '__main__':
    main()
