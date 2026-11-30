# Real committed prose as runtime SFT targets (T107)

Question: for held-out runtime turns, is it better to train on assistant-authored
targets (T61) or on the runtime's own committed prose (98 accepted rows)?

- `sft-real.jsonl` — 49 accepted runtime prose rows over 20 turns (n1/n2/n4),
  styles restrained/sensory/dialogue; `prompt` = facts verbatim, `target` =
  committed prose; `split: train`.
- `test-real.jsonl` — the 19 T105 held-out prompts (n5/n6/n7); `target` = T61
  authored target (comparability with T105); `real` = committed variants for
  16/19 turns.
- Training: 77M T5, full fine-tune, 10 epochs, lr 5e-4, max_len 512/200.

## Results (19 held-out prompts)

| model | charF1 vs T61 target | realF1 (best variant) | mean len | in 85–100 |
| --- | --- | --- | --- | --- |
| T105 (T61 targets, 21 pairs) | **0.454** | **0.332** | 73.1 | 4/19 |
| T107 (committed prose, 49 rows) | 0.303 | 0.298 | 82.1 | 1/19 |

- Committed-prose training loses 15 charF1 points against the authored target
  and is slightly below on the real references; length moves toward the band
  (82.1) but only 1/19 in band.
- The T105 advantage is mostly overlap with the authored target style: on the
  real reference distribution both models sit near 0.30.

## Reading

- More rows (49 vs 21) of real prose do not train a better runtime narrator at
  77M; target source matters more than row count here.
- Committed prose is the product model's own output (self-distillation),
  shorter (mean 75 chars) and style-varied; it may teach style, not fidelity.
- Blind check on the same 19 prompts: see below.

## Blind check

Two independent judges on the 38 interleaved items (t105 vs real on the same 19
prompts), agreement 37/38: **T105 5/19 (A) and 6/19 (B); committed-prose model
0/19 under both**. The real-prose model is uniformly rejected, not a small
loss.
