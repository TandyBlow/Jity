# -*- coding: utf-8 -*-
"""Merge the two scale shards into rows.jsonl."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOCAL = ROOT / '.local' / 'npc-value-scale'


def main():
    inputs = {json.loads(l)['id']: json.loads(l)
              for l in open(LOCAL / 'input.jsonl', encoding='utf8') if l.strip()}
    rows, seen = [], set()
    for name in ('part1.jsonl', 'part2.jsonl'):
        for line in open(LOCAL / name, encoding='utf8'):
            if not line.strip():
                continue
            r = json.loads(line)
            if r['id'] in seen:
                raise SystemExit(f'duplicate {r["id"]}')
            seen.add(r['id'])
            src = inputs[r['id']]
            for k in ('actorId', 'actorName', 'goal', 'context', 'realAction', 'sourceFile'):
                if r[k] != src[k]:
                    raise SystemExit(f'{r["id"]}:{k} changed')
            r['source'] = 'real-action+assistant'
            rows.append(r)
    missing = set(inputs) - seen
    if missing:
        raise SystemExit(f'missing {sorted(missing)}')
    rows.sort(key=lambda r: r['id'])
    (HERE / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows),
                                     encoding='utf8')
    print(len(rows))


if __name__ == '__main__':
    main()
