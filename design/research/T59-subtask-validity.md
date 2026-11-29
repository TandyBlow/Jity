# T59 子任务有效性：120 行，盲标 32/32 一致

**Question.** 旧子任务数据多为程序结构验证（父任务/归属/复述规则），按 2026-11-29
约束不能作开放语义金标。能否用助手独立标注构造“该不该加入这个子任务”的数据？

## Setup

- 30 个场景 × 4 种提议 = 120：valid、restatement、wrong_owner、parent_conflict 各 30。
- 同一场景共用 parentGoal/state/event；提议不同；按 scene 分组 96 train / 24 test。
- valid：具体、执行者在场且有能力、推进父任务；update yes。
- restatement：复述父目标或已完成动作；no。
- wrong_owner：执行者缺席/无能力/不是其职责；no。
- parent_conflict：与父目标/约束冲突或替换目标；no。
- 助手撰写；`validate.py` 0 problems；update yes 30 / no 90。

## Results

- 盲标 32 行（每类 8）：label 32/32、update 32/32 完全一致。
- 边界：sv-023（退休裁缝在家）、sv-028（校长开会无信号）同时接近 wrong_owner 与
  parent_conflict；盲标按“执行者缺席”记 wrong_owner，与作者一致。规则若优先父任务冲突
  会改判，说明标签体系需要明确优先级。

## Observation

- 四类错误都是“看起来像子任务”的失败：复述父目标、派给不在场的人、与父目标相反。
  这些不是词面错误，必须理解父任务、在场与职责。
- 盲标 100% 说明标签可复核；但样本是单轮助手构造，仍需跨场景/跨世界测试。

## Interpretation

- 子任务数据应与父任务、执行者、当前状态一起给，不能只给一句“子任务文本”；否则模型
  只能学句式。
- 旧 `subtask-contract` 的结构验证可保留为回归夹具，但开放语义判断用本集或后续独立集。

## Conditions

120 行、30 场景、助手单轮 + 32 行盲标；未训练模型；未做跨世界。

## Principle

子任务的有效性不是“像不像一个动作”，而是“是否推进父任务、由对的人、在当前状态下
可做”。标签必须把这四件事一起标，评价才能分开失败类型。

## Artifacts

`artifacts/goal/subtask-validity/{rows.jsonl,README.md}`；schema
`artifacts/goal/pipeline/schemas/subtask-validity.json`。T59。
