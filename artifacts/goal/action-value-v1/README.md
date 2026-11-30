# Action-value v1 blind outcome sheet

`blind-outcome-sheet.jsonl` is a blind labeling sheet for the action-value v1
study. It must be handed to the labeler **alone**: the rest of this directory
(`action-value-v1.jsonl`, `metrics.json`) contains settlement labels.

## Sampling

- Source: `artifacts/goal/action-value-v1/action-value-v1.jsonl` (1242 actions,
  1153 labeled, 1001 labeled with a task attachment).
- Pool: labeled task-attached actions with a resolved task goal and action text.
  All 1001 rows joined; `task_21` is absent from the static world file but the
  run state provides its goal, so it is included.
- Strata: achieved 213, partial 717,
  failed+blocked 71. `unaffected` is folded into
  `failed` by the v1 mapping.
- Selection: deterministic stratified hash sample. Within each stratum, sort by
  `sha256("file|turn|index|actor")` and take the 40 lowest. No RNG.
  Sheet order is the same hash order, so the file does not reveal strata.
- Sampled 120 rows from 16 runs and 13 actors.
  Raw outcomes in the sample (aggregate, not per row): {'partial': 40, 'completed': 40, 'blocked': 15, 'unaffected': 3, 'failed': 22}.
- Duplicate action texts in the sample: 21;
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
(6 sampled rows), that context can be one action stale. `null` means
not resolvable; the action text and task goal are still complete.

## Labeling protocol

Label each action by whether it advances the given task goal, blind to runtime
outcomes:

- `advanced`: as written, it would materially advance the task.
- `partial`: it makes real progress but leaves a required condition unmet.
- `none`: it does not advance the task (wrong target, redundant, blocked, or
  only restates intent).

Return JSONL `{"id": "...", "progress": "advanced|partial|none", "note": "..."}`.
Do not open the labeled dataset or the run evidence.

For analysis, map runtime -> independent as `achieved -> advanced`,
`partial -> partial`, `failed|blocked -> none`.

## Join results

- Action text: 1242/1242 v1 rows joined;
  unjoined: 0.
- Task goal: 1001/1001 labeled task-attached
  rows joined; unjoined: 0. Details:
  none.
- The run `smoke-space-extra6-20261129.json` has 79 space action records but no
  console outcomes, so it contributes no v1 rows and no sheet rows.
- Sampled rows with null room: 0; null task status: 0.

## SHA-256

`da1e91aa2e3315f7465614faa7c82cc7f6ca0f27d8d0a46b68731ae5e9b65642`  (`blind-outcome-sheet.jsonl`, 40607 bytes)

Reproduce with:

```bash
python artifacts/goal/action-value-v1/build_blind_sheet.py
```
