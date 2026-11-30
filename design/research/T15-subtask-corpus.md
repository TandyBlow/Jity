# T15 子任务提案语料：71 条唯一里 50 条是动作/事实句（70.4%）

**Question.** 真实运行里新增的子任务长什么样？它们是“目标”还是把动作/事实句当目标？
父任务、角色分布和冻结场景隔离如何？

**Setup.** 186 个 `evidence-*.json`；取
`snapshotAfterTurn.transport.points[*].entityDeltas[*].subtasksAdded`；按（owner、parent、
goal）去重。`actionLike` = 以句号结尾或以人物名开头；`parentGoal` 从静态世界任务表补；
冻结场景标 `split=test-scenario`。

**Results.**

| 指标 | 值 |
| --- | --- |
| 行 / 唯一 | 328 / **71**（78.4% 重复） |
| owner | caesar 70、fingel 1 |
| 父任务目标已知 / 缺失（按 turn 快照） | **71 / 0** |
| actionLike | 50 / 71（70.4%） |
| causative “让…” | 13 / 71 |
| **动作或命令句** | **63 / 71（88.7%）** |
| 干净候选 | **8**（6 goal、1 mixed、1 meta） |
| 过短（<6 字） | 0 |
| split | 67 train-run / **4 test-scenario** |
| 高频 | “拍到有辨识度的争旗场面”23 次、“路明非抓住检修盖…”12 次 |

动作/事实句样例：“路明非没有作出反应”、“路明非把胸前护目镜…取下来”、
“路明非沿楼梯走上钟楼顶层。”、“路明非推开顶层玻璃门，走到旗台外廊”。

**Interpretation.**
- 子任务提案的主要失败是**目标形态**：按第一版 flag 是 70% 动作/事实句；把“让…”命令句
  也算上后是 **63/71（88.7%）**。真正的干净候选只有 8 条，人工判定 6 条是 goal、1 条
  动作+目标混合、1 条是“达成目的”的元句。经常把主角路明非写成执行者，owner 却挂在 caesar。
  父任务链接本身完整——按 turn 快照 71/71 都能解析；之前按静态世界任务表会误报 43 条缺失。
  这不是可用的正例集，是**负例/困难样本集**。
- 建议守卫：目标不得以句号结尾、不得以人物名或“让”开头、不得含结果短语；不得把主角
  当 actor。父任务校验不是主要问题（71/71 可解析）。S13 的“复述型子任务”修复可能已覆盖
  一部分，但证据跨构建，需重跑确认。
- 交付 `subtask-corpus.jsonl`：63 条动作/命令句作负例；`subtask-candidates.jsonl` 的
  8 条里 6 条 goal 作候选正例，1 mixed、1 meta 不用。4 条冻结场景排除。
- 继续生成应针对“目标 vs 动作句”的分类/守卫数据，而不是增加同一批动作复述。

**Conditions.** 跨多个构建；部分提案早于 S13 修复；父任务缺失不等于错误（可能新父任务）；
单一世界，owner 几乎全是 caesar，角色分布不平衡。

**Artifacts.** `artifacts/goal/subtask-corpus/{extract.py, subtask-corpus.jsonl,
subtask-summary.json, README.md}`。T15。
