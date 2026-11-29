# -*- coding: utf-8 -*-
"""T19: N16 checks for the synthetic harbor training set.
The checker's name list is extended locally; the shared checker is not edited."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SA = ROOT / 'artifacts/goal/narration-standalone'
sys.path.insert(0, str(SA))

import check_natural as cn

EXTRA = ['周砚', '林鸥', '老鲁', '阿澈']


def main():
    cn.NAMES = cn.NAMES + EXTRA
    rows = {r['id']: r for r in (json.loads(line) for line in open(HERE / 'points.jsonl', encoding='utf8')
                                 if line.strip())}
    refs = json.load(open(HERE / 'references.json', encoding='utf8'))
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
