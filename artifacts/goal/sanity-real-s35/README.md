# Real sanity changes under S35 (T34)

The semantic lane's S35 run is the first real page evidence where sanity values
change. Extracted from `smoke-sanity3-extra6-20261129.json` (semantic branch,
commit `3ad3dcc1`), read via `git show` without checkout.

- 6 turns, 24 transitions across 6 characters; deltas are only `+1` (10) and
  `-2` (14) — exactly the programSanity rule (failure -2, care +1, danger
  partial -1; no -1 occurred in this run).
- Per character: chu 5, caesar 5, zhou 5, doctor 5, lu 3, nono 1.
- `summary.json` also stores the per-turn sanity sequence for every character.

This is a **rule-generated baseline**, not human/gold labels. It shows the
mechanism the user rejected (sanity tracks success/failure), and gives the
semantic lane a before/after baseline for the event-severity policy (T31).

## Files

| file | purpose |
| --- | --- |
| `extract.py` | Reads the smoke file via git show and emits transitions. |
| `transitions.jsonl` | 24 rows: turn, character, before/after/delta. |
| `check.py` | Delta/range invariants. |
| `summary.json` | Counts and per-turn sequences. |
