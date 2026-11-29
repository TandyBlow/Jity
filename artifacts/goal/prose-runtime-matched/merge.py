# -*- coding: utf-8 -*-
"""Copy authored pairs into rows.jsonl and stamp the source."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOCAL = ROOT / '.local' / 'prose-runtime-matched'


def main():
    base = {json.loads(l)['pairId']: json.loads(l)
            for l in open(LOCAL / 'input.jsonl', encoding='utf8') if l.strip()}
    rows = [json.loads(l) for l in open(LOCAL / 'pairs-out.jsonl', encoding='utf8') if l.strip()]
    seen = set()
    for r in rows:
        b = base[r['pairId']]
        if r['pairId'] in seen:
            raise SystemExit(f'duplicate {r["pairId"]}')
        seen.add(r['pairId'])
        if r['accept'] != b['prose'] or r['turn'] != b['turn'] or r['action'] != b['action'] \
                or r['facts'] != b['facts'] or r['style'] != b['style']:
            raise SystemExit(f'{r["pairId"]}: base mismatch')
        r['source'] = 'runtime-base+assistant-defect'
    missing = set(base) - seen
    if missing:
        raise SystemExit(f'missing {sorted(missing)}')
    rows.sort(key=lambda r: r['pairId'])
    (HERE / 'rows.jsonl').write_text(
        ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf8')
    print(len(rows))


if __name__ == '__main__':
    main()
