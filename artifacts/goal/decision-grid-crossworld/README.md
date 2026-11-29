# Cross-world decision grid (T68)

Purpose: test whether the decision head learned on `decision-grid/` (T49)
generalizes to new characters, tasks and condition vocabularies. **Test-only**:
never train on these rows.

## Worlds and labels

120 rows, 40 per world, 8 scenarios × 5 conditions each:

- `space` — 空间站「望舒」: 沈拓/林澜/何遇/望舒.
- `siege` — 围城「青崖」: 韩峥/苏晚/赵粟/陆平.
- `rig` — 深海钻井平台「海眼」: 周恪/阿鲨/温宁/老麦.

Each scenario has one identical `input`; its five rows differ in
`condition{personality,sanity,tasks,knowledge,experience}` and carry exactly
one accept/adjust/hesitate/refuse/delay each. Character identity is the prefix
of `personality` (the row format has no separate character field). Rows are
shuffled by id hash so file order does not encode the decision.

## Checks

- Shared schema `pipeline/schemas/decision-grid-crossworld.json`: 120 rows,
  24 scenarios, 24 of each decision, `role=test-only`, 0 problems.
- `merge_check.py`: 40 rows per world, 8 scenarios ×5, identical input within a
  scenario, all five decisions exactly once, five distinct condition blocks:
  0 problems.

## Transfer probe

`probe_transfer.py` trains a char 1–3 gram logistic head on the T49 train split
(95 rows) and tests on all 120 cross-world rows.

| arm | acc | macro-F1 | space | siege | rig |
| --- | --- | --- | --- | --- | --- |
| input only | 0.200 | 0.067 | 0.20 | 0.20 | 0.20 |
| text + condition | **0.458** | **0.465** | 0.50 | 0.45 | 0.425 |

T49 in-distribution was 0.80/0.79; the conditions still carry signal (input
alone collapses to always-accept), but cross-world transfer loses about a third
of the accuracy.

**World-diversity ablation** (`probe_diversity.py`): train on T49-train plus the
other two new worlds, test the held-out world. space 0.525 / siege 0.475 /
rig 0.350; mean **0.45** vs T49-only 0.458. Adding two new worlds does not
improve the third for a linear head — the free-text condition representation,
not the number of worlds, is the bottleneck. (This experiment consumes T68 for
development; a future independent cross-world set is needed before a product
claim.)

**Representation test** (`probe_fields.py`): concatenated 0.458/0.465;
field-separated TF-IDF 0.458/0.475 (space 0.575, siege 0.425, rig 0.375);
field-separated + parsed sanity scalar 0.458/0.471. Preserving field identity
or adding the sanity number does not close the gap; the conditions need a
semantic abstraction like T64's `eventType`, not a different bag-of-text layout.

**Coarse condition tags** (T69, `../decision-tags/`): leave-one-world-out
`tagsOnly` mean **0.475** vs text 0.450, but only siege gains (+0.10); space
−0.025 and rig 0. The five-field coarse taxonomy is too blunt; see
`design/research/T69-condition-tags.md`.

## Blind labeling

12 rows (4 per world), fresh assistant, input+condition only: **9/12 agree**.
All three disagreements are the adjust↔refuse boundary
(`dgc-siege-002`, `dgc-siege-027`, `dgc-space-037`); treat that boundary as
noisy rather than relabeling per reviewer.

## Boundaries

Assistant-authored conditions, no human gold; T49 and T68 share the row format
and decision vocabulary, so the probe measures world/condition shift, not a new
task; `role=test-only`.

## Use

- Evaluate a decision head per world; report the input-only arm to show whether
  the model reads conditions at all.
- Do not train on this set. If a retrained head is tuned against it, build a new
  cross-world set before claiming generalization.

## Files

| file | purpose |
| --- | --- |
| `merge_check.py` | merges the three worlds and checks scenario/decision structure |
| `rows.jsonl` | 120 rows + `role=test-only` |
| `probe_transfer.py` | T49-train -> cross-world probe; writes `probe-transfer.json` |
| `rows.check.json` | structural summary |
| `../pipeline/schemas/decision-grid-crossworld.json` | schema |
