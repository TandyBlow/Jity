# S09 micro-only 冻结二十输入

**Question.** micro-only 配置（不加载 0.6B）在冻结二十输入上能否 20/20 完成、刷新恢复、并保持与混合臂相近的状态？

**Method.** `/world-local?semanticArm=micro-only`，无头 Edge、`--header-shim`，冻结 `turns-20.json`；证据 `results/product/evidence/smoke-micro-only-turns20-20261129.json`。

**结果（回合）**

- 20/20 回合完成、0 failures（每回合 `problems=none`）；
- 回合等待 18.7–43.4 s（首段可读 2.6–5.7 s 草稿；accepted 5.8–15.4 s）；
- 模型请求：仅 `qwen3-1.7b-narr-lora-Q4_K_M.gguf`；`Qwen3-0.6B` 请求 **0**；`__worldArm.semanticEngine=absent`；
- 语义调用：action/targets/results/updates/subtasks/continuation 全部 program/micro，**0 次语义模型**；narration 由 1.7B 生成。

**刷新恢复**

`refreshRestore`：20 → 20 条历史，`pageSaysRestored=true`，historyStable=true，任务快照稳定，恢复耗时 46.4 s（含 1.7B 重载）；重载后模型请求仍只有 1.7B。

**状态对照（与 `09-turns20-pi.json`）**

- 最终位置：两臂终态相同；第 18–19 回合混合臂把 `lu` 移到 `shed`、micro-only 保持 `west_arcade`，第 20 回合两臂都回 `west_arcade`。micro-only 跳过了一条合法移动（position `micro_only_no_change`；「往…走」句式未被程序解析，见 S08/S10）。
- 任务定义：双方都是 73 条，无新增/缺失；
- 达成任务：混合臂 7 条、micro-only 4 条（这 4 条在世界文件初始状态已 achieved）；差异 3 条：`nono/task_nono_squad`、`fingel/task_fingel_camera`、`fingel/task_fingel_help`。事实级复核（S08）确认混合臂这三条的达成理由都是无关事实或子任务提案文本，程序裁决拒绝正确。

**Caveats**

- NPC 行动为模板闭集；targets 有弃权空目标；position/appearance/personality/sanity 保守无变化。
- **被跳过变化盘点（与 `09-turns20-pi.json` 逐字段对比）**：状态字段差异只有 `personalityChanges`（2 条：lin「蓝方低年级队员」、lu「<自信且喜欢让计划听起来毫不费力…>」，后者带模板尖括号）和位置（g8-t2/t3 两回合，S10 已修）；appearanceChanges、sanity 全 20 回合完全一致。混合臂这些阶段的模型原始输出多数不可用：position 出现 `containerId:"地点id"` 占位符、把地点 id `landing` 当 `west_arcade` 的 slot；appearance 多为 `op:"keep"`；personality 出现 `<f1>`/`<路明非的个性变化>` 占位符。即 micro-only 的保守无变化没有丢掉明确的合法外貌/理智变化，跳过的是 2 条可疑个性文本。带尖括号的个性文本已被 validator 丢弃（`personality_placeholder_text`，2026-11-29 修复）。
- 任务最终裁决默认已是程序条件（S08），10M 行为克隆模型只作 `taskStage=goal` 对照；严格金标模型未训练。
- 叙事仍用 1.7B（S06 范围）。

## 程序裁决复验（micro-only 默认 `taskJudge=program`）

证据 `smoke-micro-only-pj-turns20-20261129.json`：20/20 COMPLETED、0 failures；等待 17.9–33.2 s（全部 <60 s）；刷新恢复 20→20（`pageSaysRestored=true`，36.7 s）；模型请求只有 1.7B；任务终态与上面的模型臂完全一致（4 条 achieved，0 差异），goal-verifier ONNX 0 次。

S10/S11 修复后已复跑（`smoke-micro-only-final-turns20-20261129.json`）：20/20、0 failures、位置与混合臂全 20 回合 0 差异、targets 非空 45 次、刷新恢复 20→20；`semanticBlock.requests=[]`、0.6B 0 次。详见 S08。

## 离线（2 回合）

证据 `smoke-micro-only-offline-20261129.json`（`--offline`）：**2/2 COMPLETED、0 failures**，等待 21.1/24.4 s；模型请求仍只有 1.7B；语义调用程序/微模型。
