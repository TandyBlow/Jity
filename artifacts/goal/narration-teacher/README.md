# Teacher narration for program-constructed points (T23)

Real runs yield only 15 clean unique points (112 of 153 result rows are
truncated), so this pipeline builds points programmatically and uses a local
Qwen3-4B-Instruct teacher to write one paragraph each. Every sample must pass a
free-text check before it is kept.

## Pipeline

1. `synth_points.py` builds 60 harbor points from structured events (actor,
   action, outcome, location, other, item). Result lines and facts are rendered
   from the event, and action/location/item stay coherent.
2. `run_narration_teacher.py` asks the teacher for 80-200 chars, covering every
   result with its actor and action words, failure/partial spelled out, and no
   scenery, psychology, dialogue or new facts.
3. `check_freetext.py` rejects a sample if a result is unbound, a success
   sentence carries a failure cue, a sentence has <0.2 bigram grounding in the
   fragments, a name/number is not in the fragments, or the length is outside
   60-500.
4. Failed points are regenerated with the stricter prompt; `summarize.py` splits
   by action (堆沙袋 / 查看闸门 / 换电池 are eval-only) and reports cross-split
   similarity.
5. `build_sft.py` converts the kept samples to product-style SFT rows
   (`sft-teacher.jsonl`, prompt template mirrors `.local/narr-train/sft-v13.jsonl`).

## Results

| metric | value |
| --- | --- |
| points prepared | 300 (71 attempted) |
| kept samples | **69 / 71 attempted** (2 rejected for low grounding) |
| train / eval | 53 / 16 (split by action, no action on both sides) |
| length | mean 102.7, min 68, max 169 |
| outcomes | 29 success / 23 failure / 17 partial |
| unique texts | 69 |
| max cross-split similarity | 0.703 |
| real clean points available | 15 (112/153 result rows truncated) |

**Memory stop.** The 240-point batch (t061-t300) was stopped by the system memory
guard after 11 samples; those 11 passed and are merged. 229 prepared points have
no teacher text (the `pi` sub-thread is generating them on HPC). The real-point
result-line truncation we flagged has a root cause: `local/prompt.ts:229` slices
the joined settlement to 120 chars (independent audit, 2026-11-29).

## Cross-scene augmentation (for narration-data)

`scale-pairs-harbor.jsonl` converts the 69 kept samples to the narration-data
pair schema (`src` = player line + settlement results + facts, `tgt` = the
teacher paragraph). Suggested ablation: add the 53 train-session pairs to the
118 drill pairs, hold out the harbor eval pairs and the drill gold test; accept
only if the drill test does not regress and the harbor eval improves.

## Micro-model probe (T32)

A 0.86M char seq2seq trained from scratch on the 53 teacher pairs scores 0.357
charF1 on the held-out actions vs 0.693 for copy, with 0/16 check passes. The
1.7B LoRA gain does not transfer to this micro scale.

## Self-generated bulk (T33)

The B adapter generated the 229 unattempted points; 212 (92.6%) passed the same
free-text check. Split by action: 183 train / 29 eval. This is model-generated
self-training data, not teacher data and not gold. Arm C (base+teacher+self,
584 rows) reaches 0.904 harbor charF1 / 16 of 16 checks at 0.815 drill holdout
(T36).

## A/B result (T26)

Same base (Qwen3-1.7B), same LoRA recipe: A = 348-row base SFT, B = +53 harbor
teacher rows. Drill holdout charF1 0.798 → 0.803 (flat); harbor held-out-action
charF1 0.417 → 0.891, free-text check pass 0/16 → 13/16. Details in `T26-AB.md`.

The first pass with a laxer prompt kept 60/60 but included outcome
contradictions and invented scenery; the stricter prompt plus sentence
grounding removed them.

## Files

| file | purpose |
| --- | --- |
| `select_points.py` | Real-point ceiling: 15 clean unique points from 153 rows. |
| `clean-points.jsonl` / `clean-summary.json` | That selection. |
| `synth_points.py` | 60 program-constructed points. |
| `synth-points.jsonl` | The points (schema: playerLine, resultLines, factsText). |
| `run_narration_teacher.py` | Teacher runner (llama-server HTTP or llama-cli), `--only` for retries. |
| `check_freetext.py` | The free-text check. |
| `teacher-samples.jsonl` / `teacher-retry.jsonl` | First pass and retry raw samples. |
| `teacher-checked.jsonl` | 69 kept samples with `problems: []`. |
| `teacher-samples-batch2.jsonl` | 11 extra samples before the memory stop. |
| `rejected.jsonl` | 2 rejected samples and reasons. |
| `summarize.py` / `summary.json` | Split and stats. |
| `build_sft.py` / `sft-teacher.jsonl` / `eval-prompts.jsonl` | Product-style SFT rows and held-out prompts. |
| `scale-pairs-harbor.jsonl` | 69 pairs in `narration-data` format (point/session/src/tgt/source) for cross-scene augmentation. |
| `eval_product.py` | Baseline runner for the product GGUF (not yet completed). |
| `gen/{A,B}-{harbor,mist,holdout}.jsonl` | Raw generated texts and scores for review (no cluster paths). |
| `check_bulk.py` / `self-samples.jsonl` / `self-train.jsonl` / `self-eval.jsonl` / `self-rejected.jsonl` / `self-summary.json` | 212 self-generated samples (B adapter) that passed the free-text check; split 183/29; separate source. |
| `micro_probe.py` / `micro-probe-summary.json` | 0.86M char seq2seq learnability probe (T32). |

## Boundaries

Synthetic scene and teacher-written text; not gold. The checker verifies
grounding and result binding, not literary quality; no human rating yet. The
eval split is by action, not by world; use T02 mistport for cross-world tests.
