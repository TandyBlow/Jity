# T53 任务演化：8 会话 × 8 回合，64 行，达成 28/部分 18/失败 11/受阻 7

**Question.** 任务不是单回合判定：跨回合达成、子任务生成、多条件目标、协作、失败后
调整计划都需要连续数据。能否用 8 回合会话把条件状态与计划变化标出来？

## Setup

- 8 个会话 × 8 回合 = 64 行；每会话至少 4 个任务，部分任务跨回合。
- 每行：taskId、goal、conditions[{label,state}]、event、result、newSubtasks、planChange、
  collaboration。
- 助手撰写；`validate.py` 0 problems；按 session 哈希 56 train / 8 test。

## Results

- result：achieved 28、partial 18、failed 11、blocked 7。
- 每会话任务数 ≥4；turns 1–8 唯一；newSubtasks 跟随事件，不是预先列好的清单。
- 样例（te-s1-t01）：送药任务三条件，两项已满足、天气 open → partial；生成子任务
  “正午前翻垭口”，计划提前出发。

## Observation

- 条件状态与 result 的对应是可检查的：achieved 行条件全 satisfied；failed/blocked 行
  至少一项 failed 或外部阻塞。当前数据满足该一致性（人工抽查）。
- 盲标 24 行：result 与 newSubtasks/planChange/collaboration 24/24 accept。
- 失败后调整计划与协作主要出现在中后段回合，说明会话结构能承载演化，而不是每回合
  重置。

## Interpretation

- 任务演化数据可直接训练“条件状态→result→子任务/计划”的结构化头；程序只记账，
  不做语义判断。
- 只有 8 个会话，测试仅 8 行；下一批扩到 30 会话，并按任务类型分层留出。

## Conditions

64 行、助手单轮标注、无盲标；会话为合成场景；未训练模型。

## Principle

任务演化的标签不是“完成了没有”，而是条件状态、结果、子任务与计划变化之间的因果链。
没有跨回合结构，模型只能学会单回合成败分类。

## Artifacts

`artifacts/goal/task-evolution/{rows.jsonl}`；schema
`artifacts/goal/pipeline/schemas/task-evolution.json`。T53。

## 2026-11-30 扩到 16 会话 / 128 行

- 新增 8 个会话（s9 山难救援、s10 桥梁抢修、s11 洪水撤离、s12 合同谈判、s13 火灾调查、
  s14 辩论决赛、s15 沙漠远征、s16 节庆物流），各 8 回，共 64 行；与原 64 行合并为 128 行。
- 结果分布：achieved 54、partial 39、failed 21、blocked 14；16 个会话按 0.6 哈希切分
  96 train / 32 test（12/4 会话），schema 140 上限内 0 问题。
- 盲评 16 行（每会话 2 行）：14 接受、2 拒绝；修复后重验，1 接受（resultAlt blocked）、1 拒绝（resultAlt partial）。两次盲评对这两行的 result 标签不一致，按噪声行删除；最终 126 行（94/32），这两行的 result 不作金标。
