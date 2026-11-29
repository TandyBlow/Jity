# Runtime sanity gate package (T93)

Packages the T88 mixed gate as a drop-in model for S49: T56 positives + T60
`train-run` negatives, char TF-IDF + balanced logistic regression.

- `train_package.py` — rebuild `gate.joblib`, `metrics.json`, `fixtures.json`.
- `predict.py --text "..."` — prints `{"pUpdate", "label"}` for one runtime context.
- `metrics.json` — T56 held-out, T60 test-scenario, T64.
- `fixtures.json` — five T60 runtime fixtures with predictions.

## Metrics (rebuilt, T95 package)

See `metrics.json`. Trained on 176 rows (T56 110 + T60 train-run 27 negatives +
39 authored runtime positives). T56 held-out 0.633; T60 test-scenario predicted
yes **1/6** (accuracy 1.0, hits sanity-003, 5 negatives silent); T64 accuracy
0.867 but 60/60 predicted yes. Held-out authored positives (rp2, 19): **19/19
detected**.

## Contract and limits

- Input: one runtime action/fact line (the string the engine would pass to a
  sanity gate). No other fields are required.
- Output: P(update) and a thresholded label at 0.5.
- The gate is trained with T60 runtime negatives and 39 authored runtime
  positives; it catches the single held-out runtime positive, stays silent on
  the 5 negatives, and detects 19/19 held-out authored positives. With 6 held-out
  runtime rows and 1 positive this is directional, not strong evidence.
- It still predicts yes for all 64 T64 events, so it is not a general event
  detector; use it as a runtime dampener plus targeted runtime detection.
- Do not reuse the T56-only model (T86: 33/33 yes at runtime).

## Usage

```bash
python artifacts/goal/sanity-gate-runtime/predict.py --text "我沿庭院西侧退回服务巷，走进器材棚。"
```

Label source: T56/T60 assistant labels; packaged model is a probe, not a product
component.
