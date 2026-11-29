# -*- coding: utf-8 -*-
"""Merge the three new-scene shards and assert basic structure."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOCAL = HERE.parents[2] / '.local' / 'new-scene-narration'


def main():
    rows, seen = [], set()
    for world in ('sea', 'station', 'market'):
        part = [json.loads(l) for l in open(LOCAL / f'{world}.jsonl', encoding='utf8') if l.strip()]
        if len(part) != 15:
            raise SystemExit(f'{world}:{len(part)}')
        for r in part:
            if r['id'] in seen:
                raise SystemExit(f'duplicate {r["id"]}')
            seen.add(r['id'])
            if not 85 <= len(r['tgt']) <= 100:
                raise SystemExit(f'{r["id"]}:len-{len(r["tgt"])}')
            if '这一回合的结算结果：' not in r['src'] or '。时间到了' not in r['src']:
                raise SystemExit(f'{r["id"]}:src-shape')
            r['role'] = 'train-only'
            rows.append(r)
    rows.sort(key=lambda r: r['id'])
    (HERE / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows),
                                     encoding='utf8')
    print(len(rows))


if __name__ == '__main__':
    main()
