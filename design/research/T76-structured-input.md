# T76 结构化结算输入：渡口联合 3/15→6/15，主角发言消失；T66 持平

**Question.** T75 的 permission 失败 5/15 都是「许渡说，他…」。把改写输入的
「角色：结果」内联格式换成 JSON 记录（角色/结果/状态），能否消掉这个模式而不伤事实？

## Setup

- 输入改造：`build_structured_prompts.py` 从 src 解析结算子句，输出
  `{"角色": ..., "结果": ..., "状态": ...}`，每条子句一行；指令前缀与原 I45
  prompt 逐字相同。
- 覆盖：渡口 15/15；T66 45 行中 39 行可解析（6 行有未加角色标签的尾句，排除）。
- 生成：1.7B v3，chat 端点，temp 0.2，max 200；`assemble_lines.py` 拼装。
- 评价：54 条混合盲评（T66 39 + 渡口 15），两名独立评委，**判决 54/54 一致**。

## Results

| 数据集 | 臂 | 接受 | 长度 | 联合 | 拒绝类型 |
| --- | --- | --- | --- | --- | --- |
| 渡口 15 | 内联（基线） | 6 | 9 | 3 | permission 5、result 4、fact 2 |
| 渡口 15 | JSON 记录 | **8** | 10 | **6** | result 6、fact 6、permission 2 |
| T66 39 | 内联（重判） | 21 | 28 | 15 | — |
| T66 39 | JSON 记录 | 21 | 29 | 16 | result 12、fact 12、permission 5 |

- 渡口：输出里「许渡说」0/15，permission 5→2；接受 6→8，联合 3→6。
- T66 子集：接受持平 21/39，联合 +1；没有回退。
- 渡口剩余拒绝转为 result/fact：第二 NPC 子句丢失（hd2-001/005/010/011/013）、
  细节失真（hd2-008 圈数不符）；只剩 2 条 permission（hd2-001 加内心、
  hd2-012 主角开口）。

## Observation

- 同一模型、同一指令，只换输入表示就消掉了冒号触发的说话归属；这不是加词表或
  正则，属于表示层修复。
- 多角色结果仍是弱点：JSON 记录里明明有第二条 NPC 子句，模型仍会整句丢掉。
  下一步不是再换格式，而是把“每角色一条记录分别改写再合并”当作任务拆分实验。
- T66 上无增益，说明格式收益只在冒号被误读的场景出现；不能把它当普遍提升。

## Interpretation

- 结构化输入在渡口把联合翻倍（3/15→6/15），但渡口是发现问题的地方，属 dev 结果；
  结论需在第三个未见世界确认（T77）。
- 报告时应按世界与输入格式分列；单一总接受率会掩盖 permission 与 result 的此消彼长。

## Follow-up (T77)

第三个世界铜矿（作者对两种格式都不知情）同源双臂：内联 2/15 接受、2/15 联合、
permission 4；结构化 5/15 接受、4/15 联合、permission 0。格式收益复现，合并渡口
为 13/30 vs 8/30。剩余失败是子句丢失/失真。

## Conditions

本地 llama.cpp，temp 0.2，单 seed；54 条（T66 39 + 渡口 15）；助手盲评，未做人工
盲评；模型与产品候选同一 GGUF，非浏览器 wllama 路径。

## Principle

输入表示（冒号、字段、分隔符）能改变模型的错误类型；先定位表示层问题，再考虑训练。
开发集上的格式收益必须用未见世界复验，且要按失败类型拆开报。

## Artifacts

`artifacts/goal/structured-input/{README.md, s-t66.jsonl, s-ferry.jsonl,
judge-S.jsonl, judge-S-map.json, judge-S-out-a.jsonl, judge-S-out-b.jsonl}`；
构造脚本 `artifacts/goal/model-eval-newscene/build_structured_prompts.py`。T76。
