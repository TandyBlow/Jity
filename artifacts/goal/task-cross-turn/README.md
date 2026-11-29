# Task achievement with cross-turn evidence (T13)

Extracted from the semantic evidence files: every `scope.proposer.supports`
entry joined with the scope's `verifier` judgments and `achievedByCharacter`
list. This is the task-achievement evidence the goal asks to preserve across
events and turns, with its verification status.

## Files

| file | purpose |
| --- | --- |
| `extract.py` | Scans 186 `evidence-*.json`, walks scopes, joins supports + verifier + achieved, dedups. |
| `task-cross-turn.jsonl` | 130 unique supports: character, task, goal, basis, basisText, conditions, verified, achieved, count. |
| `task-cross-turn-summary.json` | Counts and condition kinds. |

## Result

| metric | value |
| --- | --- |
| support rows / unique | 232 / 130 (44% duplicate) |
| cross-turn unique | **122 (94%)** |
| tasks / characters | 29 / 12 |
| verified yes / no / partial / none | 85 / 9 / 4 / 32 |
| achieved unique | 85 (all verified yes) |
| condition kinds | target 64, action 31, decision 22, confirmation 11, location 6, item 6 |
| goal missing (new tasks) | 8 |
| split | **114 train-run / 16 test-scenario** |

Basis is `cross_turn` for 122; 8 have a schema variant (`f2/f3/f9/f4`) instead
of the basis label and are kept but flagged.

## Use

- Training/eval for the task verifier: `verified=yes` positives, `no/partial`
  hard negatives, `None` unlabeled (do not use as negatives).
- Audit cross-turn retention: each row keeps `basis` and `basisText`, so the
  evidence a task was achieved on is traceable.
- Dedup by the row key before training; the same support repeats across runs.
- **Filter `split != 'test-scenario'` for training.** 16 of 130 supports come
  from the frozen sc02/03/06 scenario runs; the remaining 114 are train-run.

## Boundaries

Supports are proposer output, not gold; verifier labels are program/model
judgments. Evidence spans multiple builds; the basis schema varies; 32 rows
have no verifier judgment. Goal is missing for 8 new tasks outside the static
world.
