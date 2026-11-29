# S34 物品移动冲突：从结算合并层修复，重新允许物品移动

**背景.** S26 记录了 `position_invalid: ammo_box receives conflicting positions in one point`：同一结算点内两组把同一物品移向不同位置。此前通过「space 臂不移动物品」规避；用户明确要求从结算机制修复，不得长期禁用物品移动。

## 结算修复（first-wins + 冲突记录）

- `pointEntityDeltas(groups, timeScan, conflicts?)`：同一实体在一个点内出现第二个不同位置时，不再抛 `position_invalid`；**先到者生效**，后来者丢弃并写入 `conflicts`（`{entityId, kept, dropped}`）。
- `transport.ts` 的 preview 与 commit 都传入冲突收集器，并输出 `[world-local conflict]` 控制台行；验收驱动会采集。
- 单测：两组分别把 `ammo_box` 移到 `lu` 和 `fingel` → 合并位置为 `lu`，`conflicts` 记录 `dropped= fingel`，不再抛异常。
- 位置冲突的语义裁决：同点内顺序结算，先完成的那一组移动是该点的实际结果；后一组的移动被丢弃。

## 重新允许物品移动

- space 臂恢复「持有物品可以放下/递给」；非持有物品仍只查看/检查。
- `programTransferAllowed`、`destinationHint`、`structure.ts` 的「他人持有物品不可转移」守卫保留（这是持有合法性，不是点冲突规避）。

## 验证

- 单测全绿（1553 通过）。
- 浏览器复跑 `smoke-space17-extra6-20261129.json`：6/6 COMPLETED、0 failures、无 KernelViolation；82 条动作，本轮没有选中递给/放下，因此没有触发冲突；0 新增任务；玩家到 `shed`。
- 结论：冲突不再让回合崩溃，但本轮没有实际触发冲突；需要在后续场景里制造同点两组移动同一物品来验证 first-wins 与冲突日志。

## 残留问题

1. 后一组的事实文本仍写着「去向=item:C」，而状态只保留先到者的 `item:B`——事实与状态不一致会进入叙事。下一步需要 results/updates 在写入前查询「本点已移动的实体」并抑制后一组，或把冲突暴露给结果模型重选。
2. 同组内 `readDestinations` 对同一实体多条去向取最后一条（Map 覆盖），仍会静默丢一条。
3. 冲突日志只是观测；没有进入任务/叙事证据链。

## 2026-11-29 收口

- 同组覆盖已改：`readDestinations` 先到者生效，第二条冲突写入 `DestinationConflict[]` 并在结算层打 `[world-local conflict]`；单测覆盖 kept/dropped。
- 叙事消费侧已改：`destinationsMatchState` 逐条核对事实的 `去向=` 与已提交状态；不一致的事实不进入叙事 brief/resultsText，并记 `[world-local conflict] narration dropped N stale position fact(s)`；单测覆盖角色/物品的正反例。
- 状态仍是唯一权威；事实文本不重写，只在叙事入口被过滤。
- 仍待真实页面证据：需要同点两组移动同一物品的夹具；现有 extra6 没有触发。

**Artifacts.** `state.ts`（PositionConflict）、`transport.ts`、`state.test.ts`、`action-space.ts`/test、`fact-destinations.ts`、`game-model.ts`、`chain.test.ts`；`smoke-space17-extra6-20261129.json`；S26。
