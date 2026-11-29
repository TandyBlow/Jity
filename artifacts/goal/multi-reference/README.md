# World-1 second references (T05)

Three world-1 points with a second reasonable reference (B) for the same fact
set. A is the existing N16 hand gold; B was written here with different
grouping and order, then checked with the N16 checker (0 problems).

| file | purpose |
| --- | --- |
| `w1_refs_b.json` | The three B references, each clause citing source fragments. |
| `multi_reference_eval.py` | Label agreement on common adjacent pairs, verbatim source-to-gold similarity for A/B, full-text ratio. |
| `summary.json` | Last run. |

Result: 19/31 common merge decisions agree (0.613); verbatim similarity moves
by 0.014 on average (max 0.02); full-text ratio 0.84-0.97. Grouping labels are
authorial; surface scores are stable. Combined with T02 (19/26): 38/57 = 0.667
agreement across the two sets.

Boundaries: B was deliberately varied; this is a demonstration set, not an
unbiased second-annotator sample. Three points, one world, single annotator.
