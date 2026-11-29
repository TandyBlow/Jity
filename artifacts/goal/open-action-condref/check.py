# -*- coding: utf-8 -*-
"""Structural checks for the T81 condition/reference open-action batch."""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / 'rows.jsonl'
ACTION_KEYS = ('actor', 'verb', 'target', 'item', 'location', 'conditions', 'negated',
               'hypothetical', 'reference', 'implicitGoal', 'intent', 'span')


def main():
    rows = [json.loads(l) for l in open(ROWS, encoding='utf8') if l.strip()]
    problems, flags, intents = [], Counter(), Counter()
    for r in rows:
        for k in ('id', 'text', 'actions', 'compound', 'split'):
            if k not in r:
                problems.append((r.get('id'), 'missing ' + k))
        for a in r.get('actions', []):
            missing = [k for k in ACTION_KEYS if k not in a]
            if missing:
                problems.append((r['id'], 'action missing ' + ','.join(missing)))
                continue
            if a['span'] not in r['text']:
                problems.append((r['id'], 'span not in text: ' + a['span'][:12]))
            if a['conditions']:
                flags['conditions'] += 1
            if a['reference'] != '空':
                flags['reference'] += 1
            if a['negated']:
                flags['negated'] += 1
            if a['hypothetical']:
                flags['hypothetical'] += 1
            intents[a['intent']] += 1
        if r.get('compound') != (len(r.get('actions', [])) > 1):
            problems.append((r['id'], 'compound mismatch'))
        if r.get('split') not in ('train', 'dev'):
            problems.append((r['id'], 'split ' + str(r.get('split'))))
    texts = [r['text'] for r in rows]
    print(json.dumps({'rows': len(rows), 'actions': sum(len(r['actions']) for r in rows),
                      'compound': sum(1 for r in rows if r['compound']),
                      'flags': dict(flags), 'intents': dict(intents),
                      'duplicateTexts': len(texts) - len(set(texts)),
                      'problems': len(problems)}, ensure_ascii=False))
    for p in problems[:20]:
        print(p)
    if problems:
        sys.exit(1)


if __name__ == '__main__':
    main()
