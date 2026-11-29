# Real-input open-action parses (T63)

Purpose: the semantic lane's first priority is open action parsing on real
player language, not authored examples. These 50 rows are real protagonist
inputs from the evidence runs, parsed independently; the program's own parse is
kept beside them as a baseline only, never as gold.

## Source

`micro-workflow/evidence-*.json`, 186 files; 290 unique train-run inputs after
excluding `sc01–08`/`independent-scenarios`/`decide-scenarios`. 50 sampled by
sha256(text) across 31 files; lengths 6–34 (median 19); 23 compound, 3 with
negation, 2 with anaphora. Conditional inputs are rare in the real distribution
(5/290) and none fell in this sample; the authored `open-action/` batch covers
that case.

## Labels

Two assistants parsed 25 rows each from `text` only; neither saw the program
parse. One entry per predicate, with `actor/verb/target/item/location/
conditions/negated/hypothetical/reference/implicitGoal/intent/span`; `span` is
an exact substring of the input, in order and non-overlapping. `intent` is
`new` unless the text explicitly changes/continues/cancels a prior action.

## Checks

- Shared schema `pipeline/schemas/open-action-real.json`: 50 rows, 50 unique
  texts, intent enum, 0 problems.
- `check.py`: spans are substrings, verbs inside spans, spans ordered and
  non-overlapping, `compound` consistent with the action count. <!-- CHECK-BLOCK -->
- Baseline: `compare_program.py` describes the program's own parse beside the
  independent one (coverage gaps only; not a correctness label). <!-- BASE-BLOCK -->
- Blind verification: <!-- VERIFY-BLOCK -->

## Boundaries

One world, one build; inputs are short (median 19 chars) and conditional /
anaphoric cases are rare; the sample is natural-distribution, not a hard-case
suite. The program baseline has no independent status.

## Use

- Compare the program parser with the independent parse per row; report the
  categories of gap (missed compound, null destination, empty target, `other`)
  rather than a single accuracy.
- Do not treat these labels as product gold; they are assistant-authored.

## Files

| file | purpose |
| --- | --- |
| `extract.py` | builds the 50 inputs + the program parse baseline in `.local/open-action-real/` |
| `merge.py` | merges the two author shards, asserts text/source unchanged |
| `check.py` | span/order/compound checks; writes `rows.check.json` |
| `compare_program.py` | program-vs-authored coverage baseline; writes `program-baseline.json` |
| `rows.jsonl` | 50 parsed rows + `split` |
| `../pipeline/schemas/open-action-real.json` | schema |
