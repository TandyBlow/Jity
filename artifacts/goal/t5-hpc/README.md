# T66 1.7B LoRA on HPC (T109)

First HPC training run after the network block (job 284378 completed; base and
LoRA predictions fetched as data, scrubbed).

- Model: Qwen3-1.7B remote copy; LoRA r16, alpha 32, dropout 0.05, 8 epochs,
  lr 2e-4, batch 2, grad-accum 4, max-len 1024. Base arm is the same model with
  epochs 0.
- Data: `new-scene-narration/sft-t66.jsonl`; train 30 (sea+station), eval
  dev-market 15 (market, unseen world).
- Training log: steps 20–120 loss 0.752 → 0.0425 (30 rows, overfit expected).
- Metrics (`score_hpc_predictions.py`, char F1 vs target):

| arm | charF1 | mean len | in 85–100 |
| --- | --- | --- | --- |
| base (1.7B) | 0.724 | 107.4 | 4/15 |
| LoRA 8e | **0.795** | 97.9 | 4/15 |

- Blind check (interleaved base vs LoRA, 30 items, two judges, agreement 25/30):
  **base 4–7/15, LoRA 12–14/15** (A: 7 vs 14; B: 4 vs 12).

## Reading

- 1.7B base already formats the task (0.724) far above 77M base (0.265); LoRA
  adds +0.071 charF1 and moves length toward the band (107.4 → 97.9).
- Compare 77M FT (T104: 0.599, blind 6/15) — 1.7B base alone is stronger on
  charF1; the LoRA blind count is the quantity to watch.
- Single eval world, single target per row, 30 training rows; charF1 overlap
  is generous and the train loss shows memorization, so the blind verdict is
  the gate.

Files: `base-market.json`, `lora-market.json` (predictions + targets).
