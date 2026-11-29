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

## Mixed gate with runtime negatives (T88)

Can 27 runtime negatives (T60 `train-run`, all no-update) make the gate runtime-safe
without losing event detection?

| arm | train | T56 test acc | T60 test-scenario (6; 1 yes) | T64 (60; 52 yes) |
| --- | --- | --- | --- | --- |
| T56 only | 110 | 0.633 | predYes 6/6, acc 0.167 | predYes 60/60, acc 0.867 |
| T56 + 27 runtime negatives | 137 | 0.650 | **predYes 0/6, acc 0.833** | predYes 60/60, acc 0.867 |

- Adding runtime negatives silences the gate on held-out runtime rows (6/6 → 0/6 yes;
  accuracy 0.167 → 0.833) and does not hurt T56 or T64 accuracy.
- It also silences the single runtime positive (0/6), so nothing is detected: the
  gate learned a domain cue ("short action line → no"), not event discrimination.
- On T64 it still predicts yes for all 60 events, so the gate is not a real event
  detector; the T64 accuracy comes from the 52/60 positive base rate.

Recommendation: include runtime negatives in any runtime gate; runtime positives
remain missing, so the gate can only be trusted to stay silent, not to fire.

## Runtime positives (T94)

Add 20 assistant-authored runtime-format stress inputs (4 each severe_threat /
death / injury / loss / other; audit 20/20 OK) to the T88 mixed gate.

| arm | T56 test | T60 test-scenario (6; 1 yes) | T64 |
| --- | --- | --- | --- |
| T88 mixed | 0.650 | 0/6 yes, acc 0.833 | 0.867 |
| + 20 runtime positives | 0.633 | **1/6 yes, acc 1.0** | 0.867 |

- The gate now hits exactly sanity-003, the only true runtime positive, and keeps
  the 5 negatives silent; T64 unchanged.
- Caveat: 6 held-out runtime rows, 1 positive; authored positives, assistant
  audit. One hit is directional, not strong evidence.
- Repackaged in `sanity-gate-runtime/gate.joblib` (157 training rows).

## Held-out runtime positives (T95)

Train with positives set 1 (rp1, 20), test on an independently authored set 2
(rp2, 20 authored, audit 19/20; rp2-019 dropped as non-shock).

| test set | n | true yes | predicted yes | acc |
| --- | --- | --- | --- | --- |
| rp2 held out | 19 | 19 | **19** | 1.0 |
| T60 test-scenario | 6 | 1 | 1 | 1.0 |
| T56 held-out | 60 | 24 | 46 | 0.633 |

- Detection transfers across authors/situations; the gate still fires only on
  the single T60 positive.
- Both positive sets are the same style (first-person shock actions); real
  runtime distribution is untested, and T64 still gets 60/60 yes.
- Package retrained with both sets (176 rows, 39 positives).

## Real negatives trade detection (T98)

Label T61's 40 real actions (two assistants, 40/40 no-update), train on half,
test on the other half.

| arm | T61b held out (20, all no) | T60 test (6; 1 yes) | T56 |
| --- | --- | --- | --- |
| T95 | 15/20 yes, acc 0.25 | 1/6 yes, acc 1.0 | 0.633 |
| + T61a real negatives | **1/20 yes, acc 0.95** | **0/6 yes, acc 0.833** | 0.650 |

- Real negatives fix the T61 over-fire but silence the only T60 positive: no
  operating point separates them in this feature space.
- Do not ship either gate. Priority: real runtime positives > better
  representation > more negatives. T61's 40/40 no-update also confirms runtime
  sanity updates are rare.

## Artifacts

`artifacts/goal/sanity-runtime-transfer/{probe_transfer.py, probe-transfer.json,
probe_eventtype.py, probe-eventtype.json, probe_mixed.py, probe-mixed.json,
probe_runtime_pos.py, probe-runtime-pos.json, probe_runtime_pos2.py,
probe-runtime-pos2.json, probe_t61.py, probe-t61.json, probe_t98.py,
probe-t98.json, runtime-pos.jsonl, runtime-pos-verify.jsonl, runtime-pos-2.jsonl,
runtime-pos-2-verify.jsonl, t98-label-1.jsonl, t98-label-2.jsonl,
t98-label-out-1.jsonl, t98-label-out-2.jsonl}`. T86–T88, T94–T98.

