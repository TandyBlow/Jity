# Verifier-guided runtime selection (T102)

Can a verifier trained on authored narration outputs pick better runtime
candidates (best-of-3)?

- Train: 144 labeled authored outputs (T66 I arm, salt S/PA, ferry structured,
  mine structured), char TF-IDF + logistic accept/reject.
- Leave-one-dataset-out accuracy: ferry 0.63, mine 0.53, salt 0.60, t66 0.67.
- Candidates: 3 runtime sets on the 48 split-prompts (temp 0.2 / 0.7 / 1.0).
- Selection: argmax P(accept) per row → 22 from t02, 9 from t07, 4 from t10;
  `select.json`, `selected.jsonl`.
- Judging: judge A 35/35; judge B partial (17 rows, 3 accepts); the other B
  shard never completed.

## Results

| arm | accept | length | joint | reject types (A) |
| --- | --- | --- | --- | --- |
| T100 single prompt | 9–10/35 | 31/35 | 8/35 | result 19, fact 13, permission 3 |
| T101 split clauses | 8–11/35 | 31/35 | 10/35 | result 18, fact 11, permission 0 |
| T102 verifier selection | **7/35** | 30/35 | 7/35 | result 20, fact 13 |

- Verifier-guided selection does not improve on the split arm (7 vs 8–11) and is
  at the bottom of the single-prompt range.
- LODO 0.53–0.67 is too weak to rank runtime candidates; the verifier inherits
  authored-world cues that do not separate runtime outputs.

## Reading

- Best-of-n selection with an authored-data verifier is not a gain. A runtime
  verifier would need runtime accept/reject labels and probably a stronger
  encoder; the same data bottleneck as the generator.
- Report runtime work as: generate (T100/T101) and select (T102) both fail; the
  remaining lever is training on runtime data or a stronger model.

Label source: assistant judges; verifier is a probe, not a product component.
