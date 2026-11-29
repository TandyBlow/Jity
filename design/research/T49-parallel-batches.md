# T49 并行批：选择 217 回合独立标、开放行动 120、NPC 价值 100 组、决策 24×5、规划 80

**Question.** 按 2026-11-29 的两条指令——(a) 提高数据生产效率、多任务并行、分批交付，
(b) 程序不得承担开放语义/创造/决策职责——能否在同一轮里产出多套**独立语义标注**的
数据，而不是复现程序规则？

## Setup

- 统一流水线：`artifacts/goal/pipeline/{validate.py,schemas/,README.md}`。schema 检查
  字段/枚举/范围/唯一/重复，按组哈希切分；任务特有结构另加小检查。
- 五条子线程并行撰写：开放行动解析、NPC 行动价值、决策条件矩阵、篇章规划、选择重标。
  另四条子线程复核 229 条 4B 教师正文。
- 所有标签由助手撰写或独立复核；程序只做结构校验、去重、切分与对照基线。

## Results

| 数据集 | 规模 | 标签来源 | 切分 | 结构核验 |
| --- | --- | --- | --- | --- |
| 选择（T48 重标） | 217 回合 / 35 会话 | 56 authored + 161 assistant-independent | 按回合 | 0 problems；selected/new 对齐 |
| 开放行动 | 120 行 / 194 行动 | assistant-authored | 97/23 | 0 problems；span 子串、compound 一致 |
| NPC 价值 | 100 组 / 400 候选 | assistant-authored | 79/21 | 0 problems；choice 在候选内 |
| 决策矩阵 | 24 场景 × 5 = 120 | assistant-authored | 95/25（按场景） | 0 problems；每场景五种 decision |
| 篇章规划 | 10 会话 × 8 = 80 | assistant-authored | 48/32（按会话） | 0 problems；order/段落/职责一致 |
| 教师扩量 | 229 条复核，188 accept | 4B 生成 + 助手独立复核 | 207 训练（留出 3 动作） | 41 reject（新事件/归属/矛盾等） |

- 选择重标：早期按二字重合反推的银标（1174 个 keep）只留 `rows-silver.jsonl` 作对照；
  独立标注后 keep 893，平均 4.1/回合，明显更严。
- 决策矩阵每个场景共用同一 `input`，五种条件变体恰好覆盖 accept/adjust/hesitate/
  refuse/delay，可直接测条件敏感性。
- 教师扩量：188/229 = 82% 通过助手事实复核；拒绝原因以新增事件、归属错、结果矛盾为主。
  训练集 207 行 = 53 旧教师 + 154 新教师（排除 3 个留出动作的 34 行）。

## Observation

- 独立标注比程序银标更保守：同一批文本，覆盖率法保留 54%，独立判断保留 42%。银标会
  把“正文提到但叙事上可省”的单位误标 keep。
- 并行生产没有牺牲结构一致性：五套数据 0 结构问题；但开放行动 194 个行动里 cancel=0、
  continue=3，说明“意图变化”覆盖仍偏窄。
- 教师复核的 41 条拒绝不是格式问题，而是事实问题（新物品/新事件/结果改写）；程序
  检查器对这批文本只报 grounding/binding，无法区分“改写”与“编造”，因此助手复核是
  必要的一层。

## Interpretation

- 数据生产可以流水线化：同一轮五个任务、九个 agent，按 schema 交付；每套先小批，
  不等待总规模。
- 程序规则在新约束下只保留两个角色：确定性结构校验、对照基线。选择银标、检查器标签
  都不得作为开放语义金标。
- 下一批优先级：cancel/continue 与复合嵌套、NPC 负例、决策盲标一致性、规划多参考、
  连续叙事与复杂审查。

## Conditions

五套均为助手标注，无人工金标；未做跨标注者一致性（选择重标只有单轮独立标注）；
切分为哈希分组，不是独立世界留出。

## Principle

并行提高的是吞吐，不是正确性。每套数据必须同时给出标签来源、结构核验和缺口；程序
标签只能作基线，不能因为“可自动生成”就冒充语义答案。

## Artifacts

`artifacts/goal/{narration-selection,open-action,npc-value,decision-grid,narration-planning,
pipeline}/`；教师扩量 `narration-teacher/{build_scale.py,sft-bulk.jsonl,scale-pairs-bulk.jsonl}`。
T49。
