# Injury attribution/temporal add-data (T103)

Does 40 new targeted rows improve cross-world injury labels?

- `rows.jsonl` — 60 authored rows in two new worlds (高原牧场 / 海岛渔村):
  role 16, temporal 16, negation 14, pretense 14; 40 train / 20 dev; labels follow
  `injury-v1`; evidence is an exact substring; structural check passes.
- Probe: char TF-IDF + logistic per label, trained on T47 train; arm B adds the 40
  new train rows.
- Test: T47 held-out 60 and T55 cross-world 60 (test-only).

## Results (T55 cross-world, accuracy)

| label | base | + new data | delta |
| --- | --- | --- | --- |
| self_injured | 0.717 | 0.750 | +0.033 |
| other_injured | 0.217 | 0.183 | −0.033 |
| certainty | 0.883 | 0.883 | 0 |
| temporal | 0.950 | 0.950 | 0 |
| negated | 0.933 | 0.950 | +0.017 |
| hypothetical | 0.900 | 0.917 | +0.017 |
| severity | 0.650 | 0.650 | 0 |

- T47 held-out moves slightly up (self 0.783→0.800, severity 0.633→0.683), so the
  data is learnable in-distribution.
- Cross-world, only self_injured gains ~3 points (n=60, within noise); other_injured
  stays at the convention-confounded ~0.2; severity slips.
- No material cross-world gain from 40 targeted rows.

## Reading

- The bottleneck is not row count: attribution other_injured is a convention
  problem (T55 note), and severity needs a different representation.
- Do not add more of the same rows expecting cross-world gains; align the label
  convention or change the input representation first.
- The batch remains useful as in-distribution training/dev data (40/20).

Label source: assistant-authored, structurally checked. The full 12-row audit
flagged 4 rows, all real convention violations: other-injury rows carrying a
severity (`self=no` must have `severity=none`; 59/59 in T47), a healed injury
marked `self=yes`, and a past injury marked `self=yes`. Two rules from the T47
conventions were applied to the whole batch (19 label fixes): `self=no →
severity=none`; `temporal past/healed → self=no, severity=none`. A second
auditor pair missed some of these (11/12), so the stricter full pass is the
record. After fixes, the tracked sample is consistent; probe results above are
post-fix.
