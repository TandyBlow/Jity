# Sanity-update contract rows (T25)

Program-verified valid/invalid rows for the sanity update contract: the value
set must equal the personality-changed owners, values must be integers 0-100,
and owners must not repeat.

- 33 valid rows come from the real T21 recalc events (observed identity values).
- 231 invalid rows are single-rule mutations: `no_personality`,
  `missing_owner`, `out_of_range` (±), `non_integer`, `duplicate_owner`,
  `extra_owner`.

`check.py` re-derives every label with an independent validator (mirrors the
product's `readSanityValues`); 0 mismatches.

## Files

| file | purpose |
| --- | --- |
| `build.py` | Builds `rows.jsonl` from `sanity-recalc/events.jsonl`. |
| `rows.jsonl` | 264 rows: id, sourceEvent, owners, personality, sanities, label, violation. |
| `check.py` | Independent validator and label check. |
| `summary.json` | Counts by violation. |

## How to use

- Train a guard/classifier to reject chain-violating sanity updates, or use the
  rows as regression fixtures for the update stage.
- The valid rows are identity recalculations; the invalids are structural, not
  value-semantic. This set does not teach *when* sanity should change.

## Boundaries

Single world, 33 source contexts, program mutations only; no model output here
and no human rating. The validator covers the written contract, not the
unwritten value policy.

## Superseded in part (S35, 2026-11-29)

The semantic lane's S35 removed the pairing rule; sanity may change without a
personality change. The `no_personality` rows here are **legacy** and no longer
violations. Use `sanity-contract-v2/` (T30) for the current contract.
