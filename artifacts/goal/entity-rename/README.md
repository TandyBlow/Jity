# Entity-renaming probe (T01)

Research-only probe: do the semantic existence heads (env/info) depend on the
drill world's entity names, and does renaming augmentation buy invariance beyond
plain duplication?

## Method

- Data: `artifacts/goal/micro-workflow/semantic-existence.jsonl` (383 rows:
  env 220 = 55 pos / 165 neg; info 163 = 57 pos / 106 neg).
- Split by scenario group: `md5(rowId prefix) % 4 == 0` -> test 101 rows
  (env 52 = 15 pos; info 49 = 23 pos); the other 282 rows train. Groups never
  cross the split.
- Renaming: every character (14), bare item noun (68) and location (26) in the
  test text is replaced by a pseudonym of the **same character length**; two
  independent maps A and B. Labels are unchanged. Token lengths are identical
  before/after (0 rows over the 512 window).
- Head: MiniRBT-H256 (6 layers, hidden 256, max positions 512), one linear head
  per field, 15 epochs, batch 8, lr 2e-5, seeds 20261129/30, 20261201.
- Arms: `baseline` (original rows), `duplicate` (each row twice, same steps as
  augment), `augment` (original + map-A renamed copy). Test on original,
  renamed A and renamed B.

## Run

```bash
cd D:/others/Jity
PYTHONUTF8=1 python -X utf8 artifacts/goal/entity-rename/rename_probe.py
```

`summary.json` holds per-seed runs and the 3-seed aggregate. Report:
`design/research/T01-entity-renaming.md`.

## Result

HPC job 283128, 3 seeds, 512 tokens, 0 truncated rows. env baseline: 0.955
original / 0.962 renamed, 1.9% flips. info baseline: 0.919 / 0.912, 3.4% flips
(local replication: 0.884 / 0.918, 11.5% flips). The renaming augmentation arm
ties or loses to the same-size duplication control, so it is not adopted.
See `design/research/T01-entity-renaming.md`.

## Boundaries

Probe architecture retrained here, not the deployed ONNX checkpoint; synthetic
renaming; labels assumed preserved; info train positives are 34, below the
production 50/50 gate. The grouped split is fixed, not nested.
