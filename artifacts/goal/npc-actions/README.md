# Real NPC action records (T40)

9,485 action events from 186 evidence files, deduped by (actor, text) to 496
unique records. Each row carries the structured parse (category, targets,
items, destination), the action source (`program` / `micro` / `model`), and
the recorded failure feedback (`issues`, `error`).

- 286 protagonist-command rows (`lu`), 149 model, 61 micro, 0 fallback.
- 87 rows carry an error; issue types include `action_is_task_goal` (81),
  `absent_character_in_action` (17), `absent_item_in_action` (13),
  `attribution_swap` (4), `template_failed` (5).
- `check.py` validates text/actor/category/source and list fields; 0 problems.

This is real recorded behaviour with program labels, not gold: use it for NPC
action understanding, failure feedback and hard negatives (e.g., task-goal
copies). Exclude protagonist rows for NPC-only experiments.

## Files

| file | purpose |
| --- | --- |
| `extract.py` | Scans evidence and dedupes. |
| `npc-actions.jsonl` | 496 unique records. |
| `check.py` | Field invariants. |
| `summary.json` | Counts. |
