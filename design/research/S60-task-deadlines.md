# S60 结构化任务 deadline：内核执行时间约束

**背景.** S54 把「任务达成：时间约束」标为未实现。任务的 `status` 只有 pending/achieved，目标文本里的「在…结束前」只被 `decomposeTask` 当时间词条件匹配，不与世界时钟比较。本轮把时间约束落到确定性内核：任务可以携带结构化 deadline，过期后的达成不提交。

## 机制

- `Task.deadline?: WorldTime`（`types.ts`）；`normalizeTask` 校验 calendar/dateTime/instantOrdinal，允许初始任务与 `subtasksAdded` 携带。
- `applyPoint` 先算 `nextTime = advanceTime(state.time, point.timeAdvance)`，再在 `applyTasks` 里比较：`task.deadline && Date.parse(nextTime.dateTime) > Date.parse(deadline.dateTime)` 时跳过该 `tasksAchieved`，任务保持 pending；按时/提前写入 achieved。
- 确定性：deadline 在 state 里，replay 与 `stateDigest` 一致；跨刷新不依赖墙钟。边界是「正好到 deadline」算按时（`>` 而非 `>=`）。
- 单测：同一 fixture 任务，600 s 点后达成被拒、60 s 点内达成写入；`normalizeEntityDelta` 接受 `subtasksAdded` 上的 deadline（state.test 36 通过）。

## 范围与限制

- 这是**执行**机制，不是理解机制：从任务目标文本抽取 deadline（「自由一日结束前」→ 具体时间）是模型/数据职责，尚未实现；静态世界数据也还没有 deadline 字段。
- 过期达成被静默跳过（任务仍 pending）；这是内核兜底，不是任务阶段的替代。任务/结算阶段应在宣布达成前读 deadline，避免正文/事实说完成而状态保持 pending 的不一致。
- 结构化 deadline 是可选字段；现有世界与存档无该字段时行为不变；Python 差分预言机未同步此字段，浏览器内核仍唯一权威。

## 下一步

1. 数据/模型：任务目标 → deadline（含「结束前」「日落」「N 分钟后」等），独立标注与未见世界测试。
2. 任务阶段读取 deadline：过期任务不提议达成，生成可见的过期/失败记录，避免静默跳过。
3. 静态世界逐步加 deadline（改 digest 注册），或由模型在任务创建时写入。

**Artifacts.** `frontend/src/lib/world-engine/types.ts`、`local/state.ts`、`local/state.test.ts`、本文件。
