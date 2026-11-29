# Runtime cross-turn narration rows (T61)

Purpose: N91 asked for more runtime turns, cross-turn context, and prose whose
character names recur beyond the first sentence. These 40 rows are real runtime
turns with the previous turn's committed prose attached as context and freshly
authored targets.

## Source

`narration-data/points.jsonl`: turns t02–t08 of the six real runtime sessions
(n1, n2, n4, n5, n6, n7). `action` and `facts` are copied verbatim; `prev` is
the last two sentences of the previous turn's committed prose. Two candidate
rows were removed after review (see Verification): `nr-n6-t05-up-ladder` and
`nr-n7-t04-nono-answer`, leaving 40.

## Authoring

Three assistants wrote 14 rows each from `id/session/turn/prev/action/facts`
only; none read `points.jsonl` or the current turn's reference prose. Targets
are third-person, 2–3 paragraphs, 90–260 characters, and name at least one
character in a sentence after the first. Similarity to the reference texts:
max 0.458, mean 0.215 (difflib), so the targets are not paraphrases of the
reference.

## Checks

- Shared schema `pipeline/schemas/narration-runtime-ctx.json`: 40 rows, 40
  unique ids/prose, 0 problems. `split` by session: 20 train (n2, n5, n6) /
  20 test (n1, n4, n7); a dev holdout, not a new world.
- Deterministic `check.py`: lengths 90–128; no `玩家`/outcome labels; no
  sentence copied from `prev`; no invented 2+ digit numbers; name after
  sentence 1 on 40/40. Result binding/grounding is paraphrase-sensitive: 9 hard
  and 17 soft rows (soft = the failure cue is worded differently from the
  checker's cue list, e.g. 只做到一半、没有做完). The blind verdict, not this
  checker, is the acceptance gate.
- Blind review (fresh assistant, facts+prev+prose only, default reject when
  uncertain), see `verification.json`:
  - v1, 42 rows: 32 accept / 10 reject (invented micro-actions or occupancy,
    dropped partial outcomes).
  - 10 rows fixed minimally; v2: 8 accept / 2 reject.
  - 2 rows fixed again; v3: 0 accept / 2 reject. Both removed: one row's facts
    state block conflicts with the action (service-alley hatch vs tunnel end);
    the other's partial outcome had no supportable concrete rendering.
  - Final: 40 rows, 40/40 accepted.

## Observation

- The facts state block is the pre-turn settled state. Several turns' action
  text describes movement that the settlement did not record; the facts keep
  the old position. Concrete runtime cases:
  - `n2-t03-lane-rest`: input 「我离开器材棚，回到服务巷…」 was parsed as
    `move` with **destination = shed (the origin)**, so `positionSet` stays at
    the shed.
  - `n1-t04-yard-cross`: parsed as `move` with destination `west_arcade`, but
    no `lu` `positionSet` appears in any point of that turn.
  - `n1-t05/t07/t08`: movement clauses inside `communicate`/`assist`/`observe`
    actions are not modeled as movement; position stays in the west service
    alley.
  The authored prose does not assert the unresolved arrivals; it narrates only
  what the settlement supports. These are semantic/settlement gaps to report to
  the semantic lane, not fixed here.
- For turns with a partial or failed result, the natural cue often differs from
  the checker vocabulary; that is a property of free prose, not a label defect.

## Boundaries

One world, one build, no human gold; one author per row plus one blind
reviewer. The test split is by session, so it measures cross-turn
generalization only within the same world. Five rows have no settlement result
and exercise pure state narration.

## Use

- Train with and without `prev` to isolate the cross-turn gain; report the
  session-held-out score separately.
- Do not treat references as targets for these rows (targets are independent of
  `points.jsonl`).

## Files

| file | purpose |
| --- | --- |
| `extract_input.py` | builds `.local/narration-runtime-ctx/input.jsonl` (prev join) |
| `rows.jsonl` | 40 authored rows + `split` |
| `check.py` | deterministic smoke checks; writes `rows.checked.jsonl` / `rows.check.json` |
| `merge.py` | merges the three author shards, asserts inputs unchanged |
| `verification.json` | blind-review rounds, fixes, drops, final counts |
| `rows.check.json` | checker summary |
| `../pipeline/schemas/narration-runtime-ctx.json` | schema |
