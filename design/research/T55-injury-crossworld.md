# T55 伤情跨世界：同分布 0.828，跨世界 0.759，规则 0.463

**Question.** 伤情理解在开发集同分布上 0.80/0.828；换到完全不同的世界（高原商队、
风暴渔船、沙漠考古营地）和词汇后，文本头还能剩多少？规则方案会不会更脆？

## Setup

- 60 条，六类切片各 10；作者只读 rubric，不看 `injury-v1`，三套新世界、新人物、新表达。
- 只作测试，不进入训练；`injury-v1` train 300 训练字符 n-gram 探针。
- 对比：同分布 test 60、跨世界 60、关键词+否定规则。

## Results

| 评价集 | 3 类 acc | 二分类 acc | 规则二分类 |
| --- | --- | --- | --- |
| injury-v1 test | 0.800 | 0.828 | 0.621 |
| 跨世界 | 0.717 | **0.759** | 0.463 |

跨世界分片（二分类）：degree 0.778、negation 0.556、pretense 0.889、role 0.778、
synonym 0.556、temporal 1.000。

盲标复核 60 条：self_injured 59/60（0.983）、temporal 0.983、severity 0.983、
negated 0.933、hypothetical 0.967、certainty 0.950。`other_injured` 0.233 是
“没提别人”记 unknown 还是 no 的约定差异，本集不用于评价该字段。

## Observation

- 跨世界只掉 0.07（二分类），远高于规则；主要损失在 negation 与 synonym：新世界用
  “冻伤/血泡/崴了/舱壁撞的”等不同表达，词面模型抓不住。
- temporal 反而 1.0（“昨天受伤今天没事”结构稳定），pretense 0.889（假装/万一结构稳定）。
- 规则从 0.621 掉到 0.463，说明关键词方案不是“少几个词”的问题，而是跨世界不可迁移。

## Interpretation

- 伤情文本头有跨世界信号，但 negation/synonym 仍是缺口；下一批应专补不同世界的否定
  与同义表达，而不是继续加同分布句子。
- 主标签可复核；other_injured 需要先统一“未提及=no”的约定，否则不能作为训练目标。

## Conditions

60 条、每片 9–10 条，区间很宽；单轮作者 + 60 条盲标；字符探针不是产品模型；未训练
更大模型。

## Principle

跨世界评价不是换几个名词，而是换表达体系。规则在跨世界崩掉、模型只掉 0.07，说明
能力来自可迁移的模式；但分片指标才能指出 negation/synonym 仍缺。

## Artifacts

`artifacts/goal/injury-crossworld/{rows.jsonl,README.md}`；
`artifacts/goal/injury-v1/{crossworld_eval.py,crossworld.json}`。T55。
