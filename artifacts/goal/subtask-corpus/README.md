# Added-subtask corpus and goal-shape audit (T15)

Extracted from `snapshotAfterTurn.transport.points[*].entityDeltas[*].subtasksAdded`
across 186 evidence files. This is a failure-oriented corpus: most proposed
subtask "goals" are action or fact sentences, not goals.

## Files

| file | purpose |
| --- | --- |
| `extract.py` | Extracts added subtasks, dedups, flags action-like goals and the frozen-scenario split. |
| `subtask-corpus.jsonl` | 71 unique rows: owner, parent, parentGoal, goal, status, actionLike, short, split, count. |
| `subtask-summary.json` | Counts and examples. |

## Result

| metric | value |
| --- | --- |
| rows / unique | 328 / **71** (78.4% duplicate) |
| owners | caesar 70, fingel 1 |
| parent goal known / missing (turn snapshot) | **71 / 0** |
| **action-like goals** | **50 / 71 (70.4%)** |
| short goals | 0 |
| split | 67 train-run / 4 test-scenario |
| top repeated | "拍到有辨识度的争旗场面" 23×, "路明非抓住检修盖…" 12× |

Action-like examples: "路明非没有作出反应", "路明非把胸前护目镜…取下来",
"路明非沿楼梯走上钟楼顶层。", "路明非推开顶层玻璃门，走到旗台外廊".

## Use

- Treat this as failure/hard-negative data for a subtask-goal guard or classifier:
  reject goals that are action/fact sentences (ending `。`, starting with a
  character name, containing result cues), that name the protagonist as actor,
  or whose parent is missing.
- 21 non-action goals are candidate positives; parents resolve in the turn
  snapshot (71/71). The static world table alone would falsely report 43
  missing because new parent tasks are not in it.
- Filter `split != 'test-scenario'` (4 rows).
- Dedup before use; 78.4% duplicate.

## Boundaries

Spans multiple builds; some proposals predate the S13 复述-type fix. Parent
missing may mean a new parent task, not necessarily a bug. One world; owners
are almost entirely caesar, so the corpus is not balanced across characters.
