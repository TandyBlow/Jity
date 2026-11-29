# Apply: 8-character goal-copy guard

Suggested change to `frontend/src/lib/world-engine/local/semantics/actions/checks.ts`
`taskGoalCopy`. Not applied; the semantic lane owns the product code.

## Change

Before the existing equality / short-goal / subsequence rules:

```ts
if (longestSharedSpan(text, goalText).length >= 8) return goalText;
```

The issue code `action_is_task_goal` and its repair line already exist; the new
branch reuses them. This implements the prompt's literal "no 8 consecutive
characters from a task goal".

## Regression fixtures (from `failures.md`, current guard PASS rows)

| action text | copied goal | overlap |
| --- | --- | --- |
| 林亦舟在西回廊的第三根柱子旁，向能听见的人说明是实际扭伤，不是弗里嘉弹造成的暂时失能。 | 向能听见的人说明是实际扭伤，不是弗里嘉弹造成的暂时失能 | 26 |
| 在芬格尔的相机备用电池和检修门插闩的线索中，利用路线情报换到演习照片的拍摄机会 | 在自己不被淘汰的前提下用路线情报换到演习照片的拍摄机会 | 16 |
| 让沈澄说明退出前亲眼看见的庭院路线 | 若被询问，只说明退出前亲眼看见的庭院路线 | 14 |

## Expected

- The 17 currently-passing rows (5 unique) become `action_is_task_goal`.
- The 44 already-rejected rows stay rejected.
- Audit on the 124 behavior rows: 61 flagged → all rejected after the change;
  watch for false positives on legitimately shared entity names longer than 8
  characters (none in the audit, but rerun on fresh runs).

## Boundaries

The audit used the input sheet's pending goals; the product scans all
characters' goals, so the rejected count can only grow. Recorded actions may
predate the current guard; rerun on fresh evidence.
