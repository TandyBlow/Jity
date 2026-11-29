# -*- coding: utf-8 -*-
"""Merge the three authored shards into rows.jsonl; ids must match the input."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOCAL = ROOT / '.local' / 'narration-runtime-ctx'


def main():
    inputs = {json.loads(l)['id']: json.loads(l)
              for l in open(LOCAL / 'input.jsonl', encoding='utf8') if l.strip()}
    rows, seen = [], set()
    for name in ('shard1-out.jsonl', 'shard2-out.jsonl', 'shard3-out.jsonl'):
        for line in open(LOCAL / name, encoding='utf8'):
            if not line.strip():
                continue
            r = json.loads(line)
            if r['id'] in seen:
                raise SystemExit(f'duplicate {r["id"]}')
            seen.add(r['id'])
            src = inputs[r['id']]
            for k in ('session', 'turn', 'prev', 'action', 'facts'):
                if r[k] != src[k]:
                    raise SystemExit(f'{r["id"]}:{k} changed')
            rows.append(r)
    missing = set(inputs) - seen
    if missing:
        raise SystemExit(f'missing {sorted(missing)}')
    rows.sort(key=lambda r: r['id'])
    (HERE / 'rows.jsonl').write_text(
        ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows), encoding='utf8')
    print(len(rows), sorted({r['session'] for r in rows}))


if __name__ == '__main__':
    main()
