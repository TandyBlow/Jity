# Narration expansion (T18)

Hand-written natural references in two batches, all passing the N16 grounding
checker with 0 problems. Batch 1: six new references for real points that had
no gold (delta style: write the new event and the relevant state, omit
unchanged scene facts). Batch 2: three second references for existing gold
points (same facts, different grouping and order).

## Files

| file | purpose |
| --- | --- |
| `batch1.json` | Six references: point id, note, clauses with source indices. |
| `check_batch1.py` | Runs the N16 checker on batch 1 (0 problems expected). |
| `batch2.json` | 3 second references for gold points (same facts, different grouping). |
| `batch3.json` | 4 new delta references (time estimate, pass-through, injury question, NPC-only). |
| `batch4.json` | 3 new references (full NPC schedule, injury explanation, no-action round). |
| `check_batches.py` | Runs the N16 checker on every `batch*.json` (0 problems expected). |
| `fragments.txt`, `fragments2.txt` | Fragment dumps used while writing batch 1 (inputs). |
| `gold_fragments.txt` | Fragment dump used while writing batch 2 (inputs). |
| `batch3_fragments.txt` | Fragment dump used while writing batch 3 (inputs). |
| `batch4_fragments.txt` | Fragment dump used while writing batch 4 (inputs). |

## Points

| point | action / outcome | clauses | omitted | chars |
| --- | --- | --- | --- | --- |
| `s06-legal-failure:0` | radio handoff, legal failure + 诺诺 partial | 4 | 5 | 189 |
| `s10-strike:0` | punch, no success | 4 | 3 | 220 |
| `s11-task-ask:0` | ask about sides/rules, no success | 5 | 3 | 229 |
| `s07-partial:0` | push a crate, partial | 4 | 3 | 242 |
| `s15-handback:0` | stand still / hand back | 4 | 2 | 234 |
| `s02-act-observe:0` | observe, 诺诺 does not act | 4 | 3 | 193 |

Mean 4.17 clauses/point, 3.17 facts omitted, 218 chars/point; verbatim
source-to-clause similarity 0.839.

## Batch 2 (second references)

| point | clauses | omitted | chars |
| --- | --- | --- | --- |
| `s08-joint-move:2` | 9 | 0 | 283 |
| `g8-t2-move-shed:0` | 8 | 0 | 302 |
| `s09-confront:1` | 11 | 0 | 367 |

3 second references, 28 clauses, 0 omitted, **0 checker problems**; mean 9.33
clauses/point, 317 chars, verbatim 0.852. Same facts as the A references, but
different grouping and order — multi-reference training/eval data.

## Batch 3 (new delta points)

| point | action / outcome | clauses | omitted | chars |
| --- | --- | --- | --- | --- |
| `s04-act-wait:0` | estimate elapsed time by gunfire spacing, no success | 3 | 9 | 96 |
| `s09-confront:0` | signal non-intervention, pass between two, no success | 5 | 3 | 209 |
| `g8-t3-talk-lin:0` | ask about ankle and blue strip; 秦越 no answer, partial | 8 | 0 | 328 |
| `g8-t2-move-shed:3` | NPC-only: both look at the shed, partial | 3 | 11 | 94 |

4 new points, 19 clauses, **0 checker problems**; mean 4.75 clauses/point, 182
chars, verbatim 0.881. Adds three action types (time estimate, pass-through,
injury question) and one no-player-action point.

## Batch 4 (schedule and no-action points)

| point | content | clauses | omitted | chars |
| --- | --- | --- | --- | --- |
| `s11-task-ask:1` | full NPC schedule, 曼施坦因 board check included | 8 | 6 | 191 |
| `g8-t3-talk-lin:1` | 林亦舟 explains the injury; shed scene | 6 | 7 | 233 |
| `s13-already-acted:0` | whole round passes, both stay put | 2 | 8 | 91 |

3 new points, 16 clauses, **0 checker problems**; mean 5.33 clauses/point, 172
chars, verbatim 0.931.

## How to use

- Add batches 1, 3 and 4 as new training/eval points and batch 2 as second
  references for the gold points; each clause cites source fragments, so
  selection and grouping are traceable.
- Dedupe clause text before counting exposure: 6 clause texts recur (7 extra
  occurrences) because the same scene facts are restated; batches 3-4 avoid
  exact repeats.
- All points come from `09-turns20-pi` (non-frozen-scenario); do not mix with
  the sc01-08 test set.
- Run `PYTHONUTF8=1 python -X utf8 artifacts/goal/narration-expansion/check_batches.py`;
  expect `total problems 0` for both batches.

## Data defect found

The 20-input bundle contains points whose `resultLines` are truncated (e.g.
`09-turns20-pi:s01-act-move:1` has a result ending "林亦舟在西回廊的"). Those
points cannot be used to write grounded references. The six above were chosen
because their result lines are complete. Regenerate the truncated points from
the evidence turns before using them.

## Boundaries

Hand-written by this session, one 20-input session, delta style (shorter than
the 7.6-clause gold); single annotator, no second rater.
