# S24 30 条动作评分（Agent 草案）与人格覆盖改进

状态：agent 草案，**不是人工评分**。2026-11-29。评分表 `rating-sheet.v0.jsonl` 已填 `scorePurpose/scorePersonality/scoreProgress` 与 `draft:true`；用户或独立评分人可覆盖。

**2026-11-29 更新**：用户已提供 30 条评分（`D:/others/Jity/Jity_S23_action_ratings.jsonl`，rater=`ChatGPT_assisted_nonblind`），已按 id 合并进评分表的主字段；本文件的 agent 草案保留在 `agentScorePurpose/agentScorePersonality/agentScoreProgress` 与 `agentNotes`。用户评分结果与限制见 S25。

## 结果（每臂 10 条，1–5）

| 臂 | 目的 | 人格 | 推进 |
|---|---|---|---|
| space | **3.7** | 2.9 | **2.8** |
| template | 2.5 | 2.7 | 1.9 |
| mixed（0.6B） | 3.1 | **3.1** | 2.5 |

- space 在目的与推进上领先，但人格略低于混合臂；三臂人格都不高（≤3.1），说明「符合人格」还没有被任何一臂解决。
- 典型差评：space 的 `顾岚向曼施坦因询问为可能送来的脚踝扭伤者留的情况`（主题从句截断，目的/人格/推进 3/2/2）；模板与混合臂多次 `凯撒留在红方集结点等待`（有紧急任务却原地等待，1/2/1）。
- 混合臂样本里 10 条有 3 条是等待，目的均值被拉低；space 样本没有等待。

## 评分口径限制

- 推进分只按「动作是否可能推进 pending 任务」判断，没有和结算结果对齐；混合臂的样本缺少对应结果。
- 每臂只有 10 条，且是分层抽样；不能外推到整体。
- agent 草案会受评分人对任务目标的理解影响；需要人工复核，尤其是 space 的高分是否过宽。

## 已实施的人格/文本改进

- 人格提示表按世界真实 initialPersonality 扩充：先问/核实/观察/报告 → observe/communicate；危险/受伤/救助 → assist/observe；动作快/推进/首功 → move/assist；守住/撤离/规则/安全 → guard/wait/observe；热心/安抚/配合 → assist/communicate；自信/决定/被看见 → move/communicate 等。下一轮用同一控制台口径复测人格命中率。
- 主题抽取补 `留出|准备|安排|布置|交给|送到|接应|掩护|核实` 等动词，减少「为…留」这类截断。

## 下一步

- 人工覆盖评分（至少 space 与 mixed 各 10 条），比较 agent 草案与人工分的差异。
- 复跑 space 臂，测人格命中率是否从 22% 提升；同时看等待/无效动作是否减少。
- 推进分改为与结算结果对齐（同一动作的 outcome），不再用「可能推进」判断。

**Artifacts.** `rating-sheet.v0.jsonl`；`action-policy.ts`（人格提示）；`action-space.ts`（主题抽取）；S23。
