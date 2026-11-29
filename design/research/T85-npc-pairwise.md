# T85 NPC 排序换目标函数：pairwise 0.483，仍低于词面 0.567

**Question.** T71 的 pointwise 探针跨世界 0.467，低于词面基线 0.567。换成匹配对
（pairwise）目标或困难负例，能否补上这 10 点差距？

## Setup

- 训练：T70 真实模板集 `split=train` 63 组；T71 三世界测试 60 组。
- 特征与 T71 探针一致：`state + candidate` 的 char 1–3 gram TF-IDF。
- 臂：
  - pointwise：chosen vs 非 chosen 的二分类（复现 T71）。
  - pairwise：每组 chosen 与每个负例做差特征，正反两向训练。
  - pairwise + 困难负例：只用 reasonable>=4 的负例。
  - lexical：候选与 state 的 bigram 重合率（基线）。

## Results

| 臂 | polar | inn | ship | all |
| --- | --- | --- | --- | --- |
| pointwise | 0.50 | 0.50 | 0.40 | 0.467 |
| pairwise | 0.50 | 0.55 | 0.40 | **0.483** |
| pairwise + 困难负例 | 0.50 | 0.50 | 0.45 | 0.483 |
| lexical bigram | 0.70 | 0.40 | 0.60 | **0.567** |
| chance | — | — | — | 0.333 |

- pairwise 比 pointwise 高约 1.6 点（inn +0.05），但仍低于词面基线 8.4 点。
- 困难负例没有额外收益（ship +0.05、inn −0.05）。
- 词面基线在 polar/ship 明显更强，只有在 inn 上低于学习臂（0.40 vs 0.55）。

## Observation

- 目标函数不是跨世界瓶颈：pointwise→pairwise 只动 1.5 点，而词面差距是 10 点。
- 词面重合在 polar/ship 上是强混淆；inn 是学习臂唯一占优的世界，说明世界差异
  主导结果。
- 困难负例在只有 63 组训练集上不足以改变排序。

## Interpretation

- 不要把 0.483 当成跨世界能力；T71 的结论（低于词面）在 pairwise 下仍成立。
- 下一步应换表示（结构化状态/动作槽位）或更强编码器，而不是继续换损失函数。
- 这条结果关闭了“换目标函数就能救 NPC 跨世界排序”的假设；需要新的输入表示实验。

## Conditions

scikit-learn TF-IDF + 逻辑回归；T70 63 组训练、T71 60 组测试；单次拟合，无超参
搜索；标签来自助手评分/选择。

## Principle

损失函数的增益要用基线差距衡量；当词面基线高 10 点时，1.5 点的目标函数改进不
构成能力提升。

## Artifacts

`artifacts/goal/npc-pairwise/{README.md, probe_pairwise.py, probe-pairwise.json}`。
T85。
