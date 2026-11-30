# Tasks: goal-semantic-micro

## 1. Audit and data export

- [x] 1.1 Publish the full call-path audit (`design/research/E54-semantic-call-audit.md`): per responsibility record input, output, trigger, fallback/retry/exception path, counts, latency, data source, existing replacements and unsolved capability; classify program vs language understanding vs extraction vs open generation. Verify: every `source=model` path in `local/semantics/**` maps to a row; counts reproduce E53 from `09-turns20-pi.json`.
- [x] 1.2 Add `artifacts/goal/semantic-micro/export_calls.py` to join `semanticCalls` with the turn's `semanticPrompts` and emit per-task JSONL `(turn, task, key, prompt, raw, value, issues, ms, attempt)`. Verify: run on `09-turns20-pi.json` and `10-scenarios-*`; every `source=model` call with a captured prompt is emitted; a unit test covers order/signature matching and reports unmatched counts.
- [ ] 1.3 Add dataset manifest with hashes, counts per task, and split rules (scenario/fact-set/turn); assert the frozen 8-scenario and 20-input evidence never appear in train/validation/threshold scans. Verify: `python artifacts/goal/semantic-micro/check_split.py` exits 0 on the exported set and fails on a seeded leak.
- [ ] 1.4 Record per-port baselines (program / existing micro / original 0.6B / candidate) in `artifacts/goal/semantic-micro/baselines.json` with correctness, coverage, abstain rate, error types, params, bytes, latency. Verify: report regenerated from evidence by script; numbers match E53 and the frozen scenario summary.

## 2. Task achievement

- [x] 2.1 Build the task-verification dataset from real turns: `(task goal, decomposed conditions, fact text, committed task status, LLM/silver verdict)`, labeled by committed state first and human-verified samples. Verify: dataset stats and 30-sample human check recorded; no frozen acceptance rows included.
- [x] 2.2 Measure four baselines on a grouped held-out split: current condition head + program floor, current pair verifier, original 0.6B verifier prompt replay, and a new candidate. Verify: report with yes/partial/no confusion, abstain and false-achievement rates; held-out split by task/fact-set.
- [ ] 2.3 Train the candidate verifier (shared encoder or pair scorer) with the four-state evidence discipline; export int8 ONNX. Verify: PyTorch↔ONNX parity 100% within threshold; Node and browser forward pass agree on the held-out rows.
- [ ] 2.4 Wire the candidate behind `?taskVerifier=micro` and make low confidence resolve to no-achievement with `abstain_reason` recorded. Verify: Vitest covers yes/no/partial/abstain; a turn fixture with a true achievement is either accepted or counted as `abstain_reason`, never silently dropped.
- [x] 2.5 Evaluate on the frozen 8-scenario and 20-input fixtures in the micro-only arm; report achieved tasks vs the hybrid arm, plus skipped legitimate achievements. Verify: 14/14 task expectation compared per scenario; differences listed.

## 3. New subtasks

- [ ] 3.1 Build the subtask dataset from real turns: parent task, facts, proposed subtask, committed/rejected reason (duplicate, foreign subject, restates fact, not grounded). Verify: rejection classes counted; frozen data excluded.
- [ ] 3.2 Implement candidate retrieval + micro ranking + template fill behind `?subtasks=micro`; no free-form generation. Verify: unit tests for each rejection class; an abstain produces zero new tasks with a recorded reason.
- [ ] 3.3 Evaluate subtask precision/recall on frozen fixtures and a fresh scenario set; report both wrong additions and skipped legitimate additions. Verify: report shows counts, not just accuracy; no reduction of task updates traded for success rate.

## 4. Personality and sanity

- [ ] 4.1 Export personality-change inputs/outputs and outcomes; build a grouped dataset. Verify: dataset covers all characters' trigger cases in the frozen evidence.
- [ ] 4.2 Replace personality with a program/micro judgment (change vs keep) and template-bound trait text; abstain = keep. Verify: rejected-echo and foreign-name guards still pass; unit tests cover add/remove/replace.
- [ ] 4.3 Replace sanity recalculation with a deterministic mapping from personality deltas plus a bounded micro head; abstain = keep current value. Verify: integer 0–100 bounds, paired personality/sanity commit test, no invented change.

## 5. Appearance and position

- [ ] 5.1 Export appearance and position model calls with scene/state context; measure current program+micro coverage and abstain reasons. Verify: report per stage with counts.
- [ ] 5.2 Extend the program scene/position resolution (sub-location and container locality) and add a micro disambiguation head; abstain = no change. Verify: regression tests for cross-room container cases (D-136 residual) and ambiguity abstain.
- [ ] 5.3 Replace appearance with program patches + micro selection over existing sentence fragments; abstain = no change. Verify: no invented appearance text; frozen state assertions unchanged.

## 6. Action results and NPC behavior

- [x] 6.1 Measure the remaining results LLM fallbacks (3/292) and define conservative results answers for micro-only. Verify: every abstain path produces a commit-acceptable answer in a unit test.
- [x] 6.2 Replace action-understanding LLM fallback with structured candidate decoding + micro ranking; abstain = skip with reason. Verify: frozen scenario action counts, no increase in refused player actions, status/state assertions unchanged.
- [ ] 6.3 Replace target-recognition LLM abstentions (negation, absent name, pronoun) with micro ranking over scene candidates; abstain = empty targets. Verify: frozen targets fixtures and negation cases; no missed legal reactions traded for success.
- [x] 6.4 Replace reaction LLM fallback with micro intent selection and conservative templates; abstain = neutral template. Verify: trigger-class fixtures and joint-settlement scenarios.

## 7. Structured events

- [x] 7.1 Implement the read-only `structured-events` adapter from committed results/facts/state delta to event records with actor, target, action, object, result, degree, cause, location, info, env changes, relations and source. Verify: schema tests; events reproduce the same facts without changing `WorldState`.
- [ ] 7.2 Add four-state evidence (present/absent/insufficient/conflict) and export a validation report on real turns. Verify: insufficient/conflict are excluded from negative training rows by a checker.
- [ ] 7.3 Provide the adapter output to the narration side as a read-only reference; document field coverage and gaps. Verify: a fixture narration prompt can consume the event records without protocol changes.

## 8. Micro-only configuration

- [x] 8.1 Add `?semanticArm=micro-only`: do not construct/load the semantic engine; inject `llmPolicy='block'` into every port; record arm identity and blocked-call counts. Verify: page evidence shows `__worldArm.semanticEngine=absent` and zero 0.6B requests; unit test covers the engine factory.
- [x] 8.2 Implement kernel-safe conservative answers for every port (action skip, empty targets, neutral reaction, no-change results, no-change updates, handback continuation) with recorded reasons. Verify: a full turn completes in micro-only with the 0.6B file blocked; no `turn_in_progress` deadlock.
- [ ] 8.3 Add abstention and skipped-change accounting to turn evidence. Verify: a micro-only turn with forced abstain reports counts per port; the report separates abstains from successes.

## 9. Acceptance and delivery

- [ ] 9.1 Extend the acceptance driver to assert the semantic GGUF is never requested and the semantic engine is never constructed under micro-only. Verify: driver fails when a synthetic request is injected.
- [ ] 9.2 Run frozen 8-scenario and 20-input acceptance in micro-only on desktop; compare state 48/48, tasks 14/14, achievements 3/3, state diffs, skipped changes and extra errors. Verify: evidence JSON committed under `artifacts/goal/semantic-micro/`.
- [ ] 9.3 Run refresh restore, offline, server-blocked and two-device fork checks in micro-only. Verify: evidence files match the existing acceptance format.
- [ ] 9.4 Measure desktop and mobile semantic-stage latency, full-turn latency, model load, weight bytes, peak and steady memory. Verify: report table with raw runs.
- [x] 9.5 Write the integration note: call-responsibility mapping, model assets and hashes, data manifest, training/eval commands, rollback to the hybrid arm, and open gaps. Verify: a fresh reader can rerun export, training and acceptance from the document.

## Workflow follow-up

- Archive the change after acceptance evidence and user review are complete.

## Status notes (2026-11-29)

- 1.1 counts follow E54 (E53 double-counted attempt rows); E54 is the corrected record.
- 2.3 verifier v1 (S/E57): test acc 0.914, frozen8 2/3; PyTorch↔ONNX parity 79/81, not 100% — left open.
- 3.2/3.3 program subtasks shipped (S04); dataset export and precision/recall report not written.
- 5.2 program position extended for 往/朝/向+地点+走 (S10); no micro disambiguation head.
- 6.3 rule-named scene targets are kept when the scorer abstains (S11); pronoun/absent-name ranking still open.
- 8.3 per-port abstain counts exist in `semanticCalls.issues`; no separate summary report.
- 9.1 driver now records `semanticBlock` and fails when a 0.6B GGUF is requested or `__worldArm.semanticEngine !== 'absent'`; synthetic-request injection test still pending.
- 9.2 frozen-8 and 20-input micro-only runs done; final 20-input rerun after S10/S11 has 0 position diffs vs the hybrid arm; R-matrix 48/48/14/14/3/3 not re-verified in this branch.
- 9.3 refresh restore and offline done; extra-6 free-interaction fixture run done (S13); server-blocked and two-device fork not run.
- 3.x the info-derived "查看X上的内容" subtask restated the read the player had just performed (S13 run, task_21/task_42); template removed. Capability-based subtask generation moves to the capability phase.

## Capability phase (2026-11-29 onward, S14)

The micro-only engineering goal is verified (no 0.6B request, 8 heads, 20/20 + 6/6, 0 position diffs). Research focus moves from removing the 0.6B to making the game better with task-specific models. Completion rate and latency are constraints, not success metrics.

- [ ] C1 NPC action generation: structured action candidates (verb/object/target/purpose) + legality check + scorer; baselines = current template set and 0.6B replay; metric = distinct actions per NPC, illegal rate, human value. Verify: offline replay on the 20-input states.
  - status: prototype shipped as `?action=space`; extra-6 run 6/6, 85 action calls all program, 4-7 distinct actions per NPC in 6 turns, 0 new tasks (S15/S18/S19). Purpose-bearing texts + outcome feedback lifted task-linked actions to 59/78 (75.6%) and changed the next action after 11/11 bad outcomes (S22). Plan stages, condition-based benefit and leader delegation are in; a delegation reached its target via `eventsFor` and the target moved (S27-S29, 1/2 accepted). Item movement is disabled in the space arm and foreign-held transfers are rejected; the point-level relay conflict needs a transport fix (S26). Text realization, personality quality, route legality, the 20-input/8-scenario re-run and a blind rating still open.
- [ ] C2 Open semantic parsing: schema v0 (intent, intent change, cause, action, object, interactor, request, negation, condition, sequence, location change); dataset from real inputs + hard cases; shared encoder / multi-task heads vs program rules and 0.6B replay. Verify: field F1 and abstain report on a grouped held-out split.
- [ ] C3 Settlement and world updates: positive/hard-negative sets for results, appearance, personality, sanity; restore legal changes with evidence; abstain = keep. Verify: legal-change recall and false-change rate, reported separately from turn completion.
- [ ] C4 Tasks and long-horizon reasoning: multi-fact completion (platform P05), prerequisites, negation, counts, evidence expiry, restore; subtask value rating and redundancy check. Verify: strict P/R and skipped-legal rate; no redundant restatement tasks.
- [ ] C5 Structured events: relations and provenance; consume internally for tasks/state before any narration interface. Verify: field coverage and provenance on real turns; WorldState unchanged.
- [ ] C6 Models and experiments: shared encoder vs independent heads, 1e5–1e7 params, PyTorch/ONNX/browser parity, new-world/unseen-interaction tests. Verify: cost table and grouped splits; frozen fixtures excluded.

- [ ] C7 Protagonist autonomy (S31): player input is an intent; the character accepts, adjusts, hesitates, refuses or delays based on personality, sanity, tasks, knowledge and scene. Default direct control stays as the control arm; narration needs an authorized inner-state channel. Verify: same-input controlled experiments across personality/sanity/task/knowledge; refusal vs failure distinguished; no arbitrary defiance.
  - status: experimental `?protagonist=autonomy` with a program decider (risk words + cautious/impulsive traits + sanity). Unit tests cover adjust/accept/hesitate/plain; extra-6 smoke 6/6, all accepts, arm recorded. Narration channel, knowledge/task conflict, frequency calibration and a micro decision model still open.
