# -*- coding: utf-8 -*-
"""T13: extract task-achievement supports with cross-turn evidence from the
semantic evidence files. CPU-only."""
import glob
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVIDENCE = sorted(glob.glob(str(ROOT / 'artifacts/goal/micro-workflow/evidence-*.json')))
WORLD = ROOT / 'data/worlds/dragon-raja-free-day.world.json'


def goal_map():
    world = json.load(open(WORLD, encoding='utf8'))
    goals = {}
    for character in world['initial']['characters'].values():
        for task in (character.get('tasks') or {}).values():
            goals[task['id']] = task['goal']
    return goals


def walk_scopes(node, out, seen):
    if isinstance(node, dict):
        if isinstance(node.get('proposer'), dict) and 'verifier' in node:
            if id(node) not in seen:
                seen.add(id(node))
                out.append(node)
        for value in node.values():
            walk_scopes(value, out, seen)
    elif isinstance(node, list):
        for value in node:
            walk_scopes(value, out, seen)


TEST_MARK = re.compile(r'sc0[1-8]|independent-scenarios|decide-scenarios')


def main():
    goals = goal_map()
    rows, files = [], 0
    for path in EVIDENCE:
        try:
            data = json.load(open(path, encoding='utf8'))
        except Exception:
            continue
        turns = data.get('turns') or []
        if not isinstance(turns, list):
            continue
        files += 1
        for turn in turns:
            scopes, seen = [], set()
            walk_scopes(turn, scopes, seen)
            for scope in scopes:
                verifier = {(v.get('characterId'), v.get('taskId')): v.get('satisfied')
                            for v in (scope.get('verifier') or []) if isinstance(v, dict)}
                achieved = {(a.get('characterId'), task)
                            for a in (scope.get('achievedByCharacter') or [])
                            for task in (a.get('taskIds') or [])}
                for support in (scope['proposer'].get('supports') or []):
                    if not isinstance(support, dict) or not support.get('taskId'):
                        continue
                    key = (support.get('characterId'), support.get('taskId'))
                    rows.append({
                        'source': Path(path).name, 'turnId': turn.get('id'),
                        'characterId': support.get('characterId'), 'taskId': support.get('taskId'),
                        'goal': goals.get(support.get('taskId')),
                        'basis': support.get('basis'), 'basisText': support.get('basisText'),
                        'conditions': support.get('conditions') or [],
                        'verified': verifier.get(key), 'achieved': key in achieved,
                        'split': 'test-scenario' if TEST_MARK.search(
                            Path(path).name + ' ' + str(turn.get('id'))) else 'train-run',
                    })
    unique = {}
    for row in rows:
        key = (row['taskId'], row['basisText'],
               tuple((c.get('label'), c.get('state')) for c in row['conditions']),
               row.get('verified'), row.get('achieved'))
        if key in unique:
            unique[key]['count'] += 1
            if row['split'] == 'test-scenario':
                unique[key]['split'] = 'test-scenario'
        else:
            unique[key] = {**row, 'count': 1}
    values = list(unique.values())
    condition_kinds = Counter((c.get('label') or '').split('：')[0].split(':')[0]
                              for r in values for c in r['conditions'])
    summary = {
        'evidenceFiles': files, 'supportRows': len(rows), 'uniqueSupports': len(values),
        'duplicateRatio': round(1 - len(values) / max(1, len(rows)), 4),
        'basis': dict(Counter(r['basis'] for r in values)),
        'crossTurnRows': sum(r['count'] for r in values if r['basis'] == 'cross_turn'),
        'crossTurnUnique': sum(1 for r in values if r['basis'] == 'cross_turn'),
        'tasks': len({r['taskId'] for r in values}),
        'characters': len({r['characterId'] for r in values}),
        'conditionKinds': dict(condition_kinds),
        'verified': dict(Counter(str(r.get('verified')) for r in values)),
        'split': dict(Counter(r['split'] for r in values)),
        'achievedUnique': sum(1 for r in values if r.get('achieved')),
        'goalMissingUnique': sum(1 for r in values if not r['goal']),
        'topRepeated': [{'taskId': r['taskId'], 'basis': r['basis'], 'text': r['basisText'], 'count': r['count']}
                        for r in sorted(values, key=lambda x: -x['count'])[:10]],
    }
    (HERE / 'task-cross-turn.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n'
                                                       for r in values), encoding='utf8')
    (HERE / 'task-cross-turn-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1),
                                                       encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
