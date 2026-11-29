# S51 物品移动的结算缺口：facts 层没有物品位置

**背景.** 目标要求结算覆盖物品与位置，物品交互冲突从结算机制修复，不得靠禁用物品移动规避。S50 复查发现页面冲突触发不可达；本轮用真实页面确认了下游原因：物品移动根本没有进入结算投影。

## 页面复现（2026-11-29，micro-only 臂）

`turns-item-2.json`，`--header-shim --fresh`，COMPLETED、0 failures：

1. 「我把赛区路线图卷起来塞进胸袋，然后走进器材棚。」
   - 事实：`路明非把赛区路线图卷起来塞进胸袋（达到目的）；走进器材棚。（达到目的）；去向=lu:shed。`
   - 状态：`map.position = lane`（仍在服务巷），人物 `lu` 到 `shed`。
   - 正文写了「把地图卷起来塞进胸袋」。
2. 「我把赛区路线图摊在器材棚的领用台上。」
   - 事实：`路明非把赛区路线图摊在器材棚的领用台上。（达到目的）。`
   - 状态：`map.position = lane`（仍未离开服务巷）。
   - 正文写了「拿起赛区路线图，想把它摊在领用台上」。

两回合的事实/正文与 `WorldState` 矛盾：物品从未移动。证据 `results/product/evidence/smoke-item-move-20261129.json`。

## 链条定位

- 行动结构（页面 `turn.actions`）：回合 1 `category=other, itemIds=[map], destination=null`；回合 2 `category=use, itemIds=[map], destination=null`。结构只有物品 id，没有物品去向。
- 结果提示（`buildResultsPrompt`）确实把 `物品=map；去向=无` 交给结果模型；结果模型只回成员事实，不回物品位置。
- 位置阶段 `programScenePositions` 只应用事实里的 `去向=`；`readDestinations` 对 map 找不到任何 hint；`pointEntityDeltas` 因此从未收到 map 的位置增量。
- 所以这不是合并层 first-wins 的问题，也不是 conflict 检测的问题；`state.test.ts` 的冲突测试仍然有效，但页面永远到不了那里。冲突页面触发的缺口在**上游 facts 不表达物品移动**。

## 为什么不能直接用程序补

把「塞进胸袋」「摊在领用台上」映射到容器需要开放语义理解；加动词/词表/正则正是研究约束禁止的路径。行动结构里的 `category` 也不可靠（回合 1 的“塞进胸袋”是 `other`）。正确责任层是结果/位置模型：输入已结算事实、行动结构的 `itemIds`、扫描到的物品与容器，输出物品位置变化；程序只做 id/容器/槽位合法性与合并。

## 需要的模型与数据

- 输入：成员事实（含结果标记）、`ActionStructure`（itemIds/subActions/destination）、扫描实体（物品、人物、容器与槽位）。
- 输出：`{itemId, containerId, slotId}` 列表；只允许已注册容器/槽位；冲突交给 `pointEntityDeltas` first-wins。
- 数据：真实回合的物品拿取/携带/放置/递交/放回/部分成功/失败，含行动结构、结算事实与最终物品位置；助手独立标注；测试集按世界/场景另建。现有 `action-realization`/`open-action` 只有行动文本与提及地点，没有结果后的最终位置，不能当金标。
- 评价：物品位置正确率、容器/槽位粒度、部分成功与失败不移动、与正文一致性；再用两段移动或双组移动触发页面冲突。

## 状态

- 记为**未通过**：物品移动在 micro-only 页面路径缺失，R05 的页面冲突验收不能算完成；没有改动默认行为，没有用禁用物品移动规避。
- 下一步：向数据 Agent 提物品移动标注需求；先做结果/位置模型端口与离线评价，再上页面臂。

**Artifacts.** `frontend/scripts/product-acceptance/turns-item-2.json`、`results/product/evidence/smoke-item-move-20261129.json`、本文件。

## S55 物品位置端口（2026-11-29）

- `SettlementOptions.itemEffectModel?: (input: {facts, items:[{id,name,position}], containers:[{id,name,kind,slots}]}) => {positions:[{entityId,containerId,slotId?}]} | null`。
- 在基础位置阶段之后调用；输出过 `readPositionChanges`（未注册容器/槽位拒绝）；与基础 changes 合并时已有位置优先；模型 abstain/异常不改状态并记录 `itemEffects`。
- 单测：模型返回 `tool→b` 时位置生效；返回 `nowhere` 时拒绝且状态不变；端口不改变默认行为。
- 默认页面没有模型，物品移动仍记为未通过；数据请求第 1 项的标签可直接训练此端口。冲突仍由 `pointEntityDeltas` first-wins 处理。
