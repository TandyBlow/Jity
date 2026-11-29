# env_partial seed (T11)

Program-constructed partial-state examples for the env existence head. The real
pipeline has few trainable `env_partial` positives (one at the last count); this
seed fills that shape in a second world (mistport), with verifiable labels.

## Files

| file | purpose |
| --- | --- |
| `seed.jsonl` | 16 rows in the existence format (`text`, `label`, `class`): 6 `env_partial` positives, 4 `env_success` positives, 6 `env_absent` negatives. No `环境=` marker in the text (markers are the label). |
| `partial_eval.py` | Trains the env head on W1 (220 rows); tests on all 16 seed rows; then adds the first 8 seed rows and tests on the last 8. 2 seeds. |
| `partial-summary.json` | Last run. |

## Label rule

`label=true` when the facts narrate a completed or partial environment change
(door opened, board pinned, lamp glass replaced, rope re-spliced, net freed,
cabinet opened). `label=false` when the action fails, is only looked at, or is
an item read with no environment change. Labels were hand-checked against the
same rule; the text never includes `环境=`.

## Offline check

16 rows: 10 pos / 6 neg; 6 partial, 4 success, 6 absent; 0 `环境=` leaks. The
lexical rule (fail cue -> false; `只完成一部分` -> true; `达到目的` + change
verb -> true) scores 0.938 acc / 0.952 F1; the one error is ps14 (a chart
inspection with another actor's partial result in the facts). The model
evaluation (`partial_eval.py`) was stopped by the memory guard and is pending;
do not cite model numbers until it runs.

## Use

- Treat as program-constructed seed data, not real-run evidence; do not merge
  into the frozen scenario test set.
- Use it to train/validate `env_partial` recall; keep the real-run split
  untouched.
- The `partial_eval.py` arms show whether W1 training detects mistport partials
  and whether 8 seed rows improve held-out seed rows.

## Boundaries

16 rows, one hand-authored world, single annotator; no engine run; the seed is
short-text and may not match real narrative distribution. Use as a supplement,
not a replacement for real partial states.
