# Ferry second held-out world (T75)

Second test-only world for the T72 pipeline. Authored by a fresh assistant given
only the product `src` format and the world spec, with no access to the pipeline,
prompts, or earlier outputs. Never train on these rows.

- `ferry.jsonl` — 15 `src` rows, world `ferry` (late-autumn river crossing);
  protagonist 许渡, NPCs 老柴/阿菱/孙会计. Three rows per outcome label; 5 rows
  carry a second NPC settlement clause. ASCII periods from the author were
  normalized to `。` before prompting.
- `v3-H2-lines.jsonl` — rewrites from Qwen3-1.7B page-v3 LoRA Q4_K_M,
  `/v1/chat/completions`, temp 0.2, max 200.
- `v3-H2-assembled.jsonl` — `assemble_lines.py` output.
- `judge-H2-out.jsonl` / `judge-H2-out-2.jsonl` — two independent blind judges;
  they agree on all 15 verdicts.

## Results (2026-11-30)

- Length 77–114; 9/15 in 85–100.
- Fact accept **6/15 (40%)**; joint **3/15 (20%)**.
- Reject types: permission 5 (all "许渡说，他…": the model voices the protagonist
  with a speech verb and no quoted content), result 4 (a settlement clause is
  dropped, mostly in the second actor clause), fact 2.
- Examples: hd2-009/hd2-010/hd2-012/hd2-015 all start the rewrite with
  「许渡说，他…」 although src contains no speech; hd2-011 drops 老柴's clause.
- Comparison: rainforest 9/15 joint (60%); T66 I45 re-judge 17/45 (38%); this
  world 3/15 (20%). World-level variance is large; 60% is not a stable level.

## Reproduction

```bash
python artifacts/goal/model-eval-newscene/build_line_prompts.py \
  --rows artifacts/goal/holdout2-ferry/ferry.jsonl --out .local/model-eval/prompts-H2.jsonl
python artifacts/goal/model-eval-newscene/gen_local.py \
  --prompts .local/model-eval/prompts-H2.jsonl --out .local/model-eval/v3-H2-lines.jsonl
python artifacts/goal/model-eval-newscene/assemble_lines.py \
  --rows artifacts/goal/holdout2-ferry/ferry.jsonl \
  --lines .local/model-eval/v3-H2-lines.jsonl \
  --out artifacts/goal/holdout2-ferry/v3-H2-assembled.jsonl
```

## Caveats

- n=15, one world, single seed; assistant judges, not human.
- Author was an assistant as well; authorship bias is reduced but not removed.
- The permission failures cluster on result lines that start `许渡：`; whether
  the colon triggers speech attribution is tested separately (input
  representation), not assumed here.

Label source: assistant blind judges on outputs; src is authored test input.
