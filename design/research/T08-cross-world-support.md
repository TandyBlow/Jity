# T08 跨世界 support：mistport 12 条未见实体测试（结果待跑）

**Question.** support-info 头在演习世界上接近随机；换到一个手写的 mistport 世界（未见
人物、地点、物品、事实措辞），基线与匹配对对比训练各自还能判对多少？

**Setup.** 训练：`semantic-support.jsonl` 的 info 行（去掉 `sm10-` 留出），153 行/53 对。
测试：`mistport-support.jsonl`，12 行（6 正/6 负；3 个 other_fact_set、3 个 rejected_claim），
claim/facts 全部来自 mistport 世界（海图、风灯、缆绳、油壶、渔网；沈砚/阿莉亚/博林/卡斯/
温婆婆），与训练实体不重叠。同一 MiniRBT-H256 头，20 epoch、2 seed；臂 baseline CE 与
contrastive（匹配对 pairwise 项）。指标：12 行准确率、F1、正/负召回。

**Results（2 seed，12 行）.**

| 臂 | acc | F1 | 混淆 |
| --- | --- | --- | --- |
| baseline CE | 0.500 | 0.667 | 6 TP / 6 FP（全判正） |
| contrastive | **0.667** | **0.750** | 6 TP / 2 TN / 4 FP |

- 正例两边都 6/6 全对；差别全在负例：基线 0/6，对比臂 2/6。
- 两个 seed 的混淆完全相同；说明不是种子噪声，而是模型在新世界整体偏向“支持”。
- **规则基线（T10）在 mistport 是 1.000**：12 条全部词面可分。模型 0.500–0.667 是对一个
  可解集合的失败，不是世界歧义；跨世界应先用规则。

**Interpretation.** 跨世界 support 没有解决。对比目标把负例从 0/6 提到 2/6，方向一致但
远不够；模型仍然主要看 claim 像不像事实，而不是 `信息=` 行是否支持它。跨世界部署时应
把“claim 是否出现在 `信息=` 行”做成程序特征，或按世界补困难负例/重训；不能把演习世界的
0.9 当作 mistport 的能力。

**Conditions.** 12 行手写；单标注者；文本比真实引擎短；只测 info 头；未做多世界平均。

**Artifacts.** `artifacts/goal/support-hardneg/{mistport-support.jsonl, mistport_eval.py,
mistport-summary.json}`。T08。
