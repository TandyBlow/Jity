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

Conventions used by both authors: interrogative content inside a quoted question
belongs to the asking action, not to separate actions; inanimate result clauses
(锁扣卡死) are not actions; a joint subject (两人) uses actor 我; verb-complement
compounds (走进/推开/挂到) stay single; 再问一遍 / 重新插回 count as `new` because
`continue` is reserved for explicit 继续/还是; a negated span (打不开) keeps the
positive verb (打开) with `negated: true`.

## Checks

- Shared schema `pipeline/schemas/open-action-real.json`: 50 rows, 50 unique
  texts, intent enum, 0 problems.
- `check.py`: spans are substrings, verbs inside spans (a negated span such as
  打不开 may carry the positive verb 打开), spans ordered and non-overlapping,
  `compound` consistent with the action count. Result: 50 rows, 81 actions,
  22 compound, 1 negated, 1 conditional, 0 problems.
- Baseline: `compare_program.py` describes the program's own parse beside the
  independent one (coverage gaps only; not a correctness label). Program parse:
  47 actions vs 81 authored; 3 rows with no protagonist parse; 11 rows
  `other`-only; **22/22 compound rows have ≤1 program action**; 9 rows whose
  authored parse has a movement/location but the program's destination is null;
  28 rows with an authored target but empty program `targetIds`.
- Blind verification: 20 rows sampled by sha256(id), fresh assistant, five
  checks (span/order, predicate coverage, flags/reference, intent, compound):
  **20/20 accept**. The author conventions (quoted interrogatives folded into
  the ask, inanimate result clauses omitted, causative 让 subsumed, repeats as
  `new`) were accepted; target/item/location role consistency was out of scope.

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
