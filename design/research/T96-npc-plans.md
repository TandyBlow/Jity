# T96 NPC 连续计划批：40 条、120 步、52 协作、80 知识限制，初审 12/14 修正后 14/14

**Question.** NPC 行为数据此前集中在单步候选评分（T49/T65/T70/T71），缺少连续计划、
协作、知识限制与失败反馈。补一批两个新世界的计划记录，结构可校验、语义可审计。

## Setup

- 两个新世界：内河港调度站（20 条，train）与山地救援队（20 条，dev）。
- 字段：`npc{name,role,personality}`、`state`、`recent[3]`、`goal`、`plan[2–4]`
  （每步含 step 与 condition）、`collaboration[{with,what}]`、`knowledgeLimits[]`、
  `failureFeedback`、`split`。
- 两名数据 agent 各写 20 条；结构闸 `check_t96.py`。
- 审计：独立助手抽 14 条（每世界 7）逐条检查计划顺序/可执行、recent 一致性、协作
  合理性、知识限制、失败回退与内部矛盾。

## Results

- 规模：40 条、120 个计划步骤、52 条协作、80 条知识限制；无重复 state、结构 0 问题。
- 初审：**12/14 通过**；两条问题：
  - np96a-011：计划首步与 recent 重复（“把卸货时间改到傍晚”已发生）。
  - np96b-019：计划条件与计划矛盾（“掉队者愿意让步”与帮助目标冲突）。
- 两条修正后复审 **2/2 通过**，样本最终 14/14。

## Observation

- 计划数据的主要错误不是内容空洞，而是与 recent 的重复和条件自相矛盾；这两类
  都能被独立审计稳定抓到。
- 连续计划适合结构化校验（步数、recent 长度、协作/知识数量），但语义一致性仍需
  助手审计。

## Interpretation

- 这批数据可直接用于计划延续/协作/知识限制的训练或评测；不得作为程序规则金标。
- 下一步：用计划前 k 步预测下一步，或评测模型在知识限制下是否会越权行动；先建立
  独立的计划一致性评价器。

## Conditions

助手撰写与助手审计，未做人工审计；两个世界均为合成场景。

## Principle

连续计划的审计重点是“与已发生动作的重复”和“条件-目标一致性”，不是只看步骤数。

## Artifacts

`artifacts/goal/npc-plans/{README.md, rows.jsonl, check_t96.py, verify-sample.jsonl,
audit-first.jsonl, reaudit-sample.jsonl, audit-recheck.jsonl}`。T96。
