# T57 环境变化：120 行四类各 30；盲标一致，但 proposal-only 0.60 暴露措辞捷径

**Question.** 环境部分变化是 Goal 明确点名的缺口。能否用“同一 before、不同提议”的
四类数据训练“事件是否支持该变化”，并验证标签不是程序规则？

## Setup

- 30 个场景 × 4 类提议（none/partial/full/wrong）= 120；同场景 before 相同。
- 每行给 before、event、proposal{entity,change}、judgment{expected,update,reason}。
- 定义：none=事件完全没触及该实体；partial=只支持一部分属性；full=完整支持；
  wrong=触及但方向/对象/程度错。update=是否应发生任何状态变化，partial 为 yes。
- 助手撰写；按 scene 分组 80 train / 40 test；`validate.py` 0 problems。

## Results

- 四类各 30；update yes 60 / no 60。
- 盲标 32 行：partial/full/wrong 24/24 一致；none 的 8 行被盲标记为 wrong
  （“未触及”与“对象错”的边界），update 仍 no；partial 的 8 行盲标按“原样写入”记 no，
  作者按“应用支持部分”记 yes。按 README 定义，update 32/32 一致。
- 字符探针（按 scene 留出）：

| 特征 | acc | macro-F1 |
| --- | --- | --- |
| before+event+proposal | 0.400 | 0.373 |
| before+event | 0.250 | 0.100 |
| proposal only | **0.600** | **0.605** |

## Observation

- 全特征模型（0.40）反而低于只用 proposal（0.60），说明提议措辞里有切片线索：
  none 提议多写无关实体，error 提议多写“全部/仍然/已经”等绝对词。模型学的是措辞，
  不是事件-提议对照。
- 这是数据构造缺陷，不是模型缺陷。反事实批（`rows-counterfactual.jsonl`）已完成：
  30 scene ×（2 事件 × 2 提议），同一提议同时出现在支持/不支持两行。探针结果：
  proposal-only acc 0.393（多数类 0.500），full 0.393，event 0.429；措辞捷径消失，
  但字符模型也学不会这项对照，说明任务需要更强的对照编码或更多数据。
- 反事实批盲标 32 行：expected 31/32、update 31/32；ev2-008 从 full 改为 wrong
  （“缸壁挂水珠”不等于“缸壁渗水”）。
- 输入表示诊断：只用 entity/change 与 event 的二字重合、长度比、绝对词等配对特征，
  逻辑回归 acc 0.929 / macro-F1 0.920；同一批用整段字符 bag 只有 0.393。**标签可学，
  失败在输入表示**：必须把“事件-提议对照”显式编码（配对/交叉编码），而不是把两段
  文本拼在一起。配对特征是诊断探针，不是产品规则。
- 盲标显示标签本身可复核；问题在输入分布，不在标签。

## Interpretation

- 环境变化数据的价值在于“同一状态、不同提议”的对照；如果提议措辞随类别变化，模型
  会走捷径，指标虚高。
- 程序只应用结构化 delta；判断“支持哪一部分”由模型做。update 的约定必须写清：
  是“原样写入提议”还是“应用支持部分”，否则一致率会被约定差异吞掉。

## Conditions

120 行、30 场景、助手单轮 + 32 行盲标；未训练大模型；探针是字符 n-gram，不是产品头。

## Principle

先检验“模型是否在比事件与提议”，再谈准确率。proposal-only 高于全特征，就是捷径
报警；此时应重做输入分布，而不是加数据量。

## Artifacts

`artifacts/goal/env-change/{rows.jsonl,probe.py,probe.json,README.md}`；schema
`artifacts/goal/pipeline/schemas/env-change.json`。T57。
