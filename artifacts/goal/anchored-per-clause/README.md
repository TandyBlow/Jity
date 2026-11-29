# Anchored per-clause splitting (T79)

T78's split rewrites dropped the actor name, so joined NPC actions read as the
protagonist's. This variant requires each clause rewrite to use its `角色` as
the sentence subject ("改写后的句子必须以「X」为主语，不得用代词代替").

- Builder: `build_structured_prompts.py --per-clause --anchor-subject`.
- Data: the 10 multi-actor rows (ferry 5, mine 5), same src; S = single-record
  JSON arm (T76/T77), PA = anchored split.
- Judging: 20 blinded items (S + PA mixed), two independent judges, **18/20
  verdict agreement**, with a clarified rubric: judge the labeled result
  clauses only; state-block sentences are not required.
- The earlier PA pass without the clarification split 1 vs 5 on these rows
  (disputes were all "NPC 现状缺失", i.e. state-block inclusion), so the
  clarified comparison is the one reported.

## Results (10 multi-actor rows)

| arm | accept (A/B) | length 85–100 | joint | reject types (A) |
| --- | --- | --- | --- | --- |
| S single record | 2 / 2 | 6 | 2 | result 8, fact 4, permission 1 |
| PA anchored split | **5 / 5** | 6 | 2 | fact 5, result 2 |

- Anchoring doubles accept on multi-actor rows (2 → 5); result failures drop
  8 → 2, fact failures rise 4 → 5.
- Joint stays 2/10 because both arms put 6/10 in 85–100; the gain is semantic,
  not length.
- Remaining PA rejects are fact errors: invented details and wrong locations
  in the NPC clause (e.g. mine hd3-009 puts 白露 in the mine rather than the
  infirmary), plus gender/pronoun slips.

## Reading

- On the rows that motivated it, subject anchoring fixes NPC clause coverage
  under a shared rubric. It is a dev result: both worlds were used to design
  the variant.
- A fourth world with 10 multi-actor rows (T80) is the confirmation; do not
  tune further on ferry/mine.
- Single-record JSON stays the default for single-actor rows; anchored
  splitting is only a candidate for multi-actor rows.

Label source: assistant blind judges on outputs; src rows from T75/T77.
