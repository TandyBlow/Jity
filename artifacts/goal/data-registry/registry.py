# -*- coding: utf-8 -*-
"""T06: data registry and isolation audit for the third-lane datasets.
Writes registry.json (path, sha256, rows, role, split) and checks the declared
train/test separations plus cross-dataset text overlap."""
import difflib
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]

ENTRIES = [
    ('semantic-existence', 'artifacts/goal/micro-workflow/semantic-existence.jsonl', 'semantic', 'dragon',
     'train (rule labels; control, not gold)', 'env/info existence labels; built by build_existence_data.py'),
    ('semantic-support', 'artifacts/goal/micro-workflow/semantic-support.jsonl', 'semantic', 'dragon',
     'train (rule labels; control, not gold)', 'claim-vs-settled support labels'),
    ('semantic-extraction', 'artifacts/goal/micro-workflow/semantic-extraction.jsonl', 'semantic', 'dragon',
     'train (rule/model labels; not gold)', 'action + appearance -> content span'),
    ('real-semantic-train', 'artifacts/goal/micro-workflow/real-semantic-train.jsonl', 'semantic', 'dragon',
     'train', '20-input real pipeline; scenario runs excluded'),
    ('real-semantic-test', 'artifacts/goal/micro-workflow/real-semantic-test.jsonl', 'semantic', 'dragon',
     'test-only', '8 frozen scenarios; never train'),
    ('semantic-probes-test', 'artifacts/goal/platform/eval/semantic-probes-v1.test.jsonl', 'semantic', 'dragon',
     'test-only', 'platform eval probes; static-world appearances'),
    ('behavior-data', 'artifacts/goal/micro-workflow/behavior-data.jsonl', 'semantic', 'dragon',
     'baseline-only', '124 accepted 0.6B NPC actions, 29 unique; not gold'),
    ('continuation-data', 'artifacts/goal/micro-workflow/continuation-data.jsonl', 'semantic', 'dragon',
     'weak labels (model+rule; control)', 'continuation heads; 432 rows per ledger'),
    ('narration-w1-gold', 'artifacts/goal/narration-standalone/natural-reference.json', 'narration', 'dragon',
     'train+eval', '20 hand gold points + one 策略B variant'),
    ('narration-w1-pairs', 'artifacts/goal/narration-standalone/pairs.jsonl', 'narration', 'dragon',
     'input', 'exact point inputs with product prose'),
    ('cross-world-points', 'artifacts/goal/cross-world/points.jsonl', 'narration', 'mistport',
     'test-only', '8 hand points for cross-world transfer'),
    ('cross-world-refs', 'artifacts/goal/cross-world/references.json', 'narration', 'mistport',
     'test-only', '13 references (A/B) checked by N16'),
    ('multi-reference-w1-b', 'artifacts/goal/multi-reference/w1_refs_b.json', 'narration', 'dragon',
     'eval-only', '3 second references for T05'),
    ('action-realization', 'artifacts/goal/action-realization/structures.jsonl', 'semantic', 'dragon',
     'pilot-train', '13 structures + 39 hand realizations + 31 template texts'),
    ('support-pairs', 'artifacts/goal/support-hardneg/support-pairs.jsonl', 'semantic', 'dragon',
     'control/weak labels', '105 matched claim/facts pairs (54 info, 51 env)'),
    ('support-mistport-test', 'artifacts/goal/support-hardneg/mistport-support.jsonl', 'semantic', 'mistport',
     'test-only', '12 hand claims/facts; lexical rule 1.0'),
    ('env-partial-seed', 'artifacts/goal/partial-state/seed.jsonl', 'semantic', 'mistport',
     'seed-train/test', '16 program-constructed env rows (6 partial); model eval pending'),
    ('real-actions-clean', 'artifacts/goal/action-realization/real-actions-clean.jsonl', 'semantic', 'dragon',
     'eval/training-view', '251 clean unique real NPC actions (8,946 rows, 97.1% duplicate)'),
    ('real-actions-structured', 'artifacts/goal/action-realization/real-actions-structured.jsonl', 'semantic', 'dragon',
     'training-view', '166 of the clean actions with structured.category'),
    ('task-cross-turn', 'artifacts/goal/task-cross-turn/task-cross-turn.jsonl', 'semantic', 'dragon',
     'program-verifier labels (control)', '130 unique task supports, 122 cross_turn; verifier labels joined'),
    ('targets-corpus', 'artifacts/goal/targets-corpus/targets-corpus.jsonl', 'semantic', 'dragon',
     'model/program labels (not gold)', '113 unique action->target rows; 19 test-scenario'),
    ('subtask-corpus', 'artifacts/goal/subtask-corpus/subtask-corpus.jsonl', 'semantic', 'dragon',
     'failure/hard-negative', '71 unique added subtasks; 50 action-like goals; 4 test-scenario'),
    ('personality-corpus', 'artifacts/goal/personality-corpus/personality-corpus.jsonl', 'semantic', 'dragon',
     'seed (model labels; not gold)', '29 unique personality changes; 6 prompt echoes, 5 knowledge-like; sanity absent'),
    ('sanity-audit', 'artifacts/goal/sanity-audit/sanity-audit.json', 'semantic', 'dragon',
     'audit', '0 sanity changes in 186 evidence files; values static'),
    ('sanity-recalc-events', 'artifacts/goal/sanity-recalc/events.jsonl', 'semantic', 'dragon',
     'eval/negative-view; 6 test-scenario', '33 unique sanitySet events (257 observations), all keep the current value'),
    ('sanity-teacher-seed', 'artifacts/goal/sanity-teacher/seed.jsonl', 'semantic', 'dragon',
     'teacher-only eval view; 6 test-scenario', '33 teacher values on rebuilt prompts; 20 changed; not gold'),
    ('sanity-teacher-train', 'artifacts/goal/sanity-teacher/train-seed.jsonl', 'semantic', 'dragon',
     'teacher-only train view; 27 rows', '16/27 changed; test-scenario excluded'),
    ('narration-teacher-harbor-train', 'artifacts/goal/narration-teacher/train-samples.jsonl', 'narration',
     'harbor-synth', 'train (synthetic+teacher)', '43 teacher paragraphs; strict free-text checks pass'),
    ('narration-teacher-harbor-eval', 'artifacts/goal/narration-teacher/eval-samples.jsonl', 'narration',
     'harbor-synth', 'eval-only (synthetic+teacher)', '16 paragraphs; 堆沙袋/查看闸门/换电池 held out'),
    ('sanity-contract-rows', 'artifacts/goal/sanity-contract/rows.jsonl', 'semantic', 'dragon',
     'train/eval (program-verified)', 'legacy under S35; 264 rows with the old pairing rule'),
    ('sanity-contract-v2-rows', 'artifacts/goal/sanity-contract-v2/rows.jsonl', 'semantic', 'dragon',
     'train/eval (program-verified)', 'S35 rule: 66 valid (incl. independent sanity) + 198 structural violations'),
    ('sanity-policy-rows', 'artifacts/goal/sanity-policy/rows.jsonl', 'semantic', 'dragon',
     'design seed (not validated)', '48 rows, 6 event categories with user-proposed delta ranges'),
    ('self-narration-harbor-train', 'artifacts/goal/narration-teacher/self-train.jsonl', 'narration',
     'harbor-synth', 'train (self-generated; B adapter)', '183 rows; 212/229 passed the free-text check'),
    ('self-narration-harbor-eval', 'artifacts/goal/narration-teacher/self-eval.jsonl', 'narration',
     'harbor-synth', 'eval-only (self-generated)', '29 rows; 3 actions held out'),
    ('sanity-real-s35', 'artifacts/goal/sanity-real-s35/transitions.jsonl', 'semantic', 'dragon',
     'baseline (rule-generated, not gold)', '24 real page sanity transitions; +1/-2 only (S35 rule)'),
    ('intent-preservation-rows', 'artifacts/goal/intent-preservation/rows.jsonl', 'semantic', 'dragon',
     'train/eval (program-verified)', '80 rows: 40 intent-preserved + 40 replaced (8 intents x 5 personas)'),
    ('open-semantics-rows', 'artifacts/goal/open-semantics/rows.jsonl', 'semantic', 'dragon',
     'train/eval (program-verified)', '60 rows: 12 each of simple/negation/compound/conditional/reference'),
    ('personality-persistence-rows', 'artifacts/goal/personality-persistence/rows.jsonl', 'semantic', 'dragon',
     'eval/regression (program-verified)', '24 rows: 6 chars x persist/replace/remove/recovery'),
    ('npc-action-records', 'artifacts/goal/npc-actions/npc-actions.jsonl', 'semantic', 'dragon',
     'eval/training view (program labels)', '496 unique from 9,485 events; 286 protagonist, 87 with error'),
    ('me-teacher-batch1', 'artifacts/goal/narration-teacher/me-teacher/batch1.jsonl', 'narration',
     'harbor-synth', 'train/eval (assistant teacher)', '15 hand-written paragraphs; 15/15 pass the free-text check'),
    ('me-teacher-batch2', 'artifacts/goal/narration-teacher/me-teacher/batch2.jsonl', 'narration',
     'harbor-synth', 'train/eval (assistant teacher)', '15 more hand-written paragraphs; 15/15 pass'),
    ('me-teacher-batch3', 'artifacts/goal/narration-teacher/me-teacher/batch3.jsonl', 'narration',
     'harbor-synth', 'train/eval (assistant teacher)', '15 more hand-written paragraphs; 15/15 pass'),
    ('independent-snow-points', 'artifacts/goal/independent-test/points.jsonl', 'narration', 'snow-synth',
     'test-only (built after development)', '8 points, 8 new actions/characters; 0 checker problems'),
    ('independent-snow-refs', 'artifacts/goal/independent-test/refs.jsonl', 'narration', 'snow-synth',
     'test-only (built after development)', '8 references; leakage maxSpan 10 vs harbor/mistport'),
    ('subtask-contract-rows', 'artifacts/goal/subtask-contract/rows.jsonl', 'semantic', 'dragon',
     'train/eval (program-verified)', '459 rows: 65 valid + 6 real invalid + 388 mutations; 0 label mismatches'),
    ('personality-contract-rows', 'artifacts/goal/personality-contract/rows.jsonl', 'semantic', 'dragon',
     'train/eval (program-verified)', '84 rows: 11 valid + 18 real invalid + 55 mutations; 0 label mismatches'),
    ('narration-expansion-batch1', 'artifacts/goal/narration-expansion/batch1.json', 'narration', 'dragon',
     'train/eval', '6 new verified refs; 0 N16 problems; delta style'),
    ('narration-expansion-batch2', 'artifacts/goal/narration-expansion/batch2.json', 'narration', 'dragon',
     'train/eval', '3 second refs for gold points; 0 N16 problems; full coverage'),
    ('narration-expansion-batch3', 'artifacts/goal/narration-expansion/batch3.json', 'narration', 'dragon',
     'train/eval', '4 new delta refs; 0 N16 problems; two NPC-only/partial points'),
    ('narration-expansion-batch4', 'artifacts/goal/narration-expansion/batch4.json', 'narration', 'dragon',
     'train/eval', '3 new refs: full NPC schedule, injury explanation, no-action round; 0 N16 problems'),
    ('synthetic-harbor-points', 'artifacts/goal/synthetic-narration/points.jsonl', 'narration', 'harbor-synth',
     'train-only (synthetic)', '4 program-constructed points; new scene and characters; never eval'),
    ('synthetic-harbor-refs', 'artifacts/goal/synthetic-narration/references.json', 'narration', 'harbor-synth',
     'train-only (synthetic)', '4 references, 19 clauses, 0 N16 problems (names extended locally)'),
    ('prose-defects-controlled', 'artifacts/goal/prose-defects/rows.jsonl', 'narration', 'harbor-synth',
     'train/dev (injected single defect)', '714 pairs: 114 accept + 600 reject; 164 hard negatives; 0 mismatches'),
    ('prose-defects-real', 'artifacts/goal/prose-defects/real-rows.jsonl', 'narration', 'harbor-synth',
     'dev/eval (real arm outputs)', '112 pairs: 60 accept + 52 reject; A2/A/B/S1/C/H/M on harbor'),
    ('injury-v1-rows', 'artifacts/goal/injury-v1/injury-v1.jsonl', 'semantic', 'general-zh',
     'train 300 / test 60 (10 per slice)', '360 rows, 6 capability slices; blind self agreement 0.986'),
    ('selection-turns', 'artifacts/goal/narration-selection/turns.jsonl', 'narration', 'harbor-synth+real',
     'train/dev (independent labels)', '217 turns / 35 sessions: 56 authored + 161 assistant-independent'),
    ('open-action-rows', 'artifacts/goal/open-action/rows.jsonl', 'semantic', 'general-zh',
     'train 97 / test 23', '120 inputs / 194 actions; compound 40; span-checked'),
    ('npc-value-sets', 'artifacts/goal/npc-value/rows.jsonl', 'semantic', 'general-zh',
     'train 79 / test 21', '100 states / 400 candidates; 1-5 ratings and choice'),
    ('npc-value-real-sets', 'artifacts/goal/npc-value-real/rows.jsonl', 'semantic', 'dragon',
     'train 31 / test 9 (grouped by source file)', '40 real-action sets/120 candidates; real chosen 18/40; blind best 16/20, worst 20/20'),
    ('npc-value-scale-sets', 'artifacts/goal/npc-value-scale/rows.jsonl', 'semantic', 'dragon',
     'train 63 / test 17 (grouped by source file)', '80 real-action sets/240 candidates; real chosen 10/80; scale-only held-out 0.882; blind best 11/12, worst 12/12'),
    ('npc-value-crossworld-sets', 'artifacts/goal/npc-value-crossworld/rows.jsonl', 'semantic', 'crossworld-3',
     'test-only; never train', '60 sets/180 candidates; drill-world scale-only transfer 0.467 vs lexical 0.567'),
    ('new-scene-narration', 'artifacts/goal/new-scene-narration/rows.jsonl', 'narration', 'new-3worlds',
     'train-only; never eval', '45 points, 3 new worlds, 86-94 chars; checker 24/45 result_unbound; blind 15/15 after fixes'),
    ('t66-sft-narration', 'artifacts/goal/new-scene-narration/sft-t66.jsonl', 'narration', 'new-3worlds',
     'train 30 / dev-market 15 (unseen world)', 'T66 SFT pairs; T104 charF1 0.265->0.599; T106 source ablation'),
    ('runtime-sft-narration', 'artifacts/goal/t5-runtime/sft-runtime.jsonl', 'narration', 'runtime',
     'train 21 / test 19 (by session n1/n2/n4 vs n5/n6/n7)', 'T61 facts -> authored prose; T105/T106 runtime SFT'),
    ('real-prose-sft', 'artifacts/goal/t5-real-prose/sft-real.jsonl', 'narration', 'runtime',
     'train 49 variants / 20 turns (n1/n2/n4)', 'committed runtime prose as targets; T107'),
    ('real-prose-test', 'artifacts/goal/t5-real-prose/test-real.jsonl', 'narration', 'runtime',
     'test-only; never train', 'T105 19 held-out prompts + 16 turns with real variants; T107'),
    ('rainforest-holdout-rows', 'artifacts/goal/rainforest-holdout/rainforest.jsonl', 'narration', 'rainforest',
     'test-only; never train', '15 srcs authored after the I45 pipeline; 9/15 facts, 14/15 length, 9/15 joint (one-world high sample)'),
    ('holdout2-ferry-rows', 'artifacts/goal/holdout2-ferry/ferry.jsonl', 'narration', 'ferry',
     'test-only; never train', '15 srcs by an author blind to the pipeline; 6/15 facts, 9/15 length, 3/15 joint; permission 5'),
    ('holdout3-mine-rows', 'artifacts/goal/holdout3-mine/mine.jsonl', 'narration', 'mine',
     'test-only; never train', '15 srcs by an author blind to both formats; inline 2/15 accept, structured 5/15; permission 4->0'),
    ('holdout4-salt-rows', 'artifacts/goal/holdout4-salt/salt.jsonl', 'narration', 'salt',
     'test-only; never train', '15 srcs (10 multi-actor) by an author blind to both arms; S 10/15 accept, PA 13/15; joint 5 vs 9'),
    ('open-action-condref-rows', 'artifacts/goal/open-action-condref/rows.jsonl', 'semantic', 'general-zh',
     'train/dev (assistant parses, independently audited)', '40 inputs / 70 actions: conditions 25, reference 19, negated 11, hypothetical 16; compound 29; audit 29/40 first, 40/40 after fixes'),
    ('npc-plan-records', 'artifacts/goal/npc-plans/rows.jsonl', 'semantic', 'general-zh',
     'train 20 / dev 20 (by world)', '40 NPC continuous plans: 120 steps, 52 collaboration, 80 knowledge limits; audit 12/14 first, 14/14 after fixes'),
    ('injury-extra-rows', 'artifacts/goal/injury-extra/rows.jsonl', 'semantic', 'general-zh',
     'train 40 / dev 20', '60 rows: role 16, temporal 16, negation 14, pretense 14; audit 11/12 (1 taxonomy); T55 self +0.033, other -0.033, severity -0.033'),
    ('decision-grid-crossworld-rows', 'artifacts/goal/decision-grid-crossworld/rows.jsonl', 'semantic', 'crossworld-3',
     'test-only; never train', '120 rows, 3 worlds x 8 scenarios x 5 conditions; T49-train transfer input-only 0.20 vs text+condition 0.458'),
    ('decision-condition-tags', 'artifacts/goal/decision-tags/tags.jsonl', 'semantic', 'general-zh',
     'input representation; never decision labels', '175 condition tags + 40 rig; tagsOnly leave-one-world mean 0.475 vs text 0.450'),
    ('decision-grid-rows', 'artifacts/goal/decision-grid/rows.jsonl', 'semantic', 'general-zh',
     'train 95 / test 25 (grouped by scenario)', '24 scenarios x 5 conditions; all five decisions per scenario'),
    ('narration-planning-rows', 'artifacts/goal/narration-planning/rows.jsonl', 'narration', 'general-zh',
     'train 184 / test 56 (grouped by session)', '240 turns / 30 sessions; order/paragraph/function checked'),
    ('teacher-bulk-sft', 'artifacts/goal/narration-teacher/sft-bulk.jsonl', 'narration', 'harbor-synth',
     'train (bulk teacher; scale run holds out 3 actions)', '188 of 229 reviewed rows accepted; 154 used after action holdout'),
    ('prose-complex-rows', 'artifacts/goal/prose-complex/rows.jsonl', 'narration', 'general-zh',
     'train 94 / test 26 (grouped by pairId)', '120 pairs: 60 accept + 60 reject; 12 each causal/attribution/negation/knowledge/unsettled'),
    ('danger-rows', 'artifacts/goal/danger/rows.jsonl', 'semantic', 'general-zh',
     'train 131 / test 29', '160 rows: six slices x20 plus 40 high/imminent; 28 imminent'),
    ('expression-pairs', 'artifacts/goal/expression/rows.jsonl', 'narration', 'general-zh',
     'train 88 / test 25', '113 representation-to-prose pairs after blind removal of 7 unsupported targets'),
    ('task-evolution-rows', 'artifacts/goal/task-evolution/rows.jsonl', 'semantic', 'general-zh',
     'train 94 / test 32 (grouped by session)', '126 turns / 16 sessions; 53 achieved/39 partial/21 failed/13 blocked'),
    ('continuity-rows', 'artifacts/goal/continuity/rows.jsonl', 'narration', 'general-zh',
     'train 40 / test 24 (grouped by session)', '64 turns / 8 sessions; introduced/changed and 73 cross-turn links'),
    ('injury-crossworld-rows', 'artifacts/goal/injury-crossworld/rows.jsonl', 'semantic', 'crossworld-3',
     'test-only; never train', '60 rows, 10 per slice, three new worlds; blind self agreement 0.983'),
    ('psyche-transition-rows', 'artifacts/goal/psyche-transition/rows.jsonl', 'semantic', 'general-zh',
     'train 110 / test 60 (grouped by character)', '170 rows: 120 base + 50 negative; eventType 11 classes; text+type interval 0.867/0.783'),
    ('sanity-runtime-rows', 'artifacts/goal/sanity-runtime/rows.jsonl', 'semantic', 'dragon',
     'runtime projection; 27 train-run / 6 test-scenario', '33 real recalc contexts; assistant labels, 1 update (-2); program emitted identity 33/33'),
    ('psyche-crossworld-rows', 'artifacts/goal/psyche-crossworld/rows.jsonl', 'semantic', 'crossworld-3',
     'test-only; never train', '60 rows, 20 per new world, 10 event types; blind update 20/20, type 19/20; T56-train transfer 0.733/0.767'),
    ('narration-runtime-ctx-rows', 'artifacts/goal/narration-runtime-ctx/rows.jsonl', 'narration', 'dragon',
     'train 20 / test 20 (grouped by session)', '40 real runtime turns t02-t08 with prev context; authored prose; blind 40/40; name after sentence 1 on 40/40'),
    ('prose-runtime-pair', 'artifacts/goal/prose-runtime-matched/rows.jsonl', 'narration', 'dragon',
     'train 17 / test 13 (grouped by turn)', '30 real-base pairs: 6 per defect type; min similarity 0.862; blind side 30/30, type 28/30'),
    ('open-action-real-rows', 'artifacts/goal/open-action-real/rows.jsonl', 'semantic', 'dragon',
     'train 38 / test 12 (grouped by source file)', '50 real train-run inputs; 81 independent actions; program baseline 47 actions, 22/22 compound rows <=1 action; blind 20/20'),
    ('env-change-rows', 'artifacts/goal/env-change/rows.jsonl', 'semantic', 'general-zh',
     'train 80 / test 40 (grouped by scene)', '120 rows, 30 scenes x4 proposals; proposal-only probe 0.60 flags wording shortcut'),
    ('env-counterfactual-rows', 'artifacts/goal/env-change/rows-counterfactual.jsonl', 'semantic', 'general-zh',
     'train 92 / test 28 (grouped by scene)', '120 rows, 30 scenes; proposal/event each appear twice; proposal-only 0.429 removes shortcut'),
    ('subtask-validity-rows', 'artifacts/goal/subtask-validity/rows.jsonl', 'semantic', 'general-zh',
     'train 96 / test 24 (grouped by scene)', '120 rows, 30 scenes x4 proposals; blind label/update 32/32'),
    # merged from semantic-micro-only (2026-11-30)
    ('action-gen-train', 'artifacts/goal/action-gen/train.jsonl', 'semantic', 'mixed',
     'train (97 authored + 38 real)', 'S61 text->ActionStructure compact JSON targets'),
    ('action-gen-test-real', 'artifacts/goal/action-gen/test-real.jsonl', 'semantic', 'dragon',
     'test-only (real inputs)', 'S61 real-input test split; never train'),
    ('action-gen-test-authored', 'artifacts/goal/action-gen/test-authored.jsonl', 'semantic', 'authored',
     'test-only (authored)', 'S61 authored test split; never train'),
    ('action-value-v1-rows', 'artifacts/goal/action-value-v1/action-value-v1.jsonl', 'semantic', 'dragon',
     'train/eval (pair labels)', 'S30b action-value pairs from real runs'),
    ('parse-v1-annotations', 'artifacts/goal/parse-v1/parse-annotations.v1.jsonl', 'semantic', 'dragon',
     'annotated sheet (natural inputs)', '50-row natural parse annotations; not rule gold'),
    ('delegation-decision-seed', 'artifacts/goal/delegation-decision/inputs.jsonl', 'semantic', 'dragon',
     'unlabeled seed', 'S59 46 rows (4 real x single-condition variants); drop source/variant when labeling'),
    ('injury-v0-rows', 'artifacts/goal/injury-v0/injury-v0.jsonl', 'semantic', 'dragon',
     'probe seed', 'injury attribution slice rows; labels not gold'),
    ('item-positions-runtime', 'artifacts/goal/item-positions/runtime-inputs.jsonl', 'semantic', 'dragon',
     'unlabeled runtime inputs', 'S55 five real item turns; committed state is the wrong output, never a label'),
    ('item-position-seed-rows', 'artifacts/goal/item-positions/rows.jsonl', 'semantic', 'authored+dragon',
     'train 40 / dev 38 / test-only 4', 'S55 port-shape rows; assistant labels, committed state never a label'),
    ('item-position-seed-pairs', 'artifacts/goal/item-positions/pairs.jsonl', 'semantic', 'authored+dragon',
     'pairs align to rows', '1140 (item, container) pairs / 57 positive; pair/gate/pointer probes only'),
    ('unknown-objects-rows', 'artifacts/goal/unknown-objects/rows.jsonl', 'semantic', 'dragon+tower',
     'seed (task definition)', '16 rows: 12 blocked, 1 partial, 3 counterexamples; assistant labels'),
    ('action-parse-structure', 'artifacts/goal/action-parse-structure/rows.jsonl', 'semantic', 'dragon+authored',
     'train 58 / dev 20 / test 12 (frozen)', 'S64 span/BIO parse rows; T63+T81; see BENCH.md'),
    ('action-parse-t111', 'artifacts/goal/action-parse-structure/t111-train.jsonl', 'semantic', 'dragon',
     'train 12 / talk-dev 5', 'T111-style rows, session-held-out talk'),
    ('action-parse-t111b', 'artifacts/goal/action-parse-structure/t111-train2.jsonl', 'semantic', 'dragon',
     'train 11 / plan-dev 3', 'batch2 item actions + plan held-out'),
    ('action-parse-questions', 'artifacts/goal/action-parse-structure/t111-train3.jsonl', 'semantic', 'dragon',
     'train 6', 'single-action question negatives'),
    ('action-parse-t111d', 'artifacts/goal/action-parse-structure/t111-train4.jsonl', 'semantic', 'dragon+mistport',
     'train 27', 'batch4 verbatim acceptance-turn inputs; t111 span convention'),
    ('action-parse-t111e', 'artifacts/goal/action-parse-structure/t111-train5.jsonl', 'semantic', 'dragon',
     'train 34', 'batch5 verbatim 20-turn acceptance/item inputs; T81 conditional-merge convention'),
    ('action-parse-adjacency', 'artifacts/goal/action-parse-structure/t111-train6.jsonl', 'semantic', 'authored',
     'train 20', 'authored adjacency split/single-verb batch; zero-gap boundary deficit 6 vs 122'),
    ('action-parse-unseen', 'artifacts/goal/action-parse-structure/unseen-test.jsonl', 'semantic', 'dragon',
     'test-only', '10 T111 inputs hand-annotated; never train'),
    ('results-sft-seed', 'artifacts/goal/results-sft/records.jsonl', 'semantic', 'dragon',
     'seed (real prompts + corrected targets)', '3 records: 1 unknown-object correction, 2 positive examples'),
    ('results-sft-dragon', 'artifacts/goal/results-sft/records-dragon.jsonl', 'semantic', 'dragon',
     'train (derived from one real prompt)', '11 blocked records: lu action line substituted; target authored'),
    ('protagonist-runtime-request', 'artifacts/goal/protagonist-model/runtime-request.jsonl', 'semantic', 'dragon',
     'seed (5 rows, labeled 2026-11-30)', 'same input x 5 conditions in real page fields; assistant labels + eval report'),
    ('protagonist-request-40', 'artifacts/goal/protagonist-model/request-40.jsonl', 'semantic', 'dragon',
     'dev set (40 rows, labeled 2026-11-30)', '8 real inputs x 5 conditions; runtime fields; assistant labels; LR 0/40'),
    ('npc-generation-seed', 'artifacts/goal/npc-generation/rows.jsonl', 'semantic', 'dragon',
     'seed (task definition)', '15 rows / 40 ordered proposals; S47 input shape; authored labels'),
    ('narration-e3-prompts', 'artifacts/goal/narration-e3/prompts.jsonl', 'narration', 'dragon',
     'eval-only (28 turns x A0/A1)', 'explicit-selection prompts: forbidden segments removed; derived from E2 labels'),
    ('prose-review-bench', 'artifacts/goal/prose-review-bench/rows.jsonl', 'narration', 'dragon',
     'T62 split + E1v3 test-only', '135 sentence rows; supported/defect review benchmark'),
    ('prose-review-extra-v3', 'artifacts/goal/prose-review-bench/extra-real-v3.jsonl', 'narration', 'dragon',
     'train (turn-disjoint from bench)', '77 sentences / 16 defect; 17 T111 v3 turns; assistant labels'),
    ('semantic-micro-bench', 'artifacts/goal/semantic-micro/bench-v1.jsonl', 'semantic', 'dragon',
     'eval-only', '120-row goal-task benchmark inputs with verdicts'),
    ('semantic-micro-real-inputs', 'artifacts/goal/semantic-micro/real-inputs.v1.jsonl', 'semantic', 'dragon',
     'input pool (frozen flags)', '394 real inputs with frozen-scenario flags'),
    ('real-run-eval-prompts', 'artifacts/goal/real-runs/real-eval.jsonl', 'narration', 'dragon',
     'eval-only', '26 real product narration prompts; arms real-{base,v3,v8,v9}.json'),
]


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows_of(path):
    if path.suffix == '.jsonl':
        return sum(1 for line in open(path, encoding='utf8') if line.strip())
    data = json.loads(path.read_text(encoding='utf8'))
    return len(data) if isinstance(data, list) else 1


def load_ids(path):
    rows = [json.loads(l) for l in open(path, encoding='utf8') if l.strip()]
    return {r.get('rowId') or r.get('id') for r in rows}


def main():
    entries = []
    for name, rel, task, world, split, note in ENTRIES:
        path = ROOT / rel
        entries.append({'name': name, 'path': rel, 'task': task, 'world': world, 'split': split,
                        'rows': rows_of(path), 'bytes': path.stat().st_size, 'sha256': sha256(path),
                        'note': note})
    ex_ids = load_ids(ROOT / 'artifacts/goal/micro-workflow/semantic-existence.jsonl')
    train_ids = load_ids(ROOT / 'artifacts/goal/micro-workflow/real-semantic-train.jsonl')
    test_ids = load_ids(ROOT / 'artifacts/goal/micro-workflow/real-semantic-test.jsonl')
    w1 = [r for r in json.loads((ROOT / 'artifacts/goal/narration-standalone/natural-reference.json')
                                .read_text(encoding='utf8')) if not r['note'].startswith('策略 B')]
    w2 = json.loads((ROOT / 'artifacts/goal/cross-world/references.json').read_text(encoding='utf8'))
    w1t = {c['text'] for r in w1 for c in r['clauses']}
    w2t = {c['text'] for r in w2 for c in r['clauses']}
    max_sim = max((difflib.SequenceMatcher(None, a, b).ratio() for a in w2t for b in w1t), default=0.0)
    behavior = {json.loads(l)['text'] for l in open(ROOT / 'artifacts/goal/micro-workflow/behavior-data.jsonl',
                                                    encoding='utf8') if l.strip()}
    t4 = [json.loads(l) for l in open(ROOT / 'artifacts/goal/action-realization/structures.jsonl',
                                      encoding='utf8') if l.strip()]
    t4t = {x for r in t4 for x in r['realizations']}
    probes = [json.loads(l) for l in open(ROOT / 'artifacts/goal/platform/eval/semantic-probes-v1.test.jsonl',
                                          encoding='utf8') if l.strip()]
    ex_text = '\n'.join(json.loads(l)['text'] for l in open(
        ROOT / 'artifacts/goal/micro-workflow/semantic-existence.jsonl', encoding='utf8') if l.strip())
    w1_ids = {r['id'] for r in w1}
    w2_points = [json.loads(l) for l in open(ROOT / 'artifacts/goal/cross-world/points.jsonl',
                                             encoding='utf8') if l.strip()]
    w2_ids = {r['id'] for r in w2_points}
    scenario_overlap = sorted(t for t in test_ids if any(t in w1id for w1id in w1_ids))
    seed_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/partial-state/seed.jsonl',
                                             encoding='utf8') if l.strip()]
    seed_leak = sum(1 for r in seed_rows if r['text'] in ex_text)
    real_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/action-realization/real-actions-clean.jsonl',
                                             encoding='utf8') if l.strip()]
    real_overlap = len({r['text'] for r in real_rows} & t4t)
    pair_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/support-hardneg/support-pairs.jsonl',
                                             encoding='utf8') if l.strip()]
    mistport_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/support-hardneg/mistport-support.jsonl',
                                                 encoding='utf8') if l.strip()]
    pair_mistport = len({r['claim'] for r in pair_rows} & {r['claim'] for r in mistport_rows})
    task_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/task-cross-turn/task-cross-turn.jsonl',
                                             encoding='utf8') if l.strip()]
    task_test = sum(1 for r in task_rows if r.get('split') == 'test-scenario')
    target_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/targets-corpus/targets-corpus.jsonl',
                                               encoding='utf8') if l.strip()]
    target_test = sum(1 for r in target_rows if r.get('split') == 'test-scenario')
    subtask_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/subtask-corpus/subtask-corpus.jsonl',
                                               encoding='utf8') if l.strip()]
    subtask_test = sum(1 for r in subtask_rows if r.get('split') == 'test-scenario')
    personality_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/personality-corpus/personality-corpus.jsonl',
                                                   encoding='utf8') if l.strip()]
    personality_test = sum(1 for r in personality_rows if r.get('split') == 'test-scenario')
    personality_clean = sum(1 for r in personality_rows if not r.get('promptLike') and not r.get('knowledgeLike'))
    sanity = json.load(open(ROOT / 'artifacts/goal/sanity-audit/sanity-audit.json', encoding='utf8'))
    expand = []
    for b in sorted((ROOT / 'artifacts/goal/narration-expansion').glob('batch*.json')):
        expand += json.load(open(b, encoding='utf8'))
    expand_test = sum(1 for r in expand if re.search(r'sc0[1-8]', r['id']))
    expand_texts = [c['text'] for r in expand for c in r['clauses']]
    expand_dups = len(expand_texts) - len(set(expand_texts))
    synth_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/synthetic-narration/points.jsonl',
                                             encoding='utf8') if l.strip()]
    synth_refs = json.load(open(ROOT / 'artifacts/goal/synthetic-narration/references.json', encoding='utf8'))
    synth_texts = {c['text'] for r in synth_refs for c in r['clauses']}
    recalc = [json.loads(l) for l in open(ROOT / 'artifacts/goal/sanity-recalc/events.jsonl',
                                          encoding='utf8') if l.strip()]
    st_seed = [json.loads(l) for l in open(ROOT / 'artifacts/goal/sanity-teacher/seed.jsonl',
                                           encoding='utf8') if l.strip()]
    st_train = [json.loads(l) for l in open(ROOT / 'artifacts/goal/sanity-teacher/train-seed.jsonl',
                                            encoding='utf8') if l.strip()]
    n_points = {r['id']: r for r in (json.loads(l) for l in open(
        ROOT / 'artifacts/goal/narration-teacher/synth-points.jsonl', encoding='utf8') if l.strip())}
    n_train = [json.loads(l) for l in open(ROOT / 'artifacts/goal/narration-teacher/train-samples.jsonl',
                                           encoding='utf8') if l.strip()]
    sc_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/sanity-contract/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    st_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/subtask-contract/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    pc_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/personality-contract/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    sc2_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/sanity-contract-v2/rows.jsonl',
                                            encoding='utf8') if l.strip()]
    sp_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/sanity-policy/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    sf_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/narration-teacher/self-samples.jsonl',
                                           encoding='utf8') if l.strip()]
    sf_train = [json.loads(l) for l in open(ROOT / 'artifacts/goal/narration-teacher/self-train.jsonl',
                                            encoding='utf8') if l.strip()]
    sf_eval = [json.loads(l) for l in open(ROOT / 'artifacts/goal/narration-teacher/self-eval.jsonl',
                                           encoding='utf8') if l.strip()]
    sf_train_actions = {n_points[r['pointId']]['action'] for r in sf_train if r['pointId'] in n_points}
    sf_eval_actions = {n_points[r['pointId']]['action'] for r in sf_eval if r['pointId'] in n_points}
    s35_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/sanity-real-s35/transitions.jsonl',
                                            encoding='utf8') if l.strip()]
    ip_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/intent-preservation/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    os_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/open-semantics/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    pp_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/personality-persistence/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    na_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/npc-actions/npc-actions.jsonl',
                                           encoding='utf8') if l.strip()]
    mt_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/narration-teacher/me-teacher/batch1.jsonl',
                                           encoding='utf8') if l.strip()]
    mt2_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/narration-teacher/me-teacher/batch2.jsonl',
                                            encoding='utf8') if l.strip()]
    mt3_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/narration-teacher/me-teacher/batch3.jsonl',
                                            encoding='utf8') if l.strip()]
    si_points = [json.loads(l) for l in open(ROOT / 'artifacts/goal/independent-test/points.jsonl',
                                             encoding='utf8') if l.strip()]
    si_refs = [json.loads(l) for l in open(ROOT / 'artifacts/goal/independent-test/refs.jsonl',
                                           encoding='utf8') if l.strip()]
    pd_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/prose-defects/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    pd_real = [json.loads(l) for l in open(ROOT / 'artifacts/goal/prose-defects/real-rows.jsonl',
                                           encoding='utf8') if l.strip()]
    inj_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/injury-v1/injury-v1.jsonl',
                                           encoding='utf8') if l.strip()]
    inj_agree = json.loads((ROOT / 'artifacts/goal/injury-v1/verify/agreement.json').read_text(encoding='utf8'))
    sel_turns = [json.loads(l) for l in open(ROOT / 'artifacts/goal/narration-selection/turns.jsonl',
                                             encoding='utf8') if l.strip()]
    oa_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/open-action/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    nv_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/npc-value/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    dg_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/decision-grid/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    np_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/narration-planning/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    bulk_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/narration-teacher/sft-bulk.jsonl',
                                             encoding='utf8') if l.strip()]
    cx_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/prose-complex/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    dn_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/danger/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    ex_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/expression/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    te_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/task-evolution/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    cn_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/continuity/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    xw_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/injury-crossworld/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    ps_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/psyche-transition/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    ev_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/env-change/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    ev2_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/env-change/rows-counterfactual.jsonl',
                                            encoding='utf8') if l.strip()]
    sv_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/subtask-validity/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    sr_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/sanity-runtime/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    pcw_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/psyche-crossworld/rows.jsonl',
                                            encoding='utf8') if l.strip()]
    nvr_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/npc-value-real/rows.jsonl',
                                            encoding='utf8') if l.strip()]
    nvs_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/npc-value-scale/rows.jsonl',
                                            encoding='utf8') if l.strip()]
    nvcw_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/npc-value-crossworld/rows.jsonl',
                                             encoding='utf8') if l.strip()]
    ns_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/new-scene-narration/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    rf_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/rainforest-holdout/rainforest.jsonl',
                                           encoding='utf8') if l.strip()]
    rf_judge = [json.loads(l) for l in open(ROOT / 'artifacts/goal/rainforest-holdout/judge-rf-out.jsonl',
                                            encoding='utf8') if l.strip()]
    rf_asm = [json.loads(l) for l in open(ROOT / 'artifacts/goal/rainforest-holdout/v3-rf-assembled.jsonl',
                                          encoding='utf8') if l.strip()]
    rf_accept = {r['id'] for r in rf_judge if r['verdict'] == 'accept'}
    rf_joint = sum(1 for r in rf_asm if r['id'] in rf_accept and 85 <= len(r['text']) <= 100)
    hf_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/holdout2-ferry/ferry.jsonl',
                                           encoding='utf8') if l.strip()]
    hf_judge = [json.loads(l) for l in open(ROOT / 'artifacts/goal/holdout2-ferry/judge-H2-out.jsonl',
                                            encoding='utf8') if l.strip()]
    hf_asm = [json.loads(l) for l in open(ROOT / 'artifacts/goal/holdout2-ferry/v3-H2-assembled.jsonl',
                                          encoding='utf8') if l.strip()]
    hf_accept_jids = {r['id'] for r in hf_judge if r['verdict'] == 'accept'}
    hf_map = {m['jid']: m['row'] for m in json.load(open(
        ROOT / 'artifacts/goal/holdout2-ferry/judge-map.json', encoding='utf8'))}
    hf_accept = {hf_map[j] for j in hf_accept_jids if j in hf_map}
    hm_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/holdout3-mine/mine.jsonl',
                                           encoding='utf8') if l.strip()]
    hm_judge = [json.loads(l) for l in open(ROOT / 'artifacts/goal/holdout3-mine/judge-H3.jsonl',
                                            encoding='utf8') if l.strip()]
    hm_map = {m['jid']: m['arm'] for m in json.load(open(
        ROOT / 'artifacts/goal/holdout3-mine/judge-H3-map.json', encoding='utf8'))}
    hm_verdict = {r['id']: r for r in (json.loads(l) for l in open(
        ROOT / 'artifacts/goal/holdout3-mine/judge-H3-out-a.jsonl', encoding='utf8') if l.strip())}
    hm_accept = {arm: sum(1 for j, a in hm_map.items() if a == arm and hm_verdict[j]['verdict'] == 'accept')
                 for arm in ('inline', 's')}
    hm_joint = {arm: sum(1 for j, a in hm_map.items() if a == arm and hm_verdict[j]['verdict'] == 'accept'
                         and 85 <= len(hm_judge[[x['id'] for x in hm_judge].index(j)]['output']) <= 100)
                for arm in ('inline', 's')}
    hs_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/holdout4-salt/salt.jsonl',
                                           encoding='utf8') if l.strip()]
    hs_judge = [json.loads(l) for l in open(ROOT / 'artifacts/goal/holdout4-salt/judge-H4.jsonl',
                                            encoding='utf8') if l.strip()]
    hs_map = {m['jid']: m['arm'] for m in json.load(open(
        ROOT / 'artifacts/goal/holdout4-salt/judge-H4-map.json', encoding='utf8'))}
    hs_verdict = {r['id']: r for r in (json.loads(l) for l in open(
        ROOT / 'artifacts/goal/holdout4-salt/judge-H4-out-a.jsonl', encoding='utf8') if l.strip())}
    hs_accept = {arm: sum(1 for j, a in hs_map.items() if a == arm and hs_verdict[j]['verdict'] == 'accept')
                 for arm in ('S', 'PA')}
    hs_joint = {arm: sum(1 for j, a in hs_map.items() if a == arm and hs_verdict[j]['verdict'] == 'accept'
                         and 85 <= len(hs_judge[[x['id'] for x in hs_judge].index(j)]['output']) <= 100)
                for arm in ('S', 'PA')}
    t81_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/open-action-condref/rows.jsonl',
                                            encoding='utf8') if l.strip()]
    t81_actions = sum(len(r['actions']) for r in t81_rows)
    t81_cond = sum(1 for r in t81_rows for a in r['actions'] if a['conditions'])
    t81_ref = sum(1 for r in t81_rows for a in r['actions'] if a['reference'] != '空')
    t81_first = {r['id'] for r in (json.loads(l) for l in open(
        ROOT / 'artifacts/goal/open-action-condref/audit-first.jsonl', encoding='utf8') if l.strip())
        if r['verdict'] == 'accept'}
    t81_recheck = {r['id'] for r in (json.loads(l) for l in open(
        ROOT / 'artifacts/goal/open-action-condref/audit-recheck.jsonl', encoding='utf8') if l.strip())
        if r['verdict'] == 'accept'}
    t81_final = {r['id'] for r in (json.loads(l) for l in open(
        ROOT / 'artifacts/goal/open-action-condref/audit-final.jsonl', encoding='utf8') if l.strip())
        if r['verdict'] == 'accept'}
    t81_union = t81_first | t81_recheck | t81_final
    npl_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/npc-plans/rows.jsonl',
                                            encoding='utf8') if l.strip()]
    npl_steps = sum(len(r['plan']) for r in npl_rows)
    npl_collab = sum(len(r['collaboration']) for r in npl_rows)
    npl_know = sum(len(r['knowledgeLimits']) for r in npl_rows)
    npl_first = {r['id'] for r in (json.loads(l) for l in open(
        ROOT / 'artifacts/goal/npc-plans/audit-first.jsonl', encoding='utf8') if l.strip())
        if r['verdict'] == 'OK'}
    npl_recheck = {r['id'] for r in (json.loads(l) for l in open(
        ROOT / 'artifacts/goal/npc-plans/audit-recheck.jsonl', encoding='utf8') if l.strip())
        if r['verdict'] == 'OK'}
    npl_union = npl_first | npl_recheck
    ie_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/injury-extra/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    ie_slices = len({r['slice'] for r in ie_rows})
    ie_audit = []
    for name in ('audit-out-1.jsonl', 'audit-out-2.jsonl'):
        ie_audit += [json.loads(l) for l in open(ROOT / 'artifacts/goal/injury-extra' / name,
                                                 encoding='utf8') if l.strip()]
    ie_ok = sum(1 for r in ie_audit if r['verdict'] == 'OK')
    hf_joint = sum(1 for r in hf_asm if r['id'] in hf_accept and 85 <= len(r['text']) <= 100)
    dgc_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/decision-grid-crossworld/rows.jsonl',
                                            encoding='utf8') if l.strip()]
    tag_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/decision-tags/tags.jsonl',
                                            encoding='utf8') if l.strip()]
    tag_rig = [json.loads(l) for l in open(ROOT / 'artifacts/goal/decision-tags/tags-rig.jsonl',
                                           encoding='utf8') if l.strip()]
    nc_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/narration-runtime-ctx/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    rp_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/prose-runtime-matched/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    or_rows = [json.loads(l) for l in open(ROOT / 'artifacts/goal/open-action-real/rows.jsonl',
                                           encoding='utf8') if l.strip()]
    or_pb = json.load(open(ROOT / 'artifacts/goal/open-action-real/program-baseline.json', encoding='utf8'))
    n_eval = [json.loads(l) for l in open(ROOT / 'artifacts/goal/narration-teacher/eval-samples.jsonl',
                                          encoding='utf8') if l.strip()]
    n_checked = [json.loads(l) for l in open(ROOT / 'artifacts/goal/narration-teacher/teacher-checked.jsonl',
                                             encoding='utf8') if l.strip()]
    n_attempted = set()
    for name in ('teacher-samples.jsonl', 'teacher-retry.jsonl', 'teacher-samples-batch2.jsonl'):
        path = ROOT / 'artifacts/goal/narration-teacher' / name
        if path.exists():
            n_attempted.update(json.loads(l)['pointId'] for l in open(path, encoding='utf8') if l.strip())
    n_cross = max((difflib.SequenceMatcher(None, a['text'], b['text']).ratio()
                   for a in n_train for b in n_eval), default=0.0)
    n_train_actions = {n_points[s['pointId']]['action'] for s in n_train}
    n_eval_actions = {n_points[s['pointId']]['action'] for s in n_eval}
    checks = [
        {'check': 'real-semantic test ids in existence training data', 'result': f'{len(test_ids & ex_ids)}/{len(test_ids)}'},
        {'check': 'real-semantic train ids in existence data', 'result': f'{len(train_ids & ex_ids)}/{len(train_ids)}'},
        {'check': 'world-1 vs world-2 exact reference text duplicates', 'result': f'{len(w1t & w2t)}'},
        {'check': 'world-1 vs world-2 max reference similarity', 'result': round(max_sim, 3)},
        {'check': 'T04 realizations equal recorded baseline texts', 'result': f'{len(t4t & behavior)}'},
        {'check': 'platform probe playerLine in existence texts', 'result': f'{sum(1 for p in probes if p.get("input", {}).get("playerLine") and p["input"]["playerLine"] in ex_text)}/{len(probes)}'},
        {'check': 'semantic test scenarios also used by narration W1 points', 'result': ', '.join(scenario_overlap) or 'none'},
        {'check': 'world-2 point ids in world-1 ids', 'result': f'{len(w2_ids & w1_ids)}'},
        {'check': 'T11 seed texts in existence training text', 'result': f'{seed_leak}'},
        {'check': 'T12 real clean texts equal T04 hand realizations', 'result': f'{real_overlap}'},
        {'check': 'T07 pair claims equal mistport test claims', 'result': f'{pair_mistport}'},
        {'check': 'T13 test-scenario supports (must be excluded from training)', 'result': f'{task_test}/{len(task_rows)}'},
        {'check': 'T14 test-scenario target rows (must be excluded from training)', 'result': f'{target_test}/{len(target_rows)}'},
        {'check': 'T15 test-scenario subtask rows (must be excluded from training)', 'result': f'{subtask_test}/{len(subtask_rows)}'},
        {'check': 'T16 test-scenario personality rows / clean unique', 'result': f'{personality_test}/{len(personality_rows)}; clean {personality_clean}'},
        {'check': 'T17 sanity change events in evidence', 'result': f"{sanity['changeEvents'] or 0}"},
        {'check': 'T18 expansion refs from frozen scenarios', 'result': f'{expand_test}/{len(expand)}'},
        {'check': 'T18 expansion duplicate clause texts across refs', 'result': f'{expand_dups}/{len(expand_texts)}'},
        {'check': 'T19 synthetic refs/clauses and clause overlap with W1/W2 refs',
         'result': f'{len(synth_refs)}/{len(synth_texts)}; overlap {len(synth_texts & (w1t | w2t))}'},
        {'check': 'T21 sanity recalc events with changed value / test-scenario',
         'result': f'{sum(1 for r in recalc if not r["noChange"])}/{len(recalc)}; test {sum(1 for r in recalc if r["split"] == "test-scenario")}'},
        {'check': 'T22 teacher seed changed values / rows',
         'result': f'{sum(1 for r in st_seed if r["teacherChanged"])}/{len(st_seed)}'},
        {'check': 'T22 teacher train rows with test-scenario',
         'result': f'{sum(1 for r in st_train if r["split"] == "test-scenario")}/{len(st_train)}'},
        {'check': 'T23 teacher narration kept / attempted points',
         'result': f'{len(n_checked)}/{len(n_attempted)}'},
        {'check': 'T23 train/eval action overlap and max text similarity',
         'result': f'{len(n_train_actions & n_eval_actions)}; {round(n_cross, 3)}'},
        {'check': 'T25 sanity contract rows valid/invalid',
         'result': f'{sum(1 for r in sc_rows if r["label"] == "valid")}/{sum(1 for r in sc_rows if r["label"] == "invalid")}'},
        {'check': 'T27 subtask contract rows valid/invalid',
         'result': f'{sum(1 for r in st_rows if r["label"] == "valid")}/{sum(1 for r in st_rows if r["label"] == "invalid")}'},
        {'check': 'T29 personality contract rows valid/invalid',
         'result': f'{sum(1 for r in pc_rows if r["label"] == "valid")}/{sum(1 for r in pc_rows if r["label"] == "invalid")}'},
        {'check': 'T30 sanity v2 rows valid/invalid',
         'result': f'{sum(1 for r in sc2_rows if r["kind"] == "valid")}/{sum(1 for r in sc2_rows if r["kind"] != "valid")}'},
        {'check': 'T31 sanity policy rows / categories',
         'result': f'{len(sp_rows)}/{len({r["category"] for r in sp_rows})}'},
        {'check': 'T33 self narration kept / train+eval and action overlap',
         'result': f'{len(sf_rows)}/{len(sf_train)}+{len(sf_eval)}; {len(sf_train_actions & sf_eval_actions)}'},
        {'check': 'T34 real sanity transitions / deltas',
         'result': f'{len(s35_rows)}; {sorted({r["delta"] for r in s35_rows})}'},
        {'check': 'T35 intent preservation rows preserved/replaced',
         'result': f'{sum(1 for r in ip_rows if r["label"] == "preserved")}/{sum(1 for r in ip_rows if r["label"] == "replaced")}'},
        {'check': 'T38 open semantics rows / types',
         'result': f'{len(os_rows)}/{len({r["type"] for r in os_rows})}'},
        {'check': 'T39 personality persistence rows / scenarios',
         'result': f'{len(pp_rows)}/{len({r["scenario"] for r in pp_rows})}'},
        {'check': 'T40 NPC action rows / sources',
         'result': f'{len(na_rows)}/{len({r["actionSource"] for r in na_rows})}'},
        {'check': 'T42 assistant teacher rows (b1+b2+b3)',
         'result': f'{len(mt_rows)}+{len(mt2_rows)}+{len(mt3_rows)}'},
        {'check': 'T45 independent snow test points/refs',
         'result': f'{len(si_points)}/{len(si_refs)}'},
        {'check': 'T46 controlled review accept/reject and hard negatives',
         'result': f'{sum(1 for r in pd_rows if r["label"] == "ok")}/{sum(1 for r in pd_rows if r["label"] == "defect")}; '
                   f'{sum(1 for r in pd_rows if r.get("defectType") in ("wrong_actor", "result_missing"))}'},
        {'check': 'T46 real review accept/reject',
         'result': f'{sum(1 for r in pd_real if r["label"] == "ok")}/{sum(1 for r in pd_real if r["label"] == "defect")}'},
        {'check': 'T47 injury rows train/test and blind self agreement',
         'result': f'{sum(1 for r in inj_rows if r["split"] == "train")}/{sum(1 for r in inj_rows if r["split"] == "test")}; '
                   f'{inj_agree["agreement"]["self_injured"]}'},
        {'check': 'T48 selection turns/sessions and label sources',
         'result': f'{len(sel_turns)}/{len({r["session"] for r in sel_turns})}; '
                   f'{sum(1 for r in sel_turns if r["labelSource"] == "assistant-independent")} independent'},
        {'check': 'T49 open actions rows/actions and compound',
         'result': f'{len(oa_rows)}/{sum(len(r["actions"]) for r in oa_rows)}; '
                   f'{sum(1 for r in oa_rows if r["compound"])}'},
        {'check': 'T49 NPC value states/candidates',
         'result': f'{len(nv_rows)}/{sum(len(r["candidates"]) for r in nv_rows)}'},
        {'check': 'T49 decision grid scenarios/rows/decisions',
         'result': f'{len({r["scenario"] for r in dg_rows})}/{len(dg_rows)}/'
                   f'{len({r["decision"] for r in dg_rows})}'},
        {'check': 'T49 planning sessions/rows',
         'result': f'{len({r["session"] for r in np_rows})}/{len(np_rows)}'},
        {'check': 'T49 bulk teacher accepted rows (after action holdout)',
         'result': f'{len(bulk_rows)}'},
        {'check': 'T50 complex review accept/reject and reject types',
         'result': f'{sum(1 for r in cx_rows if r["label"] == "accept")}/{sum(1 for r in cx_rows if r["label"] == "reject")}; '
                   f'{len({t for r in cx_rows for t in r["types"]})}'},
        {'check': 'T50 pairs split across train/test (must be 0)',
         'result': f'{sum(1 for p in {r["pairId"] for r in cx_rows} if len({r["split"] for r in cx_rows if r["pairId"] == p}) > 1)}'},
        {'check': 'T51 danger rows / slices / imminent',
         'result': f'{len(dn_rows)}/{len({r["slice"] for r in dn_rows})}; '
                   f'{sum(1 for r in dn_rows if r["danger"] == "imminent")} imminent'},
        {'check': 'T52 expression pairs / kinds',
         'result': f'{len(ex_rows)}/{len({r["kind"] for r in ex_rows})}'},
        {'check': 'T53 task evolution sessions/rows/results',
         'result': f'{len({r["session"] for r in te_rows})}/{len(te_rows)}/'
                   f'{len({r["result"] for r in te_rows})}'},
        {'check': 'T54 continuity sessions/rows/links',
         'result': f'{len({r["session"] for r in cn_rows})}/{len(cn_rows)}/'
                   f'{sum(len(r["links"]) for r in cn_rows)}'},
        {'check': 'T55 crossworld injury rows / slices',
         'result': f'{len(xw_rows)}/{len({r["slice"] for r in xw_rows})}'},
        {'check': 'T56 psyche rows / slices / updates',
         'result': f'{len(ps_rows)}/{len({r["slice"] for r in ps_rows})}/'
                   f'{sum(1 for r in ps_rows if r["judgment"]["update"] == "yes")}'},
        {'check': 'T57 env-change rows / scenes / slices',
         'result': f'{len(ev_rows)}/{len({r["scene"] for r in ev_rows})}/'
                   f'{len({r["slice"] for r in ev_rows})}'},
        {'check': 'T57 counterfactual env rows / scenes / full',
         'result': f'{len(ev2_rows)}/{len({r["scene"] for r in ev2_rows})}/'
                   f'{sum(1 for r in ev2_rows if r["judgment"]["expected"] == "full")}'},
        {'check': 'T59 subtask validity rows / scenes / labels',
         'result': f'{len(sv_rows)}/{len({r["scene"] for r in sv_rows})}/'
                   f'{len({r["judgment"]["label"] for r in sv_rows})}'},
        {'check': 'T60 runtime sanity rows / update yes / test-scenario',
         'result': f'{len(sr_rows)}/{sum(1 for r in sr_rows if r["label"]["update"] == "yes")}/'
                   f'{sum(1 for r in sr_rows if r["split"] == "test-scenario")}'},
        {'check': 'T64 crossworld psyche rows / worlds / update yes',
         'result': f'{len(pcw_rows)}/{len({r["world"] for r in pcw_rows})}/'
                   f'{sum(1 for r in pcw_rows if r["judgment"]["update"] == "yes")}'},
        {'check': 'T65 real NPC sets / candidates / real chosen',
         'result': f'{len(nvr_rows)}/{sum(len(r["candidates"]) for r in nvr_rows)}/'
                   f'{sum(1 for r in nvr_rows if r["choice"] == r["realAction"])}'},
        {'check': 'T70 scaled NPC sets / candidates / real chosen',
         'result': f'{len(nvs_rows)}/{sum(len(r["candidates"]) for r in nvs_rows)}/'
                   f'{sum(1 for r in nvs_rows if r["choice"] == r["realAction"])}'},
        {'check': 'T71 crossworld NPC sets / worlds / reasonable1',
         'result': f'{len(nvcw_rows)}/{len({r["world"] for r in nvcw_rows})}/'
                   f'{sum(1 for r in nvcw_rows for c in r["candidates"] if c["reasonable"] == 1)}'},
        {'check': 'T66 new-scene rows / worlds / total chars',
         'result': f'{len(ns_rows)}/{len({r["world"] for r in ns_rows})}/'
                   f'{sum(len(r["tgt"]) for r in ns_rows)}'},
        {'check': 'T73 rainforest rows / accept / joint with length',
         'result': f'{len(rf_rows)}/{len(rf_accept)}/{rf_joint}'},
        {'check': 'T75 ferry rows / accept / joint with length',
         'result': f'{len(hf_rows)}/{len(hf_accept)}/{hf_joint}'},
        {'check': 'T77 mine rows / inline / structured accept, joint',
         'result': f'{len(hm_rows)}/{hm_accept["inline"]}/{hm_accept["s"]}; joint {hm_joint["inline"]}/{hm_joint["s"]}'},
        {'check': 'T80 salt rows / S / PA accept, joint',
         'result': f'{len(hs_rows)}/{hs_accept["S"]}/{hs_accept["PA"]}; joint {hs_joint["S"]}/{hs_joint["PA"]}'},
        {'check': 'T81 open-action rows / actions / conditions / reference, audit first->union',
         'result': f'{len(t81_rows)}/{t81_actions}/{t81_cond}/{t81_ref}; audit {len(t81_first)}->{len(t81_union)}'},
        {'check': 'T96 NPC plans rows / steps / collab / knowledge, audit first->union',
         'result': f'{len(npl_rows)}/{npl_steps}/{npl_collab}/{npl_know}; audit {len(npl_first)}->{len(npl_union)}'},
        {'check': 'T103 injury extra rows / slices / audit OK',
         'result': f'{len(ie_rows)}/{ie_slices}/{ie_ok}/{len(ie_audit)}'},
        {'check': 'T68 crossworld decisions / worlds / scenarios / rows',
         'result': f'{len(dgc_rows)}/{len({r["world"] for r in dgc_rows})}/'
                   f'{len({r["scenario"] for r in dgc_rows})}/{len(dgc_rows)}'},
        {'check': 'T69 condition tags / train / rig / sanity values',
         'result': f'{len(tag_rows)}/{len(tag_rig)}/'
                   f'{len({r["sanity"] for r in tag_rows + tag_rig})}'},
        {'check': 'T61 runtime cross-turn rows / sessions / test rows',
         'result': f'{len(nc_rows)}/{len({r["session"] for r in nc_rows})}/'
                   f'{sum(1 for r in nc_rows if r["split"] == "test")}'},
        {'check': 'T62 runtime defect pairs / types / test rows',
         'result': f'{len(rp_rows)}/{len({r["defectType"] for r in rp_rows})}/'
                   f'{sum(1 for r in rp_rows if r["split"] == "test")}'},
        {'check': 'T63 real open actions / actions / compound / program actions',
         'result': f'{len(or_rows)}/{sum(len(r["actions"]) for r in or_rows)}/'
                   f'{sum(1 for r in or_rows if r["compound"])}/'
                   f'{or_pb["stats"]["programActions"]}'},
    ]
    out = {'datasets': entries, 'checks': checks}
    (HERE / 'registry.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf8')
    print(json.dumps({'datasets': len(entries), 'checks': checks}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
