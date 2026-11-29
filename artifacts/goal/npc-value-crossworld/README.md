# Cross-world NPC candidate sets (T71)

Purpose: test whether the same-distribution NPC ranker (T70 scale-only, 0.882
on held-out drill-world sets) generalizes to new worlds. **Test-only**.

## Worlds and labels

60 sets, 20 per world:

- `polar` — 极地科考站「白夜」: 陆川/沈青/老段/阿澈.
- `inn` — 边关客栈「孤雁」: 柳娘/阿七/韩漠/顾先生.
- `ship` — 远洋货轮「长鲸」: 罗远/陈拓/阿鲛/老麦.

Each set: context 60–150 chars, goal, three short template-style candidates
(5–20 chars), one clearly unreasonable (reasonable=1), one plausible
goal-directed, one middle; scores 1–5; `choice` is the best-reasoned
candidate. `role=test-only`, never train.

## Checks

- Shared schema `pipeline/schemas/npc-value-crossworld.json`: 60 rows,
  60 reasonable=1, scores 1–5, `role=test-only`, 0 problems.
- `merge_check.py`: 20 per world, 3 candidates, choice among candidates, one
  reasonable=1, one plausible, no duplicate actions: 0 problems.
- Blind review (12 sets, 4 per world, candidate order shuffled, best/worst):
  best **9/12**, worst **11/12**. The three best-choice disagreements
  (`nvc-polar-004`, `nvc-ship-007`, `nvc-ship-015`) are preference calls between
  two safe/plausible actions; `nvc-ship-015` was flagged as a near tie. The test
  labels are single-annotator and noisier than the same-world sets.

## Cross-world probe

`probe_crossworld.py`: pointwise char LR trained on the drill-world real-template
sets (or the long-authored base), tested on all 60; lexical baseline chooses the
candidate with maximum char-bigram overlap with goal+context; chance 1/3.

| train | polar | inn | ship | all |
| --- | --- | --- | --- | --- |
| T70 scale only (63) | 0.50 | 0.50 | 0.40 | 0.467 |
| T70 scale + T65 real (94) | 0.50 | 0.50 | 0.35 | 0.450 |
| base `npc-value` (79) | 0.50 | 0.65 | 0.45 | 0.533 |
| lexical baseline | 0.70 | 0.40 | 0.60 | **0.567** |

- The same-distribution ranker collapses from 0.882 to **0.467** cross-world,
  below the lexical baseline (0.567); the long-authored base transfers better
  (0.533) but still trails lexical overlap.
- The models pick surface overlap, not reasonableness; more same-world
  real-template data does not help unseen worlds.

**Cross-world training ablation** (`probe_crossworld_train.py`),
leave-one-world-out over the three T71 worlds:

| held out | drill only | other two worlds | drill + other two | lexical |
| --- | --- | --- | --- | --- |
| polar | 0.50 | 0.50 | 0.55 | 0.70 |
| inn | 0.50 | 0.40 | 0.45 | 0.40 |
| ship | 0.35 | 0.50 | 0.50 | 0.60 |
| mean | 0.45 | 0.467 | **0.50** | 0.567 |

Adding two new worlds to training lifts the held-out mean from 0.45 to 0.50
(+0.05), and inn beats its lexical baseline (0.45 vs 0.40), but polar/ship
remain below lexical. Cross-world data helps, yet the representation is still
surface-heavy; a stronger state/action representation is needed.

## Boundaries

Assistant-authored test worlds and scores; single annotator; blind review only
on 12/60; the lexical baseline is intentionally simple (char bigrams) and is a
control, not a proposed method.

## Use

- Use as a held-out generalization set for S50; report per world and beside the
  lexical baseline.
- Do not train on these rows; after any tuning, build another set of worlds.

## Files

| file | purpose |
| --- | --- |
| `merge_check.py` | merges three worlds and checks structure |
| `rows.jsonl` | 60 test-only sets (order shuffled by id hash) |
| `probe_crossworld.py` | drill-world -> cross-world probe; writes `probe-crossworld.json` |
| `rows.check.json` | structural summary |
| `../pipeline/schemas/npc-value-crossworld.json` | schema |
