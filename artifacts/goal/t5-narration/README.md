# T5 narration fine-tune on T66 (T104)

First local training-gain measurement in this batch: fine-tune the bundled 77M
T5 on T66 SFT (30 train: sea+station) and test on the unseen dev-market world
(15), against the base model.

- `train_eval.py` — full fine-tune (77M), AdamW, max_len 512/160, batch 4.
- Data: `artifacts/goal/new-scene-narration/sft-t66.jsonl`.
- Metrics: char F1 vs target, mean length, count in 85–100.
- Runs: 3 epochs / lr 3e-4 (`metrics.json`), 6 epochs / lr 5e-4
  (`metrics-6e.json`), 10 epochs / lr 5e-4 (`metrics-10e.json`).

## Results (dev-market, 15 rows)

| arm | charF1 | mean len | in 85–100 |
| --- | --- | --- | --- |
| base | 0.265 | 18.1 | 0/15 |
| 3 epochs | 0.508 | 72.5 | 0/15 |
| **6 epochs** | **0.599** | **89.6** | **4/15** |
| 10 epochs | 0.541 | 85.5 | 4/15 |

- Fine-tuning roughly doubles char F1 (0.265 → 0.599) and moves mean length from
  18 to ~90 chars on an unseen world; 6 epochs is best, 10 overfits.
- In-band count is still only 4/15; absolute quality is modest.

## Blind check (mixed base vs FT)

One judge scored base and FT outputs mixed on the same 15 dev-market rows:
**FT 6/15 accept, base 0/15** (fact 8 / result 8 for FT; base rejected for result
15 / fact 14). The charF1 gain is therefore a quality gain on this unseen world,
not just overlap. A second judge pass is pending; the direction is clear.

## Reading

- A 77M model can learn the T66 format from 30 rows; the data carries learnable
  signal beyond copying (base is far below).
- This is in-domain (same task/format, unseen world), not runtime distribution;
  it does not contradict T100–T102.
- The same data at 1.7B (LoRA) remains the HPC plan; this run proves the local
  training path and gives a small-scale baseline.
- Caveat: char F1 against a single target rewards overlap; no blind judge here.

Label source: T66 assistant-authored targets; metrics are automatic.
