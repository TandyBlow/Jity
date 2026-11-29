# Third-lane handoff index (2026-11-29)

Everything below is ready to apply or evaluate; no product component was
modified. Each item names the code, the evidence, and the acceptance check.

## For the semantic lane

| item | artifact | apply / check |
| --- | --- | --- |
| Support pairwise term | `artifacts/goal/support-hardneg/APPLY.md` | Add the pair loss to `train_support_head.py`; rule-first routing; retrain and run the existing parity gate. |
| 8-char goal-copy guard | `artifacts/goal/action-audit/GUARD.md` | Add the contiguous-span check to `taskGoalCopy`; use the five PASS fixtures. |
| Action realization | `artifacts/goal/action-realization/templates.json` + `structures.jsonl` | Slot-preserving templates + 39 hand references + 251 real clean texts; validator `validate_realizations.py`. |
| env_partial seed | `artifacts/goal/partial-state/seed.jsonl` | 16 program rows; model eval pending (memory guard); do not cite model numbers. |
| Task cross-turn | `artifacts/goal/task-cross-turn/task-cross-turn.jsonl` | 114 train-run supports with verifier labels; exclude 16 test-scenario rows. |
| Targets | `artifacts/goal/targets-corpus/targets-corpus.jsonl` | 94 train-run rows; model/program labels; exclude 19 test-scenario rows. |
| NPC actions | `artifacts/goal/npc-actions/npc-actions.jsonl` | 496 unique from 9,485 real events; category/targets/items + source + issues/error; 286 protagonist rows to exclude. |
| Subtasks | `artifacts/goal/subtask-corpus/subtask-corpus.jsonl` + `subtask-contract/` | 50 action-like goals as hard negatives; 459-row program-verified contract set (65 valid / 394 invalid) for owner/parent/copy/echo guards. |
| Protagonist intent | `artifacts/goal/intent-preservation/rows.jsonl` | 80 program rows (8 intents × 5 personas × kept/replaced); verb+object validator; encodes the S33 failure. |
| Open semantics | `artifacts/goal/open-semantics/rows.jsonl` | 60 program sentence/parse rows: negation, compound, condition, reference; marker/order validator. |
| Personality | `personality-corpus/` + `personality-contract/` + `personality-persistence/` | T29 84 guard rows (11 valid); T39 24 persistence/replace/remove/recovery sequences with a state-machine validator. |
| Sanity | `sanity-teacher/` + `sanity-recalc/` + `sanity-contract-v2/` + `sanity-policy/` + `sanity-real-s35/` | S35 allows independent sanity. Real old recalcs 257 (T21); 24 real S35 transitions, +1/-2 only (T34); teacher 20/33 (T22); probe 6.17 vs 9.50 (T24); v2 contract 66/198 (T30); 48-row design-range policy seed (T31, not validated). T25 legacy. |

## For the narration lane

| item | artifact | apply / check |
| --- | --- | --- |
| Cross-world set | `artifacts/goal/cross-world/` | Test-only mistport; run `cross_world_eval.py`; do not train on it. |
| Projection regressions | `artifacts/goal/cross-world/PROJECTION_FIXTURES.json` | Container-drop and multi-entity cases for `fact-projection.ts`. |
| Multi-reference protocol | `artifacts/goal/multi-reference/` | Report the second-reference band beside every grouping arm (64/99 agree; same-world 45/73). |
| Narration expansion | `artifacts/goal/narration-expansion/batch{1,2,3,4}.json` | 13 new points + 3 second refs, 88 clauses, 0 N16 problems; avoid the truncated `:1` points; dedupe 6 repeated clauses. |
| Synthetic-scene set | `artifacts/goal/synthetic-narration/` | **Train-only**; 4 points/19 clauses in a new scene, 0 N16 problems; use only to test transfer on mistport, never as eval. |
| Assistant teacher | `artifacts/goal/narration-teacher/me-teacher/` | 45 hand-written paragraphs (t072–t116), 45/45 pass; arm M (base+30) harbor 0.632/check 4-16, drill 0.824, mistport 0.776; below 4B, and the checker penalizes paraphrase. |
| Teacher narration batch 1+2 | `artifacts/goal/narration-teacher/` | 69 teacher (53/16) + 212 self (183/29). Same-round A2: harbor 0.410, drill 0.818; +26 → 0.866/0.820; +53 s0/s1 → 0.891/0.900 (check 13/15), drill 0.803/0.811 (T26). Mistport 0.560→0.819/0.864, 8/8 both seeds (T28). 0.86M probe fails (T32). C arm 0.904/16-16 harbor (T36). 0.5M tagger two seeds: harbor 0.599→0.781 / 0.545→0.792, drill E up (T37). `scale-pairs-harbor.jsonl` in narration-data format. |
| Scenario tags | `artifacts/goal/data-registry/scenario-tags.json` | Keep sc01-08 semantic test-only; proposed policy included. |
| Independent snow test | `artifacts/goal/independent-test/` | **Test-only**, built after development: 8 new points/actions, checker 0, maxSpan 10. Zero-shot: A2 0.446, M 0.738, S1 0.849, B 0.861, C 0.891. Rebuild another set after any tuning. |
| Permission isolation | `artifacts/goal/permission-isolation/` | Module-level purity test executed: 5 adversarial texts leave committed reads and packet byte-identical (1 test passed). Page/IndexedDB and exception paths still need the product suite. |

## 2026-11-29 parallel batches (T46–T54)

- **Rule-boundary audit**: `design/research/rule-boundary-audit.md`. Program rules still
  in the default path: movement regex + name override, CLAIM_WORDS sentence filtering,
  EVENT_VERBS narration gate, action category rules, NPC template candidates, settlement
  word-list stages, environment/information/result/projection rules, narration review/gate/
  best-of-n, and Python historical equivalents. Replace per capability; rules only as
  oracle/control.
- **Selection**: `artifacts/goal/narration-selection/` — 217 turns / 35 sessions, all
  independent labels (56 authored + 161 assistant-independent); `rows-silver.jsonl` is a
  coverage baseline only. Second-pass sample: exact 27/58, Jaccard 0.76–0.88; treat as noisy.
- **Review**: `prose-defects/` T46 is a structural baseline only; N89 shows no real-OOD
  transfer. `prose-complex/` T50 has 120 natural pairs (60/60, five error types ×12).
- **Semantic batches**: `open-action/` 120 inputs/194 actions; `npc-value/` 100 sets/400
  candidates; `decision-grid/` 24 scenarios × 5 conditions; `task-evolution/` 64 turns;
  `danger/` 160 rows (28 imminent); `injury-v1/` 360 rows; `injury-crossworld/` 60
  test-only (probe 0.759 vs 0.828 same-world; rule 0.463); `psyche-transition/` 120 rows
  (blind update 30/30, delta ±2 29/30; update probe 0.767 vs 0.600, delta regression no
  signal); `env-change/` 120 + 120 counterfactual rows (proposal-only 0.60 → 0.39
  after counterfactual design; pairwise event-proposal features 0.929, bag 0.39:
  the bottleneck is input representation, not labels); `subtask-validity/` 120 rows
  (blind label/update 32/32; four failure types each 30).
- **Narration batches**: `narration-planning/` 80 turns; `expression/` 120 pairs;
  `continuity/` 64 turns with 73 links; `narration-teacher/sft-bulk.jsonl` 188 accepted
  (scale run 207 train after action holdout).
- **Scale result**: 53/103/207 rows → harbor 0.891/0.851/0.719 (check 13/9/4 of 16);
  snow 0.861/0.920/0.899 (check 7/7/5 of 8). Non-monotonic: 103 is the snow peak, 207
  overfits the long-paraphrase style; same-world growth is not free.
- Shared validator/schemas: `artifacts/goal/pipeline/`.

## Shared

- Data registry: `artifacts/goal/data-registry/registry.json` (71 entries, sha256,
  isolation checks). Re-run `registry.py` after any data edit.
- Synthesis: `design/research/synthesis-2026-11-29-third-lane.md`.
- Do not train on any `test-scenario` row; do not treat proposer/model labels as
  gold; always report the rule baseline beside a support/target model.
- Independent audit (2026-11-29): the 58-row drill holdout overlaps the 161-input
  bundle in 15 rows (8 ids unresolved); both arms share it, so comparisons stand
  but it is not independent. Result-line truncation root cause is
  `local/prompt.ts:229` (120-char settlement slice).
