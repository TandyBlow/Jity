# Sanity value-policy seed (T31)

Program-constructed events labelled by the user's proposed sanity table
(2026-11-29): sanity = normal cognition/judgment/self-control, not action
success. Ranges are **design proposals, not validated parameters**.

| category | delta range | rows |
| --- | --- | --- |
| normal_failure | 0 | 8 |
| expected_danger | -2 .. 0 | 8 |
| sudden_severe_threat | -8 .. -3 | 8 |
| witness_major_death | -25 .. -10 | 8 |
| long_safe | +1 .. +3 (our instantiation of "slow recovery") | 8 |
| relieve_major_stress | +3 .. +10 | 8 |

Each row has the event text, current sanity, allowed range, one sampled delta
inside the range, and the applied new value (clamped 0-100). `check.py`
re-checks category -> range, delta in range, and the applied value; 0 problems.

## Use

- Implement/test the new sanity mechanism against these categories; the sampled
  delta is a target, the range is the acceptance band.
- Compare with the S35 observed changes (action-success-based, which the user
  rejected) to show the difference in event categories.
- Do not treat the numbers as validated; they are the current design proposal.

## Files

| file | purpose |
| --- | --- |
| `build.py` | Generates the 48 rows and sampled deltas. |
| `rows.jsonl` | The seed. |
| `check.py` | Independent range/value validator. |
| `summary.json` | Counts. |
