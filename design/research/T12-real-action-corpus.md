# T12 真实动作语料：8,946 条记录只有 258 条唯一文本（97.1% 重复）

**Question.** 真实运行记录里到底有多少不同的 NPC 动作？重复是采样问题还是候选/验收
环路的结构问题？能否直接抽出一份带结构的真实动作语料给文本实现用？

**Setup.** 186 个 `evidence-*.json`，取 `turns[].actions` 中 `task=action`、非主角
（`lu`）、有 `value.text` 的记录；按（文本、类别、角色）去重。目标复述检查对每回合
`before/after` 任务目标算去标点最长连续子串。过滤：重叠 <8、无句首“我”、长度 4–60。
字段来自 `value.structured`（category/targetIds/itemIds/destination）。

**Results.**

| 指标 | 值 |
| --- | --- |
| evidence 文件 / 动作记录 / 唯一文本 | 186 / 8,946 / **258** |
| 重复率 | **97.12%** |
| 每文件唯一文本（中位） | **3** |
| 干净文本（过滤后） | 251 |
| 其中带 structured.category | 166（85 条为 null） |
| 目标复述 ≥8 字 / 以“让”开头 / 句首我 | 1 / 21 / 0 |
| 类别（干净） | observe 80、other 26、guard 21、move 12、communicate 9、use 8、assist 6、wait 4、null 85 |

- 单角色：诺诺 908 行/37 唯一、唐骁 795/38、芬格尔 776/33；秦越 807/9、周映 642/10、
  曼施坦因 656/12。每人跨数百回合只有 9–38 条动作文本。
- 最高频：“诺诺走向服务巷。”839 次、林亦舟说明伤情 612 次、富山雅史递识别带 598 次。
- 目标复述只有 1 条（T03 的 124 条行为数据是 61 条）；两批数据窗口和守卫版本不同，
  不能直接比较，但都指向候选/验收，而不是模型采样。

**Interpretation.**
- 这不是“多跑几次就有更多数据”的问题：每文件只有 3 条唯一动作，角色上限 9–38 条；
  增加运行只会增加重复。S15/S18 的候选上限结论在 186 个文件上复现。
- 可用的真实语料是 251 条干净文本（166 条带结构）；它是分布真实、去重后的**评价/训练
  视图**，但没有文本实现的 long tail。T04 的 39 条手写种子补的是尾部多样性；两者组合，
  不要用真实语料冒充多样性。
- 85 条 `category=null` 是程序/模板兜底，不能做结构→文本训练，先重解析或丢弃。
- 交付：`real-actions-clean.jsonl`（251）、`real-actions-structured.jsonl`（166）、
  `real-actions.jsonl`（258 全量，含重复计数前的唯一视图）。语义 lane 可作为去重评价集；
  多样性必须改候选空间，不是加数据量。

**Conditions.** 186 个 evidence 文件、跨多个构建；主角固定 `lu`；去重按三元组；目标
复述只对回合内任务目标；structured 字段来自当时的结构解析，`null` 未重新解析。

**Artifacts.** `artifacts/goal/action-realization/{extract_real.py, real-actions*.jsonl,
real-actions-summary.json}`。T12。
