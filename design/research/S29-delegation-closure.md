# S29 委派闭环：被委派者真的出发了

**背景.** S28 的委派只是文本请求；`delegated` 在 space11/12/13 触发 0 次。本轮把委派事实作为**目标角色专属事件**送到其下一次行动，并提高被委派移动的优先级。

## 实现

- 模型保存 `delegationEvents: {text, targetId}`（最近 5 条）；`eventsFor(actorId)` 只把点名该角色的事件交给它——即使该角色对玩家是 off-screen（off-screen 原本会清空所有事件）。
- 行动处理器把 `eventsFor` 的结果并入 scene events；space 臂扫描最近事件「让<本角色>去<地点>查看」，生成 `delegated` 移动候选（+6，阶段 approach、benefit 0.5）。
- 单测：`eventsFor` 交付后，角色选择「走向<地点>，查看被委派的情况」；`onActionChosen` 把委派动作回报给模型。

## 复跑（`smoke-space14-extra6-20261129.json`）

- 6/6 COMPLETED、0 failures、无 KernelViolation、0 新增任务；玩家 `lu` 到 `shed`。
- 80 条动作，73 条挂任务（91.3%）；`benefit` 58、`delegated` 1；两次委派：曼施坦因→顾岚（西回廊）、顾岚→林亦舟（医护休息区）。
- 曼施坦因委派顾岚去西回廊后，顾岚的下一条动作是「走向西回廊，查看被委派的情况」（reasons 含 `delegated`），最终位置 `west_arcade`——闭环在真实页面成立。
- 顾岚→林亦舟的委派本轮没有被响应（林亦舟可能没有后续行动或自身任务得分更高）；接受率 1/2，不能算全闭环。

## 判断

- 委派闭环从「一句空话」变成「目标角色会出发」，但只验证了 1 次；被委派者是否会拒绝/先处理更紧急任务没有建模。
- `delegated +6` 是硬优先级，可能让被委派者放下更紧急的任务；需要按委派者身份/紧急度/角色知识调节。
- 下一步：多回合统计委派接受率；未接受时生成「收到但先处理手上事」的回应；收益与结算 outcome 对齐；盲评表。

**Artifacts.** `smoke-space14-extra6-20261129.json`；`game-model.ts`（delegationEvents/eventsFor）、`index.ts`（eventsFor + onActionChosen）、`action-space.ts`/`action-policy.ts`、单测；S28。
