# S64 行动解析冻结基准（2026-11-30）

任何行动解析实验必须按本文件的数据切分与指标报告；改动切分需新开文件并注明原因。

## 数据切分（冻结）

| 文件 | 角色 | 行数 | 说明 |
| --- | --- | --- | --- |
| `rows.jsonl` | train / dev / test | 90 | T63 真实 50（train 38/test 12）+ T81 条件/指代 40（train 20 / dev 20）；span 为原文子串 |
| `t111-train.jsonl` | train / dev | 17 | 12 训练 + 5 talk-dev；文本与真实会话逐字一致 |
| `t111-train2.jsonl` | train / dev | 14 | 11 训练（batch2 物品动作）+ 3 plan-dev |
| `t111-train3.jsonl` | train | 6 | 单动作问句负例（修复"问句内容算第二动作"） |
| `t111-train4.jsonl` | train | 27 | 11-30 验收回合逐字输入（stress/risky/extra/subtask/conflict/mistport）；连接词不进 span（t111 约定） |
| `t111-train5.jsonl` | train | 34 | 20 回合验收与物品/记录回合逐字输入；条件句合并、省略主语计行动、问句内容仍算 1 |
| `t111-train6.jsonl` | train | 20 | 自撰相邻边界批次：14 条相邻拆分 + 6 条动词连用不拆对照（`authored-adjacency`） |
| `unseen-test.jsonl` | test-only | 10 | T111 混合会话输入；**不得训练**；push/smoke 行与训练同会话（偏乐观） |

禁训：`unseen-test.jsonl`、`talk-dev`、`plan-dev`、`test` 切分。

## 指标

- `countAccuracy`：动作数 1–4 完全一致。
- `compoundAccuracy`：(预测数>1) == compound。
- `spanExact`：起止字符完全一致。
- `spanTol1`：起止允许 ±1 字。
- 所有实验报告 train/dev/talk-dev/plan-dev/test/unseen 全部切分，缺一注明原因。

## 当前最优（按职责，不按单一总分）

| 职责 | 模型 | 关键数字 |
| --- | --- | --- |
| 动作数 | MiniRBT CLS count 头（`train_count.py`） | unseen 0.80、talk 0.80、test 1.0、dev 0.80 |
| 边界 | 字符 BIO（`train_bio.py`） | talk ±1 1.0、test ±1 1.0、unseen ±1 0.65、plan ±1 0.5 |
| 组合 | BIO 候选 + count 定数量 | unseen 0.6/0.65（被可用 run 数封顶） |

已证伪：自由 JSON 生成（S61 validJson 0）；全局指针头优于 BIO（否）；count 头 +
中点切分（伤边界）；问句内容计为第二动作（数据修复有效）。

## 已知弱点

- plan/意图改变句的动作数（分类器 1.0 但 BIO run 0.667）与边界（0.5）。
- unseen 与训练同会话的 push/smoke 泄漏；真实独立集需要新会话/世界。
- 实体绑定（target/item id）未做；span 只解决"做了什么"的文本结构。
- **标注约定分裂**：`rows.jsonl` 的 span 含"再/然后"等连接词（15 处），t111 系列不含；
  T81 把"打算"标 hypothetical，t111 系列未标。跨源 flags/边界口径不一致是已知噪声，
  冻结数据不回改；新批次统一按 t111 约定（连接词不进 span，意图句标 hypothetical）。

## 变更规则

- 新数据先入新文件并登记（`artifacts/goal/data-registry/registry.py`）。
- 不得按 `unseen-test.jsonl` 逐条改实现；失败先归类（数据/表示/头/容量）。
- 每次改动在 `design/goal/ledger.md` 记一行结论。

## 批次 4/5 重训（2026-11-30，HPC 284774）

训练行 87→148（新增 t111-train4/5 共 61 行）。报告 `bio-report-v3.json` /
`count-report-v2.json`；组合评测用取回的 state_dict 本地跑
`eval_compose.py`，产物 `compose-report-v3.json` 与 `unseen-analysis.json`。

| split | BIO v2（29 T111） | BIO v3（90 T111） | count v1 | count v2 |
| --- | --- | --- | --- | --- |
| dev | .75/.85/**.611** | .70/.80/**.639** | .80 | .80 |
| talk-dev | 1.0/1.0/1.0 | 1.0/1.0/1.0 | .80 | .80 |
| plan-dev | .667/1.0/.5 | .333/1.0/**.667** | 1.0 | 1.0 |
| test | 1.0/1.0/1.0 | .917/.917/.933 | 1.0 | 1.0 |
| unseen | .4/.7/.65 | .5/.9/.65 | .80 | .70 |

组合（BIO 候选 + count top-k）：dev .8/.583 → .75/.611；plan 1.0/.5 → 1.0/.667；
test 1.0/1.0 → .917/.933；unseen .6/.65 → **.7/.55**。

**结论：同分布增标没有带来未见集收益。** span ±1 仍是 0.65（BIO）→ 组合 0.55；
count 头单点 0.8→0.7。各 split 只有 3–12 行，单点差异约等于 1 行翻转，不据此选型
（在 unseen 上挑版本等于测试集调参）。

`unseen-analysis.json` 错误归因：
- 逗号内动词串合并：un-05「试着…绑在一起」被切成两段；un-10「摘下来|递给」被并成 0–13。
- 条件句约定冲突：un-04 期望「如果门被推开」与「我就躲到柜子后面」拆开，而 T81
  冻结行把世界状态条件与行动合并成一个跨度，批次 5 又沿用了合并（1 行）。两种约定
  同时在训练集里，模型学成合并。
- 子句选择错误：un-07 选中「到了器材棚门口」而不是「我又不想进去了」。

下一步：① 新标注统一条件句拆开（冻结数据不回改）；② 一个「逗号内动词串拆分」的
定向小批次；③ 若仍无收益，转表示/容量实验（边界修复头或更大编码器），不再按同分布
增加行数。

## 相邻边界缺口（2026-11-30 诊断）

训练集原有 **6 个相邻（无标点、零间隔）行动对 vs 122 个有分隔对**；dev/unseen 的错误
恰好集中在相邻拆分（un-05 试着…绑在一起被切两段、un-10 摘下来|递给合并、oa81b-004/006/011
相邻拆分未学）。这就是「同分布增标无效」的原因：缺口是**表示/分布**，不是行数。
`t111-train6.jsonl` 是定向假设批次（自撰、真实格式）：14 条相邻拆分 + 6 条动词连用
单行动对照。下一次重训（含 train6）检验：相邻拆分的 dev/unseen 指标是否上升、
是否引入过度拆分（分离对/单行动对照变差即判负）。

## 批次 6 检验结果（2026-11-30，HPC 后续作业）：不通过，回退训练加载

含 train6（训练行 168）重训：BIO unseen ±1 **0.65（未升）**、test .867（降）、dev .611（平）；
组合 unseen .8/.60（v3 .7/.55、v2 .6/.65），count 头回到 .8 但 span 低于 v2。
新增失败模式：un-02「我跳起来大喊我是裁判」被拆成两段（单行动过度拆分）；
改进：un-07 选对子句、un-03 第三个行动找回。按预登记标准（整体 ±1 未升 +
单行动对照退化）判负：`train_bio.py` / `train_count.py` 已移除 train6 加载，
文件保留作数据/复现，不参与训练。count 头的 unseen 0.7→0.8 可能来自本批次，
单独隔离的实验留给后续（只训 count 头时）。

结论：相邻边界缺口假设未获支持（14 条相邻样例不足以改变 BIO 的合并先验），
且引入过度拆分。下一步转表示/容量：边界修复头（对相邻 token 的 split 二分类，
用同一数据派生的 junction 标签）或更大编码器，不再用同分布行数试探。

## 边界修复头（预登记，2026-11-30）

**假设**：零间隔相邻行动（如「摘下来|递给」）是 BIO 的合并先验错误；在冻结的 BIO v3
编码特征上，一个 junction 二分类头（h[p-2..p+1] → split/no-split）能修复这类边界。

**做法**：junction 标签由现有训练跨度派生（零间隔行动起点=1，其余=0；训练 23 正 /
2605 负）；MLP 只训 train 切分；推理时每个 BIO run 取其内部最高概率 junction，
概率 > τ 就切分，最多 3 刀；τ 只在 dev 上选，之后原样用于 test/unseen。

**先定标准**：unseen spanTol1 > 0.65；test ≥ 0.933；单行动行的过度拆分率不高于
BIO 基线。任一不满足即判负，不接产品、不再调阈值。

**产物**：`train_junction.py`、`junction-report.json`（含 dev τ 曲线与各 split
baseline/repaired 对比）。

## 边界修复头结果（2026-11-30，HPC 284790）：负结果

- dev 的 τ 曲线全平：19 个阈值（0.05–0.95）的 repairedSpanTol1 都是 0.639 = 基线，
  没有任何阈值带来 dev 提升（`junction-report.json` 的 `devCurve`）。
- τ=0.05（按 dev 最高分选出的并列值）用到其他 split：unseen **0.65 → 0.60**（错误切分），
  test 0.933 持平，单行动过度拆分率不变（dev 0.2、test 0、unseen 0 两者相同）。
- 按预登记标准（unseen > 0.65）**判负**；不调 τ、不换损失重跑。

**结论**：冻结的 MiniRBT-H256 特征 + 23 正/2605 负的 junction 二分类在本数据量下
学不到零间隔边界；BIO 的合并先验没有被修复头撬动。解析线到此暂缓接产品
（`actionParser` 端口不用现有 checkpoint）。再投入需新依据，候选：
① 更大编码器或联合多任务训练（junction 与 BIO 一起训、非冻结特征）；
② 改表示为「候选边界枚举 + 模型排序」；
③ 补充真实（非自撰）相邻拆分数据，规模至少与现有 23 个正例同一量级以上。
