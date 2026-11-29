# Data registry and isolation audit (T06)

One list of the third-lane datasets with path, rows, role, world, split and
sha256, plus the train/test and cross-dataset overlap checks. Regenerate after
any data edit:

```bash
cd D:/others/Jity
PYTHONUTF8=1 python -X utf8 artifacts/goal/data-registry/registry.py
```

## Datasets (52)

| name | rows | role | world |
| --- | --- | --- | --- |
| semantic-existence | 383 | train; env holdout `sm6-`, info `sm10-` | dragon |
| semantic-support | 273 | train; per-field holdout | dragon |
| semantic-extraction | 55 | train | dragon |
| real-semantic-train | 245 | train; scenario runs excluded | dragon |
| real-semantic-test | 8 | **test-only** (sc01-08) | dragon |
| semantic-probes-test | 13 | **test-only** | dragon |
| behavior-data | 124 | baseline only, not gold | dragon |
| continuation-data | 432 | train; grouped holdout | dragon |
| narration-w1-gold | 21 | train + eval | dragon |
| narration-w1-pairs | 51 | input | dragon |
| cross-world-points | 8 | **test-only** | mistport |
| cross-world-refs | 13 | **test-only** | mistport |
| multi-reference-w1-b | 3 | eval only | dragon |
| action-realization | 13 | pilot train (39 hand + 31 template texts) | dragon |
| support-pairs | 105 | training view (matched claim/facts pairs: 54 info, 51 env) | dragon |
| support-mistport-test | 12 | **test-only**; lexical rule 1.0 | mistport |
| env-partial-seed | 16 | seed train/test; 6 partial, 4 success, 6 absent | mistport |
| real-actions-clean | 251 | eval/training view; 8,946 rows deduped to 258 unique | dragon |
| real-actions-structured | 166 | training view; clean actions with a category | dragon |
| task-cross-turn | 130 | training/eval view; 122 cross_turn, verifier labels joined | dragon |
| targets-corpus | 113 | training/eval view; model/program labels, 19 test-scenario | dragon |
| subtask-corpus | 71 | failure/hard-negative; 50 action-like goals, 4 test-scenario | dragon |
| personality-corpus | 29 | eval/seed; 18 clean, 6 prompt echoes, 5 knowledge-like | dragon |
| sanity-audit | 1 | audit; 0 sanity changes in 186 evidence files, values static | dragon |
| sanity-recalc-events | 33 | eval/negative view; 257 observations, all keep the current value; 6 test-scenario | dragon |
| sanity-teacher-seed | 33 | **teacher-only** eval view; 20/33 changed values; 6 test-scenario; not gold | dragon |
| sanity-teacher-train | 27 | **teacher-only** train view; 16/27 changed; test-scenario excluded | dragon |
| narration-teacher-harbor-train | 53 | train (synthetic+teacher); strict free-text checks pass | harbor-synth |
| narration-teacher-harbor-eval | 16 | **eval-only** (synthetic+teacher); 3 actions held out | harbor-synth |
| sanity-contract-rows | 264 | **legacy (S35)**; old pairing rule | dragon |
| sanity-contract-v2-rows | 264 | train/eval (program-verified); 66 valid + 198 structural violations | dragon |
| sanity-policy-rows | 48 | design seed (not validated); 6 event categories with ranges | dragon |
| self-narration-harbor-train | 183 | **self-generated (B adapter)**; 212/229 passed checks; not gold | harbor-synth |
| self-narration-harbor-eval | 29 | **eval-only (self-generated)**; 3 actions held out | harbor-synth |
| sanity-real-s35 | 24 | baseline (rule-generated, not gold); +1/-2 only | dragon |
| intent-preservation-rows | 80 | train/eval (program-verified); 40 preserved + 40 replaced | dragon |
| open-semantics-rows | 60 | train/eval (program-verified); 5 phenomena x 12 | dragon |
| personality-persistence-rows | 24 | regression (program-verified); persist/replace/remove/recovery | dragon |
| npc-action-records | 496 | eval/training view (program labels); 286 protagonist, 87 with error | dragon |
| me-teacher-batch1 | 15 | assistant-written; 15/15 pass the free-text check | harbor-synth |
| me-teacher-batch2 | 15 | assistant-written; 15/15 pass | harbor-synth |
| me-teacher-batch3 | 15 | assistant-written; 15/15 pass | harbor-synth |
| independent-snow-points | 8 | **test-only** (built after development); 8 new actions | snow-synth |
| independent-snow-refs | 8 | **test-only**; 0 checker problems; maxSpan 10 | snow-synth |
| subtask-contract-rows | 459 | train/eval (program-verified); 65 valid + 394 invalid | dragon |
| personality-contract-rows | 84 | train/eval (program-verified); 11 valid + 73 invalid | dragon |
| narration-expansion-batch1 | 6 | train/eval; 25 clauses, 0 N16 problems, delta style | dragon |
| narration-expansion-batch2 | 3 | train/eval; 28 clauses, 0 N16 problems, second refs | dragon |
| narration-expansion-batch3 | 4 | train/eval; 19 clauses, 0 N16 problems, delta refs | dragon |
| narration-expansion-batch4 | 3 | train/eval; 16 clauses, 0 N16 problems, schedule/no-action | dragon |
| synthetic-harbor-points | 4 | **train-only (synthetic)**; new scene/characters, never eval | harbor-synth |
| synthetic-harbor-refs | 4 | **train-only (synthetic)**; 19 clauses, 0 N16 problems | harbor-synth |

`registry.json` carries the sha256 and byte size for each file.
`scenario-tags.json` maps each semantic test scenario to the narration points
and input rows that reuse it.

## Checks

| check | result |
| --- | --- |
| real-semantic test ids in existence training data | **0/8** |
| real-semantic train ids in existence data | 245/245 |
| world-1 vs world-2 exact reference duplicates | 0 |
| world-1 vs world-2 max reference similarity | 0.426 |
| T04 realizations equal recorded baseline texts | 0 |
| probe playerLine exact in existence texts | 0/13 |
| world-2 point ids in world-1 ids | 0 |
| T11 seed texts in existence training text | 0 |
| T12 real clean texts equal T04 hand realizations | 0 |
| T07 pair claims equal mistport test claims | 0 |
| T13 test-scenario supports (exclude from training) | 16/130 |
| T14 test-scenario target rows (exclude from training) | 19/113 |
| T15 test-scenario subtask rows (exclude from training) | 4/71 |
| T16 test-scenario personality rows / clean unique | 6/29; clean 18 |
| T17 sanity change events in evidence | 0 |
| T18 expansion refs from frozen scenarios | 0/16 |
| T18 expansion duplicate clause occurrences across refs | 7/88 |
| T19 synthetic refs/clauses and clause overlap with W1/W2 refs | 4/19; overlap 0 |
| T21 sanity recalc events with changed value / test-scenario | 0/33; test 6 |
| T22 teacher seed changed values / rows | 20/33 |
| T22 teacher train rows with test-scenario | 0/27 |
| T23 teacher narration kept / attempted points | 69/71 |
| T23 train/eval action overlap and max text similarity | 0; 0.703 |
| T25 sanity contract rows valid/invalid | 33/231 |
| T27 subtask contract rows valid/invalid | 65/394 |
| T29 personality contract rows valid/invalid | 11/73 |
| T30 sanity v2 rows valid/invalid | 66/198 |
| T31 sanity policy rows / categories | 48/6 |
| T33 self narration kept / train+eval and action overlap | 212/183+29; 0 |
| T34 real sanity transitions / deltas | 24; [-2, 1] |
| T35 intent preservation rows preserved/replaced | 40/40 |
| T38 open semantics rows / types | 60/5 |
| T39 personality persistence rows / scenarios | 24/4 |
| T40 NPC action rows / sources | 496/3 |
| T42 assistant teacher rows (b1+b2+b3) | 15+15+15 |
| T45 independent snow test points/refs | 8/8 |
| semantic test scenarios also used by narration W1 gold points | **6/8** (sc02, sc03, sc05, sc06, sc07, sc08) |
| semantic test scenarios appearing in narration input rows | **8/8** (6-16 rows each) |

## Reading

The semantic scenario test set is clean against the semantic existence training
data, but all 8 scenarios appear in narration input rows and 6 of them have
narration gold points. That is not current contamination of the semantic heads
(narration gold is not semantic training), but it breaks scenario-level
isolation **across tasks**: do not train semantic heads on narration-derived
facts from those scenarios, and tag test scenarios across lanes. Per-scenario
mapping and the proposed policy (keep the eight semantic test-only; agents
decide): `scenario-tags.json`.

Boundaries: manual entry list; checks are exact id/text comparisons, not
semantic similarity; hashes change when the files change.
