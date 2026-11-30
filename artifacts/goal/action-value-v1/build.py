#!/usr/bin/env python3
"""Build v1 action-value dataset: one row per space-arm action, exact outcome.

Pairing rule comes from the console trace: each space action is followed by its
own results call, whose facts print before the `results group_N` line. A row is
labeled only when exactly one fact for that actor falls in its group.

Labels keep the four settlement outcomes separate. The raw five-way token is
kept too, because `unaffected` is folded into `failed` only for modeling.
"""
import argparse
import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

ACT = re.compile(
    r'\[world-local space\] (\S+) task=(\S+) verb=(\S+)'
    r'(?: object=(\S+))?(?: target=(\S+))?(?: location=(\S+))? reasons=(\S+)')
OUT = re.compile(r'\[world-local space-outcome\] (\S+) (\S+)')
RES = re.compile(r'\[world-local task\] results (\S+)')
TURN_END = re.compile(r'\[world-local submit-finally\] \{"turn":(\d+)\}')
RUN = re.compile(r'smoke-space(\d+)-extra6')

FLAGS = ['task', 'goal_names_entity', 'urgent_goal', 'benefit', 'personality',
         'scene_danger', 'critical_task', 'follow_up_after_move', 'wander_after_move',
         'recent_signature', 'recent_failed', 'new_verb', 'delegated',
         'delegated_own_urgent', 'stage_done']
STAGES = ['approach', 'confirm', 'coordinate', 'delegate', 'hold', 'support']
LABEL = {'completed': 'achieved', 'partial': 'partial', 'blocked': 'blocked',
         'failed': 'failed', 'unaffected': 'failed'}


def rolls_by_group(data):
    """groupId -> roll list, from the cumulative transport snapshots."""
    out = defaultdict(dict)
    for turn in data.get('turns') or []:
        records = ((turn.get('snapshotAfterTurn') or {}).get('transport') or {}).get('idempotency') or {}
        for record in records.values():
            payload = (record.get('response') or {}).get('data') or {}
            for roll in payload.get('rolls') or []:
                group = roll.get('groupId')
                if group:
                    out[group][roll.get('rollId')] = {
                        'result': roll.get('result'),
                        'eligible': roll.get('eligible'),
                        'admitted': roll.get('admitted'),
                        'sourceId': roll.get('sourceId'),
                    }
    return out


def parse_run(path):
    data = json.load(open(path, encoding='utf-8'))
    lines = (data.get('environment') or {}).get('ggmlConsole') or []
    rolls = rolls_by_group(data)
    rows = []
    turn = 0
    current = None
    outcomes = []

    def close(group):
        if current is None:
            return
        rows.append({**current, 'group': group, 'outcomes': outcomes, 'outcome': None})
        # caller resets current/outcomes

    for line in lines:
        match = TURN_END.search(line)
        if match:
            turn = int(match.group(1))
            continue
        match = ACT.search(line)
        if match:
            if current is not None:
                close(None)
            reasons = [] if match.group(7) == 'base' else match.group(7).split('+')
            stage = next((r[len('stage_'):] for r in reasons if r.startswith('stage_')), None)
            flags = {name: name in reasons for name in FLAGS}
            current = {
                'actor': match.group(1), 'task': None if match.group(2) == '-' else match.group(2),
                'verb': match.group(3), 'object': match.group(4), 'target': match.group(5),
                'location': match.group(6), 'planStages': stage, 'flags': flags,
                'reasons': reasons, 'turn': turn,
            }
            outcomes = []
            continue
        match = OUT.search(line)
        if match and current is not None and match.group(1) == current['actor']:
            outcomes.append(match.group(2))
            continue
        match = RES.search(line)
        if match and current is not None:
            close(match.group(1))
            current, outcomes = None, []
    if current is not None:
        close(None)

    name = os.path.basename(path)
    run = int(RUN.search(name).group(1)) if RUN.search(name) else None
    for index, row in enumerate(rows):
        raw = row['outcomes'][0] if len(row['outcomes']) == 1 else None
        own = next((roll for roll in rolls.get(row['group'] or '', {}).values()
                    if roll.get('sourceId') == row['actor']), None)
        rows[index] = {
            'file': name, 'run': run, 'turn': row['turn'], 'index': index,
            'actor': row['actor'], 'group': row['group'], 'verb': row['verb'],
            'task': row['task'], 'object': row['object'], 'target': row['target'],
            'location': row['location'], 'planStage': row['planStages'],
            'flags': row['flags'], 'reasons': row['reasons'],
            'outcome_raw': raw, 'label': LABEL.get(raw) if raw else None,
            'exactly_one_fact': len(row['outcomes']) == 1, 'n_facts': len(row['outcomes']),
            'roll': ({'result': own['result'], 'eligible': own['eligible'],
                      'admitted': own['admitted']} if own else None),
        }
    return rows


def audit(rows):
    labeled = [r for r in rows if r['label']]
    by = lambda key: Counter(key(r) for r in labeled)
    counts = by(lambda r: r['label'])
    report = {
        'files': len({r['file'] for r in rows}),
        'actions': len(rows),
        'labeled': len(labeled),
        'unlabeled_empty_group': sum(1 for r in rows if not r['label']),
        'labels': dict(counts),
        'outcome_raw': dict(by(lambda r: r['outcome_raw'])),
        'verbs': dict(by(lambda r: r['verb'])),
        'stages': dict(by(lambda r: r['planStage'] or 'none')),
        'task_attached': sum(1 for r in labeled if r['task']),
        'flags_true': {name: sum(1 for r in labeled if r['flags'][name]) for name in FLAGS},
        'dead_flags': [name for name in FLAGS if not any(r['flags'][name] for r in rows)],
        'roll_present': sum(1 for r in labeled if r['roll']),
        'roll_admitted': sum(1 for r in labeled if r['roll'] and r['roll']['admitted']),
        'label_by_verb': {verb: dict(Counter(r['label'] for r in labeled if r['verb'] == verb))
                          for verb in sorted({r['verb'] for r in labeled})},
        'label_by_stage': {stage: dict(Counter(r['label'] for r in labeled
                                              if (r['planStage'] or 'none') == stage))
                           for stage in sorted({r['planStage'] or 'none' for r in labeled})},
    }
    keys = defaultdict(list)
    for row in labeled:
        key = (row['verb'], row['task'], row['planStage'], row['object'] is not None,
               row['target'] is not None, row['location'] is not None,
               tuple(sorted(name for name in FLAGS if row['flags'][name])))
        keys[key].append(row['label'])
    report['duplicate_feature_groups'] = sum(1 for value in keys.values() if len(value) > 1)
    report['duplicate_inconsistent_groups'] = sum(1 for value in keys.values()
                                                  if len(set(value)) > 1)
    report['duplicate_inconsistent_rows'] = sum(len(value) for value in keys.values()
                                                if len(set(value)) > 1)
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--evidence', default='results/product/evidence')
    parser.add_argument('--out', default='artifacts/goal/action-value-v1')
    args = parser.parse_args()
    paths = sorted(Path(args.evidence).glob('smoke-space*-extra6-*.json'))
    rows = []
    for path in paths:
        run_rows = parse_run(str(path))
        if run_rows:
            rows.extend(run_rows)
    rows.sort(key=lambda r: (r['run'] if r['run'] is not None else 999, r['index']))
    assert all(row['n_facts'] <= 1 for row in rows), 'group-scoped pairing must be one fact per actor'
    assert sum(1 for row in rows if row['label']) + sum(1 for row in rows if not row['label']) == len(rows)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / 'action-value-v1.jsonl', 'w', encoding='utf-8', newline='\n') as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + '\n')
    report = audit(rows)
    with open(out / 'audit.json', 'w', encoding='utf-8') as handle:
        json.dump(report, handle, ensure_ascii=False, indent=1)
    print(json.dumps({key: report[key] for key in (
        'files', 'actions', 'labeled', 'unlabeled_empty_group', 'labels', 'outcome_raw',
        'task_attached', 'dead_flags', 'roll_present', 'roll_admitted',
        'duplicate_inconsistent_groups', 'duplicate_inconsistent_rows')}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
