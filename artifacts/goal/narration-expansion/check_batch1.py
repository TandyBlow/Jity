# -*- coding: utf-8 -*-
"""T18: run the N16 checker on the new narration references (batch 1)."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SA = ROOT / 'artifacts/goal/narration-standalone'
sys.path.insert(0, str(SA))

import check_natural as cn


def main():
    rows = {}
    for name in ('pairs.jsonl', 'inputs.jsonl'):
        for line in open(SA / name, encoding='utf8'):
            if line.strip():
                row = json.loads(line)
                rows[row['id']] = row
    refs = json.load(open(HERE / 'batch1.json', encoding='utf8'))
    bad = 0
    for ref in refs:
        result = cn.check_ref(ref, rows)
        print(json.dumps({'id': ref['id'], 'clauses': result['clauses'],
                          'omitted': len(result['omitted']), 'problems': result['problems']},
                         ensure_ascii=False))
        bad += len(result['problems'])
    print('total problems', bad)


if __name__ == '__main__':
    main()
