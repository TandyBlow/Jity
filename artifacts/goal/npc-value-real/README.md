# Real-action NPC candidate sets (T65)

Purpose: S50's ranker is OOD at runtime because its training sets use long
self-descriptions while the runtime projection emits short template actions.
These 40 sets are built on real engine actions from the evidence runs: the real
action is candidate 1, two alternatives are authored around it, and all three
are scored on reasonableness, executability, task gain and risk.

## Source

`micro-workflow/evidence-*.json`, train-run turns only; NPC actions with
`source` in `micro`/`model`, structured `actorId` != protagonist, deduped by
(actor, action text). 40 sets sampled by hash across 30 files and 10 actors.
`context` holds the actor's initial personality, accumulated personality
changes, sanity, pending task goals, location and the turn situation
(179–321 chars).

## Labels

Candidate 1 is the real action verbatim; two alternatives were authored in the
same short template style, one clearly unreasonable (reasonable=1) and one
plausible. All three carry 1–5 scores and a one-clause reason. `choice` is the
best-reasoned candidate, which may be the real action or an alternative; the
real action is scored honestly even when it is not chosen. Source:
`real-action+assistant`.

## Checks

- Shared schema `pipeline/schemas/npc-value-real.json`: 40 rows, 120 candidates,
  scores 1–5, split 31 train / 9 test by source file, 0 problems.
- `check.py`: exactly 3 candidates, real action present verbatim, choice among
  candidates, at least one reasonable=1 and one plausible candidate, no
  duplicate candidate texts: 0 problems. The real action is chosen in 18/40
  sets; the reasonable=1 candidate is never chosen.

## Blind review

20 sets sampled by sha256(id); a fresh assistant saw only actor/goal/context
and the three candidate texts (A/B/C, order shuffled), and chose the best and
worst action. Agreement: best **16/20**, worst **20/20**. The four best-choice
disagreements (`nvr-005`, `015`, `021`, `022`) are two-candidate cases where the
author and the reviewer differ by preference, not by a prohibition.

## Add-data probe

`probe_add.py`: pointwise char LR, pick argmax candidate per set.

| train | real-template test (9) | base test (21) |
| --- | --- | --- |
| base only (79 sets) | 0.333 | 0.762 |
| base + real (110) | **0.889** | 0.667 |
| real only (31) | 0.667 | 0.095 |

Real-template data lifts real-template top-1 by +0.56 but costs base accuracy
−0.10; the two distributions trade off rather than compose. This is the
opposite of the T62/T68 add-data results (no gain), and supports mixing both
sources with an explicit distribution target.

## Boundaries

One world, one build; alternatives are authored, so the negative distribution is
not natural; the real action is a behavioural record, not a judgment of the
best move. The runtime projection supplies only short actions and a thin state,
so this set matches the action style but not the full runtime context.

## Use

- Train or evaluate a ranker with the real action present as a candidate; report
  how often the real action is chosen separately from ranking quality.
- Compare against `npc-value/` (long authored states); the delta is the
  template-vs-description gap S50 reported.

## Files

| file | purpose |
| --- | --- |
| `extract.py` | builds `.local/npc-value-real/input.jsonl` from the evidence runs |
| `rows.jsonl` | 40 candidate sets + `split` |
| `check.py` | structure checks; writes `rows.check.json` |
| `../pipeline/schemas/npc-value-real.json` | schema |
