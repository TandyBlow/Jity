# 伤情跨世界测试（T55）

60 条，六类切片各 10；三个与开发集不同的世界：高原牦牛商队、风暴中的近海拖网船、
沙漠考古营地。作者只读 rubric，不看 `injury-v1`，因此是独立测试集。**只用于评价，
不进入训练。**

## 结果（字符 n-gram 探针，训练 300 条 injury-v1 train）

| 评价集 | 3 类 acc | 二分类 acc | 规则基线 |
| --- | --- | --- | --- |
| injury-v1 test（同分布） | 0.800 | 0.828 | 0.621 |
| 本跨世界集 | 0.717 | **0.759** | 0.463 |

跨世界分片（二分类）：degree 0.778、negation 0.556、pretense 0.889、role 0.778、
synonym 0.556、temporal 1.000。negation/synonym 的词面变化最伤；样本每片 9–10 条，
区间很宽。

## 用法

- 评价文本伤情头的跨世界泛化；训练只能使用 `injury-v1` train，不能把本集加入训练。
- 规则基线在跨世界掉到 0.463，说明词表方案不可迁移；模型仍高于规则，但 negation/
  synonym 分片提示输入表示还需要更多世界与表达多样性。

## 核验

- 60 行、10/切片、无重复文本、evidence 均为原文子串。
- 盲标复核 30+30 条：self_injured 59/60 一致（0.983）、temporal 0.983、severity 0.983、
  negated 0.933、hypothetical 0.967、certainty 0.950。`other_injured` 只有 0.233，
  原因是作者对“没提别人”记 unknown、盲标记 no；本集只用 self 评价。
- 唯一 self 分歧 xw-008（撞舱壁后“说不清哪儿疼”）：作者 unknown、盲标 yes，保留
  unknown，属不确定而非确定受伤。
