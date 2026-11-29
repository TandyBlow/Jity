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

## Reading

- The runtime distribution needs its own pipeline path: split `；` clauses (and
  strip metadata) before rewriting, then assemble. That is T101.
- Report pipeline claims by distribution: authored worlds (T66/salt) vs runtime
  (T100) differ by 30+ points.
- Do not present the salt 13/15 as runtime evidence.

Label source: assistant blind judges; src is real runtime facts (T61).
