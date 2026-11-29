# -*- coding: utf-8 -*-
"""T27: validator for subtask contract rows; re-derives every label."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMPT_LIKE = re.compile(r'字以内|一句子任务|输出|不要')


def longest_shared(a, b):
    best = 0
    for i in range(len(a)):
        for j in range(i + best + 1, len(a) + 1):
            if a[i:j] in b:
                best = j - i
            else:
                break
    return best


def validate(row):
    if not row.get('parentOwner'):
        return 'missing_parent'
    if row['ownerId'] != row['parentOwner']:
        return 'owner_mismatch'
    goal = (row.get('goal') or '').strip()
    if not goal:
        return 'empty_goal'
    if len(goal) < 6:
        return 'short_goal'
    if PROMPT_LIKE.search(goal):
        return 'prompt_echo'
    if longest_shared(goal, row.get('parentGoal') or '') >= 8:
        return 'copy_parent'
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
