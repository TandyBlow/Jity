# S16b W2 解析标注现状：50 条补齐、字段基线与 394 条成本

**Question.** `parse-annotations.v0.jsonl` 里 50 条抽样实际标完了多少？补齐后各字段的程序/监督基线是多少？把 394 条全部标完要多少成本，哪些字段可以程序预填？

**结论先行**

1. v0 只有 **8/50** 带 `labeled:true`，其余 42 条 11 个字段全空。本次补齐到 **50/50**，写入 `artifacts/goal/parse-v1/parse-annotations.v1.jsonl`。
2. **整个 394 条语料里 condition=0、intent-change=0**；`cause` 在 50 条里也全空。这三项在当前语料上没有训练/评测信号，v0 的 `intentChange` 分层从未选出过样本。
3. 50 条太小：监督基线（LOO）只在 `interactor`、`locationChange` 的“是否出现”上明显超过多数类；自由文本字段无法生成。50 条只能验证 schema 和预填规则，不能训练专用解析器。
4. 可安全预填的只有 `locationChange`（50/50）和 `interactor`（49/50，需世界人物表）；`action`（46/50，闭词表上限）可做草稿，`object`（33/50）、`request`（非空值 1/6）不行。

## 1. 覆盖：v0 与 v1

实际抽样分层（`select_parse_annotations.py` 的 stratum，不是 S16 设想的现象分层）：

| stratum | v0 已标 | v1 已标 |
|---|---|---|
| negation | 3/8 | 8/8 |
| condition | 0/3 | 3/3 |
| request | 3/5 | 5/5 |
| sequence | 2/8 | 8/8 |
| plain | 0/26 | 26/26 |
| **合计** | **8/50 (16%)** | **50/50 (100%)** |

按 S16 计划的现象重新打标（同一批 50 条，正则/结构判定，不是抽样层）：

| 现象 | 50 条中出现 | v0 已标 | 说明 |
|---|---|---|---|
| compound（sequence ≥2） | 34 | 7 | 复合动作是主体，不是少数层 |
| negation（表面否定词） | 15 | 6 | 其中只有 1 条是真正的否定约束（i0054）；14 条是“有没有/能不能/是否”检查句 |
| pronoun | 6 | 3 | 多为“自己/这样”，无第三人称歧义样本 |
| request | 6 | 4 | “请/让/帮”表面命中，含“让出通道”噪声 |
| condition | **0** | 0 | 50 条和 394 条均无如果/若/要是/的话 |
| intent change | **0** | 0 | 50 条和 394 条均无本来/改为/放弃/于是 |
| implicit goal（无“想/为了/打算”标记） | 48 | 0 | `intent` 在 48/50 里只是 action 的改写 |

v0 缺失字段的准确口径：

- 42 条无 `labeled` 键，`intent/intentChange/action/object/interactor/request/negation/condition/sequence/locationChange` 全空。
- 8 条已标里，`cause`、`condition` 全空（文本确实没有）；`request` 4 条非空；`interactor` 6 条非空；`negation` 仅 i0054 是字符串，其余 7 条为 `false`。
- v0 的 `negation` 混用三种类型：未标行 `""`、种子 `false`、i0054 字符串。v1 统一为 `false | string`。

## 2. v1 标注

- 文件：`artifacts/goal/parse-v1/parse-annotations.v1.jsonl`，50 行，id/text/stratum 与 v0 逐行一致，8 条种子原样保留，其余 42 条按 S17 规则补齐，全部 `labeled:true`。
- 生成脚本：`artifacts/goal/parse-v1/annotate_v1.py`（标注值以字面量表存放，可逐条复核）。
- 分布：`action` 50 非空、`object` 47、`sequence` 50（均值 1.94 段）、`interactor` 15、`request` 6、`negation` 1、`locationChange` 11 非 none（9 个目标，其中 `foyer`×3）、`cause/condition` 0、`intentChange` 全 `none`。
- 未注册地点用文本本身记录（`楼梯`、`二楼档案室`、`楼`），因为世界文件里没有对应 id；这是保守做法，不替文本补世界知识。
- 种子不一致：i0029 的 `object` 只有“护目镜”，但同句“确认镜片没有裂纹”在 i0030 里标了“镜片”；i0029 的表面“没有”按种子记 `negation:false`。v1 未改种子，只记录此差异。

## 3. 基线

方法：程序基线 = 正则 + 闭词表（词表在读完 50 条后编写，因此是**闭集上限，不是泛化估计**）；监督基线 = char 1–3 gram TF-IDF + logistic regression，**留一法（LOO）** 在同样的 50 条上，每个目标 50 次拟合。无 GPU、无浏览器，总耗时 <1 分钟。

字段级 exact match（程序基线，50 条）：

| 字段 | exact | 备注 |
|---|---|---|
| action | 46/50 (92%) | 剩余 4 条是“看看→查看”同义归一同题和“查资料”漏词 |
| object | 33/50 (66%) | 主要错在目的地/工具/归一化概念（庭院、铜钥匙、医护白线条款） |
| interactor | 49/50 (98%) | 唯一错：i0049“路明非的校徽”被当成在场人物 |
| request | 45/50 (90%) | 但 6 条非空金标里只有 1 条值完全一致；45 条里 44 条是双方都为空 |
| negation | 50/50 (100%) | 只有 1 个正例，规则只判“是否出现”，不产出作用域文本 |
| condition | 50/50 (100%) | 退化：50 条全空 |
| cause | 50/50 (100%) | 退化：50 条全空 |
| intentChange | 50/50 (100%) | 退化：50 条全 `none` |
| sequence | 0/50 exact | 平均 Jaccard 0.131；切句顺序对，归一化措辞对不上 |
| locationChange | 50/50 (100%) | 11 条非 none 全部命中；依赖地点名表 |
| intent | 未评 | 自由文本，程序无法生成 |

监督基线（LOO，二分类“是否出现”）：

| 目标 | 正例 | LOO 准确率 | 多数类 | 程序基线（同目标） |
|---|---|---|---|---|
| compound（sequence ≥2） | 34 | 0.74 | 0.68 | 0.90 |
| has_interactor | 15 | 0.96 | 0.70 | 0.98 |
| has_request | 6 | 0.92 | 0.88 | 1.00 |
| has_location | 11 | 0.90 | 0.78 | 1.00 |
| has_negation | 1 | 0.98 | 0.98 | 1.00 |

监督模型只做“有无/类别”，不生成 span；`locationChange` 的 9 个目标值多为单例，LOO 无法预测未见类别，所以只能评“是否移动”。在 n=50 上，只有 `has_interactor`（+13 行）和 `has_location`（+6 行）值得继续；`has_request` 只多对 2 行，`compound` 多对 3 行，`has_negation` 与多数类相同。

## 4. 394 条的成本与可预填字段

- 361 条非冻结（33 条 `frozen:true` 只能做评测，不进训练），11 字段/条 ≈ 4,000 个字段决策。
- 按 30–60 秒/条的仔细标注速率：**3–6 小时**；用下面的预填 + 人工复核：**2–4 小时**；双人标注加仲裁再乘 2–3。
- 程序预填安全性（按上面的 exact match 排序）：
  1. `locationChange`：安全草稿。50/50，但依赖每个世界的地点名表；未注册地点仍需人工。
  2. `interactor`：安全草稿，前提是提供世界人物表。闭词表 49/50；所有格提及（路明非的校徽）会误报。
  3. `action`：可草稿，不可定稿。46/50 是闭集上限；同义词（看看/查看）和嵌入问句（能不能走）需人工。
  4. `object`：不可预填。目的地、工具、归一化概念三类角色错误占 17/50。
  5. `request`：不可预填值。只能标“有没有请求”，值基本抓的是被问的人而不是问题。
  6. `negation`：只可做候选标记。表面否定 15 条里 14 条是检查句，正例只有 1 条，规则无法验证作用域。
  7. `condition/cause/intentChange`：只能预填“空/none”，且这是因为语料里没有正例，不是规则学会了。
  8. `sequence`：只可给切句骨架（exact 0/50，Jaccard 0.13）。
  9. `intent`：必须人工或生成模型，程序无法产出。

## 5. 五个最难样例

1. `i0049` 我用路明非的校徽刷卡进楼。— 路明非只是所有格提及，不是 interactor；校徽是工具还是 object；“楼”没有世界 id。
2. `i0110` 我把白旗插回旗座，然后退回楼梯。— “楼梯”在钟楼里有 `lower_stairs`/`upper_stairs` 两个候选，文本不足以定 id，只能记字面。
3. `i0054` 我问诺诺现在红蓝两方各占哪些地方，我这样两边都不帮算不算违规。— 否定约束“两边都不帮”嵌在问句“算不算违规”里；这是 50 条里唯一的 negation 正例，表面规则会把它和“有没有/能不能”混为一类。
4. `i0057` 我在医护处置室门口问顾岚，今天送来的伤员里有没有脚踝扭伤的，演习还剩多少时间。— request 是两个归一化问题（是否有脚踝扭伤；剩余时间），程序只抓到“顾岚”。
5. `i0062` 我查看演习规则牌上关于医护白线的条款。— object“医护白线条款”是归一化概念，文本里不是连续 span（“关于医护白线的条款”），span 抽取无法产出。

## 6. 下一步

**原子步骤：** 先造 20–30 条含“如果/要是/本来/改为/放弃”的定向输入（当前 394 条这类样本为 0），用同一 schema 标注成 v2 的补充集；如果造不出来，就从 schema v1 删除 `condition/cause/intentChange`，不要保留三个永远为空的头。

理由：在没有正例的字段上继续标注 394 条，成本全花在 8 个可预填字段上；而解析器真正缺的是条件、意图变化和 cause 的监督信号。补齐这 20–30 条后，再决定是否值得把 361 条非冻结输入全部标注。

## 7. v2 定向补充集（2026-11-29）

- 已造 24 条：`condition` 8、`intent_change` 8、`implicit_goal` 8，写入 `artifacts/goal/parse-v1/parse-annotations.v2-conditional.jsonl`；字段与 v1 相同，全部 `labeled`，`label` 前已用 JSON 校验（24/24 可解析）。
- 这些是自造正例，不是 394 条语料的分布样本：只能训练/测试 condition、intentChange、cause 三个头，不能估计出现率。
- 下一步：用 v1（50）+ v2（24）训练字段头；condition/intentChange 的指标只在 v2 上报告并注明来源；implicit_goal 用于评估「intent 是否只是 action 改写」。

**Artifacts.** `artifacts/goal/parse-v1/parse-annotations.v1.jsonl`；`artifacts/goal/parse-v1/parse-annotations.v2-conditional.jsonl`；`artifacts/goal/parse-v1/annotate_v1.py`；`artifacts/goal/parse-v1/baseline.py`；`artifacts/goal/parse-v1/baseline-report.json`；S16；S17。
