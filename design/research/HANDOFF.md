# Third-lane handoff index (2026-11-30)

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
| Real-input open actions (T63) | `artifacts/goal/open-action-real/` | 50 real train-run inputs (290 unique) parsed independently (81 actions, 22 compound); program baseline 47 actions, 22/22 compound rows ≤1 action, 9 destination gaps, 28 target gaps; blind 20/20. |
| Conditions/reference actions (T81) | `artifacts/goal/open-action-condref/` | 40 inputs / 70 actions in two new worlds: conditions 25, reference 19, negated 11, hypothetical 16, compound 29; structural gate passes; full-coverage audit 29/40 first, 40/40 after three fix rounds. Assistant parses, independent audits; train/dev, not rule gold. |
| Real NPC candidates (T65) | `artifacts/goal/npc-value-real/` | 40 sets/120 candidates anchored on real engine NPC actions; real action judged best in only 18/40; blind best 16/20, worst 20/20; 31/9 split. Use as distribution anchor, not choice gold. |
| Scaled NPC candidates (T70) | `artifacts/goal/npc-value-scale/` | 80 sets/240 candidates (excluding T65 keys); real action judged best in only 10/80; scale-only held-out 0.882 (17 sets), base+scale 0.765, base-only 0.412; blind best 11/12, worst 12/12. Train for the target distribution. |
| Cross-world NPC candidates (T71) | `artifacts/goal/npc-value-crossworld/` | 60 test-only sets in 3 new worlds; T70 scale-only transfer 0.467, base 0.533, lexical baseline 0.567, chance 0.333; blind best 9/12, worst 11/12. Same-distribution 0.882 does not generalize. Pairwise 0.483 and hard pairs 0.483 (T85) still below lexical. |
| NPC pairwise objective (T85) | `artifacts/goal/npc-pairwise/` | Pointwise 0.467, pairwise **0.483**, hard-negative pairwise 0.483, lexical 0.567 (T70 train 63, T71 test 60). Inn favors learned arms (0.55 vs 0.40) but polar/ship favor lexical. The loss is not the bottleneck; change the representation next. |
| Personality | `personality-corpus/` + `personality-contract/` + `personality-persistence/` | T29 84 guard rows (11 valid); T39 24 persistence/replace/remove/recovery sequences with a state-machine validator. |
| Sanity | `sanity-teacher/` + `sanity-recalc/` + `sanity-contract-v2/` + `sanity-policy/` + `sanity-real-s35/` + `sanity-runtime/` | S35 allows independent sanity. Real old recalcs 257 (T21); 24 real S35 transitions, +1/-2 only (T34); teacher 20/33 (T22); probe 6.17 vs 9.50 (T24); v2 contract 66/198 (T30); 48-row design-range policy seed (T31, not validated); T60 runtime projection 33 real recalc contexts, independent 1/33 update (-2, test-scenario), training view 0 positives — baseline/calibration only. T25 legacy. |
| Sanity gate transfer (T86) | `artifacts/goal/sanity-runtime-transfer/` | T56-trained update gate on T60 runtime: **33/33 predicted yes**, accuracy 0.03 vs majority 0.97; T56 held-out 0.633. Runtime gate must be trained on runtime negatives or fire only on discrete eventType; do not wire the T56 gate into runtime. |
| Runtime-negative mixed gate (T88) | `artifacts/goal/sanity-runtime-transfer/` | T56 + 27 T60 train-run negatives: T60 test-scenario 6/6 → **0/6 predicted yes**, accuracy 0.167 → 0.833; T56 0.650; T64 0.867 unchanged but still 60/60 yes, and the single runtime positive is missed. Runtime gates should include runtime negatives and default to no-update; the 0.833 is silence, not detection. |
| Packaged sanity gate (T93) | `artifacts/goal/sanity-gate-runtime/` | Drop-in `gate.joblib` + `predict.py --text` (P(update), label). Rebuilt metrics: T56 0.633, T60 test 1/6 yes (1.0), T64 0.867. Use as a runtime dampener plus targeted runtime detection; S49 decides on wiring. |
| Runtime positives (T94) | `artifacts/goal/sanity-runtime-transfer/` | 20 authored runtime stress inputs (audit 20/20) added to the mixed gate: T60 test predicted yes 0/6 → **1/6 (exact sanity-003)**, accuracy 0.833 → **1.0**; T56 0.633; T64 0.867. Direction established on 6 rows/1 positive; needs more real positives and calibration. |
| Held-out runtime positives (T95) | `artifacts/goal/sanity-runtime-transfer/` | Train on rp1 only, test on independently authored rp2 (19 valid after audit): **19/19 detected**; T60 still 1/6 exact, accuracy 1.0; T56 0.633. Package retrained on 176 rows / 39 positives. But T97: on 40 real T61 actions the same gate fires 33/40 — not runtime-safe. |
| Gate over-fires on T61 (T97) | `artifacts/goal/sanity-runtime-transfer/` | Packaged gate on 40 real runtime actions (no sanity labels): **33/40 predicted yes** (magazine checks, walking, asking directions; P 0.5–0.64). The T60 6-row result does not generalize; synthetic positives taught "action line → yes". Do not ship the gate; retrain with T61-like real negatives. |
| Real-negative trade-off (T98) | `artifacts/goal/sanity-runtime-transfer/` | T61 real negatives (40/40 assistant no-update, train 20 / test 20): held-out T61 fire **15/20 → 1/20** (acc 0.95), but T60 positive **1/6 → 0/6** (0.833); T56 0.650. No operating point separates silence and detection; gate stays research-only, need real runtime positives. |
| NPC continuous plans (T96) | `artifacts/goal/npc-plans/` | 40 records in 2 new worlds (20 train / 20 dev): 120 plan steps, 52 collaboration links, 80 knowledge limits; structural gate passes; audit 12/14 first, 14/14 after fixing one duplicate-recent step and one contradictory condition. Assistant-authored, independently audited; not rule gold. |
| Cross-world psyche (T64) | `artifacts/goal/psyche-crossworld/` | 60 test-only rows in 3 new worlds (lighthouse/railway/desert); T56-train transfer: text-only 0.467/0.412 vs text+eventType 0.733/0.767; blind update 20/20, eventType 19/20, delta ±2 17/20. |
| EventType inference (T87) | `artifacts/goal/sanity-runtime-transfer/` | Text classifier on T56 eventType: held-out 0.30–0.35 (majority 0.09); on T60 runtime 0.00 accuracy, predicts severe_threat/death for almost all, misses the single expected_danger. T64's gain assumes eventType is given; lexical inference fails — use a model or explicit event tags. |
| Cross-world decisions (T68) | `artifacts/goal/decision-grid-crossworld/` | 120 test-only rows in 3 new worlds (space/siege/rig); T49-train transfer input-only 0.200/0.067 vs text+condition 0.458/0.465; per world 0.50/0.45/0.425. Free-text conditions transfer far worse than T64's discrete eventType. |
| Decision condition-flip (T89) | `artifacts/goal/decision-flip/` | T49 scenario-held-out: input+condition 0.84 with **5/5** variable-scenario predictions varying; input-only 0.20 with 0/5. In-domain conditions are genuinely used; cross-world failure is transfer, not condition neglect. |
| Cross-world decision flip (T90) | `artifacts/goal/decision-flip/` | T49→T68: full 0.542 with **24/24** scenarios varying predictions; input-only 0.200 with 0/24. Conditions are read cross-world but the mapping is wrong on ~46% of rows; next is condition-decision contrast, not another loss. |
| Decision field ablation (T91) | `artifacts/goal/decision-flip/` | Single-field T49→T68: personality 0.417, sanity 0.342, knowledge 0.325, experience 0.267, tasks 0.242, all 0.542, input 0.200. Personality/sanity carry most, tasks weakest, fields complementary; keep full condition text. |
| Field-dropout augmentation (T92) | `artifacts/goal/decision-flip/` | Negative: adding one-field-dropped copies lowers T68 accuracy 0.542 → 0.483 (predicted-variable 24/24 both). Destroying the strongest field (personality) during training hurts; design augmentation by field importance. |
| Condition tags (T69) | `artifacts/goal/decision-tags/` | 215 condition tags over 5 fields (personality/sanity/task/knowledge/experience), tagged without seeing decisions. Leave-one-world tagsOnly mean 0.475 vs text 0.450 (siege +0.10, space −0.025, rig 0). Input representation, not labels. |

## For the narration lane

| item | artifact | apply / check |
| --- | --- | --- |
| Pipeline recipe (T76–T80) | `design/research/pipeline-recipe-2026-11-30.md` | Copy-paste prompts/params: JSON settlement records for single-actor rows; anchored per-clause split for multi-actor rows. Salt 13/15 accept, 9/15 joint; ferry/mine gains; known limits and next steps. |
| Cross-world set | `artifacts/goal/cross-world/` | Test-only mistport; run `cross_world_eval.py`; do not train on it. |
| Projection regressions | `artifacts/goal/cross-world/PROJECTION_FIXTURES.json` | Container-drop and multi-entity cases for `fact-projection.ts`. |
| Multi-reference protocol | `artifacts/goal/multi-reference/` | Report the second-reference band beside every grouping arm (64/99 agree; same-world 45/73). |
| Narration expansion | `artifacts/goal/narration-expansion/batch{1,2,3,4}.json` | 13 new points + 3 second refs, 88 clauses, 0 N16 problems; avoid the truncated `:1` points; dedupe 6 repeated clauses. |
| Synthetic-scene set | `artifacts/goal/synthetic-narration/` | **Train-only**; 4 points/19 clauses in a new scene, 0 N16 problems; use only to test transfer on mistport, never as eval. |
| Assistant teacher | `artifacts/goal/narration-teacher/me-teacher/` | 45 hand-written paragraphs (t072–t116), 45/45 pass; arm M (base+30) harbor 0.632/check 4-16, drill 0.824, mistport 0.776; below 4B, and the checker penalizes paraphrase. |
| Teacher narration batch 1+2 | `artifacts/goal/narration-teacher/` | 69 teacher (53/16) + 212 self (183/29). Same-round A2: harbor 0.410, drill 0.818; +26 → 0.866/0.820; +53 s0/s1 → 0.891/0.900 (check 13/15), drill 0.803/0.811 (T26). Mistport 0.560→0.819/0.864, 8/8 both seeds (T28). 0.86M probe fails (T32). C arm 0.904/16-16 harbor (T36). 0.5M tagger two seeds: harbor 0.599→0.781 / 0.545→0.792, drill E up (T37). `scale-pairs-harbor.jsonl` in narration-data format. |
| Scenario tags | `artifacts/goal/data-registry/scenario-tags.json` | Keep sc01-08 semantic test-only; proposed policy included. |
| Independent snow test | `artifacts/goal/independent-test/` | **Test-only**, built after development: 8 new points/actions, checker 0, maxSpan 10. Zero-shot: A2 0.446, M 0.738, S1 0.849, B 0.861, C 0.891. Rebuild another set after any tuning. |
| Permission isolation | `artifacts/goal/permission-isolation/` | 2026-11-29: 5 adversarial texts + throwing-proxy projection/render exceptions leave committed reads byte-identical (2 tests passed). Offline engine suite 1396 passed / 17 skipped. Failure/session recovery 21 passed (narration engine throws 4×, recovery continues). Progress sync/lineage 40 passed / 4 skipped. IndexedDB backend (fake-indexeddb) write/read/abort/lease 1 passed. Edge 158 headless offline page shell: HTTP 200, DOM 8.9 s / load 10.3 s, 0 page errors, save server blocked. Real 1.7B turn: 143.1 s, first prose 12.7 s, 4 points, IDB revision 102/digest unchanged after reload, restored "已恢复本地存档", 0 errors. Semantic 0.6B path (`?narrationModel=semantic`, only 0.6B requested, ready 28 s): 220.9 s, 850–931 chars, fact-list copying and repeated paragraphs, "他没有成功" leak; still restores same digest. Mid-stream abort at 14.2 s (tab closed), reopen restores 1 committed point, digest 61ef…, “没有结算成功；已结算部分保留”. Two-browser partial: B restored A offline, diverged to c664… vs A 978…, both loops hit 240 s. Clean-fork run was stopped by the memory guard (dev server killed) and not restarted. |
| Runtime cross-turn (T61) | `artifacts/goal/narration-runtime-ctx/` | 40 real runtime turns (t02–t08 of 6 sessions) with `prev` = last two sentences of the previous committed prose; authored targets, blind 40/40; 20/20 by session; names after sentence 1 on 40/40; similarity to reference max 0.458 / mean 0.215. Train with and without `prev` for the ablation. |
| Runtime defect pairs (T62) | `artifacts/goal/prose-runtime-matched/` | 30 same-base pairs on real accepted runtime prose (6 per type); similarity mean 0.944 / min 0.862; blind side 30/30, type 28/30 (negation/unsettled boundary). Use for review training/eval; keep separate from natural rejected rows. |
| New-scene narration (T66) | `artifacts/goal/new-scene-narration/` | 45 train-only points in 3 new worlds (sea/station/market), targets 86–94 chars in product `src` format; consumer checker 24/45 `result_unbound` (natural failure cues not in its list); blind 15/15 after 4 fixes. For `scale-pairs` training, not eval. |
| Product model new-scene eval (T72) | `artifacts/goal/model-eval-newscene/` | 1.7B v3 on T66 new scenes: default 1/18 fact, 1/18 length; single-sentence rewrite + state assembly on all 45: **26/45 facts, 32/45 length, 20/45 joint (44%)**, permission 0; blinded re-judge 23/45 and 17/45; same-prompt rerun 22/45 and 16/45 (T74). The gain is from splitting rewrite from length padding, not from splitting result lines (T66 has one per row). Pipeline evidence, not product code. |
| Rainforest held-out (T73) | `artifacts/goal/rainforest-holdout/` | **Test-only**, world authored after the I45 pipeline; same single-sentence template: 9/15 facts, 14/15 length in 85–100, **9/15 joint (60%)**; permission 2. One-world high sample, not a stable level. Never train. |
| Ferry second held-out (T75) | `artifacts/goal/holdout2-ferry/` | **Test-only**, authored by an agent blind to the pipeline: 6/15 facts, 9/15 length, **3/15 joint (20%)**; two judges agree 15/15. Rejects: permission 5 (all 「许渡说，他…」 protagonist speech), result 4 (second NPC clause dropped), fact 2. World variance 20–60%; next test is input representation (drop the 「角色：」 colon), not a word-list patch. |
| Structured settlement input (T76) | `artifacts/goal/structured-input/` | JSON `{角色,结果,状态}` records replace the inline 「角色：结果」 form, instruction unchanged. Ferry: accept 6→8, joint 3→6, permission 5→2, 「许渡说」 0/15. T66 subset (39): 21→21 accept, 15→16 joint. Two judges 54/54. Third world confirms (T77); the second NPC clause is still dropped. |
| Mine third world (T77) | `artifacts/goal/holdout3-mine/` | **Test-only**, author blind to both formats; two arms from the same src: inline 2/15 accept, 2/15 joint, permission 4; structured **5/15 accept, 4/15 joint, permission 0**. Two judges 30/30. With ferry: 13/30 vs 8/30 accept. The format gain replicates; next is per-actor splitting. |
| Per-clause splitting (T78) | `artifacts/goal/per-clause-split/` | Negative: ferry consensus 7 vs single-record 8, mine 5 vs 5; judges agree only 26/30 (NPC-state boundary rows); split rewrites drop the subject, so NPC actions read as the protagonist's. Not adopted; single-record JSON stays. |
| Anchored per-clause (T79) | `artifacts/goal/anchored-per-clause/` | Each clause rewritten with its 角色 as subject: on the 10 multi-actor rows, accept **2/10 → 5/10**, result rejects 8 → 2, fact 4 → 5; length 6/10 both, joint 2/10 both. Two judges 18/20 with a clarified rubric (state block not required). Confirmed on the fourth world (T80). |
| Salt fourth world (T80) | `artifacts/goal/holdout4-salt/` | **Test-only**, author blind to both arms, 10/15 rows multi-actor: S single record 10/15 accept, 9/15 length, 5/15 joint; PA anchored split **13/15 accept, 11/15 length, 9/15 joint**, only fact 2; two judges 28/30. Recommended: single record for single-actor rows, anchored split for multi-actor rows. |
| State-context clause (T82) | `artifacts/goal/state-context-clause/` | Negative: append the scene-state block to each clause prompt. PA 8–10/10, PAS **0/10** (fact 9, result 5, permission 2); the model narrates the scene instead of the settlement. Keep state blocks for padding only. |
| Clause self-check (T83) | `artifacts/goal/clause-verify/` | Negative: same 1.7B verifier judges 25/25 clause rewrites OK, zero regenerations; it passes the two rows the T80 judges reject (hd4-004, hd4-013). Same-model self-check is not a usable gate; scaffold `clause_verify.py` is ready for an independent/stronger verifier. |
| Assistant audit + regen (T84) | `artifacts/goal/assist-verify-regen/` | Negative: assistant audits flag 5 of 25 clauses (including T80's two errors); one-shot feedback rewrite leaves row-level accept at **2/5 → 2/5** (hd4-013 still 书房, hd4-004 still contradictory). Audit finds errors; single-pass feedback does not fix them. Copy-then-edit also fails 0/5 (T99). |
| Copy-then-edit repair (T99) | `artifacts/goal/copy-edit-clause/` | Negative: copy the record then minimally edit per the audited problem — **0/5 fixed**. Known errors persist (书房, outermost-row contradiction, ice-block misassignment, unsupported 没有机会, "没去看"). Prompt-level repair exhausted; use constrained editing/training/human edits. |
| Pipeline on runtime facts (T100) | `artifacts/goal/pipeline-runtime/` | 35 real T61 turns with a standard settlement segment: I45 single-prompt pipeline gets 9–10/35 accept, **8/35 joint (23%)**, length 31/35; rejects result 19, fact 13, permission 3; 5 turns use another template. Authored-world gains do not transfer. |
| Runtime clause split (T101) | `artifacts/goal/pipeline-runtime/` | Split the runtime segment on `；` into 48 prompts: accept **11/11** under the original judges but **8/35** under a second pair — range 8–11, overlapping T100's 9–10. Only permission 3→0 and length 31/35 are stable. Prompt surgery exhausted; training/stronger model next. |
| Runtime verifier selection (T102) | `artifacts/goal/selector-runtime/` | Verifier trained on 144 authored outputs (LODO 0.53–0.67), best-of-3 over temp 0.2/0.7/1.0 runtime candidates: accept **6–14/35** across judges (A 7, B 6, replacement pair 14), overlapping split (8–11) and single (9–10). Judge variance dominates; selection cannot be ranked without a fixed panel or human eval. |
| Injury attribution add-data (T103) | `artifacts/goal/injury-extra/` | 60 authored rows (role 16, temporal 16, negation 14, pretense 14; 40 train / 20 dev). Full audit 8/12, all convention violations; 19 labels fixed by T47 rules (self=no→severity none; past/healed→self no). Char probe T47+40 on T55: self 0.717→0.750, other 0.217→0.183, severity 0.650→0.650. No material cross-world gain; convention/representation is the bottleneck. |
| Local T5 fine-tune (T104) | `artifacts/goal/t5-narration/` | 77M T5 on T66 (30 train), unseen dev-market (15): charF1 0.265 → **0.599** (6 epochs), length 18.1 → 89.6, 4/15 in band; mixed blind **FT 6/15 vs base 0/15**, two judges agree 30/30. A real quality gain; 1.7B LoRA remains the HPC plan. |
| Runtime T5 fine-tune (T105) | `artifacts/goal/t5-runtime/` | 21 runtime pairs train, 19 held-out sessions: charF1 0.281 → **0.454** (10 epochs), length 20.2 → 73.1, 4/19 in band; mixed blind **FT 5/19 vs base 4/19**, two judges agree 38/38. charF1 gain is mostly overlap/format; runtime quality still low. |
| Source ablation (T106) | `artifacts/goal/t5-source-ablation/` | Three 77M T5 arms: t66-only, runtime-only, both. T66 dev: both **0.601** > t66 0.547 > rt 0.336. Runtime test: rt **0.472** > t66 0.393 > both 0.379. Interleaved blind: runtime rt 4–8/19 vs both **1/19** (two judges; third 6/19), T66 t66 3–4/15 vs both 1–4/15. Mixing authored data into runtime SFT hurts quality; sources are asymmetric. |
| Real prose as SFT targets (T107) | `artifacts/goal/t5-real-prose/` | 49 accepted runtime prose variants (20 turns) as targets vs T105's 21 teacher pairs, same 19 test prompts: charF1 vs T61 target 0.303 vs **0.454**; vs real variants 0.298 vs 0.332; blind **T105 5–6/19 vs T107 0/19** (two judges, 37/38). Self-distilled prose is not a teacher-target substitute; row count is not the lever. |
| HPC 1.7B LoRA (T109) | `artifacts/goal/t5-hpc/` | Qwen3-1.7B LoRA r16 8e on T66 train 30, dev-market 15: charF1 0.724 → **0.795**, length 107.4 → 97.9, in band 4/15; interleaved blind **LoRA 12–14/15 vs base 4–7/15** (two judges, 25/30). The HPC training gain holds at 1.7B; job 284378. |
| Real-run capture batch 1 (T111) | `artifacts/goal/real-runs/` | 6 page-driven sessions, 31 turns, all COMPLETED, 0 failures; accepted 4.4–28.5 s, prose 54–128 chars. 10 turns annotated by 10 independent agents: parse action-count 0.6 / verb 0.702, NPC set 1.0, settlement label 0.7 / change 0.933, narration **0/10 accepted by both judges**, settlement judged 4–5/10. Four `地点id` placeholder position updates; settlement task prompts not exposed. |
| Compound source transfer (T108) | `artifacts/goal/open-probe-compound/` | Char n-gram probe on T81 authored (40) vs T63 real (50): authored→authored dev **0.750/0.839**; authored→real test **0.167** (predicts all 12 compound); real→real test 0.667 (12 rows, 2 positives); real 5-fold 0.82/0.80; real→authored 0.800/0.875. Authored data does not transfer to real inputs; real data transfers. |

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
  candidates; `decision-grid/` 24 scenarios × 5 conditions; `task-evolution/` 126 turns /
  16 sessions (expansion 2026-11-30, 94/32 split, 2 contested rows dropped);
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
- **Runtime cross-turn** (T61): `narration-runtime-ctx/` — 40 real runtime turns t02–t08
  of 6 sessions with `prev`; authored targets, blind 40/40 (first pass 32/42, 8/10 fixes,
  2 dropped); 20/20 by session; names after sentence 1 on 40/40. Found movement settlement
  gaps: `n2-t03` move destination=origin, `n1-t04` move without `positionSet`,
  `n1-t05/t07/t08` movement inside `communicate`/`assist`/`observe`.
- **Runtime defect pairs** (T62): `prose-runtime-matched/` — 30 same-base minimal edits on
  real accepted runtime prose, 6 per type; similarity mean 0.944 / min 0.862; blind side
  30/30, type 28/30 (negation/unsettled boundary). Pairs hold style constant by
  construction, unlike T50's authored style match.
- **Real open actions** (T63): `open-action-real/` — 50 real train-run inputs (290 unique)
  parsed independently: 81 actions, 22 compound, blind 20/20. Program baseline: 47 actions,
  3 rows without a protagonist parse, 11 `other`-only, 22/22 compound rows with ≤1 action,
  9 destination gaps, 28 target gaps.
- **Conditions/reference actions** (T81): `open-action-condref/` — 40 inputs / 70 actions
  in two new worlds: conditions 25, reference 19, negated 11, hypothetical 16, compound 29;
  full audit 29/40 first (reference over-labeling was 7 of 11 rejects), 40/40 after fixes.
  Assistant parses + independent audits; train/dev, not rule gold.
- **Cross-world psyche** (T64): `psyche-crossworld/` — 60 test-only rows in 3 new worlds;
  T56-train transfer text-only 0.467/0.412 vs text+eventType 0.733/0.767; blind update
  20/20, eventType 19/20, delta ±2 17/20. The eventType gain replicates cross-world.
- **Real NPC candidates** (T65): `npc-value-real/` — 40 sets/120 candidates anchored on
  real engine actions; the real action is judged best in only 18/40; blind best 16/20,
  worst 20/20; 31/9 split. Real actions are a distribution anchor, not choice gold.
- **Scaled NPC candidates** (T70): `npc-value-scale/` — 80 sets/240 candidates excluding
  T65 keys; real action best in only 10/80; scale-only held-out 0.882 (17 sets),
  base+scale 0.765, base-only 0.412; blind best 11/12, worst 12/12. Mixing base hurts the
  target distribution.
- **Cross-world NPC candidates** (T71): `npc-value-crossworld/` — 60 test-only sets in 3
  new worlds; T70 scale-only transfer 0.467, base 0.533, lexical baseline 0.567, chance
  0.333; blind best 9/12, worst 11/12. Same-distribution 0.882 is not generalization.
- **NPC pairwise objective** (T85): `npc-pairwise/` — pointwise 0.467, pairwise 0.483,
  hard-negative pairwise 0.483, lexical 0.567 (T70 train 63, T71 test 60). Inn favors
  learned arms (0.55 vs 0.40), polar/ship favor lexical. Loss is not the bottleneck;
  the representation is.
- **Sanity gate transfer** (T86): `sanity-runtime-transfer/` — T56-trained update gate
  fires on all 33 T60 runtime contexts (1 true yes), accuracy 0.03 vs majority 0.97;
  T56 held-out 0.633. Runtime gate needs runtime negatives or discrete eventType
  triggering; the T56 gate must not be wired into runtime.
- **EventType inference** (T87): same dir — T56 text classifier gets 0.30–0.35 in-domain
  (majority 0.09) and 0.00 on T60, predicting severe_threat/death almost everywhere.
  T64's eventType gain requires eventType as an input; lexical inference is not viable.
- **Runtime-negative mixed gate** (T88): same dir — adding 27 T60 train-run negatives
  makes the gate silent on held-out runtime rows (6/6 → 0/6 yes; accuracy 0.167 → 0.833)
  without hurting T56/T64 accuracy, but it also misses the single runtime positive and
  still predicts yes for all 60 T64 events. Silence, not detection.
- **Packaged sanity gate** (T93): `sanity-gate-runtime/` — `gate.joblib` + `predict.py`
  give P(update)/label for one runtime line; T94 metrics: T56 0.633, T60 test 1/6 yes
  (1.0, exact sanity-003), T64 0.867. S49 decides on wiring.
- **Runtime positives** (T94): `sanity-runtime-transfer/` — 20 authored runtime stress
  inputs (audit 20/20) lift the held-out runtime gate from 0/6 to **1/6 yes, accuracy
  1.0**, keeping 5 negatives silent; T56 0.633, T64 0.867 unchanged.
- **Held-out runtime positives** (T95): same dir — train on rp1, test on independently
  authored rp2: **19/19 detected** (one audited out), T60 still 1/6 exact (1.0), T56
  0.633; package retrained on 176 rows / 39 positives. Cross-author detection holds.
- **Gate over-fire on T61** (T97): same dir — the same gate predicts update for
  **33/40 real T61 actions** (routine checks/walking/asking; P 0.5–0.64). T95's
  runtime safety does not generalize; the package is a research artifact, not a gate.
- **Real-negative trade-off** (T98): same dir — T61 real negatives (40/40 no-update;
  train 20 / test 20) cut held-out T61 fire 15/20 → **1/20** but silence the T60
  positive (1/6 → 0/6). No separating operating point; collect real runtime positives
  before retraining.
- **NPC continuous plans** (T96): `npc-plans/` — 40 records, 2 worlds, 120 steps,
  52 collaboration links, 80 knowledge limits; 20 train / 20 dev; audit 12/14 first,
  14/14 after fixes. Assistant-authored + independent audit; not rule gold.
- **New-scene narration** (T66): `new-scene-narration/` — 45 train-only points in 3 new
  worlds, targets 86–94 chars in product `src` format; consumer checker 24/45
  `result_unbound` (cue vocabulary, not fact defects); blind 15/15 after fixes.
- **Product model on new scenes** (T72): `model-eval-newscene/` — 1.7B v3; default
  full input 1/18 fact, 1/18 length; single-sentence rewrite + state assembly on all 45
  T66 prompts reaches **26/45 facts, 32/45 length, 20/45 joint (44%)**, permission 0
  (blinded re-judge 23/45, 17/45); a final model polish (J) drops length to 6/45, so
  padding stays deterministic. The gain comes from splitting rewrite from length
  padding; T66 has one result line per row, so no multi-line split is involved.
- **Rainforest held-out** (T73): `rainforest-holdout/` — 15 test-only srcs authored
  after the I45 pipeline; same single-sentence template: 9/15 facts, 14/15 length
  85–100, **9/15 joint (60%)**; permission 2. One-world high sample.
- **Ferry second held-out** (T75): `holdout2-ferry/` — 15 test-only srcs by an author
  blind to the pipeline: 6/15 facts, 9/15 length, **3/15 joint (20%)**; permission 5
  (all 「许渡说，他…」), result 4 (second NPC clause dropped), fact 2. World variance
  20–60%; the 「角色：」 colon is the next input-representation test.
- **Structured settlement input** (T76): `structured-input/` — JSON records
  `{角色,结果,状态}` with the same instruction; ferry accept 6→8, joint 3→6,
  permission 5→2, 「许渡说」 0/15; T66 subset 21→21 accept, 15→16 joint; two judges
  54/54. The third world confirms it (T77). The second NPC clause is still
  dropped, so multi-actor splitting remains the next task-decomposition test.
- **Mine third world** (T77): `holdout3-mine/` — author blind to both formats;
  same src, two arms: inline 2/15 accept, 2/15 joint, permission 4; structured
  **5/15 accept, 4/15 joint, permission 0**; two judges 30/30. With ferry the
  format runs 13/30 vs 8/30 accept. Replicated format gain; remaining errors are
  dropped/distorced clauses, pointing at per-actor splitting.
- **Per-clause splitting** (T78): `per-clause-split/` — negative: ferry consensus
  7 vs 8, mine 5 vs 5; agreement 26/30 (NPC-state rubric boundary). Split
  rewrites drop the actor name, so joined NPC actions read as the protagonist's.
  Not adopted; single-record JSON remains the format.
- **Anchored per-clause** (T79): `anchored-per-clause/` — require each clause
  rewrite to use its 角色 as subject. On the 10 multi-actor rows: accept
  **2/10 → 5/10**, result rejects 8 → 2, fact 4 → 5; length and joint unchanged.
  Two judges 18/20 under a clarified rubric (state block not required).
- **Salt fourth world** (T80): `holdout4-salt/` — author blind to both arms,
  10/15 multi-actor. S single record: 10/15 accept, 5/15 joint. PA anchored
  split: **13/15 accept, 9/15 joint**, only fact 2; judges agree 28/30.
  Recommended pipeline: single record for single-actor rows, anchored split for
  multi-actor rows. Next: real-page wllama check and more worlds.
- **State-context clause** (T82): `state-context-clause/` — append the scene
  state block to each clause prompt: PA 8–10/10, PAS **0/10** (fact 9, result 5,
  permission 2). The model narrates the scene instead of the settlement; keep
  state blocks for padding only.
- **Clause self-check** (T83): `clause-verify/` — same 1.7B verifier marks 25/25
  clause rewrites OK (0 regenerations) and passes the two rows the T80 judges
  reject. Same-model self-check is not a gate; `clause_verify.py` is the scaffold
  for an independent/stronger verifier.
- **Assistant audit + regen** (T84): `assist-verify-regen/` — assistant audits
  flag 5 of 25 clauses (including T80's two errors); one-shot feedback rewrite
  leaves row accept 2/5 → 2/5. Audit finds errors, single-pass feedback does not
  fix them.
- **Copy-then-edit repair** (T99): `copy-edit-clause/` — copy the record, then
  minimally edit per the problem: **0/5 fixed**. Prompt-level repair exhausted;
  constrained editing, training, or human edits are the next mechanisms.
- **Pipeline on runtime facts** (T100): `pipeline-runtime/` — 35 real T61 turns,
  I45 single prompt + padding: accept 9–10/35, joint **8/35 (23%)**, length 31/35;
  rejects result 19 / fact 13 / permission 3. Authored-world gains do not transfer.
- **Runtime clause split** (T101): same dir — split `；` clauses into 48 prompts:
  original judges 11/11, a second pair 8/35; range 8–11 overlaps T100's 9–10.
  Only permission 3→0 and length are stable; prompt surgery exhausted.
- **Runtime verifier selection** (T102): `selector-runtime/` — verifier trained on
  144 authored outputs (LODO 0.53–0.67), best-of-3: accept 6–14/35 across judges,
  overlapping split and single; judge variance dominates, no rankable effect.
- **Injury attribution add-data** (T103): `injury-extra/` — 60 rows (role/temporal/
  negation/pretense; 40 train / 20 dev). Full audit 8/12; 19 labels fixed by T47
  conventions. T55: self +0.033, other −0.033, severity 0; T47 held-out slightly up.
  No material cross-world gain.
- **Local T5 fine-tune** (T104): `t5-narration/` — 77M T5 on T66 (30 train), unseen
  dev-market (15): charF1 0.265 → **0.599** (6 epochs), length 18.1 → 89.6; mixed
  blind **FT 6/15 vs base 0/15**, two judges 30/30. A real quality gain; 1.7B LoRA is
  still the HPC plan.
- **Runtime T5 fine-tune** (T105): `t5-runtime/` — 21 runtime pairs train, 19 held-out
  sessions: charF1 0.281 → **0.454**, length 20.2 → 73.1, 4/19 in band; mixed blind
  **FT 5/19 vs base 4/19**, two judges 38/38. charF1 gain is mostly overlap/format.
- **Source ablation** (T106): `t5-source-ablation/` — t66-only 0.547/0.393 (T66 dev /
  runtime test), rt-only 0.336/0.472, both 0.601/0.379. Interleaved blind: runtime
  rt 4–8/19 vs both **1/19** (three judges: 4, 8, 6 vs 1, 1, 1); T66 t66 3–4/15 vs
  both 1–4/15. Mixing authored data into runtime training hurts runtime quality;
  sources are asymmetric.
- **Real prose as SFT targets** (T107): `t5-real-prose/` — 49 accepted runtime prose
  variants vs T105's 21 teacher pairs on the same 19 prompts: charF1 0.303 vs 0.454
  (T61 target), 0.298 vs 0.332 (real variants); blind **0/19 vs 5–6/19** (two
  judges, 37/38). Self-distilled prose is not a teacher-target substitute.
- **HPC 1.7B LoRA** (T109): `t5-hpc/` — Qwen3-1.7B LoRA r16 8e on T66 (30 train),
  dev-market 15: charF1 0.724 → **0.795**, length 107.4 → 97.9; blind **LoRA
  12–14/15 vs base 4–7/15** (two judges, 25/30). First HPC run after the network
  block (job 284378); the training gain holds at 1.7B.
- **Real-run capture batch 1** (T111): `real-runs/` — 6 page-driven sessions,
  31 turns, 0 failures; 10 turns annotated by 10 independent agents. Narration
  0/10 accepted by both judges; settlement 4–5/10; parse action-count 0.6;
  four `地点id` placeholder position updates; settlement prompts not exposed.
- **Compound source transfer** (T108): `open-probe-compound/` — char probe on T81
  authored vs T63 real: authored→real test 0.167 (predicts all compound), real→authored
  0.80, real 5-fold 0.82. Same asymmetry on the semantic side; authored data
  miscalibrates the routing signal.
- **I45 reproducibility** (T74): `design/research/T74-i45-reproducibility.md` — same
  prompts rerun on the chat endpoint give 22/45 facts, 33/45 length, 16/45 joint;
  per-row verdict agreement 38/45. Raw `/completion` is off-distribution (echo/loops)
  and its arm is discarded. T66 has one result line per row, so T72's "per-line"
  framing is corrected: the gain is splitting rewrite from length padding, not
  multi-line splitting. Report pipeline scores as a band (22–26 accept, 16–20 joint).
- **Cross-world decisions** (T68): `decision-grid-crossworld/` — 120 test-only rows in 3
  new worlds (space/siege/rig); T49-train transfer input-only 0.200/0.067 vs
  text+condition 0.458/0.465 (per world 0.50/0.45/0.425). Free-text conditions transfer
  far worse than T64's discrete eventType.
- **Decision condition-flip** (T89): `decision-flip/` — T49 scenario-held-out: full
  0.84 with 5/5 variable-scenario predictions varying; input-only 0.20 with 0/5.
  In-domain conditions are used; cross-world failure is a transfer problem.
- **Cross-world decision flip** (T90): same dir — T49→T68 full 0.542 with 24/24
  scenarios varying predictions; input-only 0.200 with 0/24. Conditions are read but
  the mapping is wrong on ~46% of rows; target the mapping next.
- **Decision field ablation** (T91): same dir — personality 0.417, sanity 0.342,
  knowledge 0.325, experience 0.267, tasks 0.242, all fields 0.542, input 0.200.
  Personality/sanity carry most of the signal, tasks weakest, fields complementary.
- **Field-dropout augmentation** (T92): same dir — negative: one-field-dropped copies
  lower T68 0.542 → 0.483. Destroying the strongest field during training hurts;
  design augmentation by field importance.
- **Condition tags** (T69): `decision-tags/` — 215 condition tags (5 fields), tagged
  without decisions; leave-one-world tagsOnly mean 0.475 vs text 0.450, siege +0.10,
  space/rig 0. Coarse taxonomy is insufficient; a finer or learned condition encoder is
  needed.
- **Scale/source result** (4B source = clean run 283264; 283263 file damaged):
  53 rows harbor 0.891/13-16, snow 0.861/7-8; +assistant45
  0.859/16-16, 0.940/8-8; +4B45 0.829/9-16, 0.913/7-8; mixed 138 0.854/15-16, 0.925/7-8;
  +4B154 0.719/4-16, 0.899/5-8. Assistant rows are the fidelity anchor; 4B scale peaks
  near 103 then overfits.
- **Selection probes**: char bag / structured linear lose to keep-all (turn F1 0.58/0.60
  vs 0.617); gradient boosting over structured+session features reaches unit F1 0.823 /
  turn F1 0.805 in 5-fold session CV (every fold > keep-all). N91 1M tagger: unit F1
  0.645 vs keep-all 0.487; authored 0.765/0.812, runtime-silver 0.315/0.548. Labels are
  usable, but 93% of units are clauses and cannot map to runtime facts.
- **N91 adoption/limits**: planning order head tau 0.398 < display 0.673 (paused);
  expression style LoRA works but fabricates facts; T50-only LoRA 0.817 but runtime
  matched pairs 0.505, T46 addition hurts. N91 asks for more runtime turns, cross-turn
  context, and names beyond the first sentence.
- **S48–S50 adoption**: decision-grid 43k LR 20/25 scenario-held-out and browser
  `protagonistModel=lr`; T56 MiniRBT update 0.761, gate yes/no in browser; npc-value LR
  top-1 15/21 and `behaviorRank=lr`. All are opt-in arms; runtime projections are OOD, so
  the numbers do not prove product quality. T56 eventType + interval probe reaches
  0.867/0.783, so S49's chance-level severity head is an input-representation gap.
- **Psyche deltas**: update probe 0.767 vs 0.600. Added 50 negative rows (now 72 zero /
  30 positive / 39 small-neg / 29 large-neg); interval macro-F1 stays 0.43 (LR 0.567 acc,
  GBM 0.483). Negative-bin blind agreement 16/20; exact magnitude remains unreliable.
- **Offline tests (2026-11-29)**: `artifacts/goal/permission-isolation/` has 2 purity
  tests passed (adversarial + exception proxies) and the offline world-engine suite
  1396 passed / 17 skipped. Page/IndexedDB and real streaming-model exception still open.
- Shared validator/schemas: `artifacts/goal/pipeline/`.

## Shared

- Data registry: `artifacts/goal/data-registry/registry.json` (71 entries, sha256,
  isolation checks). Re-run `registry.py` after any data edit.
- Synthesis: `design/research/synthesis-2026-11-30-third-lane.md` (T73–T103);
  earlier `synthesis-2026-11-29-third-lane.md`.
- Do not train on any `test-scenario` row; do not treat proposer/model labels as
  gold; always report the rule baseline beside a support/target model.
- Independent audit (2026-11-29): the 58-row drill holdout overlaps the 161-input
  bundle in 15 rows (8 ids unresolved); both arms share it, so comparisons stand
  but it is not independent. Result-line truncation root cause is
  `local/prompt.ts:229` (120-char settlement slice).
