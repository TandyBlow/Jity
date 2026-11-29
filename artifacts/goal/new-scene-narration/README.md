# New-scene narration at 85–100 chars (T66)

Purpose: after N91's 4B run showed scale saturation on fact/permission
(0.6B→1.7B→4B), the stated next step is new scenes at the target length
(85–100 chars) rather than more short rewrites of the same scenes. These 45
rows are three new worlds written directly in the product `src` format.

## Source

Three new worlds, 15 points each, train-only:

- `sea` — 海雾渔村, protagonist 阿岚; NPCs 老盛/阿棠/小满.
- `station` — 山间气象站暴雪, protagonist 周叙; NPCs 老韩/阿真/老栾.
- `market` — 旧城夜市停电, protagonist 沈禾; NPCs 阿碧/老周/阿顺.

Each row: `action` (player input), `src` (product format: player line +
1–2 settlement results with outcomes + time + state), `tgt` 85–100 chars,
2 paragraphs. Outcome mix per world: success, partial, failure, impossible,
observation-only; movement, dialogue, items and other-character results.

## Checks

- Shared schema `pipeline/schemas/new-scene-narration.json`: 45 rows, 45 unique
  targets, `role=train-only`, 0 problems.
- `merge.py`: 15 rows per world, ids sequential, every `src` has a 结算结果
  segment and a time/state block, every `tgt` 85–100 chars: pass.
- `check.py` (consumer `check_freetext`): 24/45 hard reports, **all**
  `result_unbound`, 0 grounding reports. The strict checker requires the actor
  name, the action bigrams and a cue from its fixed list (没有成功/没能/失败/…)
  in one sentence; natural cues such as 没掰开、没够到、一拉就滑开 fail it. This
  is the same paraphrase sensitivity recorded in T58, so the checker is an
  advisory smoke test, not the acceptance gate.
- Blind review (fresh assistant, src+tgt only, default reject when uncertain):
  two samples (10 sea/market by hash, 5 station) — 11/15 accept; the 4 rejects
  were all support-axis additions in sea rows (`ns-sea-001/008/012/014`), with
  no invented names/numbers and no dropped or upgraded outcomes (completion
  15/15). After minimal fixes, a fresh review of those 4: **4/4 accept**;
  final 15/15.

## Boundaries

Assistant-authored scenes, no human gold; the worlds are invented for training
and must not be used as an eval set. The `src` facts are synthetic but in the
exact product projection shape. Failure cues are natural, so N91's strict
checker will reject part of the batch; rows passing the blind review are the
ones to keep.

## Use

- Add to `scale-pairs` training as new-scene targets at 85–100 chars; do not
  evaluate on these worlds.
- Compare with `synthetic-narration/` (4 points, train-only) and the drill-world
  data; the new worlds test whether the model can follow facts without the drill
  cast.

## Files

| file | purpose |
| --- | --- |
| `merge.py` | merges the three world shards, asserts lengths/src shape |
| `rows.jsonl` | 45 rows + `role=train-only` |
| `check.py` | consumer checker run; writes `rows.checked.jsonl` / `rows.check.json` |
| `rows.check.json` | checker summary (24 hard, 0 soft) |
| `../pipeline/schemas/new-scene-narration.json` | schema |
