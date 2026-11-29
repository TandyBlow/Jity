# Personality change corpus (T16)

Extracted from `snapshotAfterTurn.transport.points[*].entityDeltas[*].personalityChanges`.
The channel is polluted: prompt echoes and knowledge statements are mixed with
real personality changes; sanity deltas are not present in the point deltas.

## Files

| file | purpose |
| --- | --- |
| `extract.py` | Extracts changes, strips `<>`, dedups, flags prompt-like and knowledge-like texts, marks test scenarios, and counts sanity deltas. |
| `personality-corpus.jsonl` | 29 unique rows with flags and counts. |
| `personality-summary.json` | Counts and examples. |
| `GUARD.md` | Apply-ready output guard for prompt echoes and knowledge statements, with fixtures. |

## Result

| metric | value |
| --- | --- |
| rows / unique | 257 / **29** (88.7% duplicate) |
| prompt-like texts | **6** (e.g., "一句性格倾向，12字以内") |
| knowledge-like texts | **5** (e.g., "知道西回廊有蓝方伤员…") |
| clean unique | **18** |
| supersedes non-empty | 0 |
| split | 23 train-run / 6 test-scenario |
| sanity deltas in point deltas | **0** |

## Use

- Filter `promptLike` / `knowledgeLike` and `split == 'test-scenario'`; the clean
  set is 18 statements across 12 characters — a seed/eval set, not a training
  corpus.
- The prompt echo ("一句性格倾向，12字以内") is a model/prompt bug: the
  instruction is being stored as a personality change. `GUARD.md` has an
  apply-ready rejection guard and fixtures; fix the update prompt too.
- `supersedes` is empty in these snapshots; personality history is not traceable
  from this field. Sanity changes are not in point deltas; find their actual
  channel before building a sanity corpus.

## Boundaries

One world; multiple builds; 29 unique rows; no sanity; no supersession links.
