# Apply: personality-change output guard

Suggested change in the semantic lane's updates/personality acceptance. Not
applied; the product component belongs to the semantic lane.

## Problem

The recorded `personalityChanges` include prompt echoes and knowledge
statements:

- 6 prompt-like texts, e.g. "一句性格倾向，12字以内" (30 rows).
- 5 knowledge-like texts, e.g. "知道西回廊有蓝方伤员，尚不知道伤势是否真实".

Only 18 of 29 unique texts are clean personality statements.

## Guard

Reject a proposed personality change when any of:

```ts
/一句性格|字以内|^请|^不要|^输出/u.test(text)          // prompt echo
/^(知道|不知道|记得|看见|看到|听见)/u.test(text)          // knowledge state
text.length < 4 || text.length > 60                     // not a statement
```

Keep the existing acceptance path; attach the rejection reason to the evidence.
The prompt itself should stop asking for "一句性格倾向，12字以内" in a way the
model can echo; make the instruction a schema field, not prose.

## Fixtures (from `personality-corpus.jsonl`)

| text | expected |
| --- | --- |
| 一句性格倾向，12字以内 | reject |
| 知道西回廊有蓝方伤员，尚不知道伤势是否真实 | reject |
| 愿意把每一条小道说成独家情报 | accept |
| 不向任何队伍泄露对方位置 | accept |
| 自信且喜欢让计划听起来毫不费力，但不接受用真实伤势换胜利 | accept |

## History gap

`supersedes` is empty in all 29 unique changes. If personality history is a
product requirement, populate the supersedes chain when a change replaces an
earlier one; otherwise document that only the current personality is stored.
