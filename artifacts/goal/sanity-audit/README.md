# Sanity channel audit (T17)

Checks whether the recorded runs ever change sanity. They do not: 186 evidence
files, 14 characters, one distinct value per character, zero change events.
No sanity corpus is built from this data.

## Files

| file | purpose |
| --- | --- |
| `audit.py` | Scans all evidence snapshots and turn before/after sanity. |
| `sanity-audit.json` | Distinct values per character, change counts, placeholder transitions. |
| `stress-turns.jsonl` | 10 player inputs designed to lower/restore sanity; run with the acceptance driver and record before/after sanity. |

## Result

| metric | value |
| --- | --- |
| evidence files | 186 |
| characters with sanity | 14 |
| distinct sanity values per character | **1 each** |
| sanity change events | **0** |
| protagonist before/after turns | 643 |
| placeholder `—` -> value transitions | 1 (initialization, not a change) |

Initial values: lu 43, nono 58, fingel 51, chu 72, caesar 76, su 67, lin 29,
tang 38, zhou 46, qin 61, doctor 81, shen 41, tomiyama 79, manstein 84.

## Use

- Do not train or evaluate a sanity model on these runs; the duty is
  unexercised. Any claim of sanity capability would be unsupported.
- Build a stress scenario that actually reduces/restores sanity (real engine
  run) before creating a sanity corpus. `stress-turns.jsonl` is the first
  version: 9 pressure inputs and one recovery input, each with an expected
  direction. If the values still do not move, the sanity channel is unwired,
  not just unexercised.
- The registry records this as a data defect, not a dataset.

## Boundaries

One world, 186 files across builds; protagonist before/after only; the snapshot
field may be populated but never updated.
