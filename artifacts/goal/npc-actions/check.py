# -*- coding: utf-8 -*-
"""T40: invariants for the extracted NPC action records."""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CATEGORIES = {'other', 'wait', 'guard', 'observe', 'communicate', 'move', 'use', 'assist', 'hide', None}
SOURCES = {'program', 'micro', 'model'}


def main():
    rows = [json.loads(line) for line in open(HERE / 'npc-actions.jsonl', encoding='utf8') if line.strip()]
    problems = []
    for r in rows:
        if not (r.get('text') or '').strip():
            problems.append(f"empty:{r.get('id')}")
        if not r.get('actorId'):
            problems.append(f"actor:{r.get('id')}")
        if r.get('category') not in CATEGORIES:
            problems.append(f"category:{r.get('id')}:{r.get('category')}")
        if r.get('actionSource') not in SOURCES:
            problems.append(f"source:{r.get('id')}")
        if not isinstance(r.get('targetIds'), list) or not isinstance(r.get('itemIds'), list):
            problems.append(f"lists:{r.get('id')}")
    print(json.dumps({'rows': len(rows), 'problems': problems[:10], 'totalProblems': len(problems),
                      'sources': dict(Counter(r['actionSource'] for r in rows))}, ensure_ascii=False))


if __name__ == '__main__':
    main()
