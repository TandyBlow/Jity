# Cross-world psyche transitions (T64)

Purpose: test whether the sanity/personality judgment learned on the drill-world
`psyche-transition/` rows transfers to new characters, relationships and event
vocabularies. **Test-only**: never train on these rows.

## Worlds and labels

60 rows, 20 each in three new worlds:

- `lighthouse`: a lighthouse in a storm (keeper, apprentice, stranded sailors).
- `railway`: a mountain railway in winter (stationmaster, engineer, passengers).
- `desert`: a desert caravan (guide, merchant, driver).

Each row carries a character baseline (personality, sanity, relationships), one
concrete event, `eventType`, and a judgment (update, sanityDelta,
personalityChange, relationshipChange, reason). Labels follow the design table:
failure 0; expected danger 0..-2; sudden severe threat -3..-8; major death
-10..-25; relief +3..+10; recovery +1..+3. Injury, loss and isolation have no
explicit band; they use the nearest band (injury -1 to -6, loss 0 with a
personality/relationship change, isolation -1 to -2).

Distribution: death 9, severe_threat 10, injury 6, expected_danger 6, failure 5,
loss 4, relief 5, recovery 5, isolation 5, neutral 5; update yes 52 / no 8;
60 unique events.

## Checks

- Shared schema `pipeline/schemas/psyche-crossworld.json`: 60 rows, 20 per
  world, all types, update enum, delta range, sanity bounds: 0 problems.
- `check.py`: event-type bands, update coherence, post-delta sanity 0-100,
  unique events: 0 problems.
- Blind self-agreement (20 rows by sha256(id), second assistant labels without
  seeing the judgment): update **20/20**, eventType **19/20** (only `pcw-052`
  failure vs loss, a band-boundary row), delta exact 11/20, within ±2 17/20.
  See `verification.json`.

## Transfer probe

`probe_transfer.py` trains on the T56 `psyche-transition` train split (110 rows)
and tests on all 60 cross-world rows; labels are the four delta bands.

| arm | acc | macro-F1 |
| --- | --- | --- |
| text only | 0.467 | 0.412 |
| text + eventType | **0.733** | **0.767** |

This replicates the T56 in-distribution gap (text-only 0.633/0.447 vs
text+eventType 0.867/0.783) on three unseen worlds: the event-type input is the
representation fix, not a label artifact of one world.

## Boundaries

Assistant-authored, no human gold; the +eventType arm receives the type as input,
so this measures magnitude/personality mapping given the type, not type
inference from text; injury/loss/isolation bands are conventions, not the
user's table; test-only.

## Use

- Evaluate a severity head or the T56 probe on unseen worlds; report text-only
  and +eventType separately.
- Do not train on these rows; after any tuning, build another cross-world set.

## Files

| file | purpose |
| --- | --- |
| `rows.jsonl` | 60 test-only rows |
| `check.py` | band/update/sanity/unique checks; writes `rows.check.json` |
| `probe_transfer.py` | T56-train -> cross-world transfer; writes `probe-transfer.json` |
| `../pipeline/schemas/psyche-crossworld.json` | schema |
