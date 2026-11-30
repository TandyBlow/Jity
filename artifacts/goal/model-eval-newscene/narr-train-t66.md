# narr-train-t66.jsonl — new-scene narration rows in training format

Source: `artifacts/goal/new-scene-narration/rows.jsonl` (T66). Three new worlds
authored by assistants from product `src` only (never from the pipeline):

- `sea` 15, `station` 15 -> `split: train` (30)
- `market` 15 -> `split: dev-E` (held-out world; keep out of training)

`facts` = the product `src` string verbatim; `prose` = the authored target
(86-94 chars, 85-100 band by design). No runtime reference prose was used.

Verification: consumer checker + blind review; 15/15 accepted after 4 fixes
(initial 11/15). `check_freetext` flags 24/45 `result_unbound` - natural free
prose wording, not label defects (see T66 README).

Training evidence on this data (77M T5, full fine-tune): T104 charF1 0.265 ->
0.599 on market (unseen world), blind FT 6/15 vs base 0/15 (two judges, 30/30);
T106 source ablation: t66-only market 0.547, t66+runtime 0.601 (blind not
confirmed). Runtime mix caution: adding T66 rows to runtime training hurt
runtime quality (T106, rt 4-8/19 vs both 1/19 under two judges).

Do not treat these targets as gold; they are assistant-authored, one author per
row plus blind reviewer.
