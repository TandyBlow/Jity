# State-context clause prompts (T82)

Hypothesis: PA's remaining fact errors are wrong locations/details in NPC
clauses (e.g. 白露 placed in the mine instead of the infirmary). Append the
source scene-state block (time, location, environment, who is present) to each
per-clause rewrite prompt.

- Builder: `build_structured_prompts.py --per-clause --anchor-subject --with-state`.
- Data: salt's 10 multi-actor rows; PA = T80 output, PAS = state-context arm.
- Judging: 20 blinded items (PA/PAS mixed), two independent judges, **18/20
  agreement**; state sentences judged for consistency, not required inclusion.

## Results (10 multi-actor rows)

| arm | accept (A/B) | length 85–100 | joint | reject types (A) |
| --- | --- | --- | --- | --- |
| PA (record + anchor) | **10 / 8** (consensus 8) | 6 | 6 | none |
| PAS (+ scene state) | **0 / 0** | 8 | 0 | fact 9, result 5, permission 2 |

- Appending the state block collapses acceptance to 0/10 in both judges. The
  model narrates the scene instead of the clause, adding time/location/
  environment details that are not in the settlement record (fact), and the
  result is often displaced (result) or reassigned (permission).
- Length improves (8/10 in band) but that is not a win: the extra text is
  unsupported.

## Reading

- Clause rewrite prompts should carry only the settlement record (and the
  subject anchor for multi-actor rows). Scene state is for the padding stage,
  not the rewrite prompt.
- The remaining NPC fact errors need clause-level verification or training, not
  more context. This is a negative result; PA stays the recommended variant.

Label source: assistant blind judges; src rows from T80.
