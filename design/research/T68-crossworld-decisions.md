# T68 跨世界决策：T49 决策头迁移到三个新世界 0.458/0.465

**Question.** T49 的决策头在 IID 场景留出 0.80/0.79；换人物、任务与条件词汇后还剩
多少？条件输入是否仍优于只看 input？

## Setup

- 测试集：三个新世界各 40 行（空间站/围城/深海平台），8 场景 ×5 条件；同一场景
  `input` 完全相同，五行的 personality/sanity/tasks/knowledge/experience 不同，五种
  decision（accept/adjust/hesitate/refuse/delay）各一次。`role=test-only`。
- 训练：T49 `decision-grid` 的 95 行 train split；字符 1–3 gram + 逻辑回归。
- 两臂：只用 input；input + 五条件文本。

## Results

| 臂 | acc | macro-F1 | space | siege | rig |
| --- | --- | --- | --- | --- | --- |
| input only | 0.200 | 0.067 | 0.20 | 0.20 | 0.20 |
| text + condition | **0.458** | **0.465** | 0.50 | 0.45 | 0.425 |

- 结构检查：120 行、24 场景、每决策 24、每场景 input 相同且条件五份不同、0 问题。
- 盲标 12 行（每世界 4 行，只给 input+condition）：**9/12 一致**；三处分歧都是
  adjust↔refuse（`dgc-siege-002/027`、`dgc-space-037`），按边界噪声处理，不按单次
  盲评改金标。
- 对比：T49 IID 0.80/0.79；跨世界掉约 0.34。input-only 全部预测 accept，说明模型
  在跨世界时几乎不读条件，只学到“默认接受”。

## Observation

- **留一世界消融**（`probe_diversity.py`）：训练 T49-train + 另外两个新世界，测留出
  世界：space 0.525、siege 0.475、rig 0.350，均值 **0.45**，与 T49-only 的 0.458 持平。
  增加两个新世界并没有改善第三个世界；瓶颈是自由文本条件表示，不是世界数量。
- **表示对照**（`probe_fields.py`）：拼接文本 0.458/0.465；字段分块 0.458/0.475
  （space 0.575、siege 0.425、rig 0.375）；字段分块 + 解析出的理智数值 0.458/0.471。
  保留字段身份或加入理智数值都不改善迁移，说明需要类似 eventType 的语义抽象，而不是
  换 bag-of-text 的排布。
- **粗槽位**（T69，`decision-tags/`）：留一世界 tagsOnly 均值 0.475 vs text 0.450，
  但只有围城 +0.10，space −0.025、rig 0；五字段粗分类不够细，详见 T69 记录。
- 条件文本仍有信号（0.20→0.458），但远不足以支撑运行时的自主决策；模型主要依赖
  条件里的世界词汇，而不是“人格/理智/任务/知识/经历”的结构关系。
- 三个世界的准确率相近（0.425–0.50），说明不是某一个世界特别难，而是整体迁移弱。
- 这与 T64 的理智跨世界结果相反：eventType 是结构化输入，迁移 0.733；决策条件
  仍是自由文本，迁移只有 0.46。自由文本条件没有把“条件→决定”的关系压出来。

## Interpretation

- 留一世界消融说明单纯加世界不够（0.45 vs 0.458）；S48 的决策头要么把条件做成结构化
  表示（类似 eventType 的离散槽位），要么换能读条件关系的模型，否则 IID 0.80 不外推。
- 本集只能作测试；若按它调参，必须重建新的世界再报泛化。
- 下一步：把五条件拆成离散字段/标签（人格维度、理智区间、任务类型、知识真值、经历
  类型），做一次与 T64 同型的表示对照。

## Conditions

助手撰写条件与决定，无人工金标；T49/T68 共用格式与决策词表，测的是世界/条件迁移，
不是新任务；盲标只覆盖 12/120；条件文本长度 10–30 字。

## Principle

决策数据的泛化差距要按“输入表示”归因：同样是条件变化，离散 eventType 迁移 0.73，
自由文本条件只有 0.46。跨世界评价必须同时报 input-only 与带条件两臂，否则无法区分
“模型没读条件”和“条件不可迁移”。

## Artifacts

`artifacts/goal/decision-grid-crossworld/{rows.jsonl,merge_check.py,probe_transfer.py,probe-transfer.json,README.md}`；
schema `artifacts/goal/pipeline/schemas/decision-grid-crossworld.json`。T68。
