# Protagonist intent-preservation rows (T35)

The S33 experiment showed the failure mode: a cautious persona replaced the
player's stated intent (砸器材箱 → 检查门锁). This set makes that failure
program-verifiable.

- 8 explicit intents (verb + object) × 5 personas (cautious / impulsive /
  injured / low-sanity / duty) × 2 decisions = 80 rows.
- `preserved`: persona-style clause + the stated verb + object.
- `replaced`: persona-style clause + a substitute action that drops the verb.
- `check.py` labels a decision preserved iff it contains both the stated verb
  and object; 0 mismatches.

## Use

- Train/guard a classifier: does a persona-adjusted decision still pursue the
  player's stated intent?
- Use the replaced rows as the S33 failure pattern; preserved rows as the
  minimal acceptable form.
- This is program-constructed surface data, not natural prose; it tests intent
  preservation, not literary quality.

## Files

| file | purpose |
| --- | --- |
| `build.py` | Generates the 80 rows. |
| `rows.jsonl` | input, persona, verb/object, decision, label. |
| `check.py` | Verb+object validator. |
| `summary.json` | Counts. |
