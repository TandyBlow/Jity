# Handoff: matched-pair contrastive support training (T07/T08)

To the semantic lane. This does not touch product code; it is a training
objective + data view for the support head (`train_support_head.py`).

## What to adopt

1. Keep the current CE training unchanged.
2. For each positive row (`verified_present`) that has a matched
   `other_fact_set` row with the **same claim**, add a pairwise term:
   `loss += softplus(-(s_pos - s_neg))`, where
   `s = logit(supported) - logit(not supported)`.
3. The pair view is `support-pairs.jsonl` (105 pairs: 54 info, 51 env). It is
   derived from `semantic-support.jsonl`; the rows already exist. Exclude the
   holdout prefix (`sm10-` info, `sm6-` env) from training pairs.

## Evidence

- Fixed holdout `sm10-`, 3 seeds, HPC 283134: baseline 0.533 acc / 0.410 F1;
  contrastive 0.900 / 0.896. Local replication: 0.533 / 0.410 vs 0.867 / 0.859.
- Grouped 3-fold CV (HPC 283134, 2 seeds): info acc 0.663 -> 0.782, F1
  0.577 -> 0.698, hard-negative recall 0.482 -> 0.798; env acc 0.532 -> 0.705,
  F1 0.648 -> 0.751, hard recall 0.200 -> 0.518.
- The baseline is not stably weak but unstable: one seed predicts all-negative,
  two predict 5 false positives. The contrastive arm is 8-10/10 on every seed.
- Cross-world (mistport, 12 hand rows): baseline 0.500 / 0.667 (all-positive);
  contrastive 0.667 / 0.750 (6 TP / 2 TN / 4 FP). Positives transfer, negatives
  do not; do not treat the in-world number as cross-world capability.

## Integration note

`probe.py` and `cv.py` are standalone probes (same `Head`/`encode` as the
trainer). The production trainer should keep its holdout logic, add the pair
term, retrain, and run the existing parity/deployment gate. For cross-world,
add a program feature "claim appears in the `信息=` line" rather than relying
on the head alone.

## Isolation note

The semantic test scenarios sc01-sc08 are also used by narration points/inputs
(T06). Keep them semantic test-only; do not derive semantic training labels from
the narration data in those scenarios. `data-registry/scenario-tags.json` has
the per-scenario mapping and the proposed policy.

## Caveats

10-row fixed holdout plus grouped 3-fold CV (HPC 283134); MiniRBT-H256; one
drill world plus one hand-authored test world; pairs are a derived view, not new
labels.
