# Real sanity recalculation events (T21)

Every evidence point whose `entityDeltas` carries `sanitySet` is a sanity
recalculation. The chain rule is: task achieved -> personality change -> sanity
recalc (only this chain may change sanity). Extracted from 186 evidence files:
257 events, 33 unique, always paired with a personality change, 19 also with
`tasksAchieved`.

**All 33 unique events keep the value equal to the current sanity** (values 29-84;
6 test-scenario, 27 train-run). The stage runs, but has never changed a value.

This corrects two earlier records: T16 looked for `sanityDelta` (0 in point
deltas) but the field is `sanitySet`; T17's "static values" is right, but the
duty is not unexercised — it recalculates 257 times and chooses identity.

## Files

| file | purpose |
| --- | --- |
| `extract.py` | Scans evidence, dedupes by (character, personality, tasks, value), writes `events.jsonl`. |
| `events.jsonl` | 33 unique events: context, personality change, tasks, current and emitted sanity, count. |
| `check_seed.py` | Invariants: int 0-100, personality non-empty, value equals current, unique ids. |
| `summary.json` | Last run. |

## How to use

- As **shape/negative supervision**: a sanity stage must emit an integer for
  exactly the characters that changed personality; these 33 rows show the
  observed identity behavior and the paired-key constraint.
- Not a positive-change corpus: there are 0 changed values, so nothing here can
  teach the model to move sanity.
- To create positives, first declare a value policy (what event, what magnitude);
  then run the 10 stress inputs (`sanity-audit/stress-turns.jsonl`) on the real
  engine, or generate teacher values and check them against that policy. Without
  a policy, teacher values are not verifiable.

## Boundaries

186 evidence files from one drill world; 33 unique contexts; all from model
outputs of the same build. Exclude the 6 test-scenario rows from training.
