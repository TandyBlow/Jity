# Subtask contract rows (T27)

Program-verified valid/invalid rows for the subtask update contract: the parent
task must exist and its owner must match the subtask owner; the goal must be
non-empty, at least 6 chars, not an instruction echo, and not copy >=8 chars of
the parent goal.

- 71 real rows from T15; parent owner looked up in the turn state.
- 65 pass the structural rules; 6 real rows violate one (copy/echo/short).
- 388 mutations from the valid rows: `missing_parent`, `owner_mismatch`,
  `copy_parent` (only when the parent goal is >=8 chars), `prompt_echo`,
  `empty_goal`, `short_goal`.

`check.py` re-derives every label; 0 mismatches.

## Files

| file | purpose |
| --- | --- |
| `build.py` | Joins T15 rows to the source state, labels real rows, adds mutations. |
| `rows.jsonl` | 459 rows: source ids, owner/parent, goal, label, violation. |
| `check.py` | Independent validator and label check. |
| `summary.json` | Counts. |

## How to use

- Guard/regression data for subtask generation; train a classifier to reject
  owner/parent/copy/echo violations before they reach the state.
- Structural validity is not goal quality: T15 showed most recorded goals are
  action-like. This set does not decide what a good subtask goal is.

## Boundaries

One world, 71 source rows, program mutations; no model output and no human
rating.
