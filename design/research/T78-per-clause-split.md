# T78 按角色拆分改写：无增益，分歧落在 NPC 状态句边界

**Question.** T76/T77 的 JSON 记录输入已经消掉主角发言，但多角色行的第二 NPC 子句
仍会被整句丢掉。把每条记录单独改写再合并，能否补上第二子句？

## Setup

- 构造：`build_structured_prompts.py --per-clause`，每条记录一个 prompt（渡口/铜矿
  各 20 个 prompt，15 行）。
- 生成：1.7B v3，chat 端点，temp 0.2，max 200；`assemble_lines.py` 按行号拼接。
- 评价：30 条盲评（渡口 15 + 铜矿 15），两名独立评委。

## Results

| 世界 | 臂 | 评委 A | 评委 B | 共识 | 长度 | 联合(A) | 拒绝类型(A) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 渡口 | 单记录（T76） | 8 | 8 | 8 | 10 | 6 | permission 2、result 6、fact 6 |
| 渡口 | 按角色拆 | 11 | 7 | **7** | 10 | 7 | fact 4、result 3、permission 2 |
| 铜矿 | 单记录（T77） | 5 | 5 | 5 | 8 | 4 | fact 8、result 5、permission 0 |
| 铜矿 | 按角色拆 | 5 | 5 | 5 | 7 | 3 | fact 8、result 2、permission 1 |

- 没有增益：渡口共识 7 vs 8，铜矿 5 vs 5；长度与联合持平或略降。
- 评委一致率降到 26/30。四条渡口分歧全部是评委 B 因“漏老柴/阿菱船上状态”拒绝、
  评委 A 不把 NPC 在场状态计入结算——是 rubric 边界，不是臂间差异。
- 拆句后主语丢失：铜矿 hd3-006 第二子句写成「他把换绳的时辰和在场人手记进台账」，
  拼在石川句后，NPC 的动作读成主角的动作——单记录臂没有这个错归。

## Observation

- 拆分的收益被两个问题抵消：一是第二子句改写不保主语；二是拼接后指代默认指回
  主角，反而制造归属错误。
- 这说明“任务拆分”不是无条件有利：拆到单角色后，合并阶段需要显式的主语锚定，
  否则只是把“丢子句”换成“错归子句”。

## Interpretation

- 按角色拆分的当前实现不采用；单记录 JSON 输入仍是推荐格式（T76/T77）。
- 下一个变体应要求每条子句改写以 `角色` 为主语开头，并在未参与设计的新世界上复验；
  不在渡口/铜矿上继续调。

## Conditions

本地 llama.cpp，temp 0.2，单 seed；30 条；助手盲评，未做人工盲评；模型与产品候选
同一 GGUF，非浏览器 wllama 路径。

## Principle

任务拆分的收益要看合并后的语义，而不是只看单步召回；拆分实验必须同时报告评委
一致率与错归类型，否则会把边界争议当成提升。

## Artifacts

`artifacts/goal/per-clause-split/{README.md, p-ferry.jsonl, p-mine.jsonl,
judge-P.jsonl, judge-P-map.json, judge-P-out-a.jsonl, judge-P-out-b.jsonl}`；
构造脚本 `artifacts/goal/model-eval-newscene/build_structured_prompts.py`。T78。
