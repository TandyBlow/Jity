# Runtime sanity projection rows (T60)

Purpose: S49 asked for sanity labels on the **real runtime projection** — real
fact strings, personality, current sanity — not on invented scenarios. This set
labels the 33 contexts where the runtime chain actually reaches the sanity
stage.

## Source

`artifacts/goal/sanity-recalc/events.jsonl` (T21): every evidence point whose
`entityDeltas` carries `sanitySet`, deduped to 33 unique contexts from 186
evidence files of one drill-world run. These are exactly the characters whose
personality changed, so the chain makes them eligible for a sanity recalc. In
all 33 the program emitted the current value (`sanitySet == currentSanity`, no
change), i.e. its identity prior is 33/33 no-change.

`join_split.py` copies the source `split` into every row: 27 `train-run`,
6 `test-scenario`.

## Labels

Assistant-labeled in two passes. The labeler saw only `id`, `turnId`,
`characterId`, `currentSanity`, `personality`, `tasks`, `input`; it did **not**
read `sanitySet`/`noChange`. Labels follow the design table (failure 0,
expected danger 0..-2, severe threat -3..-8, major death -10..-25, relief
+3..+10, recovery +1..+3, personality/experience weighted). Label source:
`real-runtime+assistant`.

## Result

- **update yes 1/33**, `neutral` 32, `expected_danger` 1; delta `-2` x1, `0` x32.
- The one positive, `sanity-003` (lu, `sc02-conflict-yard-cover`, sanity 43):
  enters a live standoff with hands raised to call a ceasefire — expected
  danger -2. It is a `test-scenario` row.
- Agreement with the program identity: **32/33**. The only disagreement is the
  test-scenario row above; on the 27 `train-run` rows the independent labels
  are 27/27 no-change.
- Borderline rows kept neutral on pass 2: `sanity-016` (hangs a broken blue
  band; no death/loss stated) and the rest-area tidying rows (no actual rest or
  recovery act).

## What this supports, and what it does not

- It gives S49 the **runtime base rate**: in the observed runtime projection,
  sanity almost never moves. Any severity head trained on uniformly sampled
  runtime turns will be dominated by negatives.
- It is negative supervision and calibration data, **not positive supervision**:
  the training view (27 rows) has 0 positives. Positive-change examples must
  come from `psyche-transition/` (T56) or stress turns; do not train the
  severity head on this set alone.
- It also measures the program's identity prior: 33/33 emitted no change, while
  an independent judge says 1/33 should move (within the -2 band). One row is
  not proof of a rule defect, but it is the first real-runtime sample where the
  identity rule misses an expected-danger situation.
- The chain legality question ("should sanity recalc only after a personality
  change?") is not answered here; these rows are all chain-eligible contexts.

## Boundaries

One drill world, one build, terse one-line inputs; the single positive could
defensibly be -1 instead of -2; no human gold. Exclude `test-scenario` rows
from any training view.

## Files and checks

| file | purpose |
| --- | --- |
| `rows.jsonl` | 33 rows: context + `label{update,delta,eventType,reason}` + `source` + `split` |
| `check_semantics.py` | deterministic coherence: nonzero delta requires update yes; event-type delta bands; writes `rows.semantic-check.json` |
| `join_split.py` | copies the source split by id |
| `rows.check.json` | shared-schema validation (0 problems) |
| `../pipeline/schemas/sanity-runtime.json` | schema: enums/ranges/row count |

Run: `python artifacts/goal/pipeline/validate.py --path artifacts/goal/sanity-runtime/rows.jsonl --schema artifacts/goal/pipeline/schemas/sanity-runtime.json` and `python artifacts/goal/sanity-runtime/check_semantics.py`.
