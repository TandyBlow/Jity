# Salt fourth held-out world: single record vs anchored split (T80)

Fourth test-only world for the narration pipeline, authored by a fresh assistant
given only the product `src` format and the world spec, blind to both arms.
This world deliberately carries 10 multi-actor rows and 5 single-actor rows.

- `salt.jsonl` — 15 src rows, world `salt` (coastal salt field, early winter);
  protagonist 何砚, NPCs 老麦/小季/曹姐. Five outcome labels, 23 labeled clauses;
  10 rows have two settlement clauses.
- `s-assembled.jsonl` — single JSON record per row (`build_structured_prompts.py`).
- `pa-assembled.jsonl` — anchored per-clause split
  (`--per-clause --anchor-subject`).
- `judge-H4.jsonl` + `judge-H4-map.json` — 30 blinded items (S/PA mixed).
- `judge-H4-out-a/b.jsonl` — two independent judges; **28/30 agreement**; rubric
  clarified: only the labeled settlement clauses count, state block not required.

## Results (2026-11-30)

| arm | accept (A/B) | length 85–100 | joint | reject types (A) |
| --- | --- | --- | --- | --- |
| S single record | 10 / 10 | 9/15 | 5/15 | result 4, fact 4, permission 2 |
| PA anchored split | **13 / 13** | 11/15 | **9/15** | fact 2 |

- On a world authored blind to both arms, anchored splitting wins: accept
  10 → 13, joint 5 → 9, permission 0, result rejects 0, fact 2.
- PA is now the best multi-actor configuration tested: 13/15 accept (87%),
  9/15 joint (60%), with all remaining rejects being single fact errors.
- S still carries the protagonist-speech and dropped-clause failures on
  multi-actor rows (e.g. hd4-003 S writes 「何砚说，明天再来…」).

## Reading

- Recommendation: single-record JSON for single-actor rows, anchored per-clause
  split for multi-actor rows. This is the first pipeline variant that is both
  format-fixed and multi-actor-fixed on a blind world.
- Caveats: n=15; the salt world is relatively easy for this model (S 10/15 vs
  mine 2/15 inline); assistant judges, not human; one model/seed.

## Reproduction

```bash
python artifacts/goal/model-eval-newscene/build_structured_prompts.py \
  --rows artifacts/goal/holdout4-salt/salt.jsonl --out .local/model-eval/prompts-H4-s.jsonl
python artifacts/goal/model-eval-newscene/build_structured_prompts.py \
  --rows artifacts/goal/holdout4-salt/salt.jsonl --out .local/model-eval/prompts-H4-pa.jsonl \
  --per-clause --anchor-subject
python artifacts/goal/model-eval-newscene/gen_local.py --prompts .local/model-eval/prompts-H4-s.jsonl --out .local/model-eval/v3-H4-s.jsonl
python artifacts/goal/model-eval-newscene/gen_local.py --prompts .local/model-eval/prompts-H4-pa.jsonl --out .local/model-eval/v3-H4-pa.jsonl
python artifacts/goal/model-eval-newscene/assemble_lines.py --rows artifacts/goal/holdout4-salt/salt.jsonl \
  --lines .local/model-eval/v3-H4-s.jsonl --out artifacts/goal/holdout4-salt/s-assembled.jsonl
python artifacts/goal/model-eval-newscene/assemble_lines.py --rows artifacts/goal/holdout4-salt/salt.jsonl \
  --lines .local/model-eval/v3-H4-pa.jsonl --out artifacts/goal/holdout4-salt/pa-assembled.jsonl
```

Label source: assistant blind judges on outputs; src is authored test input.
