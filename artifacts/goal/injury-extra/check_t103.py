# -*- coding: utf-8 -*-
"""Structural checks for the T103 injury attribution/temporal batch."""
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROWS = HERE / 'rows.jsonl'
SLICES = {'role', 'temporal', 'negation', 'pretense'}
FIELDS = {'self_injured': {'yes', 'no', 'unknown'},
          'other_injured': {'yes', 'no', 'unknown'},
          'certainty': {'certain', 'likely', 'uncertain'},
          'temporal': {'current', 'past', 'healed'},
          'severity': {'none', 'mild', 'moderate', 'severe', 'unknown'}}


def main():
    rows = [json.loads(l) for l in open(ROWS, encoding='utf8') if l.strip()]
    problems = []
    for r in rows:
        if r.get('slice') not in SLICES:
            problems.append((r.get('id'), 'slice ' + str(r.get('slice'))))
        ev = r.get('evidence', '')
        if not ev or ev not in r.get('text', ''):
            problems.append((r['id'], 'evidence not substring'))
        for k, allowed in FIELDS.items():
            if str(r['labels'].get(k)) not in allowed:
                problems.append((r['id'], f'{k}={r["labels"].get(k)}'))
        for k in ('negated', 'hypothetical'):
            if not isinstance(r['labels'].get(k), bool):
                problems.append((r['id'], k + ' not bool'))
        if r.get('split') not in ('train', 'dev'):
            problems.append((r['id'], 'split ' + str(r.get('split'))))
    texts = [r['text'] for r in rows]
    print(json.dumps({'rows': len(rows), 'slices': dict(Counter(r['slice'] for r in rows)),
                      'splits': dict(Counter(r['split'] for r in rows)),
                      'duplicates': len(texts) - len(set(texts)),
                      'problems': len(problems)}, ensure_ascii=False))
    for p in problems[:20]:
        print(p)
    if problems:
        sys.exit(1)


if __name__ == '__main__':
    main()
