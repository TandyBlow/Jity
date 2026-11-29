# Cross-world narration set (T02)

Research-only second world for narration evaluation. **Test-only**: do not train
on it; world 1 (the drill world) remains the training source. The point is to
measure transfer of the existing micro-components to unseen entities, a
different space, different task forms and different fact shapes.

## Files

| file | purpose |
| --- | --- |
| `world.json` | 5 characters, 6 locations, 6 items, 3 tasks, relationships and interaction notes. Reuses the `mistport` names already present in the semantic generative tests (`artifacts/goal/micro-workflow/hand_test.py`). |
| `points.jsonl` | 8 points in the engine's narration-input format (`playerLine`, `resultLines`, `factsText`); 59 fragments total. One point is automatic (no player line). |
| `references.json` | 13 hand-written references: A for all 8 points, B for 5 points (same facts, different organization). Each clause cites source fragment indices. |
| `cross_world_eval.py` | Gold checks plus the transfer arms: verbatim, N27 projection, N51 lexicon, grouping. |
| `summary.json` | Output of the last run; `run.log` is the same JSON on stdout. |

## Coverage

Vertical space (lighthouse stairs above the reef), tide-gated path, nested
containers (cabinet in the warehouse, toolbox on the jetty), delivery / repair /
retrieval tasks, one NPC task that runs without the player, a joint settlement,
a dialogue quote, failure and partial outcomes, cross-turn state (chart moved
from the cabinet to the lamp room). The world is not loaded by `/world-local`.

## Checks and run

`references.json` is checked with the N16 checker (`check_natural.py`), with the
character-name list replaced by this world's names. The current set passes 13/13
references with 0 problems: every result appears in a clause that carries its
actor, action and outcome cue; every cited fact attribute is covered; no invented
names or numbers. Negative control: swapping a result actor raises
`invented_name` + `result_not_in_its_clause`; removing the result clause raises
`result_missing`.

```bash
cd D:/others/Jity
PYTHONUTF8=1 python -X utf8 artifacts/goal/cross-world/cross_world_eval.py
```

## Boundaries

Hand-authored in one session (single annotator). Clauses are shorter than the
world-1 gold (4.6 vs 7.6 per point) and still closer to their sources (median
verbatim similarity 0.909 vs 0.833). 47 adjacent pairs: enough for a transfer
probe, not for world-internal training. No product-page or 1.7B arm. Results:
`design/research/T02-cross-world-narration.md`.
