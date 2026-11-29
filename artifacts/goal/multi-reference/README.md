# World-1 second references (T05)

Three world-1 points with a second reasonable reference (B) for the same fact
set. A is the existing N16 hand gold; B was written here with different
grouping and order, then checked with the N16 checker (0 problems).

| file | purpose |
| --- | --- |
| `w1_refs_b.json` | The three B references, each clause citing source fragments. |
| `multi_reference_eval.py` | Label agreement on common adjacent pairs, verbatim source-to-gold similarity for A/B, full-text ratio. |
| `summary.json` | Last run on `w1_refs_b.json`. |
| `eval_batch2.py` | Same method against the T18 batch2 second references (3 gold points). |
| `summary-batch2.json` | Batch2 run plus the T05+batch2 band. |

Result: 19/31 common merge decisions agree (0.613); verbatim similarity moves
by 0.014 on average (max 0.02); full-text ratio 0.84-0.97.

T18 batch2 second references (3 points): 26/42 agree (0.619); verbatim delta
0.035 mean, 0.051 max; full-text ratio 0.72-0.92. T05+batch2 same-world band:
45/73 = 0.616. With T02 (19/26): 64/99 = 0.646.

Grouping labels are authorial across independent references; surface scores are
stable. Report the band beside every grouping arm.

Boundaries: B was deliberately varied; this is a demonstration set, not an
unbiased second-annotator sample. Three points, one world, single annotator.
