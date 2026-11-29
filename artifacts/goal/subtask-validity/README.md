# 子任务有效性（T59 batch 1）

120 行，30 个场景 × 4 种提议：有效、复述、归属错误、父任务冲突各 30。同一场景共用
parentGoal/state/event，提议不同；按场景分组 96 train / 24 test。助手撰写；程序只校验
结构与切分。

## 格式

`{"id","scene","parentGoal","state","event","proposal":{subtask,owner},"judgment":{label,update,reason},"slice"}`

- valid：具体、执行者在场且有能力、推进父任务；update yes。
- restatement：复述父目标或已完成动作，没有新步骤；no。
- wrong_owner：执行者缺席/无能力/不是其职责；no。
- parent_conflict：与父目标或约束冲突，或替换成另一个目标；no。

## 计数与核验

- 四类各 30；update yes 30 / no 90；0 结构问题。
- 盲标 32 行（每类 8）：label 32/32、update 32/32 完全一致。边界 sv-023/sv-028
  同时接近 wrong_owner 与 parent_conflict，需在 rubric 明确优先级。

## 用途

训练“该子任务是否值得加入/由谁做”的判断头；程序只记账与检查父任务/归属引用，
不做语义判断。旧 `subtask-contract` 的程序结构验证只作对照，不作开放语义金标。
