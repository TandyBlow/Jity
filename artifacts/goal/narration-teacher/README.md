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

## Results

| metric | value |
| --- | --- |
| points | 60 |
| kept samples | **58** (2 rejected for low grounding) |
| train / eval | 43 / 15 (split by action, no action on both sides) |
| length | mean 104.2, min 68, max 169 |
| outcomes | 26 success / 18 failure / 14 partial |
| unique texts | 58 |
| max cross-split similarity | 0.703 |
| real clean points available | 15 (112/153 result rows truncated) |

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
| `teacher-checked.jsonl` | 58 kept samples with `problems: []`. |
| `rejected.jsonl` | 2 rejected samples and reasons. |
| `summarize.py` / `summary.json` | Split and stats. |

## Boundaries

Synthetic scene and teacher-written text; not gold. The checker verifies
grounding and result binding, not literary quality; no human rating yet. The
eval split is by action, not by world; use T02 mistport for cross-world tests.
