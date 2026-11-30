# S46 环境/外貌变化模型端口

**背景.** S42 把 `fact-environments.ts` 的 `EFFECTS` 动词→状态映射列为违规：环境/外貌变化是理解与生成，应由模型判断；程序只校验与提交。`EFFECTS` 保留为对照。

## 端口

- `SettlementOptions.environmentModel?: (input: {facts: string[]; entities: Array<{id, kind, name, appearance}>}) => {changes: Array<{entityId, text, reason?}>} | null`。
- micro-only 外貌阶段：模型先答；`changes: []` 合法；null/异常/形状错误 → 记录 `[world-local appearance] model fallback to program` 并走环境补丁对照。
- 校验：entityId 必须在本次扫描集合内；文本 1–60 字；不得与有效外貌记录重复；每人每次最多 6 条；未知实体单条拒绝。
- 位置仍由位置阶段/`pointEntityDeltas` 负责，本端口只改环境/外貌文本。
- 单测：模型给角色加「手上沾了灰」生效；未知实体被拒绝。

## 数据需求

- 300+ 条（行动意图、对象属性、前外貌/环境、结算结果）→ 后外貌/环境增量；覆盖失败、部分成功、无变化反例；
- 独立标注，不得用 `EFFECTS` 规则输出当金标；跨世界与未见对象类别另建测试。

**Artifacts.** `semantics/settlement/{types.ts,updates.ts}`、`settlement.test.ts`、本文件。
