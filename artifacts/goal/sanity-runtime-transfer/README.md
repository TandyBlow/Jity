# Sanity gate transfer: T56 events → runtime contexts (T86)

T60 found the runtime training view has 0 positives (32 no / 1 yes). Test what the
T56-trained update gate does on those runtime contexts.

- Train: T56 `split=train` (110 rows, 74 update-yes), char 1-3 gram TF-IDF on
  `event + personality`, balanced logistic.
- Test: T56 held-out (60, 24 yes) and T60 (33 real runtime recalc contexts, 1 yes).

## Results

| set | n | true yes | predicted yes | accuracy | majority |
| --- | --- | --- | --- | --- | --- |
| T56 test | 60 | 24 | — | 0.633 | — |
| T60 runtime | 33 | 1 | **33** | **0.03** | 0.97 |

- The gate fires on **every** runtime row (33/33), including the 32 that the
  assistant labeled "no update". Runtime accuracy collapses to 0.03.
- The failure is total, not marginal: no threshold below 1.0 would leave the
  single positive while silencing the negatives.

## Reading

- A T56-trained update gate cannot be used on runtime projections. The runtime
  input is a short action command, not an event description; the feature space
  and the base rate differ, and the gate defaults to "yes".
- Runtime use needs training on runtime negatives (T60 provides 32) and runtime
  positives (rare). Alternatively, only fire on discrete event types; do not
  learn the gate from authored events alone.
- T60's "0 positives" is therefore not just a data gap: the T56 gate would
  over-update at runtime, so a runtime-trained gate is required even if it can
  only learn "no update" first.

## Artifacts

`artifacts/goal/sanity-runtime-transfer/{probe_transfer.py, probe-transfer.json}`.
T86.
