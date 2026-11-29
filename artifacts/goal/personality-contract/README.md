# Personality-update contract rows (T29)

Program-verified valid/invalid rows for the personality update guard: the text
must be non-empty, at most 12 chars (the product prompt's limit), not a prompt
echo, not a knowledge statement, and contain no character name.

- 29 real rows from T16, labelled by these rules: only **11 pass**;
  18 violate (8 too long, 6 prompt echoes, 5 knowledge-like, overlaps explain
  the rest).
- 55 mutations from the valid rows: empty, too_long, prompt_echo,
  knowledge_like, name_in_text.

`check.py` re-derives every label; 0 mismatches.

## Files

| file | purpose |
| --- | --- |
| `build.py` | Labels T16 rows and adds mutations. |
| `rows.jsonl` | 84 rows with source ids, text, label, violation. |
| `check.py` | Independent validator and label check. |
| `summary.json` | Counts. |

## How to use

- Train a classifier/guard to reject prompt echoes, knowledge statements, names
  and over-long text before a personality change reaches the state.
- Note the length rule comes from the product prompt; the backend does not
  enforce it. If the product relaxes the limit, recompute.

## Boundaries

One world, 29 source rows, program mutations; no model output and no human
rating. The valid rows are only "structurally clean", not judged for quality.
