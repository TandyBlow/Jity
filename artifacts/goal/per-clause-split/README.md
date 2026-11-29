# Per-clause splitting (T78)

The JSON-record arm (T76/T77) still drops the second NPC clause. Test whether
one prompt per clause, rewritten separately and joined, fixes coverage.

- Builder: `build_structured_prompts.py --per-clause` (20 prompts per world).
- Data: ferry 15 and mine 15 (5 multi-actor rows each).
- Judging: 30 blinded items, two independent judges; **agreement 26/30**.

## Results

| set | arm | judge A | judge B | consensus | length | joint (A) | reject types (A) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ferry | single record (T76) | 8 | 8 | 8 | 10 | 6 | permission 2, result 6, fact 6 |
| ferry | per clause | 11 | 7 | **7** | 10 | 7 | fact 4, result 3, permission 2 |
| mine | single record (T77) | 5 | 5 | 5 | 8 | 4 | fact 8, result 5, permission 0 |
| mine | per clause | 5 | 5 | 5 | 7 | 3 | fact 8, result 2, permission 1 |

- No gain over the single-record arm: ferry consensus 7 vs 8, mine 5 vs 5.
- Judge agreement drops to 26/30. The four ferry disagreements are all judge B
  rejecting for a missing NPC state clause ("漏老柴船上状态") that judge A does
  not count; they are rubric-boundary rows, not an arm effect.
- Per-clause rewrites often drop the actor name: e.g. mine hd3-006 second clause
  becomes 「他把换绳的时辰和在场人手记进台账」; joined after 石川's sentence,
  the NPC's action reads as the protagonist's — an attribution risk the
  single-record arm does not create.

## Reading

- Splitting without name anchoring moves the problem from "clause missing" to
  "subject ambiguous"; it is not a usable decomposition as implemented.
- The next variant should anchor each clause rewrite on its `角色` subject
  (e.g. require the record's 角色 as the sentence subject) and be confirmed on a
  world not used to design it. Do not tune further on ferry/mine.
- Single-record JSON input remains the recommended format (T76/T77).

Label source: assistant blind judges on outputs; src rows from T75/T77.
