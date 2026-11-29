# Research records (Chapter 8 material)

One file per experiment. Each record answers a research question with measured
numbers, states the conditions under which it holds, and ends with a design
principle that can be cited. Records are written when the experiment runs, not
after the fact; failures stay in.

## Format

```text
# E<nn> <short title>
Question      one sentence, the research question
Setup         code paths, page/offline, model ids and hashes, driver hash
Data          ids, counts, splits/holdouts, label provenance
Arms          what is compared and how each arm decides
Metrics       definitions and thresholds (frozen before the run)
Results       tables with real numbers; failures included
Conditions    what the numbers do and do not cover (proxy vs device, sample size)
Principle     one or two sentences a paper can quote
Artifacts     evidence files, manifests, commits
```

## Index

| id | title | status |
|---|---|---|
| E01 | Information extraction: rule distillation vs appearance-level holdout | done |
| E02 | Fact-support verification: claim vs settled record | done |
| E03 | Existence-gated decision arm for information reads | done (experimental) |
| E04 | Mobile-proxy timing composition | done (proxy only) |
| E05 | Deployment parity: PyTorch vs int8 ONNX heads | done |
| E06 | Information as events: independent annotation vs clause labels | done |
| E07 | Negation/failure probes with verified golds | done |
| E08 | Same-budget decomposition: shared vs split heads | done (criterion partly met) |
| E09 | Narration representation A/B: prose-facts vs serialized | done (prose-facts direction) |
| E10 | Outcome relation: model head vs rule on narration | done (HPC) |
| E11 | Condition relation: fact vs task goal | done (HPC, directional) |
| E12 | Decide vs shadow on read turns: where the model's turn never comes | partial (turn 4 unmeasured) |
| E13 | Cross-turn relation: prior point in the goal decision | done (HPC, directional) |
| E14 | Relation heads: int8 export and decision parity | done (deployment-ready) |
| E15 | Five-arm scoreboard: measured cells and gaps | done (2/5 fixed, 1/5 end-to-end) |
| E16 | Cross-appearance negatives fix the extraction pointer | done (holdout 8/9 when decided) |
| E17 | Decide arm increments predate the topic guard | done (3 corroborated decisions) |
| E18 | Contribution accounting for the hybrid arm | done (5131 micro vs 133 LLM) |
| E19 | Per-role guard: model channel measurable in the page | done (1 decision/turn) |
| E20 | Five-arm end to end: the LLM arm | done (26/48 state, 264 s) |
| E21 | Micro-generative arm: measured below its gate | done (0% event exact) |
| E22 | Mobile-proxy timing: current build | done (218.6/252.8 s, still 4x) |
| E23 | LLM fixed-event cell: direct four-state probe | done (7/19 vs heads 17/19) |
| E24 | 20-input acceptance on the micro default | done (20/20 gates) |
| E25 | Phone real device: single 0.6B CPU arm, two turns | done (25.2/193.3 s; WebGPU still crashes) |
| E28 | Narration reverse decomposition: six-operation taxonomy, open share | done (30-sample manual: open 3.6%) |
| E29 | Memory baseline: single-engine arm on desktop | done (page 0.72 GB attribution; Edge RSS peak 4.65 GB; JS heap 58 MB) |
| E30 | Planning dataset v0: fact-clause selection and order | done (58.8% clauses expressed) |
| E31 | Program reconstruction baseline | done (program plan 0.21 / oracle plan 0.29 char F1) |
| E32 | Clause selection model (0.1M logistic) | done (grouped CV F1 0.906; reconstruction 0.265) |
| E33 | plan-to-prose v0 (0.84M char transformer) | negative (charF1 0.332 but degenerate/garbled samples) |
| E34 | Word-level edit profile | done (delete 63.8%, replace 22.6%, keep 11.5%, insert 2.1%) |
| E35 | Edit decoder v1: char keep/delete tagger | done (charF1 0.465, zero invention, but char-scrambled output) |
| E36 | Edit decoder v2: word-level span pointers | done (charF1 0.459, wordRatio 0.312, zero invention, incoherent) |
| E37 | Replacement layer: phrase rewrite pairs + tiny seq2seq | negative (exact 1.2%, charF1 0.212; needs joint decoding) |
| E38 | Joint edit decoder v1 + phase-3 synthesis | negative (mode collapse; data volume is the bottleneck) |
| E39 | Corpus ceiling: all human-written targets sum to 362 passages | done (expansion needs new human writing) |
| E40 | Snapshot growth: 200 KB/turn, dominated by per-point full states | done (pointStates 1.77 MB over 12 turns) |
| E41 | Hand-written expansion: 62 targets, corpus 362 to 424, frozen holdout | done (410 SFT rows; curve run in E43) |
| E42 | Semantic context sizing: 64k real calls, KV budget, page memory | done (max 6,797 tokens; 8192 is safe) |
| E44 | Context-aware rewrite choice: retrieval and a 10-feature ranker | done (rank 0.116 vs freq 0.104 exact) |
| E45 | Zero-invention pointer editor (copy + learned order) | done (charF1 .431, zero invention, 13 test) |
| E46 | 1.7B LoRA data curve, same 58-prompt holdout | negative (290 rows .709 vs 339 rows .671) |
| E47 | Semantic ctx A/B, headless single turn | done (12288 2342.7MB vs 8192 2064.3MB, delta 278MB) |
| S1 | Synthesis 2026-11-28: what is publishable, what is still open | done |
| E48 | Memory levers measured: browser 731MB, Next 270MB, KV q4 −227MB, n_batch no-op, URL/OPFS no-op | done |
| E49 | Pointer v3: beam search +0.05, bigram prior hurts every metric | done (λ=0: .600/.496/.495, zero invention) |
| E50 | Sentence frames from fact clauses: generic patterns express 10/10, charF1 .899 vs human | done |
| E51 | Frame v2: 160 annotations, slots are verbatim fact spans, frozen inventory | done (160/160 render, held-out 27/30) |
| E52 | Structure model: 1.24M end-to-end pattern+span | negative (test .036 vs .107 majority; oracle 0.706) |
| E53 | Semantic LLM call audit with per-task attribution | done (344 calls/20 turns; handoff) |

> 编号前缀（2026-11-28）：叙事实验用 `N`，语义实验用 `S`，实验平台用 `P`；
> 第三方数据/泛化实验用 `T`（2026-11-29 起，独立评价与交付数据）。
> 本页 N01–N08 即 2026-11-28 之前的 E54–E61（与语义分支的 E54–E57 冲突后重编）。
| N01 | Role parse of settled facts: 36% subject-less, 4.5% recoverable from settlement | done (bundle fixed) |
| N02 | Rule composer baseline: fidelity by construction, length 0.45x, drops 36% of clauses | done (bundle fixed) |
| N03 | Rule organization: 29 merges (1.8%), event clustering is the missing step | done (bundle fixed) |
| N04 | Event clustering: discourse inheritance recovers 26% at 86% precision; 693 merges; log feel is in the facts | done |
| N05 | Per-point grounded eval: 1.7B covers 57% of facts and 0% of NPC outcome labels; rules 67%/100% | done |
| N06 | Delta narration: 82% of fact clauses repeat; delta arm covers 100%/100% in 57% of current chars | done |
| N07 | Zero-parameter candidate: action opening + delta + all results; 103 chars/point, 100%/100%, 0.069 ms | done |
| N08 | Failure taxonomy: candidate has 0 misattribution and 100% outcome labels; current arm omits 99% | done |
| N09 | Page integration: rules arm runs 3/3 turns, loads only the 0.6B, 554-593 chars/turn | done (3-turn smoke) |
| N10 | Sentence-boundary probe, content-grouped: 0.801 vs 0.588; 267 pairs = 63 contexts; 13.08 -> 10.55 sentences | done (21% ceiling gap) |
| N11 | Acceptance: 8/8 scenarios clean, 17/20 inputs clean, restore 8->8, only the 0.6B requested | interrupted by memory guard at 17/20 |
| N12 | Boundary model in the renderer: 13.08 -> 10.12 sentences/point, zero fragments lost (OOF 10.55) | done (offline prototype) |
| N13 | Annotation schema pilot: selection+groups render deterministically; join punctuation and selection policy are the gaps | done (2 points) |
| N14 | Boundary model asset: 31KB, 1,974 non-zero weights, independent recompute 267/267 | done (not wired, per review) |
| N15 | Naturalness gap: aspect, connectives, entity-attribute rewriting and ellipsis, not grouping | done (analysis) |
| N16 | Natural reference + grounding checks: 20 points, 151 clauses, 0 problems; per-result and per-attribute checks | done (20 points) |
| N17 | Edit operations: all 25 single-source clauses edited, median 16.7% chars | done |
| N18 | Fact projection: 47.4% of fact sentences split into entity + attributes (mean 2.14) | done |
| N19 | Acceptance matrix: 8/8 scenarios, 20/20 inputs, offline and regeneration pass; mobile 229-298 s/turn | done |
| N20 | Selection policy v0: results and actor facts mandatory; lookup facts optional; markers never written | done (20 golds) |
| N21 | Gold-clause grouping model: leave-one-point-out 0.964 vs 0.478 always-join | feasibility (20 points) |
| N22 | Three-arm comparison: 1.7B covers 40% of gold at 0.523 edit; program covers 100% at 0.254 | done |
| N23 | Grouping model asset: 33.5KB, 2,389 weights, Python 247/247 and TS 20/20 parity | asset only, not wired |
| N24 | Mobile attribution: emulation runs CPU-only (phone default) and reloads the model 6x in 3 turns | done |
| N25 | Edit-rule prototype: projection + attribute order reaches 0.839 vs gold, verbatim 0.523 | done (9 clauses) |
| N26 | End-to-end program arm: grouping + projection cuts edit distance 0.260→0.233 at gold sentence count | done (20 points) |
| N27 | Edit layer v3 wired into the rules arm: all 14 projections grammatical, page text clean, edit distance 0.224 | done (1-turn page evidence) |
| N28 | Blind evaluation packet for the program arm vs gold vs 1.7B, identities shuffled | ready, awaiting human scores |
| N29 | Fragment addresses cover 81% of hand slots; deterministic filling reaches charF1 0.680 vs E52 oracle 0.706 | done (28 grouped test rows) |
| N30 | Filler v1 adds template pairing and clause-source constraints: charF1 0.786, slot exact 0.722, 18/28 rows exact | done |
| N31 | Learned fragment-candidate ranker (24k candidates) scores 0.696, below the 0-parameter filler: supervision is the limit | done |
| N32 | Rule-based pattern selection scores 0.393 pattern accuracy, above the E52 small model (0.250); charF1 0.811 without oracle pattern | done |
| synthesis 2026-11-29 | Pointer-scheme comparison across E52/N29-N32 | done |
| N33 | First-person restatement in the rules arm; fixes the s13 echo flag | done (unit tests + 1-turn page recheck) |
| N34 | Acceptance refresh on the edit-layer build: 8/8, 20/20, offline 3/3, mobile 202-298 s | done |
| N35 | Same-input comparison: 8 scenarios and 20 inputs; 1.7B binds 0.018 of 275 results vs 0.993 for rules | done |
| N36 | Inter-clause relations: marker rules recover 57%; the rest is authorial choice, not fact text | done |
| N37 | Frame pipeline on independent gold clauses: 0.51 charF1 vs 0.851 verbatim; use frames for tuple facts, not clause-like input | done |
| N38 | Result-line separator when settlement splits one action into two facts; semantic handoff noted | done (unit test + 1-turn page check) |
| N39 | Rubric eval on eight scenarios: rules bind 0.966 of results and keep 0.902 of negation; 1.7B binds 0.092 and keeps 0.006 | done |
| N40 | Real clauses fit the frozen frame inventory 97.4% (0.818), but automatic selection+filling stays at 0.534 vs 0.845 verbatim | done |
| N41 | Learned frame choice on teacher data: 0.639 accuracy, but the filler only realizes 0.417 | done |
| N42 | Slot ranker trained on teacher slots: charF1 0.569, best automatic number on real clauses, still below 0.845 verbatim | done |
| N43 | E52-style 99K char-pointer model retrained with teacher clauses: 0.618 free-pattern charF1, best automatic number | done |
| N44 | Routing frames by source count scores 0.628 vs 0.851 for verbatim; clause-shaped input should never use frames | done |
| N45 | Narration component latency: 0-1 ms per point on desktop and mobile emulation; the 60 s gate is semantic-bound | done |
| N46 | Tuple-shaped input: automatic frame selection keeps only 18.2% of attributes; coverage-first chaining keeps 100%; dataset materialized | done |
| N47 | Cross-point result dedupe: duplicate sentences 10→0 with result binding unchanged at 0.968 | done |
| N48 | Frame model asset: 98,994 params, 456 KB ONNX, 80/80 parity, 1.13 ms CPU | done |
| N49 | POV filter and bookkeeping removal: sc01 prose 594→317 chars, off-screen results dropped | done |
| N50 | Planning gap: 61% of gold clauses merge 2-3 program sentences, order never changes, surface edit 16.7% | done |
| N51 | Edit-op lexicon loses to verbatim copy (0.726/0.669 vs 0.812); the editor needs a contextual model | done |
| N52 | HPC comparison: 192K free-generation seq2seq reaches 0.930 (25/32 exact), tagger 0.875, copy 0.786; 5M/10M collapse | done |
| N53 | Paragraph demo with oracle grouping: 0.915-0.930 paragraph similarity; long-clause decode loops remain | done |
| N54 | End-to-end with predicted grouping: 0.730 mean paragraph similarity; three style candidates await the user anchor | done |
| N55 | Focus-first rule pipeline: turn type + retrieval + introduced-set cuts facts to 2-4 per turn and stops repeats | done |
| N56 | Revised continuous samples (no input restatement, facts fixed) + 32-turn dataset with known/new/literary layers across two worlds; selector gaps: observe recall, unseeded introduced-set, contradictory intent | done |
| N57 | World-2 focus sample: old references list the visible state, focus version keeps the action object; settled dialogue rendered as direct speech | done |
| N58 | Lighthouse five-turn demo: automatic NPC turn, failure as experience, partial success, shouted dialogue, cross-turn lamp motif | done |
| N59 | Expression boundary by player impact (not description category) + proposal/validate protocol for model-invented details | done |
| N60 | Rules gate passes the user's 6 boundary cases; matched-turn prose-to-input bigram overlap 0.154 vs 0.365 before revision | done |
| N61 | Minimal proposal loop: fabricated faction answer and psychology rejected, sensory line accepted; rule explanation needs the semantic validator | done |
| N62 | Three-judge panel: Y (sensory) > X (restrained) > Z (staccato) unanimously; fixture p05/p06 tide conflict; adopted W = Y with attribution and tide fixes | done |
| N63 | Focus-conditioned 19-turn smoke test: sim 0.135 vs copy 0.314, cross-turn leakage; data scale is the blocker | done |
| N64 | Foyer segment: user-written sc07 enters the dataset verbatim; hatch→foyer→table continuity with proxy turns around it | done |
| N65 | Scenario first four turns: unanswered question, courtyard ceasefire shout, equipment shed, magazine transfer; E is now a full 8-turn session | done |
| N66 | Five-fold session holdout: all folds below copy (best 0.175 vs 0.268); pastiche across training targets and one repetition loop | done |
| N67 | Edit tagger beats free generation in all five folds (0.213-0.330 vs 0.067-0.175), passes copy in fold B; over-deletion is the main failure | done |
| N68 | Length-calibrated editor reaches copy parity (0.362 vs 0.361 mean), beats copy in three folds; 70K params vs 174K-211K for free generation | done |
| N69 | Clean source + per-turn length: mean 0.389 vs copy 0.383, four folds above; the win partly keeps the player action sentence | done |
| N70 | Action-span role feature fails to stop restatement (0.23-0.58) and lowers similarity to 0.371; move the filter into the input projection | done |
| N71 | Facts-only source cuts restatement to 0.07-0.16 at copy parity (0.494 vs 0.495); remaining task is clause linking, not deletion | done |
| N72 | Facts-only free generation still fails (0.150 vs editor 0.494); clause linking must stay inside the edit/plan framework | done |
| N73 | Insertion threshold 0.3 vs 0.5 changes nothing (0.493 vs 0.494); connective capacity, not threshold, is the limit | done |
| N74 | Readability diagnostic: 1.67 semicolons vs 0.11 in gold, 35 vs 60 chars; gap is boundary choice and connectives, not clause length | done |
| N75 | Programmatic boundary rewrite: semicolons 1.67 to 0 and similarity 0.475 to 0.497 at zero parameters | done |
| N76 | Twenty-turn middle excerpt: five short/no-action turns added; s10/s12/s14 skipped on fixture contradictions | done |
| N77 | Six-fold 32-turn: editor 0.510 vs copy 0.518; boundary rewrite lifts to 0.529, four folds above copy | done |
| N78 | Five-judge evaluation: naturalness 1.70/5, readability 2.17/5 despite 0.529 similarity; insertion artifacts and fabrication | done |
| N79 | Insertion whitelist removes fabrication but produces function-word spam ("的门", "有是"); char-edit approach at its ceiling | done |
| N80 | Program baseline beats the model 3.25 vs 1.75 naturalness (10 wins, 1 loss, 5 ties); product baseline should be program-first | done |
| N81 | Blind three-arm: gold > product rules > 1.7B on all eight items; the in-service 1.7B is below the program baseline | done |
| N82 | Scale sweep 0.1M-30M on 75 pairs: no positive scaling; 30M tagger collapses to identity copy; data and training method are the blockers | done |
| N83 | 98 pairs + early stopping/trigram: tagger 1M 0.648 beats copy; seq2seq peaks at 10M 0.282; 30M still collapses | done |
| T02 | Cross-world transfer: grouping AUC 0.56-0.65, projection covers 4/37 clauses, two references disagree on 27% of merges | done |
| T01 | Entity-renaming probe: env head name-robust (0.955/0.962, 1.9% flips); info flips 3.4-11.5%; renaming augmentation loses to a same-size duplication control | done |
| T03 | Action goal-copy audit: 61/124 accepted NPC actions copy >=8 goal chars; the current guard passes 17 of them (5 unique) | done |
| T04 | Structured-action realization seed: 13 structures, 39 hand realizations and 31 template texts, all guard-clean; the recorded baseline fails the 8-char guard in 12/13 | pilot |
| T05 | World-1 second references: T05 19/31 (0.613) + T18 batch2 26/42 (0.619); same-world 45/73, with T02 64/99 | done |
| T06 | Data registry: 14 datasets hashed; semantic test 0/8 in training; 6/8 test scenarios also used by narration W1 | done |
| T07 | Matched-pair contrastive support: info 0.663->0.782 (below rule 0.871), env 0.532->0.705 (above rule 0.509); fixed holdout 5/10 -> 9/10 | done |
| T08 | Cross-world support on mistport: rule 1.000, baseline 0.500, contrastive 0.667; the model fails a lexically solvable set | done (negative) |
| T09 | Support pair-count curve: hard-negative recall saturates at 50% (0.825 vs 0.807), acc/F1 still rise at 100% (0.736/0.626 -> 0.798/0.723) | done |
| T10 | Support rule audit: info 0.871, env 0.509, mistport 1.000; rule baseline required, model gains only on env and the 20 info hard negatives | done |
| T11 | env_partial seed: 16 program-constructed mistport rows (6 partial); offline rule 0.938 / F1 0.952; model eval pending (memory guard) | seed ready |
| T12 | Real action corpus: 8,946 rows -> 258 unique (97.1% duplicate), median 3 unique per evidence file; 251 clean / 166 structured | done |
| T13 | Task cross-turn corpus: 130 unique, 122 cross_turn; 16 test-scenario excluded, 114 train-run; verifier yes 85 / no 9 / partial 4 / none 32 | done |
| T14 | Action-to-target corpus: 1,360 rows -> 113 unique (91.7% dup); model 64/program 46; 19 test-scenario; 5 shared actions agree 5/5 | done |
| T15 | Added-subtask corpus: 328 rows -> 71 unique (78.4% dup); 63/71 action/command-like (88.7%); only 6 clean goal candidates; parents resolve 71/71 | done |
| T16 | Personality corpus: 257 rows -> 29 unique; 6 prompt echoes, 5 knowledge-like, 18 clean; sanity deltas 0; 6 test-scenario | done (partial) |
| T17 | Sanity audit: 186 files, 14 characters, 1 distinct sanity value each, 0 change events; duty unexercised, no corpus | done (negative) |
| T18 | Narration expansion: batches 1-4 (13 new points + 3 second refs), 88 clauses, all N16 checker 0 | done |
| T19 | Synthetic-scene narration: 4 program-constructed points, new scene/characters, 19 clauses, 0 N16 problems; train-only, transfer test on mistport | seed ready |
| T20 | Second-reference grouping augmentation: base 0.964 vs augment 0.955 (14 clean points 0.966 vs 0.960); alternate labels are not extra ground truth | done (negative) |
| T21 | Sanity recalc events: 257 observations, 33 unique, all pair with personality changes and all keep the current value; shape/negative seed, positives need a value policy | done |
| T22 | Sanity teacher seed: 33 rebuilt prompts, 33/33 parsed, teacher changed 20 values (16/27 train-run), product 0; teacher-only, not gold | seed ready |
| T23 | Teacher narration pipeline: 71 attempted synthetic points, 69 kept (53 train / 16 eval by action), strict free-text checks; batch 2 stopped by memory at 11/240 | batch 1+2 partial |
| T24 | Sanity teacher probe: MAE 6.17 vs identity 9.50 on 6 held-out, exact 0 vs 2; signal present, exact imitation fails | done |
| T25 | Sanity contract rows: 33 valid + 231 program mutations, independent validator 0 mismatches; guard/error-update data | done |
| T27 | Subtask contract rows: 65 valid + 6 real invalid + 388 mutations, validator 0 mismatches; owner/parent/copy/echo guard data | done |
| T26 | Narration A/B on HPC: base 0.798 vs +teacher 0.803 on drill holdout; harbor 0.417 vs 0.891; check pass 0/16 vs 13/16 | done (positive) |
| T28 | Cross-world A/B on mistport: charF1 0.531→0.819, coverage 0.765→0.933, invented 9.0→4.8, 8/8 points improve | done (positive) |
| T29 | Personality contract rows: 84 rows (11 valid, 18 real invalid, 55 mutations), validator 0 mismatches; prompt-echo/knowledge/name/length guard | done |
| T30 | Sanity contract v2 (S35): independent sanity allowed; 66 valid + 198 structural violations, validator 0 mismatches | done |
| T31 | Sanity value-policy seed: 48 program events, 6 categories with user-proposed ranges (0 / 0..-2 / -3..-8 / -10..-25 / +1..+3 / +3..+10), validator 0 mismatches | design seed |
| T32 | Micro-model probe: 0.86M char seq2seq on 53/26 teacher pairs scores 0.357/0.363 vs copy 0.693, 0/16 check pass; the 1.7B gain does not transfer to this micro scale | done (negative) |
| T33 | Self-generated bulk: B adapter on 229 points yields 212 passes (92.6%), split 183/29; separate source, not teacher/gold | batch done |
| T34 | S35 real sanity changes: 6 turns, 24 transitions, +1×10 / -2×14 only; rule-generated baseline, not gold | done |
| T35 | Protagonist intent-preservation rows: 80 program rows (8 intents × 5 personas × kept/replaced), validator 0 mismatches; encodes the S33 failure | done |
| T36 | Self-augmented arm C (348+53+183): harbor 0.904 / 16 of 16 checks, drill 0.815, mistport 0.848; small gain over B, no holdout cost | done |
| T37 | Tagger micro-model (0.5M) two seeds: harbor 0.599→0.781 / 0.545→0.792 (copy 0.683); drill E up both seeds | done (positive) |
| T38 | Open-semantics rows: 60 program sentences (negation/compound/condition/reference), validator 0 mismatches | done |
| T39 | Personality persistence rows: 24 program sequences (persist/replace/remove/recovery), validator 0 mismatches | done |
| T40 | NPC action records: 9,485 events → 496 unique, sources program/model/micro, 87 with error, 0 field problems | done |
| T42 | Assistant as teacher: 45 hand-written paragraphs, 45/45 pass; arm M (base+30) harbor 0.632 (check 4/16), drill 0.824, mistport 0.776 | batch 1-3 + arm |
| T45 | Independent snow test (built after development, 8 new actions): A2 0.446/0-8, M 0.738/4-8, B 0.861/7-8, S1 0.849/7-8, C 0.891/6-8 | done (independent) |
| synthesis 2026-11-29 third lane | T07 positive support contrastive; cross-world T02/T08; T03/T04 data quality; T06 registry; handoffs | done |
| handoff 2026-11-29 | Apply-ready handoff index: support pair patch, 8-char guard, projection fixtures, data list | ready |
| status 2026-11-29 | Goal completion checklist with evidence and open items | done |
