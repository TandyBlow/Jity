# Mine third held-out world: inline vs structured input (T77)

Third test-only world, authored by a fresh assistant given only the product
`src` format and the world spec, blind to both input formats and to all earlier
outputs. Both arms are generated from the same 15 src rows.

- `mine.jsonl` — 15 src rows, world `mine` (mountain copper mine, early winter);
  protagonist 石川, NPCs 老贺/白露/小丁. Three rows per outcome label; 5 rows
  carry a second NPC clause. ASCII periods normalized to `。` before prompting.
- `inline-assembled.jsonl` — baseline pipeline (`build_line_prompts.py`).
- `structured-assembled.jsonl` — JSON record input (`build_structured_prompts.py`).
- `judge-H3.jsonl` + `judge-H3-map.json` — 30 blinded items (two arms mixed).
- `judge-H3-out-a/b.jsonl` — two independent judges; **30/30 verdict agreement**.

## Results (2026-11-30)

| arm | accept | length 85–100 | joint | reject types |
| --- | --- | --- | --- | --- |
| inline | 2/15 | 10/15 | 2/15 | fact 9, result 7, permission 4 |
| structured | **5/15** | 8/15 | **4/15** | fact 8, result 5, permission 0 |

- Structured input removes all permission rejects again (4 → 0) and doubles
  accept (2 → 5) and joint (2 → 4). Text scan: inline has 3 rows with speech
  insertions (「石川说…」), structured 0.
- Combined with T76 (ferry): structured 13/30 accept vs inline 8/30; joint
  10/30 vs 5/30. The format effect replicates on a world authored blind to it.
- This world is hard overall (inline 2/15); remaining rejects are fact/result:
  dropped clauses and detail distortions, not speech.

## Reproduction

```bash
python artifacts/goal/model-eval-newscene/build_line_prompts.py \
  --rows artifacts/goal/holdout3-mine/mine.jsonl --out .local/model-eval/prompts-H3-inline.jsonl
python artifacts/goal/model-eval-newscene/build_structured_prompts.py \
  --rows artifacts/goal/holdout3-mine/mine.jsonl --out .local/model-eval/prompts-H3-s.jsonl
python artifacts/goal/model-eval-newscene/gen_local.py \
  --prompts .local/model-eval/prompts-H3-inline.jsonl --out .local/model-eval/v3-H3-inline.jsonl
python artifacts/goal/model-eval-newscene/gen_local.py \
  --prompts .local/model-eval/prompts-H3-s.jsonl --out .local/model-eval/v3-H3-s.jsonl
python artifacts/goal/model-eval-newscene/assemble_lines.py \
  --rows artifacts/goal/holdout3-mine/mine.jsonl \
  --lines .local/model-eval/v3-H3-inline.jsonl \
  --out artifacts/goal/holdout3-mine/inline-assembled.jsonl
python artifacts/goal/model-eval-newscene/assemble_lines.py \
  --rows artifacts/goal/holdout3-mine/mine.jsonl \
  --lines .local/model-eval/v3-H3-s.jsonl \
  --out artifacts/goal/holdout3-mine/structured-assembled.jsonl
```

## Caveats

- n=15, one world, single seed; assistant judges, not human.
- Both arms use the same model and instruction prefix; only the settlement
  record format differs.
- The world is harsh for this model (2/15 inline); the format gain is relative.

Label source: assistant blind judges on outputs; src rows are authored test
inputs.
