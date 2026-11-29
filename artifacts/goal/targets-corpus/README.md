# Action-to-target corpus (T14)

Real action → target-id pairs from 186 evidence files, with the label source
(`model` / `program` / `micro`) and the frozen-scenario split.

## Files

| file | purpose |
| --- | --- |
| `extract.py` | Joins each turn's `task=action` text with the `task=targets` record, dedups, compares model vs program on shared actions. |
| `targets-corpus.jsonl` | 113 unique rows: action text, actor, targetIds, labelSource, split, count. |
| `targets-summary.json` | Counts, target distribution, agreement. |

## Result

| metric | value |
| --- | --- |
| action-target rows / unique | 1,360 / **113** (91.7% duplicate) |
| label source (unique) | model 64, program 46, micro 3 |
| split | 94 train-run / 19 test-scenario |
| target ids | nono 46, lu 18, fingel 13, shen 12, ... |
| shared actions with model + program | **5** |
| exact agreement on shared actions | **5/5 (1.0)** |

The model and the rule agree on all five actions where both produced a label,
but five shared actions are too few to claim broad label agreement. The 64
model-only labels have no independent check; the 46 program-only labels are
rule-derived.

## Use

- Filter `split != 'test-scenario'` for training (19 rows are from sc01-08).
- Use program labels as the rule baseline; model labels as candidate coverage,
  not gold. Dedup by (text, actor, targets, source).
- The corpus is small in diversity; more runs add duplicates (91.7% here), so
  candidate/labeling changes matter more than volume.

## Boundaries

One world; model labels span multiple builds; targets can be multi-valued; the
protagonist is included; five shared actions cannot establish agreement.
