# -*- coding: utf-8 -*-
"""T27: subtask contract rows. Real rows from T15 labelled by the structural
rules (parent exists, owner matches the parent owner, goal not empty/short, not
a copy of the parent goal, no prompt echo); mutations add single-rule
violations. The validator in check.py re-derives every label."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CORPUS = ROOT / 'artifacts/goal/subtask-corpus/subtask-corpus.jsonl'
EVIDENCE = ROOT / 'artifacts/goal/micro-workflow'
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


def violation_of(row):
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


def parent_owner_of(row, cache):
    if row['source'] not in cache:
        cache[row['source']] = json.load(open(EVIDENCE / row['source'], encoding='utf8'))
    data = cache[row['source']]
    turn = next((t for t in data.get('turns') or [] if t.get('id') == row['turnId']), None)
    state = (((turn or {}).get('snapshotAfterTurn') or {}).get('transport') or {}).get('state') or {}
    for character in (state.get('characters') or {}).values():
        task = (character.get('tasks') or {}).get(row['parentTaskId'])
        if task:
            return task.get('ownerId')
    return None


def main():
    rows = [json.loads(line) for line in open(CORPUS, encoding='utf8') if line.strip()]
    cache, out = {}, []
    for row in rows:
        base = {'source': row['source'], 'turnId': row['turnId'], 'pointId': row['pointId'],
                'ownerId': row['ownerId'], 'parentTaskId': row['parentTaskId'],
                'parentOwner': parent_owner_of(row, cache), 'parentGoal': row['parentGoal'],
                'goal': row['goal']}
        found = violation_of(base)
        rid = '%s-%s-real' % (row['pointId'], row['ownerId'])
        out.append({**base, 'id': rid, 'label': 'invalid' if found else 'valid', 'violation': found})
        if found:
            continue
        other = 'nono' if base['ownerId'] != 'nono' else 'lu'
        out.append({**base, 'ownerId': other, 'id': rid.replace('-real', '-owner_mismatch'),
                    'label': 'invalid', 'violation': 'owner_mismatch'})
        out.append({**base, 'parentTaskId': 'task_missing_000', 'parentOwner': None,
                    'id': rid.replace('-real', '-missing_parent'),
                    'label': 'invalid', 'violation': 'missing_parent'})
        if len(base['parentGoal']) >= 8:
            out.append({**base, 'goal': base['parentGoal'],
                        'id': rid.replace('-real', '-copy_parent'),
                        'label': 'invalid', 'violation': 'copy_parent'})
        out.append({**base, 'goal': '一句子任务目标，12字以内',
                    'id': rid.replace('-real', '-prompt_echo'),
                    'label': 'invalid', 'violation': 'prompt_echo'})
        out.append({**base, 'goal': '',
                    'id': rid.replace('-real', '-empty_goal'),
                    'label': 'invalid', 'violation': 'empty_goal'})
        out.append({**base, 'goal': '看看',
                    'id': rid.replace('-real', '-short_goal'),
                    'label': 'invalid', 'violation': 'short_goal'})
    (HERE / 'rows.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in out),
                                     encoding='utf8')
    summary = {'rows': len(out),
               'valid': sum(1 for r in out if r['label'] == 'valid'),
               'realInvalid': sum(1 for r in out if r['label'] == 'invalid' and r['id'].endswith('-real')),
               'mutations': sum(1 for r in out if not r['id'].endswith('-real')),
               'violations': {v: sum(1 for r in out if r['violation'] == v)
                              for v in ('missing_parent', 'owner_mismatch', 'empty_goal', 'short_goal',
                                        'prompt_echo', 'copy_parent')}}
    (HERE / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
