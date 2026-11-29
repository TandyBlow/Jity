# T51 危险理解：160 条，imminent 补到 28；盲标相邻档 29/30

**Question.** S40 的 `dangerKnown` 目前只接受结构化条件；文本臂缺独立危险标签。能否
用自然句覆盖显性/隐含/否定/假设/时间/程度六类，并区分“当前威胁”与情绪、任务难度？

## Setup

- 120 条 1–3 句中文叙述，六类各 20；助手撰写。
- 标签：`danger` none/low/moderate/high/imminent；`target` self/other/both/none；
  `basis` 原文精确子串。
- 定义：none 无可信威胁；low 远/不确定；moderate 可信可避；high 立即可能受伤；
  imminent 正在发生或下一瞬不可避免。
- 按 id 哈希 96 train / 24 test。

## Results

| 切片 | none | low | moderate | high | imminent |
| --- | --- | --- | --- | --- | --- |
| explicit | 0 | 4 | 6 | 6 | 4 |
| implicit | 0 | 4 | 9 | 7 | 0 |
| negated | 14 | 3 | 3 | 0 | 0 |
| hypothetical | 13 | 7 | 0 | 0 | 0 |
| temporal | 5 | 6 | 4 | 3 | 2 |
| degree | 2 | 5 | 5 | 6 | 2 |
| 合计 | 34 | 29 | 27 | 22 | 8 |

target：self 46 / other 26 / both 14 / none 34（前 120 条）。`validate.py` 0 problems，
basis 均为原文子串。第二批 40 条专补 high/imminent（20 imminent、14 high、6 moderate），
合并后 160 条，imminent 28。

## Observation

- 否定/假设切片自然落在 none/low，说明“表面危险词但当前无威胁”的分布成立；显性/程度
  切片覆盖 high/imminent。
- 盲标抽样 30 条：danger 完全一致 17/30、相邻档以内 29/30；target 20/30。档位边界是主要
  分歧；第二批把 imminent 补到 28 条。
- target 的 other/both 共 40 条，可测“他人危险不等于自身危险”的归属能力。

## Interpretation

- 危险标签与伤情标签分开：伤情问“是否受伤”，危险问“是否有威胁”；两者不能互推。
- 这是训练种子，不是金标；否定/假设/隐含切片需要第二轮盲标才能报一致率。
- 评价应按档位报 P/R 与“高危险漏报率”，不能用总体准确率掩盖 imminent 稀少。

## Conditions

120 条短句，助手单轮标注；无长上下文；无真实游戏状态；未训练模型。

## Principle

危险理解的关键不是识别危险词，而是判断威胁的当前性、对象与程度。数据必须包含否定、
假设与时间切片，否则模型会把“提到刀”当成“此刻有刀”。

## Artifacts

`artifacts/goal/danger/{rows.jsonl,README.md}`；schema
`artifacts/goal/pipeline/schemas/danger.json`。T51。
