# Third-lane synthesis (2026-11-30)

Scope: T73–T103, data/probe/experiment results for the semantic and narration
lanes. No product code was modified; deliverables are datasets, probes, metrics,
and failure analyses.

## Narration lane

### What works
- **Settlement records as JSON** (`{角色,结果,状态}`) instead of inline
  `角色：结果` removes protagonist-speech artifacts: ferry accept 6→8, mine 2→5,
  permission 4→0/5→2 (T76/T77).
- **Anchored per-clause split** for multi-actor rows: salt blind world 13/15
  accept, 9/15 joint vs 10/15 and 5/15 for single records (T80); dev ferry+mine
  2/10→5/10 (T79).
- **Recipe** with exact prompts/params: `design/research/pipeline-recipe-2026-11-30.md`.

### What fails
- Unanchored splitting (T78), scene state inside clause prompts (T82, 0/10),
  same-model self-check (T83, misses known errors), one-shot feedback rewrite
  (T84, 2/5→2/5), copy-then-edit (T99, 0/5).
- **Runtime distribution**: 35 real T61 turns give 9–10/35 accept (T100); clause
  splitting 8–11 (T101, judge variance); authored-data verifier selection 6–14
  (T102). Authored-world 44–67% does not transfer.
- Judge variance is large: the same output sets move 8–14/35 across judge pairs.

### Gaps / next
1. Runtime-trained model (LoRA on runtime facts) — blocked on HPC.
2. Fact/result errors inside clauses remain; constrained editing or a stronger
   teacher needed, not more prompts.
3. Any adoption should be evaluated on the runtime fixture
   (`artifacts/goal/pipeline-runtime/`), not only T66/salt.

## Semantic lane

### Sanity runtime gate
- T56-trained gate fires on **33/33** runtime contexts (T86); eventType cannot be
  inferred lexically (T87, 0/33; in-domain 0.30–0.35).
- Adding T60 runtime negatives silences it (T88, 6/6→0/6) but misses the positive.
- Adding 20 authored runtime positives hits the single T60 positive (T94, 1.0) and
  detects 19/19 held-out authored positives (T95) — but over-fires on 33/40 real
  T61 actions (T97), and adding real T61 negatives silences both (T98). No
  separating point in TF-IDF space; gate not deployable. Package
  (`sanity-gate-runtime/`) is research-only.

### Decisions and conditions
- In-domain conditions are used: 0.84, 5/5 variable scenarios (T89); input-only 0.20.
- Cross-world: 0.542, 24/24 scenarios vary but ~46% map wrong (T90); personality
  strongest (0.417), tasks weakest (0.242), fields complementary (T91); field
  dropout hurts (0.542→0.483, T92).
- Next: condition-decision contrast pairs; runtime-format conditions.

### NPC, semantics, injury
- NPC continuous plans: 40 records, 120 steps, 52 collaboration links, 80 knowledge
  limits, audit 12/14→14/14 (T96).
- Open actions with conditions/reference: 40 inputs/70 actions, audit 29/40→40/40
  (T81).
- Injury attribution add-data: no cross-world gain (self +0.033, other −0.033,
  severity −0.033; T103); label convention/representation is the bottleneck.

## Cross-cutting lessons
1. **Distribution beats volume**: authored-world gains shrink or invert on runtime
   data; always report by distribution.
2. **Judge variance** rivals effect sizes on hard sets; use fixed panels or human
   eval before claiming wins.
3. **Independent audit finds what self-check misses**; same-model verification is
   not evidence.
4. **Label conventions** (healed=no/none, other_injured agreement) must be
   explicit; a convention mismatch looks like model failure.

## Blockers
- HPC unreachable (two submissions, 12 connection timeouts; a 5 s probe also
  fails): no LoRA training or runtime-model training has run.
- Adoption by N91/S48/S49/S50 is pending; the lane handoff lists apply/check items.

## Artifacts index
`design/research/DELIVERY-LOG.md`, `HANDOFF.md`; data dirs under
`artifacts/goal/` (T73–T103), registry at `artifacts/goal/data-registry/`.
