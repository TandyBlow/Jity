# Pipeline on real runtime facts (T100)

First evaluation of the narration pipeline on real runtime facts (T61), not
authored worlds.

- `rows.jsonl` — 40 real T61 turns; 35 have a standard settlement segment, 5 are
  skipped (no `这一回合的结算结果：…` marker). Settlement metadata (`涉及/去向/环境`)
  is trimmed before prompting.
- `prompts.jsonl` / `outputs.jsonl` — I45-style single-sentence rewrite per row
  (inline segment, one prompt), Qwen3-1.7B page-v3, chat endpoint.
- `assembled.jsonl` — joined rewrite + state padding.
- `judge-RT*.jsonl` — 35 blinded items; two judges, **34/35 agreement**.

## Results

| metric | value |
| --- | --- |
| length 85–100 | 31/35 |
| accept (A/B) | 9 / 10 |
| joint | 8/35 (23%) |
| reject types (A) | result 19, fact 13, permission 3 |

- On real runtime facts the pipeline accepts ~26%, vs 54% on T66 (I45) and 67%
  on salt (single record). Authored-world gains do not transfer to runtime.
- Length still holds (31/35); the failure is fact/result, dominated by dropped
  result clauses: 17 of the 40 runtime segments contain 2–4 `；`-separated
  clauses, and the single inline prompt loses them.
- 5 rows use a different settlement template and are not covered by the pipeline
  at all — a format gap for the runtime lane.

## Clause splitting on runtime segments (T101)

Split the trimmed runtime settlement segment on `；` into one prompt per clause
(48 prompts from 35 rows), assemble, and judge with two fresh judges.

| arm | accept (A/B) | length | joint | reject types (A) |
| --- | --- | --- | --- | --- |
| T100 single prompt | 9 / 10 | 31/35 | 8/35 | result 19, fact 13, permission 3 |
| T101 split clauses | **11 / 11** | 31/35 | **10/35** | result 18, fact 11, permission 0 |

- Splitting gives a small gain under the two original judges (accept 9–10 → 11,
  joint 8 → 10, permission 3 → 0, result 19 → 18; agreement 35/35), but a second
  judge pair on the same outputs scores the split arm at **8/35**. The accept
  range is therefore 8–11, overlapping T100's 9–10: the gain is within judge
  noise. Only the permission drop and length are stable.
- Runtime accept remains ~25–31%, far below authored worlds (T66 54%, salt 67%).
  The remaining failures are result/fact inside clauses; prompt surgery is not
  the lever — a stronger model or training is.
- Files: `prompts-split.jsonl`, `outputs-split.jsonl`, `assembled-split.jsonl`,
  `judge-RS*`.

## Reading

- The runtime distribution needs its own pipeline path: split `；` clauses (and
  strip metadata) before rewriting, then assemble. That is T101.
- Report pipeline claims by distribution: authored worlds (T66/salt) vs runtime
  (T100) differ by 30+ points.
- Do not present the salt 13/15 as runtime evidence.

Label source: assistant blind judges; src is real runtime facts (T61).
