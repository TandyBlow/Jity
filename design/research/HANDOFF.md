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
| Subtasks | `artifacts/goal/subtask-corpus/subtask-corpus.jsonl` + `subtask-contract/` | 50 action-like goals as hard negatives; 459-row program-verified contract set (65 valid / 394 invalid) for owner/parent/copy/echo guards. |
| Personality | `artifacts/goal/personality-corpus/personality-corpus.jsonl` + `personality-contract/` | 18 clean of 29 by T16 flags; T29 guard rules leave 11 valid and yield 84 program-verified rows for prompt-echo/knowledge/name/length guards. |
| Sanity | `sanity-teacher/` + `sanity-recalc/` + `sanity-contract-v2/` + `sanity-policy/` | S35 allows independent sanity. Real 257 recalcs (T21); teacher 20/33 changed (T22); probe 6.17 vs 9.50 (T24); v2 contract 66 valid + 198 structural violations (T30); 48-row design-range policy seed from the user's table (T31, not validated). T25 is legacy. |

## For the narration lane

| item | artifact | apply / check |
| --- | --- | --- |
| Cross-world set | `artifacts/goal/cross-world/` | Test-only mistport; run `cross_world_eval.py`; do not train on it. |
| Projection regressions | `artifacts/goal/cross-world/PROJECTION_FIXTURES.json` | Container-drop and multi-entity cases for `fact-projection.ts`. |
| Multi-reference protocol | `artifacts/goal/multi-reference/` | Report the second-reference band beside every grouping arm (64/99 agree; same-world 45/73). |
| Narration expansion | `artifacts/goal/narration-expansion/batch{1,2,3,4}.json` | 13 new points + 3 second refs, 88 clauses, 0 N16 problems; avoid the truncated `:1` points; dedupe 6 repeated clauses. |
| Synthetic-scene set | `artifacts/goal/synthetic-narration/` | **Train-only**; 4 points/19 clauses in a new scene, 0 N16 problems; use only to test transfer on mistport, never as eval. |
| Teacher narration batch 1+2 | `artifacts/goal/narration-teacher/` | 71 attempted, 69 kept (53/16). A/B: harbor 0.417→0.891 (check 0/16→13/16), drill flat 0.798→0.803 (T26); mistport 0.531→0.819, 8/8 (T28). `scale-pairs-harbor.jsonl` gives the same 69 pairs in narration-data format for cross-scene augmentation. |
| Scenario tags | `artifacts/goal/data-registry/scenario-tags.json` | Keep sc01-08 semantic test-only; proposed policy included. |

## Shared

- Data registry: `artifacts/goal/data-registry/registry.json` (40 entries, sha256,
  isolation checks). Re-run `registry.py` after any data edit.
- Synthesis: `design/research/synthesis-2026-11-29-third-lane.md`.
- Do not train on any `test-scenario` row; do not treat proposer/model labels as
  gold; always report the rule baseline beside a support/target model.
