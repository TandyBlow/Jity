# T79 主语锚定的按角色改写：多角色行接受 2/10→5/10，结果缺失 8→2

**Question.** T78 的按角色拆分丢主语，合并后 NPC 动作读成主角的。要求每条子句以
`角色` 为主语、不用代词，能否在多角色行上补上 NPC 结果？

## Setup

- 变体：`build_structured_prompts.py --per-clause --anchor-subject`，每条记录一个
  prompt，追加“改写后的句子必须以「X」为主语，不得用代词代替”。
- 数据：渡口 5 条 + 铜矿 5 条多角色行（两世界都参与过设计，属 dev）。
- 对照：S = 单记录 JSON（T76/T77 同源输出）；PA = 锚定拆分。
- 评价：20 条混合盲评（S/PA 各 10），两名独立评委，**18/20 一致**。rubric 明确：
  只判带结果标签的结算子句，状态块句子不作要求。未澄清前的首轮出现 1 vs 5 分歧，
  四条分歧全是“NPC 现状缺失”，即状态块是否计入；澄清后的对比才用于结论。

## Results（10 条多角色行）

| 臂 | 接受（A/B） | 长度 85–100 | 联合 | 拒绝类型（A） |
| --- | --- | --- | --- | --- |
| S 单记录 | 2 / 2 | 6 | 2 | result 8、fact 4、permission 1 |
| PA 锚定拆分 | **5 / 5** | 6 | 2 | fact 5、result 2 |

- 锚定把多角色行的接受从 2 提到 5；result 拒绝 8→2，fact 拒绝 4→5。
- 联合仍为 2/10：两臂都只有 6/10 落在 85–100，收益是语义覆盖，不是长度。
- PA 剩余拒绝是事实错误：NPC 子句的地点写错（铜矿 hd3-009 把白露放进矿井而不是
  医务室）、虚构细节、性别/代词错。

## Observation

- 主语锚定确实补上了第二 NPC 子句，且是在同一评委、同一 rubric 下的对照，不是
  评委噪声：S 2/2、PA 5/5，一致率 18/20。
- 问题从“子句整句丢失”转为“子句内容有事实错误”；下一步应针对 NPC 子句的地点/
  细节保真，而不是继续调主语。
- 澄清 rubric 后，首轮 1 vs 5 的分歧消失，说明多角色实验必须先把状态块是否计入
  写死，否则评委差异会盖过臂间差异。

## Interpretation

- 多角色行建议用“锚定拆分 + 合并”而不是单记录；单角色行继续用单记录。
- 渡口/铜矿都已参与设计，5/10 是 dev 结果；第四世界（T80，10 条多角色）确认后再
  决定是否进入推荐管线。
- 联合被长度限制，后续可把拆分合并后的长度补齐单独评估。

## Conditions

本地 llama.cpp，temp 0.2，单 seed；20 条混合盲评；助手评委，未做人工盲评；模型与
产品候选同一 GGUF，非浏览器 wllama 路径。

## Principle

拆分实验的收益要在同一 rubric、同一评委下与单记录对照；状态块与结果子句的边界
必须先定义，否则“缺失”类拒绝不可比。

## Artifacts

`artifacts/goal/anchored-per-clause/{README.md, pa-ferry.jsonl, pa-mine.jsonl,
judge-M.jsonl, judge-M-map.json, judge-M-out-a.jsonl, judge-M-out-b.jsonl}`；
构造脚本 `artifacts/goal/model-eval-newscene/build_structured_prompts.py`。T79。
