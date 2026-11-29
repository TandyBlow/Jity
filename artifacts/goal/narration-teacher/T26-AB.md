# Narration A/B: base corpus vs base + teacher rows (T26)

Controlled training-gain test for the T23 teacher data.

- Arm A: the v13 adapter, trained on the 348-row base SFT corpus.
- Arm B: same base and schedule, trained on 401 rows = 348 base + 53 harbor
  teacher rows (`sft-teacher.jsonl`, train split only).
- Base Qwen3-1.7B, LoRA r16/alpha32, 5 epochs, lr 1e-4, max-len 1280; both arms
  trained/merged on the cluster.
- Eval 1: 58-prompt drill holdout (`sft-curve-holdout.jsonl`), unseen prompts.
- Eval 2: 16 harbor prompts whose action types (堆沙袋 / 查看闸门 / 换电池) never
  appear in training.
- Metrics: charF1 against the target, word order ratio, fact-word coverage,
  invented words, empty count; free-text check pass on harbor.

## Results

| eval | A (base) | B (base+teacher) |
| --- | --- | --- |
| drill holdout charF1 | 0.798 | **0.803** |
| drill holdout wordRatio | 0.708 | 0.709 |
| drill holdout coverage | 0.806 | 0.795 |
| drill holdout invented | 6.4 | 6.3 |
| harbor charF1 | 0.417 | **0.891** |
| harbor free-text check pass | **0/16** | **13/16** |
| harbor mean chars | 39.2 | 84.8 |

Decision: B wins the harbor eval (+0.474 charF1, 13/16 vs 0/16 constraint pass)
with no drill regression (+0.005 charF1, coverage -0.011).

## Cross-world check (T28)

Same adapters on the 8 mistport points (different world, test-only):
charF1 0.531 → 0.819, coverage 0.765 → 0.933, invented 9.0 → 4.8, 8/8 points
improve. Details in `T28-AB-mistport.md`.

## Reading

- The base model cannot handle the unseen harbor scene: 16/16 outputs fail the
  free-text constraints (too short, results unbound). Adding 53 teacher rows
  fixes most of them.
- The harbor eval targets are teacher-written; part of B's gain is imitating the
  teacher's style. The held-out action split and the flat drill holdout make
  memorization an unlikely full explanation, but this is not a human-quality
  result.
- Caveats: one synthetic world, one teacher, single seed, 16 eval items.

## Files

| file | purpose |
| --- | --- |
| `compare_t26.py` | Reads the four eval_lora outputs, scores harbor with the free-text check, writes `t26-summary.json`. |
| `t26-summary.json` | Sanitized summary (no cluster paths). |
| `sft-teacher.jsonl` | 69 rows; train split 53 used in arm B. |

Raw generations are published (texts only) in `gen/{A,B}-{harbor,mist,holdout}.jsonl`.
A same-round retrain of the A arm (348 rows, seed 0) is submitted so the two arms
no longer differ by training round; its result will be added when it lands.
