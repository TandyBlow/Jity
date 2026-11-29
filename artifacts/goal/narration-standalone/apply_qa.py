# -*- coding: utf-8 -*-
"""Filter accepted-runtime.jsonl by QA re-verification verdicts.

Usage: python apply_qa.py <journal.jsonl> [...]
Records without a QA verdict are kept (not yet re-checked).
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'narration-data'


def main(paths):
    verdicts = {}
    for path in paths:
        for line in open(path, encoding='utf8'):
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get('type') != 'result':
                continue
            result = event.get('result') or {}
            for verdict in result.get('verdicts') or []:
                if 'rid' in verdict:
                    verdicts[verdict['rid']] = verdict['verdict']
    target = DATA / 'accepted-runtime.jsonl'
    rows = [json.loads(line) for line in target.read_text(encoding='utf8').splitlines() if line.strip()]
    kept = [row for row in rows if verdicts.get(row['id'], 'accept') == 'accept']
    target.write_text('\n'.join(json.dumps(row, ensure_ascii=False) for row in kept) + '\n'
                      if kept else '', encoding='utf8')
    print(json.dumps({'before': len(rows), 'after': len(kept),
                      'rejected': len(rows) - len(kept), 'verdicts': len(verdicts)}, ensure_ascii=False))


if __name__ == '__main__':
    if len(sys.argv) < 2:
        raise SystemExit('usage: python apply_qa.py <journal.jsonl> [...]')
    main(sys.argv[1:])
