# Action goal-copy audit (T03)

Independent audit of recorded NPC actions against the action prompt's own rule:
no 8 consecutive characters copied from a pending task goal. Source:
`artifacts/goal/micro-workflow/behavior-data.jsonl` (124 accepted 0.6B actions,
four runs, 29 unique texts).

## Files

| file | purpose |
| --- | --- |
| `audit_goal_copy.py` | Skeleton longest-common-substring audit + approximation of the current `taskGoalCopy` guard. |
| `summary.json` | Counts overall and by category, plus the flagged unique texts with the guard decision. |
| `failures.md` | The flagged texts, the copied goal, and whether the current guard rejects or passes them. |

## Result

61/124 rows (11/29 unique) copy at least 8 consecutive goal characters. The
current guard (equality, short-goal 60% span, 85% subsequence coverage) rejects
44 of them and passes 17 (5 unique), including a 26-character contiguous copy.
The 85% coverage uses the action text length as denominator, so a long action
dilutes a copied goal.

## Guard gap and suggested fix

`semantics/actions/checks.ts` `taskGoalCopy` does not implement the prompt's
literal 8-character rule. Add a contiguous-span check over the skeleton before
the existing rules:

```ts
if (longestSharedSpan(text, goal).length >= 8) return goalText;
```

Use the PASS rows in `failures.md` as regression fixtures. The issue code
`action_is_task_goal` and its repair line already exist.

## Caveats

Approximation uses only the input sheet's pending goals (the real guard scans
all characters' goals), so the pass count is an upper bound on false negatives.
The recorded actions may predate the current guard. Single world, 124 rows.
