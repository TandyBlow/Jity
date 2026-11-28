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
