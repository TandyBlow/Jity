# S08 程序裁决臂：完全去掉任务阶段的行为克隆模型（设计）

**Question.** 在 S06 台账下，任务达成是否还需要 10M 行为克隆模型？如果完全由程序条件覆盖裁决，冻结八场景的任务集合会差多少？

**动机**

- 用户复核指出：累计事实最终仍交给学习旧系统判断的 10M 模型，不能算语义修复。
- 台账已经保证「每条条件都有 completed 事实」；模型的剩余作用只是判断这些证据是否真的满足目标。对可程序化的目标（物品/动作/确认/位置/决策），程序条件本身就是判据。

**实验臂**

- `?taskJudge=program`（配合 `semanticArm=micro-only`）：
  - 台账全部条件覆盖 → 直接达成，不调用模型；
  - 条件集只有 `target` 且目标含 `而不是/不把/不让/若` 等条件/否定结构 → 拒绝（证据不足），不用模型补；
  - 其它情况（无分解条件）→ 不达成；
  - 证据里记录 `covered` 映射与 `decision:'program_conditions'`。
- 对照：现有 `taskStage=goal` 严格臂（台账 + 模型）。

**测量**

- 冻结八场景：任务集合、状态、失败、耗时；与严格臂、混合臂对比；
- 逐条列出「程序拒绝但模型接受」「程序接受但模型拒绝」的任务；
- 如果任务集合一致，任务阶段可去掉 10M 模型；如果不一致，逐条人工读评决定谁对。

**风险**

- 程序条件仍来自 `decomposeTask`，对目的从句/否定约束覆盖不足；缺条件是保守不达成，可能漏掉合法任务。
- 不能为了消模型而放宽覆盖门（例如允许 target-only 直接达成）。

**Artifacts.** 计划：goal-verifier 选项、页面臂、冻结八场景证据。S08。

## 实现（2026-11-29）

- `GoalVerifierOptions.programJudge`：台账全部条件覆盖后直接达成（score 1），不调用模型；单条件 target + 目标含 `而不是/不把/不让/若` 时记 `program_guard` 并拒绝；`scored` 记录 `program_conditions`。
- 页面臂：`?taskJudge=program`（可与 `semanticArm=micro-only` 组合）。
- 单测：完全覆盖的目标不触达 scorer；target-only 条件目标被 guard 拒绝（`goal-verifier.test.ts` 12 项通过）。
- 冻结八场景结果（`smoke-micro-only-programjudge-frozen8-20261129.json`）：**8/8 COMPLETED、0 failures**，等待 18.8–39.1 s；模型请求只有 1.7B，**goal-verifier ONNX 请求 0**；最终任务集合与严格模型臂完全一致（73 条，0 差异），`lu_kit` pending、`lu_route` 以 `program_conditions` 达成。
- 决策：micro-only 默认使用程序裁决（页面在 `semanticArm=micro-only` 时自动启用 `programJudge`）；10M 行为克隆模型在 micro-only 中不再加载，只保留为 `taskStage=goal` 对照臂。
- 记录修正（2026-11-29）：`__worldArm.taskJudge` 之前只看 URL 参数，micro-only 实际用程序裁决却写成 `model`；已改为 `taskJudgeProgram || microOnly ? 'program' : 'model'`。此前证据的行为（无 goal ONNX 请求、source=program）不受影响，只是 arm 标签错误。

## 最终复跑（2026-11-29，S10/S11 修复后）

证据 `smoke-micro-only-final-turns20-20261129.json`：

- 20/20 COMPLETED、0 failures；`semanticBlock={engine:'absent', requests:[]}`；gguf 请求只有 1.7B（初始+刷新各一次）；
- 微型资产 8 个：task-heads、task-match、task-condition、movement、judge-heads、behavior-head、continuation-heads、pair-scorer；
- 刷新恢复 20→20、`pageSaysRestored=true`（42.2 s）；ready 49.6 s（冷启动含 1.7B）；
- 任务终态 4 条（世界文件初始已 achieved），0 新增；
- **位置与混合臂全 20 回合 0 差异**：g8-t2/t3 `lu=shed`，g8-t4 回 `west_arcade`——S10 的程序移动在真实页面生效；
- targets 非空 45 次（S11 规则保留前为 25），fallback 空目标 6 次（前为 27）。

## 二十输入结果（2026-11-29）

证据 `smoke-micro-only-pj-turns20-20261129.json`（`?semanticArm=micro-only`，程序裁决默认）：

- 20/20 COMPLETED、0 failures；等待 17.9–33.2 s，全部 <60 s；刷新恢复 20→20（`pageSaysRestored=true`，恢复 36.7 s）；
- 模型请求只有 `qwen3-1.7b-narr-lora-Q4_K_M.gguf`；0.6B 0 次，goal-verifier ONNX 0 次；
- 任务终态与 micro-only 模型臂（`smoke-micro-only-turns20-20261129.json`）完全一致：4 条 achieved、0 差异；4 条都来自世界文件初始状态，不是本局语义达成；
- 与混合臂 `09-turns20-pi.json` 的差异只有 3 条 NPC 任务。

**事实级复核（3 条差异）**

混合臂的达成理由都不成立：

- `nono/task_nono_squad`：理由「路明非观察器材棚门口进出的人」，与「让红方旗台行动有可执行掩护，而不把路明非当诱饵」无关；
- `fingel/task_fingel_help`：理由同上；玩家全程没有向芬格尔求助，条件未触发；
- `fingel/task_fingel_camera`：理由把子任务提案文本连同「（达到目的）」标记当成证据（「在芬格尔的相机上更换备用电池，拍摄有辨识度的争旗场面（达到目的）」），该回合玩家只是在走向器材棚，没有换电池或拍照。

即混合臂的行为克隆模型在拿无关事实/提案文本当过证据（S01 已标为 control）。程序裁决拒绝这三条是正确的；这三条不再进入「疑似被跳过的合法达成」队列。

**位置差异（同一输入序列）**

- 终态位置两臂相同；第 18–19 回合混合臂把 `lu` 移到 `shed`，micro-only 保持 `west_arcade`，第 20 回合两臂都回 `west_arcade`；
- 原因：micro-only 的 position 阶段 `micro_only_no_change`，而程序动作解析对「贴着服务墙往器材棚走」给出 `destination:null`、`category:observe`（「往…走」不在 `CATEGORY_RULES.move`），`destinationHint` 也不认这个句式，`programMoveAllowed` 无法确认；
- 结论：这是一条被保守跳过的合法移动。程序补「往/朝/向 + 地点名 + 走」的目的地解析即可在不加载模型的情况下更新位置（S10）。
