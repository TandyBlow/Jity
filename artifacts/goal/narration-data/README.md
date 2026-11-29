# 叙事训练数据 v1（工作流生成 + 事实核验）

**来源.** `narration-variant-scaleup` 工作流：每回合生成 3 种风格（克制/感官/对话-反应），
再由独立核验 Agent 按事实、归属、元数据、输入复述四项裁决。事实集来自
`focus-annotation.json`。四份工作流日志（batch1 `wf_96210ac4-290`、s11 补跑
`wf_c5995d8c-a3e`、batch2 `wf_5e90d946-9ad`、batch3 `wf_f077aae9-9a6`）由
`collect_variants.py` 合并。

**当前数量（2026-11-29）.** 32 回合 × 3 变体 = 96 条候选：86 接受、10 拒绝。
训练对 `scale-pairs.jsonl` = 32 gold + 86 variant = 118 行。合并语料 `scale-pairs-all.jsonl`
= 118 标注 + 69 教师（`narration-teacher/scale-pairs-harbor.jsonl`）+ 运行时 = 194 行 / 104 点。

**拒绝记录（10 条）.** 事实新增或遗漏为主：w2-p01 感官（风扑脸、灯晃）、w2-p05 感官
（刮响、水声密）、w2-p06 感官（只有水声、漏网眼撕开）、s06/s09/s11 等复述或新增。

**文件.**
- `accepted.jsonl`：接受样本（id/turn/action/known/new/literary_allowed/prose/style/source/verification）。
- `rejected.jsonl`：拒绝样本，保留作负例。
- `scale-pairs.jsonl`：118 行训练对；`build_scale_pairs.py` 生成。
- `raw-pairs.jsonl`：从 101 份运行证据里抽出的 75 条唯一（playerInput, 结算结果）对，
  POV 过滤后按 `nearby` 裁剪；`extract_raw_pairs.py` 生成，供扩数据用。
- `scripts/session-n{1,2}-10.json`：两条新 10 回合输入脚本；n1 已跑完 10/10。
- `points.jsonl`：运行时格式样本（`facts` 为页面真实投影）；`extract_points.py` 抽取。
- `eval-candidates.jsonl`：六维盲评输入（当前为三架构对照的 pipeline vs single）。
- `accepted-runtime.jsonl` / `rejected-runtime.jsonl`：运行时样本；经 `apply_qa.py` 严格复核（33 接受）。
- `focus-rows-runtime.jsonl`：选择任务对（facts → new），19 点。
- `scripts/session-n{4,5,6,7}-08.json`：四个开发会话，扩充运行时语料（进行中）。
- `hpc-scale-118-*.json`、`hpc-pointer-{98,118}-*.json`：118 对扫描与指针复制（N84）。
- `hpc-holdE-*.json`、`hpc-ptrholdE-*.json`、`hpc-wl-*.json`、`hpc-lc-*.json`：
  会话留出 + 多参考、白名单、长度控制（N85）。

**核验.** 接受样本的 `verification.verdict=accept`；拒绝样本保留理由。

**注意.** 本数据是开发期候选，不替代人工签字；规模化前继续按同一格式扩世界与回合。
