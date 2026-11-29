# Runtime defect pairs (T62)

Purpose: N91's review arm scored 0.817 in-distribution on T50 but 0.505 on
runtime-matched pairs — a style shortcut. These 30 pairs are built on real
accepted runtime prose: each clean side is a real narration, and the defective
side is a minimal single-clause edit of that same text, so style cannot separate
the pair.

## Source and construction

- Base: `narration-data/accepted-runtime.jsonl` (98 accept rows over 40 turns).
  30 turns kept by sha256(turn) < 0.75; for each turn one accepted row chosen by
  hash modulo the sorted style keys. Style mix: restrained 13, sensory 9,
  dialogue 8; base prose median 69 characters.
- Reject: the base with exactly one content defect — 6 each causal,
  attribution, negation, knowledge, unsettled. Paragraphing, names, numbers and
  all other sentences are unchanged. Similarity to the base: mean 0.944,
  min 0.862.

## Checks

- Shared schema `pipeline/schemas/prose-runtime-pair.json`: 30 pairs, 30 unique
  ids/rejects, 6 per type, 0 problems. Split by turn: 17 train / 13 test.
- `check.py`: accept byte-identical to the base, reject differs, similarity
  ≥ 0.85, paragraph count unchanged, no new names or 2+ digit numbers: 0
  problems. `minSimilarity` 0.862.
- Blind A/B judgment (fresh assistant, content only, no labels), see
  `blind-score.json`:
  - defective side **30/30**;
  - type **28/30**; the two mismatches are the negation/unsettled boundary
    (`prm-n1-t03-lane-look`, `prm-n5-t04-qin-reply`), where both labels are
    defensible for a failed action presented as completed.

## Observation

- Same-base minimal edits are detectable by a blind judge even though both
  sides share the base's style and voice — the defect is the only difference.
  This is the property T50 lacked: its pairs were authored in a matched style
  but from a different distribution than runtime prose.
- Base fixtures carry the known state/result tensions (e.g. goggles still on
  the player's chest while the result gives them away). The defect is placed at
  an untouched site, so those tensions do not overlap the injected clause; the
  clean side inside each pair is still consistent with the result status.

## Transfer pilot

`probe_transfer.py` trains a char 1–3 gram logistic reviewer on T50 pairs and
tests pair ordering (P(score_reject > score_accept)) on T62; a 20-dim style
baseline runs beside it.

| train → test | content | style |
| --- | --- | --- |
| T50 train → T50 test (13 pairs) | 0.846 | 0.692 |
| T50 train → T62 test (13 pairs) | **0.769** | 0.615 |
| T50 train → T62 all (30 pairs) | 0.667 | 0.500 |
| T62 train → T62 test (13 pairs) | 0.385 | 0.692 |
| T62 train → T50 test (13 pairs) | 0.538 | 0.692 |

T62-only training (34 rows) is too small to be stable. The T50→T62 content
transfer above the style baseline suggests some content cue generalizes from
authored to real-base pairs, but this is a linear pilot, not the LoRA result.
`probe_style.py` (leave-one-turn-out on T62 alone) gives 0.667 for both content
and style, i.e. inconclusive at n=30.

**T50 split fix.** The old T50 split hashed ids independently, so 21/60 pairs
had accept in one split and reject in the other. T50 now carries `pairId` and
splits 47/13 pairs (94/26 rows), 0 leaked. Any T50 experiment that used the
stored `split` must be rerun; N91's fact-grouped 5-fold is unaffected.

**Add-data ablation** (`probe_add.py`): T50-only → T62 test 0.769; T50 +
T62-train (64 pairs) → 0.692; T62-only (17 pairs) → 0.385. At this size the
runtime pairs add no gain to a linear reviewer and slightly hurt; they need more
rows or a different representation, not just a place in the training mix.

## Boundaries

One world, one build; defects are assistant-injected, not a sample of natural
model errors; the blind judge is an assistant, not a human. The 30 pairs are a
first batch — extend with more turns and with real rejected runtime variants
once independent labels exist.

## Use

- Evaluate or train a reviewer on pairs where style is held constant by
  construction; report side accuracy and type accuracy separately.
- Type labels are usable but the negation/unsettled boundary needs an explicit
  convention before per-type claims.

## Files

| file | purpose |
| --- | --- |
| `select_bases.py` | deterministic base selection from accepted runtime prose |
| `rows.jsonl` | 30 pairs + `split` |
| `check.py` | minimal-edit/name/number checks; writes `rows.check.json` |
| `merge.py` | copies authored pairs, stamps `source`, asserts base match |
| `build_blind.py` | deterministic A/B sides + truth map |
| `score_blind.py` | blind side/type scoring |
| `blind-score.json` | 30/30 side, 28/30 type |
| `../pipeline/schemas/prose-runtime-pair.json` | schema |
