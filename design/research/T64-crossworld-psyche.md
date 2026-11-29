# T64 跨世界理智：T56 探针在三个新世界 0.733/0.767（text-only 0.467/0.412）

**Question.** T56 在钻族世界内证明 eventType 输入把区间 macro-F1 从 0.447 提到 0.783。
这是世界特定的标签伪影，还是可迁移的输入表示修复？S49 的 severity 头在运行时投影上
是否也该吃 eventType？

## Setup

- 测试集：三个新世界各 20 行（灯塔风暴、山隘铁路、沙漠商队），新人物、新关系、新
  事件词汇；`role=test-only`，从不训练。
- 标签：助手按设计表写 update/delta/eventType/personalityChange/relationshipChange；
  death 9、severe_threat 10、injury 6、expected_danger 6、failure 5、loss 4、
  relief 5、recovery 5、isolation 5、neutral 5；update yes 52 / no 8。
- 训练：T56 `psyche-transition` 的 110 行 train split；标签为四档区间
  （zero/positive/neg_small/neg_large）。
- 两个臂：字符 1–3 gram 文本；文本 + eventType one-hot + 当前理智/100。

## Results

| 臂 | 跨世界 acc | 跨世界 macro-F1 | T56 同分布 acc / F1 |
| --- | --- | --- | --- |
| text only | 0.467 | 0.412 | 0.633 / 0.447 |
| text + eventType | **0.733** | **0.767** | 0.867 / 0.783 |

- 结构检查：60 行、20/世界、10 类事件、delta 全在区间内、post-delta sanity 37–76、
  事件无重复，0 问题。
- 盲标 20 行（按 sha256(id) 抽）：update **20/20**、eventType **19/20**（唯一分歧
  `pcw-052` failure vs loss，属区间边界）、delta 精确 11/20、±2 内 17/20。精确幅度仍是
  噪声最大的一项，与 T56 的结论一致。

## Observation

- eventType 的收益在跨世界设置下复现：+0.266 acc / +0.355 macro-F1（跨世界），
  同分布是 +0.234 / +0.336。这不是单一世界的标签伪影。
- 绝对水平从同分布 0.867/0.783 降到跨世界 0.733/0.767：换人物、关系与事件词汇的代价
  约 13 个点；仍远高于 text-only，说明输入表示是主因，世界词汇是次因。
- 三个无设计区间的类型（injury/loss/isolation）使用最近区间，是约定不是用户表；
  这会引入少量标签噪声，但不影响 text vs +type 的对照，因为两臂用同一批标签。

## Interpretation

- S49 的 severity 头应把 eventType（或等价的类型预测）作为输入；运行时投影还必须
  先得到事件类型，否则会退回 text-only 的 0.47 水平。
- 跨世界下降说明仅靠设计表标签仍有一部分世界词汇依赖；下一批应增加世界数与人物关系
  类型，并把“类型推断”和“幅度判断”分开评价。
- 本集是 test-only；任何按它调参后的结果都不能再当独立泛化证据，需重建新世界。

## Conditions

助手标注，无人工金标；训练与测试共用同一设计表约定；+eventType 臂直接收到类型，
测的是给定类型后的幅度/人格映射，不是类型推断；三个类型无用户区间。

## Principle

输入表示实验必须在未见世界上复现才算能力；单世界内的提升可能来自标签约定。跨世界
评价要同时报告 text-only 与结构化输入两臂，并说明类型是输入还是预测。

## Artifacts

`artifacts/goal/psyche-crossworld/{rows.jsonl,check.py,probe_transfer.py,probe-transfer.json,README.md}`；
schema `artifacts/goal/pipeline/schemas/psyche-crossworld.json`。T64。
