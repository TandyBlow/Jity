# T40 真实 NPC 行动记录：9,485 事件→496 唯一，含结构化解析与失败反馈

**Question.** NPC 行为方向缺“行动收益/失败反馈”的结构数据。真实运行的 actions 记录
能否整理成带来源与错误标签的语料？

**Setup.** 扫描 186 个 evidence 的 `turns[].actions`（task=action），取结构化字段
（category、targets、items、destination）、来源（program/micro/model）、失败反馈
（fallback、issues、error）；按（actor, text）去重。

**Results.**

| 指标 | 数值 |
| --- | --- |
| 文件 | 186 |
| 事件 | 9,485 |
| 唯一 | **496** |
| 来源 | program 286 / model 149 / micro 61 |
| 带 error | 87 |
| 问题类型 | action_is_task_goal 81、absent_character 17、absent_item 13、attribution_swap 4、template_failed 5 |
| 主角行 | 286 |

- 0 fallback；错误主要来自动作句复述任务目标与缺席角色/物品。
- `check.py` 字段校验 0 problems。

**Interpretation.**
- 这是真实的 NPC 行为记录，标签来自程序与运行日志，不是金标；可直接做行动理解、
  失败反馈与困难负例（复述任务目标的动作）。
- 主角行（286）应剔除后做 NPC-only 实验；NPC 唯一记录约 210 条。
- “行动收益”仍缺：记录里没有逐 NPC 的结算结果，只有动作与解析；收益标签需要另接
  result lines 或真实回合。

**Conditions.** 186 文件、单世界；去重按 actor+text；无人工读评。

**Principle.** 运行日志里的失败反馈是现成的困难负例来源；先把来源与错误类型标清，
再谈收益标签。

**Artifacts.** `artifacts/goal/npc-actions/{extract.py, npc-actions.jsonl, check.py,
summary.json, README.md}`。T40。
