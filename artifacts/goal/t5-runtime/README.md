# T5 runtime fine-tune (T105)

Can fine-tuning on real runtime pairs improve the runtime distribution that
T100–T102 failed on?

- `sft-runtime.jsonl` — 40 T61 pairs (`facts` → accepted runtime prose), split by
  session: 21 train (n1/n2/n4), 19 test (n5/n6/n7).
- `train_eval.py` — 77M T5, full fine-tune, 6 epochs, lr 5e-4, max_len 512/200.
- Metrics: charF1 vs reference prose, mean length, in 85–100.

## Results (19 held-out runtime turns)

| arm | charF1 | mean len | in 85–100 |
| --- | --- | --- | --- |
| base | 0.281 | 20.2 | 0/19 |
| fine-tuned | **0.433** | **66.0** | 1/19 |

- Runtime fine-tuning lifts charF1 by 15 points and length from 20 to 66, but
  still short of 85 and only 1/19 in band.
- The gain is smaller than T66's (0.265→0.599 with 30 train rows); runtime
  references include state blocks and only 21 training pairs are available.
- Directionally: the runtime gap is trainable, not fundamental; it needs more
  runtime pairs or a larger model.

## Reading

- This is the first training evidence that runtime SFT helps at small scale; it
  supports the HPC plan (1.7B LoRA on runtime/T66 data).
- Absolute quality is low; do not present it as a runtime solution. charF1 is not
  blind-judged.
- Split is session-held-out (n5–n7 unseen), so the gain is not from seeing the
  same sessions.
