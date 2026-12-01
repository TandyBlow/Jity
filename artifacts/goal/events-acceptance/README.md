# 结构化事件真实验收（2026-12-01）

**运行.** 真实 `/world-local` 页面（production build，3182 端口），同一回合
（`turns-smoke1.json`，s01-act-move），两轮 A/B：

- `real-run-events-20261201.json`：`?narrationCandidate=rules&events=1`
- `real-run-baseline-20261201.json`：`?narrationCandidate=rules`

**结果（已核对原始证据）.**

| 项 | events 轮 | 基线轮 |
| --- | --- | --- |
| head point | `point_round_3_2` | `point_round_3_2` |
| `transport.events` | **13 条**（p1: 1，p2: 12） | `{}` |
| `eventIssues` | `{}` | `{}` |
| lu 位置 / 时间 | `lane/slot_wall` · 15:21 | 相同 |
| 运行耗时 | 首段 ~3.5 s；整回合 waitMs ~39.5 s | 相同 |

事件示例：`ev_group_5_lu`（lu，occurred=yes，goalOutcome=partial，kind=other）。

**臂与限制.** 两轮都是 `narrationCandidate=rules`（程序旁白，未加载 1.7B 模型），
因此 harness 状态为 FAILED，problems=`program_text_not_model / no_streaming_stage_observed /
source_program`——这是规则臂的预期标签，不代表事件缺陷；本对拍验证的是**事件开关与结算
一致性**，不是模型叙事质量。默认仍关闭 `events`；开启门槛＝多回合（≥10）与默认旁白臂的
同口径对拍。
