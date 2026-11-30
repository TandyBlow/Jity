# Compound-action detection: authored vs real source transfer (T108)

Probe question: can a character n-gram logistic probe detect compound player
inputs, and does authored data (T81 `open-action-condref`) transfer to real
inputs (T63 `open-action-real`)?

- Inputs: T81 40 authored rows, 29 compound; T63 50 real rows, 22 compound,
  split 38 train / 12 test (2 compound in test).
- Probe: TF-IDF char 1–3, LogisticRegression, `class_weight='balanced'`.
- Labels: assistant parses, not gold. Numbers are acc / compound F1.

## Results (`probe.json`)

| train → test | acc | compound F1 | predicted pos / gold pos |
| --- | --- | --- | --- |
| authored train → authored dev (20) | 0.750 | 0.839 | 16/15 |
| authored (40) → real test (12) | 0.167 | 0.286 | 12/2 |
| authored (40) → real (50) | 0.440 | 0.611 | 50/22 |
| real train (38) → real test (12) | 0.667 | 0.333 | 4/2 |
| both → real test (12) | 0.583 | 0.286 | 5/2 |
| real 5-fold CV (50) | 0.820 | 0.800 | — |
| real train (38) → authored dev (20) | 0.800 | 0.875 | 17/15 |
| real (50) → authored dev (20) | 0.700 | 0.800 | 15/15 |

## Reading

- In-domain compound detection is learnable from either source (authored dev
  0.75/0.84; real 5-fold 0.82/0.80).
- Transfer is asymmetric: authored→real **over-fires** (predicts all 50 rows
  compound); real→authored transfers (0.80/0.875). Authored texts carry explicit
  connectives (如果/然后) that short real inputs lack.
- Real test has only 2 compound rows; 0.667 acc is 8/12 and not a stable
  estimate. The 5-fold number shares rows across folds and is in-distribution.
- Same direction as T106: authored data is not a substitute for target-
  distribution data; here it also miscalibrates a routing signal.

## Boundaries

Lexical probe, 50/40 rows, assistant-authored labels, one world. This is a
data-source signal, not a product detector.
