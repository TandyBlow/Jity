# S15 W1 基线：NPC 动作候选空间实测

**Question.** 二十回合里 NPC 动作高度重复，是模型选择问题还是候选集本身就没有内容？先量出当前生成器的候选上限。

**方法.** `micro/behavior-candidates.probe.test.ts` 读最终二十输入证据（`smoke-micro-only-final-turns20-20261129.json`），对每回合每个角色的状态建 scene，调用真实的 `behaviorCandidates(scene, state)`，按角色去重候选文本；同时统计证据里实际发出的 action 文本。

**结果（20 回合，去重文本数）**

| 角色 | 候选上限 | 实际发出 |
|---|---|---|
| caesar | 2 | 1 |
| chu | 7 | 1 |
| doctor | 4 | 1 |
| fingel | 7 | 2 |
| lin | 6 | 2 |
| manstein | 6 | 1 |
| nono | 9 | 1 |
| qin | 3 | 2 |
| shen | 5 | 1 |
| su | 8 | 1 |
| tang | 6 | 1 |
| tomiyama | 7 | 1 |
| zhou | 5 | 1 |
| lu（玩家） | 10 | 20 |

**结论**

1. 候选上限本身只有 2–9 条/角色/20 回合。生成器从「待办任务」拼固定句子（走向X、查看X、向Y求助…），状态不变就重复同一批候选；`behaviorCandidates` 还只取前 3 个 pending 任务并截断 10 条。
2. 行为头只输出 7 个类别（move/assist/guard/communicate/observe/use/other），三判官在候选里选；候选少、类别粗，实际只落到 1–2 条。
3. 因此重复不是「模型偏好」而是**表示层缺少组合**：没有 verb × object × target × purpose 的结构化动作空间，也没有「与最近动作不同」的多样性项。

**W1 实验设计（下一步）**

- 动作结构：`{verb, object?, target?, purpose?, location?}`；verb 用有限集（观察/询问/移动/守护/协助/使用/等待/隐蔽），object/target 来自 scene 的合法实体，purpose 关联一条 pending 任务。
- 候选枚举：verb × 合法实体组合，程序检查场景/状态/持有关系与任务相关性；每条候选保留来源（任务、实体）。
- 排序：规则分（任务相关、人格一致、场景合理）+ 微型头类别概率 + 最近动作多样性惩罚；取 top-k。
- 文本实现：先模板实现结构（可控），再比较受限生成。
- 基线：本文件的候选上限与最终二十回合实际动作；0.6B 混合臂 46 条去重文本（其中 23 条来自 0.6B）。
- 指标：每角色去重动作数、非法率、同状态重复率、人工价值评分（1–5）。
- 数据：E54 导出的 0.6B NPC 动作与真实回合状态差分作正/负例；按场景/回合分组，冻结夹具不进训练。

**Artifacts.** `behavior-candidates.probe.test.ts`；本文件；S14 W1。
