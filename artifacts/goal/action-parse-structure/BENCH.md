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
