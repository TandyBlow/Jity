# Decision condition tags (T69)

Purpose: test whether a coarse semantic representation of the five decision
conditions transfers across worlds better than free text. These tags are an
input representation, not labels for decisions; the tagging did not see the
decision.

## Taxonomy

- `personality`: 1–3 of duty, caution, empathy, ambition, distrust, impulse,
  pragmatism.
- `sanity`: stable (clear/rested or ≥70), strained (tired/anxious or 40–69),
  impaired (<40, drunk, panicked, concussed).
- `task`: life_safety, deadline, resource, role_duty, none.
- `knowledge`: certain, uncertain, conflicting, missing.
- `experience`: success, failure, none (own/own-team outcomes only).

Tagged rows: 175 training candidates (T49 train 95 + T68 space/siege 80) in
`tags.jsonl`; 40 rig test rows in `tags-rig.jsonl`. Value counts:

| field | training | rig test |
| --- | --- | --- |
| sanity | stable 85 / strained 66 / impaired 24 | stable 16 / strained 24 |
| task | role_duty 53 / none 45 / life_safety 42 / resource 29 / deadline 6 | role_duty 17 / life_safety 10 / resource 6 / deadline 5 / none 2 |
| knowledge | certain 143 / uncertain 19 / missing 13 / conflicting 0 | certain 37 / uncertain 1 / missing 2 |
| experience | none 67 / success 60 / failure 48 | none 16 / failure 14 / success 10 |

Personality is multi-label (227 occurrences in training, 62 in rig); caution,
pragmatism and duty dominate. `conflicting` never occurred and `ambition` is
rare, so those values carry no usable signal.

## Probe

`probe_tags.py` (in `decision-grid-crossworld/`) trains a char input model plus
one-hot tags, leave-one-world-out over T68; `text` uses the concatenated
condition text, `tagsOnly` drops the condition text, `tagsPlusInput` uses input
chars + tags.

| held out | text | tagsOnly | tags + input |
| --- | --- | --- | --- |
| space | 0.525 / 0.507 | 0.500 / 0.497 | 0.475 / 0.473 |
| siege | 0.475 / 0.464 | **0.575 / 0.561** | 0.525 / 0.511 |
| rig | 0.350 / 0.324 | 0.350 / 0.326 | 0.350 / 0.326 |
| mean | 0.450 | **0.475** | 0.450 |

The tags help only on siege (+0.10) and do not move space (−0.025) or rig (0).
This is not a reliable representation fix at this granularity; the "eventType"
success in T64 does not automatically transfer to a five-field coarse taxonomy.

## Boundaries

Tags are assistant-authored with judgment calls (sanity band edges, task
category for time-pressured repairs, experience for witnessed rather than own
outcomes); the tagger re-read 20 rows per file and corrected two numeric-band
mistakes. Test rows were tagged without seeing decisions, so tags are an input
representation, not leakage. `conflicting` is unused.

## Use

- Reproduce the probe with `probe_tags.py`; do not treat tags as decision
  labels.
- If refining, split the coarse fields further (task sub-types, personality
  intensity, knowledge source) or learn the condition encoder; the current
  taxonomy is too blunt to close the cross-world gap.

## Files

| file | purpose |
| --- | --- |
| `tags.jsonl` | 175 training-condition tags |
| `tags-rig.jsonl` | 40 rig test-condition tags |
| `../decision-grid-crossworld/probe_tags.py` | leave-one-world-out tag probe |
| `../decision-grid-crossworld/probe-tags.json` | results |
