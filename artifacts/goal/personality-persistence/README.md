# Personality persistence, replacement and recovery (T39)

Program-constructed sequences over the personality record model: add, replace
(with `supersedes`), remove, and recovery (a negative trait is deactivated
while a positive one remains). 24 rows = 6 characters x 4 scenarios.

`check.py` re-applies the operations and verifies the final active set and
supersede links; 0 mismatches. The recovery rows end with the negative trait
inactive.

## Use

- Regression fixtures for the personality state machine (persistence across
  turns, supersede history, removal/recovery).
- Structural only: it does not decide whether a change is narratively right.

## Files

| file | purpose |
| --- | --- |
| `build.py` | Generates the 24 sequences. |
| `rows.jsonl` | steps + final active set. |
| `check.py` | Re-applies operations and checks the final set. |
| `summary.json` | Counts. |
