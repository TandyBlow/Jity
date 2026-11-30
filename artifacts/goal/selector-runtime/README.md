# Verifier-guided runtime selection (T102)

Can a verifier trained on authored narration outputs pick better runtime
candidates (best-of-3)?

- Train: 144 labeled authored outputs (T66 I arm, salt S/PA, ferry structured,
  mine structured), char TF-IDF + logistic accept/reject.
- Leave-one-dataset-out accuracy: ferry 0.63, mine 0.53, salt 0.60, t66 0.67.
- Candidates: 3 runtime sets on the 48 split-prompts (temp 0.2 / 0.7 / 1.0).
- Selection: argmax P(accept) per row → 22 from t02, 9 from t07, 4 from t10;
  `select.json`, `selected.jsonl`.
- Judging: judge A 7/35; original judge B 6/35; a replacement pair scores the
  same outputs 11/18 + 3/17 = **14/35**. The accept range is therefore 6–14/35,
  and judge variance dominates the comparison.

## Results

| arm | accept | length | joint | reject types (A) |
| --- | --- | --- | --- | --- |
| T100 single prompt | 9–10/35 | 31/35 | 8/35 | result 19, fact 13, permission 3 |
| T101 split clauses | 8–11/35 | 31/35 | 10/35 | result 18, fact 11, permission 0 |
| T102 verifier selection | 6–14/35 (A 7, B 6, B' 14) | 30/35 | 7/35 (A) | result 20, fact 13 |

- The selected arm cannot be separated from the split or single arms given judge
  variance: A/B put it at 6–7, the replacement pair at 14.
- The lesson is not "selection works" or "selection fails"; it is that the
  runtime accept metric is not stable enough to rank these arms without a fixed
  judge panel or human evaluation.
- LODO 0.53–0.67 verifier is weak regardless; do not adopt.

## Reading

- Best-of-n selection with an authored-data verifier is not a gain. A runtime
  verifier would need runtime accept/reject labels and probably a stronger
  encoder; the same data bottleneck as the generator.
- Report runtime work as: generate (T100/T101) and select (T102) both fail; the
  remaining lever is training on runtime data or a stronger model.

Label source: assistant judges; verifier is a probe, not a product component.
