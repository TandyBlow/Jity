# S28 收益代理与委派闭环（初版）

**背景.** S27 的计划阶段仍是固定权重；用户要的是「行动的实际收益」。本轮把收益改成**任务条件覆盖**的代理，并尝试委派闭环。

## 收益代理

- 每条 pending 任务先用 `decomposeTask` 分解条件（时间/地点/物品/对象/决策/确认/动作）。
- 每个计划阶段按它能覆盖的条件数给 `benefit`（0–2）：
  - confirm = 确认 1 + 地点/物品各 0.5；
  - hold = 动作 1 + 地点 0.5；
  - support = 物品 1 + 动作 0.5；
  - coordinate = 对象 1 + 确认 0.5；
  - approach = 地点 1，否则 0.5；delegate = 地点 0.5。
- 打分器加 `benefit`（直接加），并保留阶段权重、紧迫、人格、危险、连续性。
- 危险场景下任务目标含「救助/伤员/受伤/救护/接诊」→ `critical_task +1.5`。

## 委派闭环（初版）

- 角色最近事件里出现「让<本角色>去<地点>查看/侦察/确认」时，生成一条 `delegated` 移动候选（+3）；文本「走向<地点>，查看被委派的情况」。
- 目的：被委派者下一回合真的会去该地点，而不是把委派当一句空话。

## 复跑（`smoke-space11-extra6-20261129.json`）

- 6/6 COMPLETED、0 failures、无 KernelViolation、0 新增任务；玩家 x05 后到 `shed`。
- 81 条动作，75 条挂任务（92.6%）；`benefit` 63、`personality` 58（71.6%）、`stage_coordinate` 33、`stage_approach` 19、`stage_confirm` 18、`stage_delegate` 2、`stage_hold` 1、`stage_support` 2。
- 委派：曼施坦因→顾岚（西回廊）、顾岚→曼施坦因（医护休息区）。
- **`delegated` 触发 0 次**：被委派者的 scene.recentEvents 没有拿到委派文本（委派是行动事实，未进入目标角色的事件流）。闭环尚未验证，不能算完成。

## 判断

- 收益代理让「确认/守点/查看物品」按任务条件而不是固定阶段权重排序，方向正确，但仍是程序近似；「实际收益」应以结算结果为准（下一轮把 benefit 与 outcome 对齐）。
- 委派闭环的文本/事件通道还没打通：需要把委派事实作为目标角色的 recent event，或在目标角色的场景里查询最近的委派请求。

## 下一步

1. 委派事件通道：在 buildScene/事件流里包含「被委派」的行动事实（只读，不改协议），再测 `delegated` 命中。
2. 收益与结果对齐：同一阶段动作的 achieved/partial 作为收益反馈，更新下一次收益权重。
3. 任务优先级：从期限/职责/风险推导，而不是只靠 urgent 关键词。
4. 盲评表：隐藏方案身份并附逐条结算结果。

**Artifacts.** `smoke-space11-extra6-20261129.json`；`action-space.ts`、`action-policy.ts`、单测；S27。
