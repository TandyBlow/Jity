#!/usr/bin/env python3
"""Build a blind outcome-label sheet from action-value v1 rows.

The sheet carries actor, task goal, action text and the last committed scene
context only. Settlement labels, outcomes, ranker reasons/flags and rolls are
excluded. Stratified hash sample: 40 achieved, 40 partial, 40 failed+blocked.
"""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

STRATA = {'achieved': ('achieved',), 'partial': ('partial',),
          'failed_blocked': ('failed', 'blocked')}
PER_STRATUM = 40
SHEET_KEYS = {'id', 'actor', 'actorName', 'taskGoal', 'actionText', 'scene'}
SCENE_KEYS = {'phase', 'actorRoom', 'taskStatus', 'location', 'object', 'target'}


def digest(row):
    key = f"{row['file']}|{row['turn']}|{row['index']}|{row['actor']}"
    return hashlib.sha256(key.encode('utf-8')).hexdigest()


def initial_of(state):
    if isinstance(state, dict) and 'initial' in state:
        return state.get('initial') or {}
    return state or {}


def actor_entry(state, actor):
    ini = initial_of(state)
    return ((state.get('characters') or {}).get(actor)
            or (ini.get('characters') or {}).get(actor) or {})


def room_name(state, actor):
    ini = initial_of(state)
    entry = actor_entry(state, actor)
    pos = entry.get('position') or entry.get('initialPosition') or {}
    container = pos.get('containerId')
    seen = set()
    while container and container not in seen:
        seen.add(container)
        location = (ini.get('locations') or {}).get(container)
        if location:
            return location.get('name') or container
        candidates = [
            ((state.get('characters') or {}).get(container) or {}).get('position'),
            ((state.get('items') or {}).get(container) or {}).get('position'),
            ((ini.get('characters') or {}).get(container) or {}).get('initialPosition'),
            ((ini.get('items') or {}).get(container) or {}).get('initialPosition'),
        ]
        following = next((value.get('containerId') for value in candidates
                          if isinstance(value, dict) and value.get('containerId')), None)
        if not following:
            return None
        container = following
    return None


def name_of(ini, kind, entity_id):
    if not entity_id:
        return None
    return ((ini.get(kind) or {}).get(entity_id) or {}).get('name') or None


def task_info(state, actor, task):
    ini = initial_of(state)
    entry = actor_entry(state, actor)
    found = (entry.get('tasks') or {}).get(task)
    if not found:
        found = (((ini.get('characters') or {}).get(actor) or {}).get('tasks') or {}).get(task)
    if not found:
        return None, None
    return found.get('status'), found.get('goal')


def world_goals(path):
    world = json.load(open(path, encoding='utf-8'))
    goals = {}
    for collection in (world.get('initial', {}).get('characters', {}),
                       world.get('characters', {})):
        for character in collection.values():
            for task_id, task in (character.get('tasks') or {}).items():
                goals[task_id] = task.get('goal')
    return goals


def extract_file(path):
    data = json.load(open(path, encoding='utf-8'))
    turns = data.get('turns') or []
    texts = defaultdict(list)
    for turn_index, turn in enumerate(turns):
        for record in turn.get('actions') or []:
            if record.get('task') == 'action' and 'space_action' in (record.get('issues') or []):
                value = record.get('value') or {}
                texts[(turn_index, record.get('key'))].append(value.get('text') or '')
    states = []
    for turn_index in range(len(turns)):
        if turn_index == 0:
            transport = (turns[0].get('snapshotAfterTurn') or {}).get('transport') or {}
            states.append(transport.get('initial'))
        else:
            transport = (turns[turn_index - 1].get('snapshotAfterTurn') or {}).get('transport') or {}
            states.append(transport.get('state'))
    return texts, states


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', default='artifacts/goal/action-value-v1/action-value-v1.jsonl')
    parser.add_argument('--evidence', default='results/product/evidence')
    parser.add_argument('--world', default='data/worlds/dragon-raja-free-day.world.json')
    parser.add_argument('--out', default='artifacts/goal/action-value-v1')
    parser.add_argument('--sheet', default='blind-outcome-sheet.jsonl')
    args = parser.parse_args()
    rows = [json.loads(line) for line in open(args.dataset, encoding='utf-8') if line.strip()]
    goals = world_goals(args.world)
    by_file = defaultdict(list)
    for row in rows:
        by_file[row['file']].append(row)

    joined = {}
    unjoined_text = []
    unjoined_goal = []
    for file, file_rows in by_file.items():
        texts, states = extract_file(Path(args.evidence) / file)
        cells = defaultdict(list)
        for row in file_rows:
            cells[(row['turn'], row['actor'])].append(row)
        for (turn_index, actor), cell_rows in cells.items():
            cell_rows = sorted(cell_rows, key=lambda row: row['index'])
            cell_texts = texts.get((turn_index, actor), [])
            state = states[turn_index] if turn_index < len(states) else None
            ini = initial_of(state) if state else {}
            for order, row in enumerate(cell_rows):
                text = cell_texts[order] if order < len(cell_texts) else None
                status, goal = task_info(state, actor, row['task']) if state and row['task'] else (None, None)
                joined[(file, row['index'])] = {
                    'text': text,
                    'goal': goal or goals.get(row['task']),
                    'status': status,
                    'room': room_name(state, actor) if state else None,
                    'actorName': name_of(ini, 'characters', actor) or actor,
                    'location': name_of(ini, 'locations', row['location']),
                    'object': name_of(ini, 'items', row['object']),
                    'target': name_of(ini, 'characters', row['target']),
                }
        del texts, states

    pool = []
    for row in rows:
        if not row['label'] or not row['task']:
            continue
        context = joined.get((row['file'], row['index']))
        if not context or not context['text']:
            unjoined_text.append(row)
            continue
        if not context['goal']:
            unjoined_goal.append(row)
            continue
        pool.append((row, context))

    selected = []
    strata_counts = {}
    for label, labels in STRATA.items():
        candidates = sorted([pair for pair in pool if pair[0]['label'] in labels],
                            key=lambda pair: digest(pair[0]))
        if len(candidates) < PER_STRATUM:
            raise SystemExit(f'stratum {label} has {len(candidates)} < {PER_STRATUM}')
        strata_counts[label] = len(candidates)
        selected.extend(candidates[:PER_STRATUM])
    selected.sort(key=lambda pair: digest(pair[0]))

    sheet = []
    for row, context in selected:
        sheet.append({
            'id': digest(row)[:12],
            'actor': row['actor'],
            'actorName': context['actorName'],
            'taskGoal': context['goal'],
            'actionText': context['text'],
            'scene': {
                'phase': row['turn'] + 1,
                'actorRoom': context['room'],
                'taskStatus': context['status'],
                'location': context['location'],
                'object': context['object'],
                'target': context['target'],
            },
        })
    assert len(sheet) == len(STRATA) * PER_STRATUM
    assert len({row['id'] for row in sheet}) == len(sheet)
    assert all(set(row) == SHEET_KEYS and set(row['scene']) == SCENE_KEYS for row in sheet)
    assert all(row['taskGoal'] and row['actionText'] for row in sheet)

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    sheet_path = out_dir / args.sheet
    with open(sheet_path, 'w', encoding='utf-8', newline='\n') as handle:
        for row in sheet:
            handle.write(json.dumps(row, ensure_ascii=False) + '\n')
    payload = sheet_path.read_bytes()
    sha = hashlib.sha256(payload).hexdigest()

    sampled_raw = Counter(row['outcome_raw'] for row, _ in selected)
    sampled_runs = len({row['file'] for row, _ in selected})
    sampled_actors = len({row['actor'] for row, _ in selected})
    sampled_texts = Counter(context['text'] for _, context in selected)
    null_room = sum(1 for _, context in selected if not context['room'])
    null_status = sum(1 for _, context in selected if not context['status'])
    multi_cell = sum(1 for row, _ in selected
                     if sum(1 for other in rows if other['file'] == row['file']
                            and other['turn'] == row['turn']
                            and other['actor'] == row['actor']) > 1)

    def describe(rows_list):
        return [{'file': row['file'], 'turn': row['turn'], 'index': row['index'],
                 'actor': row['actor'], 'task': row['task']} for row in rows_list]

    readme = f"""# Action-value v1 blind outcome sheet

`blind-outcome-sheet.jsonl` is a blind labeling sheet for the action-value v1
study. It must be handed to the labeler **alone**: the rest of this directory
(`action-value-v1.jsonl`, `metrics.json`) contains settlement labels.

## Sampling

- Source: `artifacts/goal/action-value-v1/action-value-v1.jsonl` (1242 actions,
  1153 labeled, 1001 labeled with a task attachment).
- Pool: labeled task-attached actions with a resolved task goal and action text.
  All 1001 rows joined; `task_21` is absent from the static world file but the
  run state provides its goal, so it is included.
- Strata: achieved {strata_counts['achieved']}, partial {strata_counts['partial']},
  failed+blocked {strata_counts['failed_blocked']}. `unaffected` is folded into
  `failed` by the v1 mapping.
- Selection: deterministic stratified hash sample. Within each stratum, sort by
  `sha256("file|turn|index|actor")` and take the {PER_STRATUM} lowest. No RNG.
  Sheet order is the same hash order, so the file does not reveal strata.
- Sampled {len(sheet)} rows from {sampled_runs} runs and {sampled_actors} actors.
  Raw outcomes in the sample (aggregate, not per row): {dict(sampled_raw)}.
- Duplicate action texts in the sample: {sum(1 for value in sampled_texts.values() if value > 1)};
  the same template can recur across runs and strata, so label each row independently.

## Blindness

Each row carries exactly: `id`, `actor`, `actorName`, `taskGoal`, `actionText`,
and `scene` = `phase`, `actorRoom`, `taskStatus`, `location`, `object`, `target`.
Omitted: settlement label, `outcome_raw`, facts, ranker reasons/flags, roll,
group, task id, file/run, verb, plan stage. The `id` is the first 12 hex chars
of `sha256("file|turn|index|actor")`; it is reproducible but does not encode the
label.

`scene.actorRoom` and `scene.taskStatus` are taken from the last committed state
before the turn. For an actor with more than one action in a turn
({multi_cell} sampled rows), that context can be one action stale. `null` means
not resolvable; the action text and task goal are still complete.

## Labeling protocol

Label each action by whether it advances the given task goal, blind to runtime
outcomes:

- `advanced`: as written, it would materially advance the task.
- `partial`: it makes real progress but leaves a required condition unmet.
- `none`: it does not advance the task (wrong target, redundant, blocked, or
  only restates intent).

Return JSONL `{{"id": "...", "progress": "advanced|partial|none", "note": "..."}}`.
Do not open the labeled dataset or the run evidence.

For analysis, map runtime -> independent as `achieved -> advanced`,
`partial -> partial`, `failed|blocked -> none`.

## Join results

- Action text: {len(rows) - len(unjoined_text)}/{len(rows)} v1 rows joined;
  unjoined: {len(unjoined_text)}.
- Task goal: {len(pool)}/{len(pool) + len(unjoined_goal)} labeled task-attached
  rows joined; unjoined: {len(unjoined_goal)}. Details:
  {json.dumps(describe(unjoined_goal), ensure_ascii=False) if unjoined_goal else 'none'}.
- The run `smoke-space-extra6-20261129.json` has 79 space action records but no
  console outcomes, so it contributes no v1 rows and no sheet rows.
- Sampled rows with null room: {null_room}; null task status: {null_status}.

## SHA-256

`{sha}`  (`blind-outcome-sheet.jsonl`, {len(payload)} bytes)

Reproduce with:

```bash
python artifacts/goal/action-value-v1/build_blind_sheet.py
```
"""
    (out_dir / 'README.md').write_text(readme, encoding='utf-8')
    print(json.dumps({'sheet': str(sheet_path), 'rows': len(sheet), 'sha256': sha,
                      'strata': strata_counts, 'pool': len(pool),
                      'unjoined_text': len(unjoined_text),
                      'unjoined_goal': describe(unjoined_goal),
                      'null_room': null_room, 'null_status': null_status,
                      'multi_action_cell_rows': multi_cell,
                      'sampled_raw': dict(sampled_raw)}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
