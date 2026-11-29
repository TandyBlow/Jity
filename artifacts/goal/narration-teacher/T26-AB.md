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

Same-round retrain A2 (348 rows, seed 0), H (base+26 teacher, seed 0), B
(base+53 teacher, seed 0), S1 (base+53 teacher, seed 1):

| eval | A2 base | H +26 | B +53 s0 | S1 +53 s1 | C +53+self |
| --- | --- | --- | --- | --- | --- |
| drill holdout charF1 | 0.818 | **0.820** | 0.803 | 0.811 | 0.815 |
| drill holdout wordRatio | 0.740 | 0.737 | 0.709 | 0.732 | 0.746 |
| drill holdout coverage | 0.815 | 0.818 | 0.795 | 0.803 | 0.818 |
| drill holdout invented | 6.1 | 5.9 | 6.3 | 6.4 | 6.0 |
| harbor charF1 | 0.410 | 0.866 | 0.891 | 0.900 | **0.904** |
| harbor free-text check pass | 0/16 | 12/16 | 13/16 | 15/16 | **16/16** |
| harbor mean chars | 39.6 | 80.2 | 84.8 | 87.1 | 87.1 |

The older v13 adapter (previous round) scored 0.798 / 0.417 for reference.

Decision: the harbor gain replicates across two seeds and against a same-round
base (0.410 → 0.891/0.900). At 26 rows the gain is nearly complete (0.866) with
no holdout cost; 53 rows add +0.025 harbor at a small holdout cost (-0.007 to
-0.015). 26 rows is the better cost/benefit point at this data scale. The
self-augmented arm C (T36) reaches 0.904 / 16 of 16 checks at 0.815 holdout.

## Cross-world check (T28)

Same adapters on the 8 mistport points (different world, test-only): vs the
same-round base A2 (0.560), B scores 0.819 and S1 0.864, each winning 8/8. The
old v13 adapter scored 0.531. Details in `T28-AB-mistport.md`.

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
