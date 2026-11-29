# Sanity gate / eventType transfer (T86/T87)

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

## EventType inference (T87)

Can eventType be inferred from text with a lexical classifier?

- Train: T56 11-class eventType, char TF-IDF on `event + personality`.
- Test: T56 held-out and T60 (32 neutral, 1 expected_danger).

| arm | T56 acc | T56 macro-F1 | T60 acc | T60 predicted |
| --- | --- | --- | --- | --- |
| balanced | 0.35 | 0.182 | 0.00 | severe_threat 19, death 10, other 2, injury 1, failure 1 |
| plain | 0.30 | 0.126 | 0.00 | severe_threat 23, death 8, other 2 |

- Even in-domain the classifier is weak (chance 0.09); on runtime it labels almost
  everything severe_threat/death and misses the one expected_danger row.
- T64's eventType gain assumes eventType is given; inferring it from text is a
  separate unsolved component. Do not use a lexical eventType classifier at
  runtime; use a model or explicit event tags.

## Artifacts

`artifacts/goal/sanity-runtime-transfer/{probe_transfer.py, probe-transfer.json,
probe_eventtype.py, probe-eventtype.json}`. T86, T87.

