# Second-reference grouping augmentation (T20)

Controlled test: do the six N16-checked second references (T05 + T18 batch2)
improve the N21 clause-grouping model when added as extra training rows?

## Method

- Base arm: gold grouping labels from the 20 N16 points only, leave-one-point-out.
- Augment arm: the same, plus all second-reference pair labels except the held-out
  point's own second reference (no leakage).
- Model and features identical to N21 (`LogisticRegression(C=0.5, balanced)`,
  `FeatureHasher(4096)`, `train_renderer_boundary.features`).
- The clean comparison is the 14 gold points that own no second reference; the
  other 6 are reported separately.

## Results

| arm | all 20 acc / F1 | 14 clean points acc / F1 |
| --- | --- | --- |
| base | 0.964 / 0.963 | 0.966 / 0.966 |
| augment | 0.955 / 0.954 | 0.960 / 0.960 |

Per-point delta: 18 of 20 unchanged, 2 worse (`s09-confront:1` -0.067,
`sc02-conflict-yard-cover:0` -0.083); no point improves.

## Reading

Adding alternate authorial groupings as plain extra rows does not help a
near-ceiling surface model and can hurt: the second reference relabels adjacent
pairs that the model already predicts from surface cues. This matches T05 —
grouping is authorial; a second reference is a variance band, not extra ground
truth. If multi-reference labels are used, they should enter as soft targets or
a consistency regularizer, not as a larger hard-label set.

## Files

| file | purpose |
| --- | --- |
| `augment_eval.py` | Both arms, LOPO, per-point output. |
| `summary.json` | Last run. |

Boundaries: 20 gold points, 247 evaluation pairs, one small surface model, one
seed; a null/negative result at this scale does not rule out gains for a larger
model or a different label scheme.
