# T100 管线在真实运行时事实上只有 23% 联合：作者世界收益不外推

**Question.** T72–T80 的叙事管线在作者构造的新世界达到 44–67% 联合。放到 T61 的
真实运行时事实上，是否保持？

## Setup

- 数据：T61 的 40 条真实回合 facts；35 条有标准结算段（5 条模板不同，跳过）。
  结算元数据（`；涉及=`/`；去向=`/`；环境=`）在改写前裁掉。
- 管线：I45 式单句改写（整段一个 prompt）+ 状态句补齐；1.7B v3，chat 端点。
- 评价：35 条盲评，两名评委，**34/35 一致**。

## Results

| 指标 | 值 |
| --- | --- |
| 长度 85–100 | 31/35 |
| 接受（A/B） | 9 / 10 |
| 联合 | **8/35（23%）** |
| 拒绝类型（A） | result 19、fact 13、permission 3 |

- 真实运行时接受约 26%，对比 T66 I45 54%、盐场单记录 67%；作者世界的收益没有
  迁移到运行时。
- 长度仍稳（31/35）；失败集中在 fact/result，主要是丢结算子句：40 条中有 17 条的
  结算段含 2–4 个 `；` 子句，整段单 prompt 会丢。
- 5 条使用了不同的结算模板，管线完全不覆盖——运行时还有格式缺口。

## Observation

- 运行时 facts 与作者 src 的结构不同：多子句、带结算元数据、模板不统一；单句
  改写假定“一条结果”，在运行时约一半的行上不成立。
- 这与 T72 在 T66 上的教训同向：多子句需要拆分，不是靠加提示词。

## Interpretation

- 运行时需要单独的管线路径：先按 `；` 拆子句、裁元数据，再逐句改写、拼装（T101）。
- 管线结论必须按分布报告：作者世界（T66/盐场）与运行时（T100）差 30+ 点；不能拿
  盐场 13/15 当运行时证据。
- 5 条模板外回合需要单独解析或回退。

## Follow-up (T101)

按 `；` 拆成 48 个子句 prompt 后：接受 11/35、联合 10/35、permission 0、
result 18、fact 11，两评委 35/35 一致。拆分有小幅真实增益，但运行时仍是约 31%
接受，未回到作者世界水平；瓶颈在模型/数据，不在 prompt。

## Conditions

本地 llama.cpp，temp 0.2，单 seed；35 条真实运行时回合；助手盲评；未做人工盲评。

## Principle

管线泛化要按数据分布验证；作者构造世界的成绩不能替代真实运行时分布。

## Artifacts

`artifacts/goal/pipeline-runtime/{README.md, rows.jsonl, build_runtime_prompts.py,
prompts.jsonl, outputs.jsonl, assembled.jsonl, judge-RT.jsonl, judge-RT-map.json,
judge-RT-out-a.jsonl, judge-RT-out-b.jsonl}`。T100。
