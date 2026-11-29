# -*- coding: utf-8 -*-
"""T30: validator for the S35 sanity contract. Sanity may be recalculated
without a personality change; only structural rules remain."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def validate(row):
    owners = set(row['owners'])
    seen, values = set(), {}
    for item in row['sanities']:
        cid = item.get('characterId')
        if cid in seen:
            return 'duplicate_owner'
        seen.add(cid)
        if cid not in owners:
            return 'extra_owner'
        value = item.get('value')
        if not isinstance(value, int) or isinstance(value, bool):
            return 'non_integer'
        if not 0 <= value <= 100:
            return 'out_of_range'
        values[cid] = value
    for owner in owners:
        if owner not in values:
            return 'missing_owner'
    return 'valid'


def main():
    rows = [json.loads(line) for line in open(HERE / 'rows.jsonl', encoding='utf8') if line.strip()]
    problems = []
    for row in rows:
        found = validate(row)
        if found != row['kind']:
            problems.append(f"mismatch:{row['id']}:{found}!={row['kind']}")
    print(json.dumps({'rows': len(rows), 'problems': problems[:10], 'totalProblems': len(problems)},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
