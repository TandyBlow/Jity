# -*- coding: utf-8 -*-
"""Build v6: v3 prompts with an explicit unresolved-item constraint when the turn failed."""
import json
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / 'narration-data'
LINE = '注意：本回合的尝试没有成功，相关方向或结果仍是未知；正文不得写出结论。\n正文：\n'


def main():
    rows = [json.loads(line) for line in open(BASE / 'sft-all-v3.jsonl', encoding='utf8') if line.strip()]
    changed = 0
    for row in rows:
        if '（没有成功）' in row['prompt']:
            row['prompt'] = row['prompt'].replace('正文：\n', LINE)
            changed += 1
    out = BASE / 'sft-all-v6.jsonl'
    out.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n', encoding='utf8')
    counts = Counter((r['source'], r['split']) for r in rows)
    print(json.dumps({'rows': len(rows), 'constrained': changed,
                      'counts': {f'{k[0]}/{k[1]}': v for k, v in counts.items()}}, ensure_ascii=False))


if __name__ == '__main__':
    main()
