# -*- coding: utf-8 -*-
"""Build v9: v3 rows plus the 98 selective targets (about half the facts used)."""
import json
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / 'narration-data'


def main():
    rows = [json.loads(line) for line in open(BASE / 'sft-all-v3.jsonl', encoding='utf8') if line.strip()]
    template = rows[0]['prompt'].split('事实：')[0] + '事实：\n{facts}\n正文：\n'
    added = 0
    for name in ('select-v1.jsonl', 'select-v2.jsonl'):
        path = BASE / name
        if not path.exists():
            continue
        for line in open(path, encoding='utf8'):
            if not line.strip():
                continue
            row = json.loads(line)
            if row['id'] in {'n1-t07-help-lin-dialogue-sel', 'n1-t10-stairs-up-dialogue-sel',
                             'n2-t01-fingel-ask-dialogue-sel'}:
                continue
            rows.append({'id': row['id'], 'source': 'selective', 'split': 'train',
                         'prompt': template.format(facts=row['facts']), 'target': row['prose']})
            added += 1
    out = BASE / 'sft-all-v9.jsonl'
    out.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n', encoding='utf8')
    counts = Counter((r['source'], r['split']) for r in rows)
    print(json.dumps({'added': added, 'rows': len(rows),
                      'counts': {f'{k[0]}/{k[1]}': v for k, v in counts.items()}}, ensure_ascii=False))


if __name__ == '__main__':
    main()
