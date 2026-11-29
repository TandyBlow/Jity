# Research queue (data, distillation, generalization)

Third lane: training data, teacher/program labels, independent evaluation. Update
after each round; one line per item with status and evidence.

Date: 2026-11-29.

| item | status | next / evidence |
| --- | --- | --- |
| Cross-world narration set and transfer probe | done | T02: 8 points, 13 references, 0 checker problems; grouping AUC 0.56-0.65; projection 4/37; multi-reference label agreement 0.731. Next: expand to 20 points and 2 annotators. |
| Multi-reference evaluation protocol | done (pilot) | T02 19/26 + T05 19/31 + T18 batch2 26/42 = 64/99 (0.646); same-world 45/73 (0.616); surface delta 0.014-0.051. Report the band beside every grouping arm. |
| Entity-renaming invariance of env/info heads | done | T01 (HPC 283128): env 0.955/0.962, 1.9% flips; info 0.919/0.912, 3.4% flips (local 11.5%); rename augmentation loses to the duplication control. |
| Cross-world semantic heads | partial | T08 mistport support: rule 1.000, model 0.667; T01 existence heads are name-robust. Next: rule-first routing (T10) and world-specific negatives. |
| Matched-pair contrastive support training | done (env win) | T07: info 0.663→0.782 (below rule 0.871), env 0.532→0.705 (above rule 0.509), hard recall +0.32; pairs manifest + `HANDOFF.md`. |
| Support rule baseline audit | done | T10: info 0.871, env 0.509, mistport 1.000; rule baseline required; hybrid routing in `HANDOFF.md`. |
| Support pair-count curve | done | T09: hard recall saturates at 50%; acc/F1 still rise at 100%; keep the full 54 info pairs, 50% is a negative-only fallback. |
| Semantic partial-state data (env_partial) | seed ready, eval blocked | T11: 16 program-constructed mistport rows (6 partial), offline rule 0.938; model eval stopped by the memory guard, not restarted. |
| Teacher-label quality without an external teacher | open | Current "teacher" frames are search-fitted from hand gold (N40/N43). Next: compare search-fitted frames vs hand-written frames on the same fact sets. |
| Data-size curve on the narration corpus | closed (negative) | E41/E43/E46: 290 vs 339 rows no gain; needs new human targets, not more template variants. T09 covers the support pair curve. |
| Data registry and isolation audit | done | T06: 14 datasets with hashes; semantic test 0/8 in training; 6/8 test scenarios also used by narration; add the registry check to the training gate. |
| Shared cross-task scenario tags | tagged, policy proposed | `scenario-tags.json`: 8/8 semantic test scenarios have narration inputs, 6 have narration gold; proposed policy = keep semantic test-only, agents decide. |
| Action goal-copy audit (baseline NPC actions) | done | T03: 61/124 rows (11/29 unique) copy >=8 goal chars; the current guard passes 17; fix = contiguous span >=8 plus the 5 PASS fixtures. |
| Real action corpus diversity | done | T12: 8,946 rows -> 258 unique (97.1%), median 3 texts/file; 251 clean / 166 structured; candidate/acceptance is the bottleneck, not run count. |
| Task achievement cross-turn corpus | done | T13: 130 unique, 122 cross_turn; 16 frozen-scenario rows excluded, 114 train-run; verifier yes 85 / no 9 / partial 4 / none 32. |
| NPC action records + failure feedback | done | T40: 9,485 events → 496 unique; program/model/micro sources; 87 with error; 286 protagonist rows to exclude for NPC-only. |
| Target recognition corpus | done | T14: 113 unique from 1,360 (91.7% dup); model 64/program 46; 19 test-scenario; 5 shared actions 5/5 agree. |
| Subtask generation corpus | done | T15: 71 unique; 63/71 action/command-like (88.7%), only 6 clean goal candidates, parents resolve 71/71; failure/guard data. |
| Subtask contract set | done | T27: 65 valid + 6 real invalid + 388 mutations, validator 0 mismatches; owner/parent/copy/echo guard rows. |
| Personality/sanity corpus | done (partial) | T16: 29 unique; T29 guard 11 valid + 84-row contract set; T39 24 persistence/recovery sequences; T31 sanity policy seed. |
| Sanity channel | S35 real changes + v2 contract + policy seed | T34: 24 real transitions (+1/-2 only, rule baseline). T22 teacher 20/33; T24 probe 6.17 vs 9.50; T30 v2 66/198; T31 48 design-range rows. Next: compare the new policy on the same six turns. |
| Narration training-data expansion | batch 1-4 done | T18: 13 new points + 3 second refs, 88 clauses, all checker 0; 6 duplicate clause texts to dedupe; truncated-result points flagged; next batch needs new scenes. |
| Synthetic-scene narration training set | seed ready | T19: 4 program-constructed points/19 clauses in a new scene, 0 N16 problems; train-only; next: train with vs without, evaluate on mistport (test-only). |
| Teacher narration at scale | 69 teacher + 212 self; 1.7B and 0.5M tagger both positive | T26 harbor 0.410→0.891/0.900; T28 mistport 0.560→0.819/0.864; T36 C 0.904/16-16; T37 tagger 0.599→0.781 (copy 0.683), drill E 0.449 no regression; T32 from-scratch char model fails. Next: second seed, human rating. |
| NPC action text realization (semantic S19, issue 1) | pilot + real corpus | T04 hand seed (39 texts); T12 real corpus (251 clean, 166 structured) but only 258 unique from 8,946 rows. Candidate space must change; pair real distribution with hand tail. |
| Action-scorer value ratings (semantic S19, next step) | blocked (human) | Human 1-5 ratings on real 0.6B NPC actions; needs the user/independent rater. |
| Narration permission isolation | module-level pass | T41: 5 adversarial texts leave committed reads/packet unchanged (vitest, temp file removed); page/IndexedDB still open. |
| Protagonist intent preservation | guard set ready | T35: 80 program rows (8 intents × 5 personas × kept/replaced), validator 0 mismatches; encodes the S33 failure; next: real S33 outputs as a test split. |
