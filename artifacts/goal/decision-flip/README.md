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

## Cross-world flip (T90)

Same probe trained on T49, tested on T68 (120 rows, 24 new-world scenarios).

| arm | acc | variable scenarios | predicted variable |
| --- | --- | --- | --- |
| input + condition | 0.542 | 24 | **24/24** |
| input only | 0.200 | 24 | 0/24 |

- Cross-world the model still varies every scenario's prediction with the
  condition (24/24), so it is not collapsing to one decision per scenario; it is
  varying but wrong on about 46% of rows.
- The earlier T68 arm (0.458/0.465) used a different setup; 0.542 is not a new
  SOTA, only a flip-behavior measurement.
- The cross-world gap is a semantic-mapping problem, not condition blindness;
  next experiments should target mapping accuracy, not more condition text.

## Field-dropout augmentation (T92)

Train T49 with five extra copies per row, each dropping one condition field;
test T68.

| arm | T68 acc | predicted variable |
| --- | --- | --- |
| baseline | **0.542** | 24/24 |
| field dropout | 0.483 | 24/24 |

- Dropout lowers accuracy by 5.9 points. The damage comes from copies that drop
  personality, the strongest single field (T91); training teaches the model to
  ignore it.
- Augmentation is not neutral: preserve the fields that carry the mapping.

`artifacts/goal/decision-flip/{README.md, probe_flip.py, probe-flip.json,
probe_flip_cross.py, probe-flip-cross.json, probe_fields.py, probe-fields.json,
probe_dropout.py, probe-dropout.json}`. T89–T92.

Label source: T49/T68 assistant-authored conditions/decisions.
