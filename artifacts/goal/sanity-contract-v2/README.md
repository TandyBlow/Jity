# Sanity contract rows v2 (T30)

Under the S35 rule, sanity may change independently of personality. The only
remaining structural rules: the value set equals the requested owners, values
are integers 0-100, and owners do not repeat.

- 66 valid rows: the 33 observed recalcs plus 33 independent-change rows (a
  sanity value for a character with no personality change, now legal).
- 198 invalid rows: extra owner, missing owner, out-of-range (+/-), non-integer,
  duplicate owner.

`check.py` re-derives every label; 0 mismatches. Rows come from the T21 events;
no model output.

## Files

| file | purpose |
| --- | --- |
| `build.py` | Builds `rows.jsonl` from `sanity-recalc/events.jsonl`. |
| `rows.jsonl` | 264 rows: owners, sanities, kind. |
| `check.py` | Independent structural validator. |
| `summary.json` | Counts. |

## Relation to T25

T25 encoded the old pairing rule (sanity requires a personality change); its
`no_personality` rows are **legacy** and no longer violations. Use this v2 set
for the current contract; keep T25 only as a historical fixture.
