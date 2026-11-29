# Scaled real-action NPC candidate sets (T70)

Purpose: scale the T65 real-template candidate data to 80 new sets and test
whether the same-distribution gain holds on a larger held-out split.

## Source and labels

Same extraction as T65 on `micro-workflow/evidence-*.json`, excluding the 40
(actor, action) keys already used in `npc-value-real/`. 80 sets across 34 files
and 11 actors. Candidate 1 is the real engine action; two alternatives are
authored, one clearly unreasonable (reasonable=1) and one plausible; all three
are scored 1–5 on reasonableness/executability/task gain/risk; `choice` is the
best-reasoned candidate. Split by source file: 63 train / 17 test.

Real action chosen in only **10/80** sets (12.5%; T65 was 18/40): most real
engine actions are generic fallbacks (“先放下手上这件事…”, “查看…里的变化”,
或走向已所在的位置) with near-zero task gain, so the goal-directed alternative
wins. The real action is a behavioural record, not choice gold.

## Checks

- Shared schema `pipeline/schemas/npc-value-scale.json`: 80 rows, 240
  candidates, scores 1–5, `source`, 0 problems.
- `check.py`: exactly 3 candidates, real action present verbatim, choice among
  candidates, one reasonable=1 and one plausible per set, no duplicate
  candidates: 0 problems.
- Blind review (12 sets, candidate order shuffled, best/worst): best **11/12**,
  worst **12/12**. The only best-choice disagreement is `nvs-043`, where both
  the real action and the chosen alternative are listed tasks (reviewer chose
  the message delivery; author chose the preparation task).

## Add-data probe

`probe_add.py`: pointwise char LR, argmax per set.

| train | scale test (17) | base test (21) |
| --- | --- | --- |
| base only (79) | 0.412 | 0.762 |
| base + scale (142) | 0.765 | 0.714 |
| scale only (63) | **0.882** | 0.333 |

- The scale data is learnable on held-out same-distribution sets: **0.882**,
  replicating T65's 0.889 on 9 sets with a larger test.
- Adding the long-authored base hurts the scale test (0.765) and base data
  suffers in the other direction — the two distributions trade off, so train
  for the target distribution or use explicit mixture weights.
- The real-action-chosen rate (12.5%) means a ranker trained to imitate the
  engine would learn the generic fallbacks, not the goal-directed actions.

## Boundaries

One world, one build; alternatives authored; scores are single-annotator
judgment; the real action is a record, not a label of the best move. The
runtime projection is thinner than the context here.

## Use

- Train/evaluate S50's ranker on this distribution; report same-distribution
  top-1 and the real-action-chosen rate separately.
- Do not mix with the long-authored base without checking the target
  distribution; the probe shows a tradeoff, not a free gain.

## Files

| file | purpose |
| --- | --- |
| `extract.py` | builds the 80 bases (excluding T65 keys) |
| `merge.py` | merges the two author shards, asserts inputs unchanged |
| `check.py` | structure checks; writes `rows.check.json` |
| `probe_add.py` | base vs base+scale vs scale-only; writes `probe-add.json` |
| `rows.jsonl` | 80 sets + `split` |
| `../pipeline/schemas/npc-value-scale.json` | schema |
