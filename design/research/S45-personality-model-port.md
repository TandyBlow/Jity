# S45 人格变化模型端口

**背景.** S42 把 `personality-ledger.ts`/`programPersonality` 列为违规：人格变化应由模型判断，程序只校验与提交。S36 的 3 点强化/6 点衰减保留为对照。

## 端口

- `SettlementOptions.personalityModel?: (input: {personality, activeTraits: string[], facts: string[]}) => {changes: Array<{op:'add'|'remove', text?, recordId?, reason?}>} | null`。
- micro-only 人格阶段：每个有事实的角色调用一次；`changes: []` 是合法的「不变化」；null/异常/形状错误 → 记录 `[world-local personality] model fallback` 并整阶段走 S36 程序规则（对照）。
- 校验：add 文本 2–24 字、不得与有效特质重复；remove 的 recordId 必须是该角色当前有效的记录；每人每次最多 4 条；非法条目单条拒绝，阶段继续。
- 与理智配对：人格变化仍由 sanity 阶段补当前理智；模型路径不推进 S36 的计数账本。
- 单测：模型 add 生效；模型 null 回退到程序（单点不产生变化）；remove 未知记录被拒绝。

## 数据需求

- 300+ 条带事实序列、当前人格、活跃特质的「是否变化/方向/模板文字」独立标签；
- 覆盖持续强化、反向证据、恢复/衰减、知识 vs 临时情绪区分；
- 独立测试集另建；S36 规则只作基线。

**Artifacts.** `semantics/settlement/{types.ts,updates.ts}`、`settlement.test.ts`、本文件。
