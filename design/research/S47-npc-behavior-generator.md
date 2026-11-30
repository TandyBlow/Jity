# S47 NPC 行为生成模型端口

**背景.** S42 把 `action-space.ts` 的模板候选与 `action-policy.ts` 的程序排序列为违规：NPC 做什么是行为选择，应由模型生成/排序。模板与规则保留为对照。

## 端口

- `ActionHandlerOptions.behaviorGenerator?: (input: {actorId, actorName, personality, sanity, tasks, visible, items, held, recentEvents, history}) => BehaviorProposal[] | null`，按模型给出的顺序。
- `BehaviorProposal = {text, verb?, category?, targetId?, objectId?, locationId?, taskId?, planStage?}`。
- 校验：文本非空且通过 `checkActionText`；targetId 必须在场或登记缺席；objectId 必须是物品（场景/持有/世界）；locationId 必须已注册；未知 id 的提案丢弃；最多 6 条。
- 选择：第一条合法提案被执行；没有合法提案时记录 `[world-local behavior-model] fallback to templates` 并走模板对照。存在生成器时程序打分器不再决定顺序（仅作回退）。
- 单测：模型两条提案选第一条；首条对象未知被丢弃、选第二条。

## 数据需求

- 500+ 条（场景/任务/知识/历史/人格 → 有序行动 + 理由），含多步计划、失败后改法、协作/委派/信息交换；
- 独立标注，不得用模板或价值模型的输出当金标；
- 另建未见场景与世界测试；评价看任务推进、重复率、目的性，不看动作多样性。

**Artifacts.** `semantics/actions/{types.ts,index.ts}`、`actions.test.ts`、本文件。
