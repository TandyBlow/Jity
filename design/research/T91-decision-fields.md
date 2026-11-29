# T91 条件字段消融：人格最强，任务最弱，字段间互补

**Question.** T90 的跨世界决策映射错误 46%。哪个条件字段携带最多映射信号？

## Setup

- 训练：T49 `split=train` 95 行；测试：T68 三世界 120 行。
- 臂：`input + 单字段`（personality/sanity/tasks/knowledge/experience）、全部字段、
  仅 input；char TF-IDF + 逻辑回归。
- 指标：T68 准确率；预测随条件变化的场景数。

## Results

| 字段 | T68 准确率 | 预测可变 |
| --- | --- | --- |
| 全部 | **0.542** | 24/24 |
| personality | 0.417 | 24/24 |
| sanity | 0.342 | 24/24 |
| knowledge | 0.325 | 18/24 |
| experience | 0.267 | 23/24 |
| tasks | 0.242 | 17/24 |
| 仅 input | 0.200 | 0/24 |

- 人格单字段最强（+0.217 vs input），理智、知识次之；任务单字段几乎不高于 input。
- 没有单字段接近全字段 0.542：字段之间互补，不是某一个字段的问题。
- 预测可变：人格/理智 24/24，经验 23/24，知识 18/24，任务 17/24。

## Observation

- 跨世界映射的主要信号在人格与理智文本；任务文本单独最弱，可能与任务措辞的世界
  差异大有关。
- “全字段”明显最好，说明映射需要多字段组合；这也解释了粗槽位 tags 的边际收益
  （T69）。

## Interpretation

- S48 的表示应优先保留人格/理智的完整文本，任务/知识作为补充；不要只留任务或
  只留离散标签。
- 任务字段的弱信号值得单独研究（任务措辞跨世界差异、或任务与决策的映射本身多义）。
- 下一步：条件-决策对照样本，针对错误映射，而不是继续加字段。

## Conditions

scikit-learn TF-IDF + 逻辑回归；T49 95 训练、T68 120 测试；单次拟合；标签助手撰写。

## Principle

字段消融要看“相对 input 的增量”和“与全字段的差距”，不能只看单字段绝对值。

## Artifacts

`artifacts/goal/decision-flip/{README.md, probe_fields.py, probe-fields.json}`。T91。
