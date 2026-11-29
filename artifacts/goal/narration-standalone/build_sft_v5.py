# -*- coding: utf-8 -*-
"""Build v5: v3 minus flagged rows, plus the p3/p4 same-prompt paraphrases."""
import json
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / 'narration-data'
SRC = BASE / 'accepted-runtime.jsonl'
DROP = {'n4-t07-corridor-lin-restrained-v1', 'n2-t04-listen-guns-restrained-v2',
        'n2-t05-mag-check2-restrained-v2'}


def main():
    base = [json.loads(line) for line in open(BASE / 'sft-all-v3.jsonl', encoding='utf8') if line.strip()]
    base = [r for r in base if r['id'] not in DROP]
    src = {json.loads(line)['id']: json.loads(line)
           for line in open(SRC, encoding='utf8') if line.strip()}
    template = base[0]['prompt'].split('事实：')[0] + '事实：\n{facts}\n正文：\n'
    added = 0
    for name in ('para-v3a.jsonl', 'para-v3b.jsonl'):
        path = BASE / name
        if not path.exists():
            continue
        for line in open(path, encoding='utf8'):
            if not line.strip():
                continue
            row = json.loads(line)
            if row['facts'] != src[row['source_id']]['facts']:
                raise SystemExit(f'facts mismatch {row["id"]}')
            split = 'dev-n2' if row['source_id'].startswith('n2-') else 'train'
            base.append({'id': row['id'], 'source': 'para-p', 'split': split,
                         'prompt': template.format(facts=row['facts']), 'target': row['prose']})
            added += 1
    out = BASE / 'sft-all-v5.jsonl'
    out.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in base) + '\n', encoding='utf8')
    counts = Counter((r['source'], r['split']) for r in base)
    print(json.dumps({'added': added, 'rows': len(base),
                      'counts': {f'{k[0]}/{k[1]}': v for k, v in counts.items()}}, ensure_ascii=False))


if __name__ == '__main__':
    main()
