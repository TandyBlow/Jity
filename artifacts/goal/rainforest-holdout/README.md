# Rainforest held-out world (T73)

Test-only world authored after the T72 I45 pipeline (per-result-line rewrite +
deterministic state-sentence assembly) was fixed. Never train on these rows.

- `rainforest.jsonl` — 15 product-format `src` rows, world `rainforest`;
  protagonist 林越, NPCs 老岩/阿苗/陈博士. Every row has 结算结果 and 时间到了;
  all five outcome labels appear.
- `v3-rf-lines.jsonl` — 15 rewrites from Qwen3-1.7B page-v3 LoRA Q4_K_M
  (same model as the product candidate), temp 0.2, ctx 2048, one prompt per row.
- `v3-rf-assembled.jsonl` — `assemble_lines.py` output (rewrite + state
  sentences copied from src until 85 chars).
- `judge-rf-out.jsonl` — independent blind verdicts (two assistant judges,
  combined) judging fact/permission/result against src.

## Results (2026-11-30)

- Length 85–102; 14/15 in 85–100.
- Fact accept **9/15 (60%)**; rejects: result 3 (rf-002 漏北坡猎道, rf-008
  漏说服进展, rf-009 未呈现失败结果), fact 3 (rf-007 疼痛结果失真, rf-009
  编造猎道入口位置, rf-013 未说完写成说完), permission 2 (rf-012 代林越发言,
  rf-013 把阿苗的话安给林越).
- Joint (accept and length 85–100): **9/15 (60%)**.
- Compare: T72 I45 on T66 (3 dev worlds) 26/45 accept, 20/45 joint; the same
  45 rows re-judged in a blinded mixed pass (2026-11-30) give 23/45 and 17/45.
- Input granularity: T66 has one result clause per row, so pipeline I already
  used one prompt per row; rainforest rows often put two actor clauses in one
  `。`-joined segment and were rewritten by the same single-sentence template.

## Reproduction

```bash
python artifacts/goal/model-eval-newscene/build_line_prompts.py \
  --rows artifacts/goal/rainforest-holdout/rainforest.jsonl \
  --out .local/model-eval/rf-prompts.jsonl
# run prompts through llama-server/llama-cli as in T72; write .local/model-eval/v3-rf-lines.jsonl
python artifacts/goal/model-eval-newscene/assemble_lines.py \
  --rows artifacts/goal/rainforest-holdout/rainforest.jsonl \
  --lines .local/model-eval/v3-rf-lines.jsonl \
  --out artifacts/goal/rainforest-holdout/v3-rf-assembled.jsonl
```

## Caveats

- n=15, one world, single seed, temp 0.2; judge is assistant blind, not human.
- The pipeline is the same as I45; no multi-line splitting is exercised anywhere
  because T66 and rainforest each carry a single result segment per row.

Label source: assistant blind judges on outputs; src is authored test input.
