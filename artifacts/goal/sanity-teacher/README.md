# Sanity teacher seed (T22)

Bootstraps positive sanity labels where the real runs have none. For each of
the 33 unique T21 recalc events, the product's sanity instruction text is
rebuilt with the event context (character, initial personality, active change,
current sanity, turn input) and sent to a local Qwen3-4B-Instruct teacher
(temperature 0). Answers are checked structurally (owner set, integer 0-100).

**Teacher values are not gold.** They are distillation targets with clear
provenance (teacher + structural checks), recorded next to the product's
identity value.

## Results

| metric | value |
| --- | --- |
| prompts / parsed | 33 / 33 |
| teacher changed the value | 20/33 (16/27 train-run) |
| product model changed the value | 0/33 |
| delta range | -6 .. +32 |
| rows | `seed.jsonl` 33 (6 test-scenario); `train-seed.jsonl` 27 |

## Files

| file | purpose |
| --- | --- |
| `run_teacher.py` | Rebuilds prompts from T21 events, calls llama-server or llama-cli, writes `teacher-raw.jsonl`. |
| `build_seed.py` | Joins teacher values with events; writes `seed.jsonl` + `train-seed.jsonl` + summary. |
| `check_seed.py` | Invariants: range, personality present, flag/delta consistency, no test rows in train. |
| `seed.jsonl` / `train-seed.jsonl` | Teacher seed (all / train-run only). |
| `summary.json` | Last run. |

## How to use

- Train the sanity stage to emit `sanitySet` for exactly the paired owners, with
  teacher values as the target; evaluate against the structural constraints and
  on held-out stress turns.
- The 6 test-scenario rows are for evaluation only; never train on them.
- Acceptance still needs a real-run check: after training, run the 10 stress
  inputs and require at least one chain-consistent change; teacher imitation
  alone is not capability evidence.

## Boundaries

Prompt rebuilt from stored events: the settled-facts header is approximated by
the turn input, so this is not the exact product prompt. Single local teacher,
single sample per prompt, teacher-only labels; 33 unique contexts from one
world.
