# S44 理智变化模型端口与教师数据探针

**背景.** S42 把 `programSanity` 列为违规组件：理智变化应由模型判断，程序只做合法性与提交。S35/S37 的程序规则保留为对照。数据侧已有 T22 教师种子（33 行）、T21 真实重算（257 行）、T30 契约（66/198）。

## 教师种子探针（33 行，LOO）

种子只有 currentSanity、personality、tasksAchieved 和 teacherValue，没有结算事实原文。用 char n-gram + 当前理智做留一法：

| 指标 | 值 |
| --- | --- |
| delta 均值 / 范围 | 6.48 / −6…32 |
| 预测 0（程序 S35 基线）MAE | 6.85 |
| 模型 MAE | 5.92 |
| 符号准确率：程序（全判非正） | 0.424 |
| 符号准确率：模型 | 0.667 |
| 预测与 delta 相关 | 0.535 |

33 行、缺事实原文，只能说明「人格+任务对教师变化有一点信号、程序零基线更差」，不能当模型可用；必须补带事实的独立样本。

## 模型端口

- `SettlementOptions.sanityModel?: (input: {currentSanity, personality, facts: string[]}) => {delta, reason?} | null`。
- micro-only 理智阶段：有端口时先对每个有事实的角色调用；delta 必须是 −25…25 的整数，0 是合法答案；null/异常/越界 → 记录 `[world-local sanity] model fallback` 并走程序严重度规则（对照）。
- 证据 `detail.source` 为 `model_with_program_fallback`，并记录 modelOwners/modelReasons。
- 空闲时间扫描的 +1 恢复仍是游戏规则（时间机制），不进模型端口。
- 单测：模型 −3 生效；越界 99 回退到危险失败 −1。

## 数据需求

- 300–500 条带结算事实、角色人格、当前理智、任务状态与独立人工/教师 delta 标签；
- 覆盖压力、恢复、累积、关系/任务重要性、低理智修正；
- 独立测试集另建；训练/评测分开，程序规则只作基线。

**Artifacts.** `semantics/settlement/{types.ts,updates.ts}`、`settlement.test.ts`、`artifacts/goal/sanity-model/{train_teacher.py,report.json}`。
