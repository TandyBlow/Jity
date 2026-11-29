# 叙事训练数据 v1（工作流生成 + 事实核验）

**来源.** `narration-variant-scaleup` 工作流：16 个回合，每回合生成 3 种风格（克制/感官/
对话-反应），再由独立核验 Agent 按事实、归属、元数据、输入复述四项裁决。事实集来自
`focus-annotation.json`。

**当前数量（2026-11-29）.** 72 条候选：66 接受、6 拒绝；24 个回合（两批 + s11 补跑）。
格式见 `design/research/data-request-narration-v1.md`。

**拒绝记录.**
- `s06-legal-failure-sensory`：开头复述玩家递交动作；量词“一只电台”与悬空位置。
- `s09-confront-sensory`：新增石板响声与次数“一声”，事实中没有。

**文件.**
- `accepted.jsonl`：接受样本（id/turn/action/known/new/literary_allowed/prose/style/source/verification）。
- `rejected.jsonl`：拒绝样本，保留作负例。
- `scale-pairs.jsonl`：训练对（32 gold + 66 variant = 98 行），`build_scale_pairs.py` 生成。
- `hpc-scale-{0.1M,1M,5M,10M,30M}.json`：规模扫描结果（75 对版本）。
- `hpc-scale-98-*.json`：98 对 + 早停/重复惩罚的扫描（运行中）。

**核验.** 接受样本的 `verification.verdict=accept`；拒绝样本保留理由。工作流原始日志在
session 的 `subagents/workflows/wf_96210ac4-290/journal.jsonl`，收集器
`collect_variants.py` 可重放。

**注意.** 本数据是开发期候选，不替代人工签字；规模化前继续按同一格式扩世界与回合。
