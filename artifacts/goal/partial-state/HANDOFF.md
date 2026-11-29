# Handoff: env_partial seed (T11)

To the semantic lane. Program-constructed partial-state data; no product code
touched. The model evaluation is **pending** (the background probe was stopped
by the memory guard); do not cite model numbers.

## What is delivered

- `seed.jsonl`: 16 rows in the existence format. 6 `env_partial` positives,
  4 `env_success` positives, 6 `env_absent` negatives; 10 pos / 6 neg; no
  `环境=` marker in the text.
- `seed_check.py` / `seed-check.json`: counts and a lexical rule (0.938 acc /
  0.952 F1). The one error is ps14: a chart inspection with another actor's
  `只完成一部分` in the facts — the environment did not change. Keep it as a
  hard negative.
- `partial_eval.py`: W1 env head on all 16; then add the first 8 seed rows and
  test the last 8. Designed, not run.

## How to use

- Treat as program-constructed seed data, not real-run evidence; do not merge
  into the frozen scenario test set.
- Use it to train/validate `env_partial` recall; keep the real-run split
  untouched. The label rule is in `README.md`.
- When memory allows, run `partial_eval.py`; report partial recall, not only
  overall accuracy. If the seed improves held-out partial rows, scale it with
  real turns; if not, record the negative and use real partial states.

## Why the eval is pending

The background probe was stopped by the system memory guard while idle. Per the
guard's instruction it was not restarted. The seed and the offline check are
complete and committed; the model numbers are intentionally absent.
