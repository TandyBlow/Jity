# Matched-pair contrastive support training (T07)

The support-info head is near-random on its holdout: 5/10, probabilities
0.46-0.58, all four `other_fact_set` negatives predicted positive. The data
already contains matched pairs: the same claim with its own facts (positive)
and with another row's facts (negative). This probe trains the same MiniRBT
head with a pairwise term:

`loss = CE(logits, label) + softplus(-(s_pos - s_neg))`

on every positive row that has a matched `other_fact_set` row. The baseline arm
is the same head with CE only.

## Files

| file | purpose |
| --- | --- |
| `probe.py` | Fixed-holdout arms: `baseline`, `balanced`, `hard2`, `hard3`, `contrastive`; 3 seeds. |
| `cv.py` | Grouped 3-fold CV over all rows; baseline vs contrastive. |
| `support-pairs.jsonl` | 105 matched pairs (54 info, 51 env): claim, positive facts, negative facts, holdout flag. |
| `summary-info.json` | Last fixed-holdout run. |
| `cv-info.json` | Last CV run (when run). |

## Result (3 seeds, holdout sm10-)

| environment | arm | acc mean (range) | F1 mean | hard-negative recall |
| --- | --- | --- | --- | --- |
| HPC 283134 | baseline CE | 0.533 (0.50-0.60) | 0.410 | 0.333 |
| HPC 283134 | contrastive | **0.900 (0.80-1.00)** | **0.896** | **0.750** |
| local | baseline CE | 0.533 (0.50-0.60) | 0.410 | 0.417 |
| local | contrastive | **0.867 (0.80-0.90)** | **0.859** | **0.917** |

Per seed (HPC): contrastive 1.0/0.9/0.8; baseline 0.5/0.6/0.5 (one seed collapses
to all-negative, F1 0).

## Grouped 3-fold CV (HPC 283134, 2 seeds)

| field | arm | acc | F1 | pos recall | neg recall | hard-negative recall |
| --- | --- | --- | --- | --- | --- | --- |
| info (163 rows) | baseline | 0.663 | 0.577 | 0.658 | 0.665 | 0.482 |
| info (163 rows) | contrastive | **0.782** | **0.698** | 0.719 | 0.816 | **0.798** |
| env (110 rows) | baseline | 0.532 | 0.648 | 0.864 | 0.200 | 0.200 |
| env (110 rows) | contrastive | **0.705** | **0.751** | 0.891 | 0.518 | **0.518** |

Both fields move in the same direction; hard-negative recall +0.32. The gain is
in-world (see the mistport check below), not cross-world.

## Pair-count curve (info, 1 seed, 3-fold CV)

| pairs used | acc | F1 | hard-negative recall |
| --- | --- | --- | --- |
| 0% (baseline) | 0.663 | 0.604 | 0.544 |
| 50% | 0.736 | 0.626 | **0.825** |
| 100% | **0.798** | **0.723** | 0.807 |

Hard-negative recall saturates at 50% of the pairs; accuracy/F1 keep rising at
100%, so keep the full 54 info pairs for the head. 50% is a cheap fallback but
loses positive recall (0.632 vs 0.754).

## Rule baseline (T10)

| field | rule acc / F1 | contrastive |
| --- | --- | --- |
| info 163 | **0.871 / 0.842** | 0.782 / 0.698 |
| env 110 | 0.509 / 0.036 | **0.705 / 0.751** |
| mistport 12 | **1.000 / 1.000** | 0.667 / 0.750 |

The rule is `claim in facts` after punctuation stripping. Info is mostly lexical
and the rule beats the model; env needs the model; mistport is fully lexical.
Use the rule first, the pairwise model for env and the 20 info hard negatives.

## Cross-world check (mistport, 12 hand rows)

| arm | acc | F1 | confusion |
| --- | --- | --- | --- |
| baseline CE | 0.500 | 0.667 | 6 TP / 6 FP |
| contrastive | **0.667** | **0.750** | 6 TP / 2 TN / 4 FP |

Positives transfer (6/6 both); negatives do not (0/6 vs 2/6). The in-world gain
does not carry to the new world; treat cross-world support as unsolved.

## Use

- Generate the pair view from `semantic-support.jsonl` (`support-pairs.jsonl`
  is the current view); exclude holdout rows from training.
- Add the pairwise term to the support-head training as a candidate; keep the
  CE term unchanged.
- The pair file is derived data, not new labels; the positive/negative rows
  already exist in the source file.

## Boundaries

10-row holdout; single world; MiniRBT-H256; the task is hard and the baseline
near-random, so a large gain is plausible but the final estimate needs CV and
more seeds. The pair loss is a training-target method, not new label generation.
