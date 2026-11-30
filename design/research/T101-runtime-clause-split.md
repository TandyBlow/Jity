# T101 运行时按子句拆分：接受 9–10→11/35，联合 8→10，仍未回到作者世界水平

**Question.** T100 在真实运行时只有 23% 联合，主要丢结算子句。把结算段按 `；` 拆成
每子句一个 prompt，能否补回？

## Setup

- 数据：T100 的 35 条真实运行时回合；裁掉 `；涉及=/去向=/环境=` 元数据后，按 `；`
  拆成 48 个子句 prompt（部分行 2–4 子句）。
- 管线：每子句单句改写 + 状态句补齐；1.7B v3，chat 端点。
- 评价：35 条盲评，两名评委，**35/35 一致**。

## Results

| 臂 | 接受（A/B） | 长度 | 联合 | 拒绝类型（A） |
| --- | --- | --- | --- | --- |
| T100 整段单 prompt | 9 / 10 | 31/35 | 8/35 | result 19、fact 13、permission 3 |
| T101 按子句拆分 | **11 / 11** | 31/35 | **10/35** | result 18、fact 11、permission 0 |

- 拆分带来小幅真实增益：接受 9–10→11、联合 8→10、permission 3→0、result 19→18。
- 但运行时接受仍约 31%，远低于作者世界（T66 54%、盐场 67%）。剩余拒绝是子句内的
  result/fact，不是权限或格式。

## Judge variance（同一批输出，换评委重判）

- 原两名评委：11、11；另外两名分片评委：5/18 + 3/17 = **8**。
- 因此拆分的接受区间是 **8–11/35**，与 T100 的 9–10 重叠；“+1–2 增益”在评委噪声
  内，不能算稳健提升。
- 稳健的只有：permission 3→0、长度 31/35 保持；result/fact 仍是主要失败。

## Observation

- 子句拆分能消掉权限问题并补回少量结果，但救不回整体；运行时的结算内容与作者
  世界不同，1.7B 的改写能力在运行时分布上就是更弱。
- 提示级手段到这里已经用尽：整段、按子句、锚定（作者世界）都试过；运行时要继续
  提升，需要更强模型或训练，而不是继续改 prompt。

## Interpretation

- 运行时管线建议：拆子句 + 状态补齐（T101），但预期接受率约 31%，不能按作者世界
  的数字宣传。
- 任何产品采用都应带运行时评价（T100/T101），而不是只看 T66/盐场。
- 下一步：在运行时数据上做 LoRA/更强模型（HPC 恢复后），或引入训练过的事实改写
  编辑模型。

## Conditions

本地 llama.cpp，temp 0.2，单 seed；35 条真实回合（5 条模板外未覆盖）；助手盲评。

## Principle

任务分解在真实分布上只有边际收益时，瓶颈是模型/数据，不是 prompt；报告必须同时
给出拆分前后与作者世界对照。

## Artifacts

`artifacts/goal/pipeline-runtime/{README.md, build_split_prompts.py,
prompts-split.jsonl, outputs-split.jsonl, assembled-split.jsonl, judge-RS.jsonl,
judge-RS-map.json, judge-RS-out-a.jsonl, judge-RS-out-b.jsonl}`。T101。
