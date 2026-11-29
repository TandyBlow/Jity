# T63 真实输入开放行动：50 条独立解析，程序 22/22 复合行只出 1 个动作

**Question.** 语义方向第一优先是开放行动解析。现有 `open-action/` 120 条是助手撰写的
句子；程序解析器在真实玩家输入上表现如何？能否用独立解析给真实短句建立回归集？

## Setup

- 来源：`micro-workflow/evidence-*.json`（186 文件）中 290 条不重复的 train-run 主角
  输入（排除 sc01–08 / independent-scenarios / decide-scenarios）。按 sha256(text)
  取 50 条，覆盖 31 个文件；长度 6–34（中位 19）；23 条含逗号。
- 标注：两名助手各 25 行，只读 `text`，不读程序解析；每条按谓词拆
  `actor/verb/target/item/location/conditions/negated/hypothetical/reference/
  implicitGoal/intent/span`，span 为文本子串、按序不重叠。
- 程序对照：同一回合 `actions[]` 中 `actorId == protagonistId` 的结构化解析另存为
  baseline，不参与标注。

## Results

| 指标 | 独立解析 | 程序解析 |
| --- | --- | --- |
| 行 | 50 | 50 |
| 动作数 | **81** | **47** |
| 复合行 | 22 | 22/22 行 ≤1 个动作 |
| 无主角解析 | 0 | 3 行 |
| `other` 类 | — | 11 行全部只出 `other` |
| 移动/位置有值但 destination 空 | — | 9 行 |
| 有 target 但 targetIds 空 | — | 28 行 |
| 否定 / 条件 / 指代 | 1 / 1 / 1 | 无对应字段 |

- 结构检查：50 行、81 动作、22 复合、1 否定、1 条件，0 问题（允许否定 span
  「打不开」配正向动词「打开」）。
- 真实输入的语义复杂度低于合成集：全集 290 条中条件仅 5 条、指代 13 条、显式意图
  变化 1 条；本样本条件 1 条、指代 1 条、否定 1 条。
- 盲评 20 行（按 sha256(id) 抽）：**20/20 接受**；问句内容归并、无生命结果从句、
  “让”字句并入动作、重复算 `new` 等约定均被接受；target/item/location 的角色一致性
  不在五项检查范围内。

## Observation

- 程序解析的主要问题不是“类别错”，而是**结构缺失**：复合句不拆（22/22 行只出 1 个
  动作）、目标不填（28 行 targetIds 空）、移动目的地不填（9 行）、3 行干脆没有主角
  解析、11 行只落到 `other`。
- 真实输入很少出现条件/指代/意图变化；合成集覆盖的复杂语言在真实运行里是长尾。这不
  意味着可以忽略复杂句，而是说程序在**简单复合句**上已经失败，优先级应先修结构提取。
- 之前 T61 发现的 `n2-t03` 目的地取成起点、`n1-t04` move 无 positionSet，与本批的
  destination 空缺是同一类能力缺口。

## Interpretation

- 独立解析可以作为真实输入的回归目标：按行对比动作数、span、target、destination，
  而不是只看类别准确率。
- 程序解析的类别/目标/目的地字段不能当金标；本批可作为对照集与错误分析集。
- 下一批应扩到 100–150 条并覆盖全部 5 条条件输入、13 条指代输入；同时把“复合拆分”
  作为单独指标，不混进总体准确率。

## Conditions

单世界、单构建；真实输入短（中位 19 字）；样本按哈希取，不是分层；盲评只覆盖 20 行；
作者约定（问句内容归入提问动作、无生命结果从句不算动作、合称主语用“我”）已写入
README。

## Principle

评价行动解析必须同时报告“动作数/结构覆盖”和“字段值”，否则类别准确率会掩盖复合句
被压成单动作的问题；真实输入分布与合成测试集要分开报告。

## Artifacts

`artifacts/goal/open-action-real/{rows.jsonl,check.py,compare_program.py,program-baseline.json,README.md}`；
schema `artifacts/goal/pipeline/schemas/open-action-real.json`。
