# T13 任务达成跨回合语料：130 条唯一支持，122 条 cross_turn，verifier yes 85

**Question.** Goal 要求“任务达成保留跨事件与跨回合证据”。真实运行里这些证据是否被记录、
能否抽成带验证标签的语料？提议支持与已验证达成是否一致？

**Setup.** 186 个 `evidence-*.json`；对每个 turn 的 `scope`（含 `proposer` 与
`verifier`）取 `proposer.supports`，连接 `verifier` 的 (characterId, taskId)→satisfied
与 `achievedByCharacter`；按（任务、依据文本、条件、verified、achieved）去重。目标从
静态世界任务表补。

**Results.**

| 指标 | 值 |
| --- | --- |
| support 行 / 唯一 | 232 / **130**（44% 重复） |
| cross_turn 唯一 | **122（94%）** |
| 任务 / 角色 | 29 / 12 |
| verifier yes / no / partial / 无判定 | **85 / 9 / 4 / 32** |
| achieved 唯一 | 85（全部对应 yes） |
| 条件类型 | target 64、action 31、decision 22、confirmation 11、location 6、item 6 |
| 目标缺失（新任务） | 8 |

- 94% 的支持带 `basis=cross_turn`，依据文本与条件都在行内；跨回合证据确实被保留。
- 85 条 verifier yes 与 achieved 完全一致；9 条 no、4 条 partial 是任务核验的困难负例；
  32 条没有 verifier 判定（来自没有 verifier 的调用/构建），不能当负例。
- 8 条 `basis` 是 `f2/f3/f9/f4` 形态而非标签，属 schema 变体，已保留并标记。
- 44% 重复：同一支持跨运行重复出现；训练前按行键去重。
- **隔离**：16/130 来自冻结场景 sc02/03/06（`split=test-scenario`），训练必须排除；
  可用的是 114 条 train-run。

**Interpretation.**
- 跨回合证据不是缺数据，而是缺**干净的标签与去重**：122 条 cross_turn 支持 + 85 条
  verified yes 可直接做任务核验的训练/评价集；9 no + 4 partial 是现成的困难负例。
- 32 条无判定说明部分构建的 verifier 没有跑或没对上；先用有判定的 98 条，别把 None
  当负例。
- 交付：`task-cross-turn.jsonl`（130）给语义 lane；用于核验器训练/评价与跨回合保留审计。

**Conditions.** 证据跨多个构建；`basis` schema 有变体；supports 是提议输出、不是金标；
verifier 是程序/模型判定；8 个新任务没有静态目标；16 条来自冻结场景，训练须过滤。

**Artifacts.** `artifacts/goal/task-cross-turn/{extract.py, task-cross-turn.jsonl,
task-cross-turn-summary.json, README.md}`。T13。
