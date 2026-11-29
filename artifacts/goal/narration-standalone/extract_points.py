# -*- coding: utf-8 -*-
"""Extract per-point narration facts from acceptance evidence (pointPrompts).

The rules/instruct prompt embeds the projected fact sentences between '事实：'
and '正文：'. One row per unique (action, facts) pair.
"""
import glob
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / 'narration-data' / 'points.jsonl'


def facts_of(prompt):
    marker = '\n事实：\n'
    end = '\n正文：'
    start = prompt.find(marker)
    if start < 0:
        return ''
    start += len(marker)
    stop = prompt.find(end, start)
    return prompt[start:stop if stop >= 0 else None].strip()


def main(paths):
    files = paths or glob.glob(str(HERE.parent / 'narration-data' / 'capture-*.json'))
    seen = {}
    for path in files:
        try:
            data = json.load(open(path, encoding='utf8'))
        except Exception:
            continue
        for turn in data.get('turns') or []:
            action = turn.get('input') or ''
            prompts = turn.get('pointPrompts') or (turn.get('product') or {}).get('pointPrompts') or []
            for entry in prompts:
                facts = facts_of(entry.get('prompt') or '')
                if not facts:
                    continue
                if '玩家这回合让' not in facts:
                    continue
                key = (action, facts)
                if key in seen:
                    seen[key]['files'].append(Path(path).name)
                    continue
                seen[key] = {
                    'id': str(turn.get('id') or f'pt-{len(seen) + 1:03d}'),
                    'turn': turn.get('id'),
                    'point': entry.get('pointId'),
                    'action': action,
                    'facts': facts,
                    'text': entry.get('text') or '',
                    'files': [Path(path).name],
                }
    rows = list(seen.values())
    OUT.write_text('\n'.join(json.dumps(r, ensure_ascii=False) for r in rows) + '\n', encoding='utf8')
    print(json.dumps({'points': len(rows)}, ensure_ascii=False))


if __name__ == '__main__':
    main(sys.argv[1:])
