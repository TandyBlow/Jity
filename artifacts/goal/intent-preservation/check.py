# -*- coding: utf-8 -*-
"""T35: validator for intent-preservation rows; a decision is preserved iff it
contains both the stated verb and object."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def validate(row):
    decision = row['decision']
    return 'preserved' if row['verb'] in decision and row['object'] in decision else 'replaced'


def main():
    rows = [json.loads(line) for line in open(HERE / 'rows.jsonl', encoding='utf8') if line.strip()]
    problems = [f"mismatch:{r['id']}" for r in rows if validate(r) != r['label']]
    print(json.dumps({'rows': len(rows), 'problems': problems[:10], 'totalProblems': len(problems)},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
