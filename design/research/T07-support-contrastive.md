# T07 匹配对对比训练：info 0.663→0.782（仍低于规则 0.871），env 0.532→0.705（高于规则 0.509）

**Question.** support-info 头在留出集上接近随机（5/10，概率 0.46–0.58），且 4 个
`other_fact_set` 负例全部判正。数据里已经有“同一 claim + 自己的 facts（正）/ 另一行的
facts（负）”的匹配对；加上 pairwise 训练目标能否把这类误报压下去？

**Setup.** `semantic-support.jsonl`：info 163 行（57 正/106 负），8 个 `sm10-` 行留出
（4 正/6 负，其中 4 个 other_fact_set）。同一 MiniRBT-H256 头，20 epoch、lr 2e-5；
臂：
- `baseline`：逐行交叉熵。
- `contrastive`：同一交叉熵，外加每个有匹配负例的正例行的 pairwise 项
  `softplus(-(s_pos - s_neg))`，`s = logit(支持) - logit(不支持)`。
匹配对 105 组（info 54、env 51），训练只用训练折内的对，留出折的对不参与。

**Results（3 seed，10 行留出 sm10-）.**

| 环境 | 臂 | acc 均值（范围） | F1 均值 | 困难负例召回 |
| --- | --- | --- | --- | --- |
| HPC 283134 | baseline CE | 0.533（0.50–0.60） | 0.410 | 0.333 |
| HPC 283134 | contrastive | **0.900（0.80–1.00）** | **0.896** | **0.750** |
| 本地 | baseline CE | 0.533（0.50–0.60） | 0.410 | 0.417 |
| 本地 | contrastive | **0.867（0.80–0.90）** | **0.859** | **0.917** |

- 逐 seed（HPC）：对比臂 1.0/0.9/0.8；基线 0.5/0.6/0.5，其中一个 seed 全判负（F1=0）。
- 53 个训练匹配对；对比臂把 4 个 other_fact_set 负例中的 2–4 个判对；基线三个 seed
  分别是 5 FP、4 FN、5 FP——不是稳定但弱，而是**不稳定**。
- 基线概率挤在 0.46–0.58，阈值无法分开；对比臂直接优化“同一 claim 的两份 facts
  谁支持它”，这是任务本身，不是更多标签。

**Grouped 3-fold CV（HPC 283134，2 seed；按 rowId 前缀整组切分）.**

| 字段 | 臂 | acc | F1 | 正例召回 | 负例召回 | 困难负例召回 |
| --- | --- | --- | --- | --- | --- | --- |
| info（163 行） | baseline | 0.663 | 0.577 | 0.658 | 0.665 | 0.482 |
| info（163 行） | contrastive | **0.782** | **0.698** | 0.719 | 0.816 | **0.798** |
| env（110 行） | baseline | 0.532 | 0.648 | 0.864 | 0.200 | 0.200 |
| env（110 行） | contrastive | **0.705** | **0.751** | 0.891 | 0.518 | **0.518** |

- 两个字段方向一致：acc +0.119（info）/ +0.173（env），F1 +0.121 / +0.103，
  困难负例召回 +0.316 / +0.318。
- 固定 10 行留出（3 seed，HPC）也一致：baseline 0.533、contrastive 0.900。
- **规则基线（T10）**：info 0.871/0.842、env 0.509/0.036。对比模型在 info 上仍**低于**
  词面规则，在 env 上**高于**规则；support 必须分字段报告。
- 跨世界 mistport（T08）只有 0.500→0.667：增益在演习世界内成立，不自动跨世界。

**Interpretation.** 数据里已有匹配对，缺的是 pairwise 目标；CV 与固定留出、两台机器、
两个字段都确认它相对 CE 的方向一致。但 T10 的规则基线把结论收窄了：**info 上规则 0.871
仍高于模型 0.782**；**env 上模型 0.705 高于规则 0.509**，这才是模型相对规则的真正增益。
交付 `support-pairs.jsonl`、`probe.py`/`cv.py` 与训练建议（`support-hardneg/HANDOFF.md`）：
env 用 pairwise 训练，info 先跑规则、规则未命中的 20 条困难负例交给模型（或继续补这
类数据）；跨世界先用规则。不直接改产品组件，不把 in-world 0.9 当跨世界能力。

**Conditions.** CV 163/110 行、3 组折、2 seed；固定留出 10 行、3 seed；单一演习世界、
MiniRBT-H256；对比对是派生视图，不是新标签；跨世界只有 12 条手写 mistport 行。CV 的
困难负例是 `other_fact_set`，与训练对同分布；其他负例类型未单独报告。

**Artifacts.** `artifacts/goal/support-hardneg/{probe.py, cv.py, support-pairs.jsonl,
summary-info.json, summary-hpc-info.json, cv-hpc-info.json, cv-hpc-env.json, README.md,
HANDOFF.md}`；HPC 283134。T07。
