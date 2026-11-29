# Handoff: narration cross-world and multi-reference findings (T02/T05)

To the narration lane. No product code touched; these are evaluation assets and
measured boundaries.

## What is delivered

- `cross-world/`: second world (mistport), 8 points, 13 references (A for all,
  B for 5), N16 checker 0 problems, `cross_world_eval.py`, `summary.json`.
- `multi-reference/w1_refs_b.json`: 3 world-1 second references.
- `data-registry/scenario-tags.json`: cross-task scenario reuse tags.

## What the measurements say

- **Grouping does not transfer as-is.** World-1 LOPO 0.964; world-2 train-on-1
  acc 0.574 (deployed features), 0.660 (structural only), AUC 0.557/0.650.
  Do not wire the N21/N23 grouping asset into a new world without retraining or
  structural features; report AUC, not just accuracy under a different join rate.
- **The N27 projection rule is world-form-specific.** World-1 +0.040; world-2
  +0.006 and it changes only 4/37 clauses. It drops containers
  (`木柜里有海图` -> `海图，…`) and merges multi-entity subjects
  (`灯架和油壶只剩半壶油`). Needs a container/multi-entity guard before use.
- **The N51 edit lexicon negative generalizes.** World-2 0.745 vs verbatim
  0.844 (world-1: 0.729 vs 0.812). Verbatim remains the baseline to report.
- **Single-reference grouping is authorial, surface scores are not.** Two
  reasonable references disagree on 13/31 world-1 merge labels (T05) and 7/26
  world-2 labels (T02); combined 38/57 agree (0.667). Verbatim source-to-gold
  similarity moves only 0.014-0.046. Report the multi-reference band beside any
  grouping arm; charF1 alone hides it.

## How to use

- Run `PYTHONUTF8=1 python -X utf8 artifacts/goal/cross-world/cross_world_eval.py`.
- Treat world 2 as test-only; never train on it. Add points/refs with the same
  source-citation schema and the N16 checker.
- For new gold, write a second reference per point (T05 protocol) and report
  label agreement plus the score band.

## Boundaries

8 points, single annotator, one hand-authored world; the world is not loaded by
the engine; references are demonstration alternatives, not an unbiased
second-annotator sample. The T06 scenario tags are informational; the policy
decision (whether reused scenarios stay test-only across tasks) is the agents'.
