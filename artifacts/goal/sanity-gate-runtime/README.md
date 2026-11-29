# Runtime sanity gate package (T93)

Packages the T88 mixed gate as a drop-in model for S49: T56 positives + T60
`train-run` negatives, char TF-IDF + balanced logistic regression.

- `train_package.py` — rebuild `gate.joblib`, `metrics.json`, `fixtures.json`.
- `predict.py --text "..."` — prints `{"pUpdate", "label"}` for one runtime context.
- `metrics.json` — T56 held-out, T60 test-scenario, T64.
- `fixtures.json` — five T60 runtime fixtures with predictions.

## Metrics (rebuilt)

See `metrics.json`. Reference numbers from T88: T56 held-out 0.650; T60
test-scenario predicted yes 0/6 (accuracy 0.833); T64 accuracy 0.867 but 60/60
predicted yes.

## Contract and limits

- Input: one runtime action/fact line (the string the engine would pass to a
  sanity gate). No other fields are required.
- Output: P(update) and a thresholded label at 0.5. The gate is trained to stay
  silent on runtime-style inputs; **silence is not event detection**. It cannot
  be trusted to catch a real runtime shock, only to avoid updating every turn.
- Runtime positives are missing (T60 has 1, test-scenario). Until they exist,
  use the gate as a dampener, not as the decision maker.
- Do not reuse the T56-only model (T86: 33/33 yes at runtime).

## Usage

```bash
python artifacts/goal/sanity-gate-runtime/predict.py --text "我沿庭院西侧退回服务巷，走进器材棚。"
```

Label source: T56/T60 assistant labels; packaged model is a probe, not a product
component.
