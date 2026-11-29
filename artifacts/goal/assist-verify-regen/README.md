# Assistant-verified clause regen (T84)

Follow-up to T83: use independent assistants to find clause errors, then feed
the problem back to the 1.7B for a one-shot rewrite.

- `assist-checks.jsonl` — 25 clause rewrites with record + state; audited by two
  assistant agents (13 / 12).
- `assist-out-1/2.jsonl` — 5 flagged clauses (hd4-003#1, hd4-004#1, hd4-005#0,
  hd4-007#0, hd4-013#0), 20 OK. The independent audit catches the two errors
  the same-model self-check missed (hd4-004 遮挡矛盾, hd4-013 书房).
- `pav-salt.jsonl` — the 5 flagged clauses regenerated with the problem as
  feedback, merged with the 20 kept clauses and assembled.
- `judge-PV*.jsonl` — PA vs PAV on the 5 changed rows (10 items); two judges,
  **10/10 agreement** (a third pass also agreed with judge B 10/10).

## Results (5 changed rows)

| arm | accept (A/B) | length | joint | reject types |
| --- | --- | --- | --- | --- |
| PA (original) | 2 / 2 | 5/5 | 2 | fact 3 |
| PAV (assistant feedback + rewrite) | 2 / 2 | 5/5 | 2 | fact 3 |

- No net gain at row level: hd4-013 still says 书房, hd4-004 still contradicts
  the occluded row, hd4-003 is still rejected (its reason changed), and the two
  accepted rows stay accepted.
- The feedback is understood enough to change wording but not enough to fix the
  fact; the model re-invents details instead of following the correction.

## Reading

- Independent audit is necessary (5 errors found vs 0 by self-check), but a
  one-shot "上一版问题：…请重写" loop does not repair them.
- Clause repair needs stronger mechanisms: constrained decoding/editing against
  the record, a stronger teacher, training, or human edit. Do not claim the
  verify-and-regenerate loop as a fix.
- `clause_verify.py` + the assistant audit format are reusable for building
  such a repair set.

Label source: assistant auditors; judges assistant blind. src rows from T80.
