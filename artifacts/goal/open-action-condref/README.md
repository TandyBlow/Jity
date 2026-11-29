# Open-action conditions/reference batch (T81)

Extends open-action coverage with conditional, referential, negated,
hypothetical and compound inputs in two new worlds (高原驿站, 沙漠商队).

- `rows.jsonl` — 40 inputs / 70 actions in the `open-action` format:
  `actor, verb, target, item, location, conditions[], negated, hypothetical,
  reference, implicitGoal, intent, span` plus `compound` and `split`.
- `check.py` — structural gate: spans exact substrings, compound consistent,
  no duplicate texts, split=train.
- Coverage: conditions 25, reference 19, negated 11, hypothetical 16;
  compound inputs 29; intents new 61 / cancel 4 / modify 3 / continue 2.
- Split: 20 train (高原驿站) / 20 dev (沙漠商队), by world.
- Audits (assistant-authored parses, independent assistant auditors):
  - `audit-first.jsonl` — first full-coverage pass over all 40: **29/40 accept**.
    A second independent pass on shard 2 is in `audit-first-shard2b.jsonl`
    (9/13 vs 7/13; 11/13 agreement), so the first-pass number carries ±2
    judge variance.
  - `audit-recheck.jsonl` — 11 rejected rows were fixed by the authors and
    re-audited: **9/11 accept**.
  - `audit-final.jsonl` — the last 2 rows fixed and re-audited: **2/2 accept**.
  - Union of post-fix accepts: **40/40 rows**.
- The dominant audit error was over-labeling `reference` (7 of 11 rejects:
  no antecedent, unrelated, or not a pronoun), followed by condition
  inheritance (3) and one dropped action / intent.

```bash
python artifacts/goal/open-action-condref/check.py
```

Label source: assistant-authored parses, independent assistant audits; no
program rule is used as a label. Role: train/dev for the semantic lane; do not
use it as a target for rule replication.
