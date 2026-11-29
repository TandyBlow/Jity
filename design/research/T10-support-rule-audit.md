# T10 support 词面规则审计：info 规则 0.871 高于模型 0.782，env 规则 0.509 模型才有增益

**Question.** support 任务有多少是“claim 是否逐字出现在 facts 里”？一个 3 行规则与
T07 的模型相比如何？这决定 info/env 是否该用同一个方案。

**Setup.** `semantic-support.jsonl` 273 行（info 163、env 110）；规则 = 去标点后
`claim in facts`，不训练。mistport 12 行同规则。模型数字取 T07 的 grouped CV（HPC 283134）。

**Results.**

| 字段 | 规则 acc | 规则 F1 | 规则错误 | 模型（对比） |
| --- | --- | --- | --- | --- |
| info 163 | **0.871** | **0.842** | 20 个负例含 claim、1 个正例不含 | 0.782 / 0.698 |
| env 110 | 0.509 | 0.036 | 54/55 正例不是逐字子串 | **0.705 / 0.751** |
| mistport 12 | **1.000** | **1.000** | 0 | 0.667 / 0.750 |

- info 的正例 56/57 逐字命中；20 个 `rejected_claim` 负例虽然含 claim，但被标 false
  （claim 是规则条款/字段不匹配），这是 info 上唯一的非词面部分。
- env 的 claim 用 `entity:state` 形态，facts 里是 `环境=entity:state`，骨架串不相等；
  规则几乎全判负，模型 0.705 才是有效方法。
- mistport 全是 info 形态；规则 12/12，模型 6–8/12——不是跨世界歧义，是头不会用
  `信息=` 行。

**Interpretation.**
- support 不是单一任务：**info ≈ 词面匹配 + 20 条困难负例；env 需要模型**。
- 任何 support 报告都必须带规则基线（与叙事里的逐字复制基线同理）。T07 的对比模型
  在 info 上低于规则，在 env 上高于规则；不要把 info 的 0.782 当成最佳方案。
- 建议的混合：先跑规则；命中且无冲突 → 支持；规则未命中 → 模型（info 的 20 条困难
  负例、env 全部）。跨世界（mistport）先用规则，模型只处理规则不确定的行。
- 数据侧：info 的 20 条 `rejected_claim` 是值得保留的困难负例；继续生成应针对它们，
  而不是更多逐字正例。

**Conditions.** 骨架只去标点、不做同义/词序归一；规则是精确子串；mistport 12 行手写；
模型数字来自 T07 的 3 折 CV/2 seed（info 0.782、env 0.705）。

**Artifacts.** 规则复算见 `support-hardneg/rule_baseline.py`；与 T07/T08 共用数据。T10。
