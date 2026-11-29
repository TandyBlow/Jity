# Clause self-verification (T83)

After PA, verify each clause rewrite against its record and regenerate flagged
lines (the pipeline recipe's suggested next step).

- `clause_verify.py` — `build` (record + scene state + rewrite → check prompt),
  `apply` (flagged → regen prompts + plan), `merge` (plan + regen outputs).
- Data: salt's 25 clause rewrites (PA arm).
- Verifier: the same Qwen3-1.7B page-v3 LoRA, temp 0.2, max 60.

## Results

- **25/25 rewrites judged OK**, zero regenerations.
- The two rows rejected by the independent T80 judges both pass the check:
  - hd4-004 (reject: 遮挡对象矛盾) → check OK for both clauses;
  - hd4-013 (reject: 地点错为书房) → check OK.
- Since nothing was flagged, the arm is identical to PA; there is no output to
  re-judge.

## Reading

- Same-model self-verification is too lenient: the checker misses exactly the
  fact errors the independent judges catch. It cannot serve as a gate or a
  regeneration trigger.
- Clause fact checking needs an independent verifier (assistant/human), a
  stronger model, or training. A same-size model reviewing its own output is
  not evidence of correctness.
- `clause_verify.py` remains useful as the scaffold for an independent checker
  (swap the verifier model/prompt); do not wire the self-check into the product.

Label source: model verifier; not gold. Compare against T80's independent judges.
