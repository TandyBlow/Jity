# T87 eventType 文本推断：域内 0.30–0.35，运行时 0/33 命中

**Question.** T64 证明 eventType 能把跨世界理智预测从 0.467 提到 0.733/0.767。
eventType 本身能否用文本分类器从输入推断出来？

## Setup

- 训练：T56 的 11 类 eventType，`event + personality` 的 char 1–3 gram TF-IDF；
  balanced 与 plain 两个逻辑回归。
- 测试：T56 留出 60 行；T60 的 33 条运行时上下文（32 neutral、1 expected_danger）。

## Results

| 臂 | T56 准确率 | T56 macro-F1 | T60 准确率 | T60 预测分布 |
| --- | --- | --- | --- | --- |
| balanced | 0.35 | 0.182 | 0.00 | severe_threat 19、death 10、other 2、injury 1、failure 1 |
| plain | 0.30 | 0.126 | 0.00 | severe_threat 23、death 8、other 2 |

- 域内就弱：11 类多数类约 0.09，准确率只有 0.30–0.35。
- 运行时几乎全判 severe_threat/death，唯一 expected_danger 也没命中；准确率 0.00
  vs 多数类 0.97。

## Observation

- eventType 不是词面可分的：同一措辞可对应 neutral 或 severe_threat，取决于语境和
  后果。
- T64 的收益以“eventType 已知”为前提；把 eventType 从文本推断出来是另一个未解决
  组件。
- 运行时使用词面 eventType 分类器会比 T86 的更新门更糟：它把日常行动全判为危险。

## Interpretation

- 不要在运行时接线词面 eventType 分类器；eventType 应来自模型判断或引擎的显式
  事件标签。
- S49 的 severity 头要拿 eventType 作为输入，就必须先解决 eventType 来源；当前唯一
  可靠来源是标注/更强模型，不是 TF-IDF。
- 下一步：用 LLM 做 eventType 推断并在 T60/T64 上评；或让引擎在结算时显式产出
  eventType。

## Conditions

scikit-learn TF-IDF + 逻辑回归；T56 110 训练/60 留出；T60 33 条；标签来自助手。

## Principle

“输入里有 eventType 时收益大”与“eventType 能从输入推断”是两件事；后者必须单独
验证，否则运行时收益是空的。

## Artifacts

`artifacts/goal/sanity-runtime-transfer/{README.md, probe_eventtype.py,
probe-eventtype.json}`。T87。
