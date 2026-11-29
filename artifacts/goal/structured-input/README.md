# Structured settlement input (T76)

Hypothesis from T75: the inline 「角色：结果」 form makes the model read the
colon as a speech cue ("许渡说，他…"). Replace the result text handed to the
rewrite prompt with JSON records `{"角色", "结果", "状态"}` while keeping the
instruction prefix byte-identical.

- Builder: `artifacts/goal/model-eval-newscene/build_structured_prompts.py`.
- Coverage: ferry 15/15; T66 39/45 (6 rows carry an unlabeled trailing clause
  and are excluded from this arm).
- Generation: Qwen3-1.7B page-v3 LoRA Q4_K_M, `/v1/chat/completions`, temp 0.2,
  max 200; assembled with `assemble_lines.py`.
- Judging: 54 blinded items (`judge-S.jsonl` + `judge-S-map.json`), two
  independent judges, **54/54 verdict agreement**.

## Results

| set | arm | accept | length | joint | reject types |
| --- | --- | --- | --- | --- | --- |
| ferry (15) | inline (baseline) | 6 | 9 | 3 | permission 5, result 4, fact 2 |
| ferry (15) | JSON records | **8** | 10 | **6** | result 6, fact 6, permission 2 |
| T66 subset (39) | inline (re-judge) | 21 | 28 | 15 | — |
| T66 subset (39) | JSON records | 21 | 29 | 16 | result 12, fact 12, permission 5 |

- Ferry: the structured form removes the protagonist-speech pattern (permission
  5 → 2; "许渡说" 0/15), accept 6 → 8, joint 3 → 6.
- T66 subset: unchanged on accepts (21 → 21), +1 joint. No regression.
- Remaining ferry rejects are now result/fact: dropped NPC clauses (hd2-001,
  005, 010, 011, 013) and detail distortions (hd2-008 圈数不符), not speech.

## Reading

- Input representation is a real lever for the permission failure, not a
  word-list patch: the same instruction and model, only the record format
  changed. On the world where speech artifacts dominated, accept and joint
  improve; on T66 it is neutral.
- The next error layer is multi-actor coverage: the second NPC clause is still
  dropped in the structured arm, so one JSON record per row is not enough to
  make the model narrate both actors.
- Ferry was used to discover the pattern, so this is a dev result; a third
  unseen world must confirm the gain (T77).

Label source: assistant blind judges on outputs; src rows are authored test
inputs (T66/T75).
