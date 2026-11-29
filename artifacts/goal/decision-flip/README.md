# Decision condition-flip probe (T89)

Does the in-domain decision model actually use the condition, or does it fit the
scenario alone?

- Data: T49 decision-grid, 120 rows, 24 scenarios x 5 conditions; scenario-held-out
  split 95/25.
- Arms: `input + condition` vs `input` only (char 1-3 gram TF-IDF + logistic).
- Metrics: row accuracy; among test scenarios whose gold decisions vary across
  conditions, how many also have varying predictions.

## Results

| arm | test acc | test scenarios | variable scenarios | predicted variable |
| --- | --- | --- | --- | --- |
| input + condition | **0.84** | 5 | 5 | **5/5** |
| input only | 0.20 | 5 | 5 | 0/5 |

- Full features reproduce S48's ~0.80 and, in every test scenario where gold
  decisions differ across conditions, predictions differ too.
- Without conditions the model collapses to one decision per scenario (0/5) and
  accuracy falls to 0.20.

## Reading

- In-domain, the condition text is genuinely used: the model is not a scenario
  classifier. S48's browser arm has a real conditioning signal.
- This does not contradict T68 (cross-world 0.458): the same model fails when the
  condition wording/world changes. The gap is transfer, not condition neglect.
- Caveat: 5 test scenarios, all variable; the flip metric is coarse.

Label source: T49 assistant-authored conditions/decisions.
