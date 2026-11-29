# T82 场景状态块进子句 prompt：接受 8–10/10→0/10，上下文反而诱发虚构

**Question.** PA 臂剩余错误是 NPC 子句的地点/细节写错（如把白露放进矿井）。把源
状态块（时间、地点、环境、在场人物）附到每条子句改写 prompt，能否减少这类错误？

## Setup

- 变体：`build_structured_prompts.py --per-clause --anchor-subject --with-state`，
  在记录与主语锚定之后追加“当前场景：时间到了…”。
- 数据：盐场 10 条多角色行；PA = T80 同源输出，PAS = 附状态块臂。
- 评价：20 条混合盲评（PA/PAS 各 10），两名独立评委，**18/20 一致**；状态句只判
  一致性，不要求复现。

## Results

| 臂 | 接受（A/B） | 长度 85–100 | 联合 | 拒绝类型（A） |
| --- | --- | --- | --- | --- |
| PA（记录+锚定） | **10 / 8**（共识 8） | 6 | 6 | 无 |
| PAS（+场景状态） | **0 / 0** | 8 | 0 | fact 9、result 5、permission 2 |

- 附状态块后两名评委都判 0/10：模型转去叙述场景，把时间/地点/环境细节写进正文
  （fact），结算结果被挤掉（result）或错归（permission）。
- 长度反而更好（8/10 在区间），但增加的是无来源内容，不是收益。

## Observation

- “给更多上下文”不是免费的：状态块不是结算结果，进入改写 prompt 后模型把它当作
  可叙述内容，违背“不得添加结算结果之外内容”的约束。
- PA 在同一批评委下 10/10（A）与 8/10（B），共识 8；状态块臂 0/0，差异不是评委噪声。

## Interpretation

- 子句改写 prompt 只放结算记录（多角色加主语锚定）；场景状态只用于后续长度补齐。
- NPC 子句的剩余事实错误需要子句级校验或训练，不是继续加语境。
- 负结果保留，PA 仍是推荐变体。

## Conditions

本地 llama.cpp，temp 0.2，单 seed；20 条混合盲评；助手评委，未做人工盲评；盐场已
参与 T80 设计，属 dev。

## Principle

上下文增强要区分“任务需要的信息”和“可被叙述的内容”；把状态块塞进改写任务会
直接制造越权事实。

## Artifacts

`artifacts/goal/state-context-clause/{README.md, pas-salt.jsonl, judge-PS.jsonl,
judge-PS-map.json, judge-PS-out-a.jsonl, judge-PS-out-b.jsonl}`；
构造脚本 `artifacts/goal/model-eval-newscene/build_structured_prompts.py`。T82。
