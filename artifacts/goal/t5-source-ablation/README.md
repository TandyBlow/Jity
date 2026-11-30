# T5 data-source ablation (T106)

Same base 77M T5 (`.local/models`), same optimizer (AdamW, lr 5e-4), three
training sources; evaluate every arm on both held-out sets.

- `t66`: T66 assistant-authored SFT train (30 rows, sea+station), 6 epochs.
- `rt`: runtime SFT train (21 pairs from 40 settled runtime rows), 10 epochs.
- `both`: t66 + rt concatenated, 8 epochs.
- Eval A: T66 dev-market 15 rows (unseen world, authored targets).
- Eval B: runtime test 19 rows (held-out sessions n5–n7, authored targets).
- Metrics: char F1 vs target, mean length, count in 85–100.

## Results (`matrix.json`)

| train \ eval | T66 dev charF1 / len / in-band | runtime test charF1 / len / in-band |
| --- | --- | --- |
| t66 | **0.547** / 97.3 / 0 | 0.393 / 66.7 / 0 |
| rt | 0.336 / 173.5 / 0 | **0.472** / 106.8 / 5 |
| both | **0.601** / 73.6 / 3 | 0.379 / 104.9 / 1 |

## Readings

- Each source is best on its own eval; cross-source transfer is asymmetric:
  t66→runtime 0.393 is usable, runtime→t66 0.336 with length blow-up 173.5.
- Adding runtime rows to T66 **helps** T66 eval (0.547→0.601, 0→3 in-band) but
  adding T66 rows to runtime **hurts** runtime eval (0.472→0.379, 5→1 in-band).
  The authored distribution dominates when mixed; runtime rows are the scarce
  source for runtime quality.
- Length follows the source: rt-only overgenerates on T66 (173.5); t66-only
  undergenerates on runtime (66.7).
- charF1 is single-target overlap; blind cross-source judging is in
  `judge-RS6*` (runtime arms) and `judge-AS6*` (T66 arms).

## Blind check (interleaved, 2 judges per set)

Runtime set (rt vs both, 38 mixed items): judge A rt 4/19 / both 1/19; judge B
rt 8/19 / both 1/19; a third pass rt 6/19 / both 1/19. All three put the mixed
model at 1/19; the charF1 drop (0.472→0.379) is a real quality drop, not overlap.

T66 set (t66 vs both, 30 mixed items): judge A 4/15 vs 4/15; judge B 3/15 vs
1/15. Agreement 26/30. The charF1 rise from mixing (0.547→0.601) does not show
in blind acceptance; t66-only is at least as good.

First pass was built arm-separated (invalid mixed design) and is superseded by
the `*m` sets.

Artifacts: `train_matrix.py`, `{arm}-on-{eval}-preds.jsonl`, `matrix.json`.
