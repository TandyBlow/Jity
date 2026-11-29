# Open-semantics parse rows (T38)

Program-constructed sentences with structured parses for five phenomena:
simple transfer, negation, compound intent, condition, and implicit reference.

- 60 rows: 12 per type. The surface is rendered from the parse, and `check.py`
  independently verifies act verbs/objects and order, the negation marker, the
  condition marker, and the pronoun/antecedent.
- 0 mismatches.

## Use

- Train/evaluate a semantic parser on negation scope, compound act order,
  conditional triggers and pronoun binding.
- The surface is template-like (not a natural corpus); labels are structural,
  not human interpretations. Use it as a parser regression set and as a seed
  for paraphrase expansion.

## Files

| file | purpose |
| --- | --- |
| `build.py` | Renders 60 sentence/parse rows. |
| `rows.jsonl` | surface + parse (acts, negation, condition, reference). |
| `check.py` | Surface-marker and order validator. |
| `summary.json` | Counts by type. |
