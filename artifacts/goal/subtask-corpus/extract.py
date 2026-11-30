# -*- coding: utf-8 -*-
"""T15: extract added subtasks from the evidence points, audit goal shape, and
mark frozen-scenario rows. CPU-only."""
import glob
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVIDENCE = sorted(glob.glob(str(ROOT / 'artifacts/goal/micro-workflow/evidence-*.json')))
WORLD = ROOT / 'data/worlds/dragon-raja-free-day.world.json'
TEST_MARK = re.compile(r'sc0[1-8]|independent-scenarios|decide-scenarios')
VERDICT = {
    '拍到有辨识度的争旗场面': 'goal',
    '在芬格尔身上换上相机备用电池，拍到有辨识度的争旗场面': 'mixed',
    '确认西回廊的路线图上是否仍能通行': 'goal',
    '确定西回廊的路线是否能通行': 'goal',
    '确认地图信息并达成目的': 'meta',
    '腾出中间的过道': 'goal',
    '拍摄有辨识度的争旗场面': 'goal',
    '确认地下检修通道的入口': 'goal',
}
NAMES = None


def goal_map():
    world = json.load(open(WORLD, encoding='utf8'))
    goals = {}
    for character in world['initial']['characters'].values():
        for task in (character.get('tasks') or {}).values():
            goals[task['id']] = task['goal']
    return goals, [c['name'] for c in world['initial']['characters'].values()]


def main():
    goals, names = goal_map()
    rows = []
    for path in EVIDENCE:
        try:
            data = json.load(open(path, encoding='utf8'))
        except Exception:
            continue
        for turn in data.get('turns') or []:
            turn_goals = dict(goals)
            characters = (((turn.get('snapshotAfterTurn') or {}).get('transport') or {}).get('state') or {})
            for character in (characters.get('characters') or {}).values():
                for task in ((character or {}).get('tasks') or {}).values():
                    if task.get('goal'):
                        turn_goals[task['id']] = task['goal']
            points = (((turn.get('snapshotAfterTurn') or {}).get('transport') or {}).get('points') or {})
            for point_id, point in points.items():
                for owner, delta in ((point or {}).get('entityDeltas') or {}).items():
                    for task in (delta or {}).get('subtasksAdded') or []:
                        if not isinstance(task, dict) or not task.get('goal'):
                            continue
                        goal = task['goal']
                        rows.append({
                            'source': Path(path).name, 'turnId': turn.get('id'), 'pointId': point_id,
                            'ownerId': task.get('ownerId') or owner, 'parentTaskId': task.get('parentTaskId'),
                            'parentGoal': turn_goals.get(task.get('parentTaskId')),
                            'goal': goal, 'status': task.get('status'),
                            'actionLike': bool(re.search(r'。$', goal)) or goal.startswith(tuple(names)),
                            'causative': goal.startswith('让'),
                            'short': len(goal) < 6,
                            'split': 'test-scenario' if TEST_MARK.search(Path(path).name + ' ' + str(turn.get('id')))
                            else 'train-run',
                        })
    unique = {}
    for row in rows:
        key = (row['ownerId'], row['parentTaskId'], row['goal'])
        if key in unique:
            unique[key]['count'] += 1
            if row['split'] == 'test-scenario':
                unique[key]['split'] = 'test-scenario'
        else:
            unique[key] = {**row, 'count': 1}
    values = list(unique.values())
    summary = {
        'rows': len(rows), 'unique': len(values),
        'duplicateRatio': round(1 - len(values) / max(1, len(rows)), 4),
        'owners': dict(Counter(r['ownerId'] for r in values)),
        'parentKnown': sum(1 for r in values if r['parentGoal']),
        'parentMissing': sum(1 for r in values if not r['parentGoal']),
        'actionLike': sum(1 for r in values if r['actionLike']),
        'causative': sum(1 for r in values if r['causative']),
        'actionOrCommand': sum(1 for r in values if r['actionLike'] or r['causative']),
        'cleanCandidates': sum(1 for r in values if not r['actionLike'] and not r['causative']),
        'short': sum(1 for r in values if r['short']),
        'split': dict(Counter(r['split'] for r in values)),
        'actionLikeExamples': [r['goal'] for r in values if r['actionLike'] or r['causative']][:10],
        'topRepeated': [{'goal': r['goal'], 'count': r['count'], 'owner': r['ownerId']}
                        for r in sorted(values, key=lambda x: -x['count'])[:8]],
    }
    (HERE / 'subtask-corpus.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n'
                                                      for r in values), encoding='utf8')
    candidates = [{**r, 'verdict': VERDICT.get(r['goal'], 'unreviewed')}
                  for r in values if not r['actionLike'] and not r['causative']]
    (HERE / 'subtask-candidates.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n'
                                                          for r in candidates), encoding='utf8')
    (HERE / 'subtask-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1),
                                               encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
