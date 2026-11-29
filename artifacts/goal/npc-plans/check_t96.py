# -*- coding: utf-8 -*-
"""Structural checks for the T96 NPC continuous-plan batch."""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / 'rows.jsonl'


def main():
    rows = [json.loads(l) for l in open(ROWS, encoding='utf8') if l.strip()]
    problems = []
    worlds = Counter()
    for r in rows:
        for k in ('id', 'world', 'npc', 'state', 'recent', 'goal', 'plan',
                  'collaboration', 'knowledgeLimits', 'failureFeedback', 'split'):
            if k not in r:
                problems.append((r.get('id'), 'missing ' + k))
        if not (2 <= len(r.get('plan', [])) <= 4):
            problems.append((r['id'], 'plan size ' + str(len(r.get('plan', [])))))
        for s in r.get('plan', []):
            if not s.get('step') or 'condition' not in s:
                problems.append((r['id'], 'plan step fields'))
        if len(r.get('recent', [])) != 3:
            problems.append((r['id'], 'recent size'))
        if not (0 <= len(r.get('collaboration', [])) <= 2):
            problems.append((r['id'], 'collab size'))
        if not (1 <= len(r.get('knowledgeLimits', [])) <= 3):
            problems.append((r['id'], 'knowledge size'))
        if not r.get('failureFeedback'):
            problems.append((r['id'], 'empty failureFeedback'))
        if r.get('split') not in ('train', 'dev'):
            problems.append((r['id'], 'split ' + str(r.get('split'))))
        worlds[r.get('world')] += 1
    texts = [r.get('state', '') + r.get('goal', '') for r in rows]
    print(json.dumps({'rows': len(rows), 'worlds': dict(worlds),
                      'planSteps': sum(len(r.get('plan', [])) for r in rows),
                      'collab': sum(len(r.get('collaboration', [])) for r in rows),
                      'knowledge': sum(len(r.get('knowledgeLimits', [])) for r in rows),
                      'duplicateStates': len(texts) - len(set(texts)),
                      'problems': len(problems)}, ensure_ascii=False))
    for p in problems[:20]:
        print(p)
    if problems:
        sys.exit(1)


if __name__ == '__main__':
    main()
