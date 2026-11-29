# -*- coding: utf-8 -*-
"""T25: validator for sanity-update rows. Mirrors the product's readSanityValues:
the value set must equal the personality owners, be integers 0..100, and have
no duplicates. Confirms every program label in rows.jsonl."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def validate(row):
    owners = set(row['owners'])
    personality = set(row['personality'])
    if owners != personality:
        return 'no_personality' if not personality else 'owner_mismatch'
    seen = set()
    values = {}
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
    return None


def main():
    rows = [json.loads(line) for line in open(HERE / 'rows.jsonl', encoding='utf8') if line.strip()]
    problems = []
    for row in rows:
        found = validate(row)
        if row['label'] == 'valid' and found is not None:
            problems.append(f"valid_rejected:{row['id']}:{found}")
        if row['label'] == 'invalid' and found != row['violation']:
            problems.append(f"label_mismatch:{row['id']}:{found}!={row['violation']}")
    print(json.dumps({'rows': len(rows), 'problems': problems[:10], 'totalProblems': len(problems)},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
