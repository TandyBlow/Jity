# S38 角色知识：事实账本与三道闸门

**背景.** S25/S27 的用户反馈点名「缺少角色知识」：角色会走向没去过的地点，动作会挂上别的房间的物品，叙事会把别处角色的结算写进主角正文。约束：`WorldState`/`TimelinePoint`/`stateDigest` 不变；`TimelinePoint` 只有合并后的 `entityDeltas`，没有执行者、没有事实原文（`types.ts:35-36`）。所以知识是**浏览器本地 sidecar**：已提交点可确定性重放；told/read 只在实时结算里出现，跨刷新靠可选的 note 账本，缺失时降级。

**证据（最后 6 回合，`smoke-micro-only-final-turns20-20261129.json` / `smoke-space-turns20-20261129.json`）.** 每个整轮点 7 条事实里 5–6 条是别处角色；6 回合共 14 个叙事 prompt、56 条分句，32 条带名且 POV 看不到。正文实际用了别处事实 2/6 回合：turn 15「芬格尔也查了相机备用电池」、turn 20「芬格尔也看了一遍」。`instructNarrationInput` 还把事实串截断在 120 字（`prompt.ts:229`），turn 15/20 的「秦越」被截成「秦」。

## 0. 架构约束对齐（2026-11-29 重读）

- 机械部分保留：点重放（位置/同室/直接容器/task）、POV 房间投影、已知 id 的结构校验——都是确定性机制。
- told/read/delegation/声音事件必须由模型产出结构化字段（results 增加 `knowledge: [{subjectId, kind, objectId, channel, viaId?}]`；confidence 由通道决定），程序只校验 id 存在与角色范围；`信息=`/`去向=` 是既有 wire marker，只做格式解析，不从散文猜语义。
- `behaviorCandidates`/`action-space` 是实验枚举臂，不是目标产品；目标路径是「把 known set 投影进 action/targets prompt + 决策后结构校验」，不枚举行为。
- 闸门 (a) 的第一次试跑（把任务文本里的目的地按「没去过=不知道」过滤）导致 170 条找路/打听、0 次任务地点移动，已回退；这正是「用程序假设替代语义、削减游戏能力」，不能靠加规则修复。

## 1. 知识事实 schema（新文件 `local/micro/knowledge.ts`）

```ts
export type KnowledgeKind = 'location' | 'character' | 'item' | 'task' | 'event' | 'whereabouts';
export type KnowledgeRole = 'actor' | 'witness' | 'recipient' | 'told' | 'read';

export interface KnowledgeFact {
  id: string;                 // `${kind}:${subjectId}:${objectId}`；whereabouts 再加 `:${sequence}`
  subjectId: Id;              // 谁知道
  kind: KnowledgeKind;
  objectId: Id;               // 实体/任务 id；event 用事实键
  role: KnowledgeRole;
  viaId?: Id;                 // told: 告知者；read: 被读实体；effect: 容器
  confidence: number;         // 1.0 亲历/直视；0.8 被告知/阅读；0.6 同室效果；0.4 声音
  pointId: Id;                // 首次建立该知识的提交点
  sequence: number;
  time: string;               // 该点 after.time.dateTime
  detail?: { from?: Id; to?: Id; text?: string; locationId?: Id; channel?: 'sight' | 'sound' | 'effect' };
}

export interface KnowledgeLedger { version: 1; worldId: Id; headPointId: Id; facts: KnowledgeFact[]; }
export interface KnowledgeView {
  knows(kind: KnowledgeKind, objectId: Id): boolean;   // confidence >= 0.5
  knowsLocation(id: Id): boolean;                      // knows('location', id)
  knowsCharacter(id: Id): boolean;
  knowsItem(id: Id): boolean;
  confidence(kind: KnowledgeKind, objectId: Id): number;
  fact(kind: KnowledgeKind, objectId: Id): KnowledgeFact | null;
}
```

- **身份**：`(kind, subjectId, objectId)` 唯一；重建时按人展开 witness，查询走 `Map`，O(1)。同 id 取高 confidence，平手取更早 `sequence`；`whereabouts` 例外，每次信念单独一条（id 含 sequence）。
- **可见性**：`role` + `viaId` 表达 actor / witness / told-by；`detail.channel` 区分看见、听见、只看到效果。`whereabouts` 存「相信某实体在某地」（`detail.locationId`），v1 的三道闸门都不读它，只用于假信念测试。
- **重建** `rebuildKnowledge(initial, points, notes?)`：按 `sequence` 升序 `applyPoint`（`state.ts:906/952`），每点用 before/after 的 `roomOf`（`prompt.ts:19`）产出：自己的房间、同室角色、同室**直接容器**物品（容器里的物品只记容器）、移动者起点/终点、物品移动的旧/新房间目击者、角色外貌变化的本/同室目击者、`tasksAchieved` 的本人。纯函数，无随机。
- **跨刷新**：`LocalGameSnapshot` 加可选 `knowledgeNotes?: KnowledgeNote[]`（产出、校验、持久化见 `S58-told-knowledge-protocol.md`），与 `goalTaskLedger` 同模式（`session.ts:32-47` 字段、`:303` 恢复、`:365` 保存）。notes 只存点重放推不出的 told/read/heard/delegation/briefed；恢复时 `pointId` 不在点表或 `sequence > head.sequence` 即丢弃并计数。没有 notes（旧存档/别设备）时只重建确定性核心，told/read 视为未知，闸门降级。
- **无协议变更**：不碰 `WorldState`、`TimelinePoint`、`stateDigest`；notes 随 opaque `LocalGameSnapshot` 走同步（`progress-sync/product.ts:19`）。账本不参与 apply/merge/commit，只服务行动输入投影/结构校验与委派送达；**叙事只读已提交状态与 POV 投影，不读账本**。session 按 `headPointId` 记忆化，命中后不重放。

## 2. 从结算事实推导知识

| 知识 | 当前事实模式 | 推导 | 真实证据 |
|---|---|---|---|
| 看见地点/人物 | 点前后 `roomOf` + `positionSet` | 同室角色互相认识；移动者知道起点/终点 | turn 20 `去向=lu:west_arcade`；prompt「路明非从西侧服务巷走到了西回廊」 |
| 看见物品 | 直接容器是房间或同室角色 | 记物品；容器里的物品只记容器 | turn 18/19 prompt「屋里有开盖演习弹药箱，箱内…」 |
| 被告诉 | 现在：`delegation.ts:9-20` 正则；决定：fact 可选 `delegation:{targetId, locationId}`（S58） | 被委派者知道地点（0.8, via 委派者）；委派者必须已认识被委派者与地点，否则不登记（闸门 b） | space14/16「曼施坦因让顾岚去西回廊查看情况」 |
| 读 | `信息=entity:clause`（`fact-informations.ts:12-21`） | 执行者获得该实体的 read 事实（1.0），旁人不获得 | personality-extra6「信息=goggles_lu:镜片无裂纹」 |
| 听见枪声 | 无结构化声音通道；`DANGER` 只读事件（`action-policy.ts:34`） | 决定：results 模型在 `knowledge[]` 声明谁听见（channel=heard，object=房间 id，0.4）；程序不做关键词判断（S58） | 本 run 无此类结算事实；turn 4 的枪声只在玩家输入里 |
| 委派送达 | `delegationEvents`（`game-model.ts:226/267/335`） | 送达时给目标 told 地点事实；未送达不算 | space14 顾岚收到委派后走西回廊 |
| 效果目击 | `entityDeltas.positionSet/appearanceChanges`，无执行者 | 物品旧/新房间内角色 witness(0.6)；新容器是角色 X 则 X actor(1.0) | 点只有合并 delta，不知道谁搬的：这是下界 |

自由文本「告诉/通知」不由程序解析；told 走 results 的结构化 `knowledge[]`（见 S58），不要从散文猜。初始静态 task 的 destination 不算知识，v1 只作行动上下文。

## 3. 三道闸门

### (a) 候选生成排除不知道的物品/地点

- `semantics/actions/candidates.ts:28` `behaviorCandidates(scene, state, knowledge)`：`:49` 的 `matchLocation(state, goal)` 与 `:52-57` 的 move/guard 候选要求 `knowledge.knowsLocation(actorId, location.id)`；未知时在 `:58` 附近推 `observe` 候选：`向<visible[0]>打听<place>怎么走` 或 `查看<当前房间>里有没有路线或地图`，保留 `taskId`。物品候选 `:59-64` 已限定同室/持有（`:29-32`），不改。
- `micro/action-space.ts:85` `structuredActionCandidates(..., knowledge)`：`:114`（被委派移动）只在 `knowsLocation` 或该事件是送达本人的委派（told）时保留；`:146` 的任务地点同样过滤；`:155-166` 的委派目标来自 `scene.visible`（看见即知道），加显式 guard。
- `semantics/actions/structure.ts:136-143`：`fieldsFor` 的 `Object.entries(state.initial.items)` 改成 `scene.items` + `scene.actor.held`。这修掉真实证据里的 `曼施坦因走向西回廊 → itemIds=[canvas_blind]`（布在东回廊，`structure.ts:89` 的全量名字匹配）。
- **fallback**：未知地点 → 打听/查看；未知物品 → 查看已知容器或四周。绝不生成走向/使用未知对象的动作，也不硬拦截整回合。

### (b) 委派目标必须认识

- `micro/delegation.ts:10-20` `readDelegationFact`：resolver 增加 `known` 判定，只返回委派者和地点都认识的 fact；调用点 `game-model.ts:255-273` 用 `knowledge.knowsCharacter(fact.actorId, targetId)` 与 `knowsLocation(fact.actorId, placeId)`。
- `candidates.ts:65-67` 与 `action-space.ts:155-166` 的目标来自 `scene.visible`（同室 ⇒ 已认识），保留并加断言即可。
- 送达时（`game-model.ts:335-338` 的 `eventsFor`）给目标写 told 地点事实；`action-space.ts:111-121` 的 delegated 移动因此有知识依据。
- **fallback**：目标/地点未知 → 事实只留证据并记 `delegation_dropped_unknown_target`，不注册、不送达；委派者仍可做本地 observe。

### (c) 叙事输入只含 POV 知道的事实

- `local/game-model.ts:653-700` `narration()`：`:670` 拿到 `settledFacts` 后过滤 `povFacts = settledFacts.filter(f => factVisibleToPov(f, after, after.protagonistId))`；把 `povFacts` 渲染成 `povResultsText`（每条 `名字：fact.text`，text 已以该名字开头则不重复加，join('；')），传给 `:681` 的 `instructNarrationInput`；把 `povFacts` 传给 `:675` 的 `adoptNarrationCandidate`；把 `delta` 过滤成 `povDelta`（本人 + after 同室实体）后同样传入。`legacyNarrationInput` 同源。原 `resultsText` 只留作证据。
- `local/prompt.ts:193-260` 不改签名：`:217-229` 只看到 POV 事实，`:254-260` 只看到 POV 可见的 delta；`visibleCharacters`/`sameRoomItems` 本来就是 POV 房间。顺带把 `:229` 的 120 字整串截断改成按分句截断（当前会把「秦越」截成「秦」）。
- `factVisibleToPov` 的规则：`actorId === pov`、`targetId === pov`、或 actor 的 after 房间 === pov 的 after 房间。v1 不读 note 账本（叙事只读已提交状态与 POV 投影）；只看 after，避免「出发房间的旧事」被当成亲历。
- **fallback**：`povFacts` 为空也照常生成，brief 仍有 POV 位置/同室人物/自身移动；不阻断、不补写。证据里记 `hiddenFacts` 数量。

## 4. 测试矩阵

| 类型 | 场景 | 文件 | 断言 |
|---|---|---|---|
| 正例 | 角色 A→B 移动；同室 B 内角色/直接物品 | 新 `micro/knowledge.test.ts` | 知道 A/B、同室角色、直接物品；provenance 是该点 |
| 反例 | C 在 A，D/物品在 B；物品在关闭容器 K 内 | 同上 | 不知道 D/物品；只知道 K；未知地点不生成 move |
| 边界 | 部分知识（知道地点不知道内容）；假信念（whereabouts 过期）；不遗忘 | 同上 | 闸门只用 knows，不读 whereabouts；第 50 点仍记得第 1 点 |
| 连续 | 同点内先移动后观察；两设备恢复 | 同上 + `failure-recovery.test.ts` | 新知识 provenance=当前点；无 notes 恢复后 told/read=false，闸门降级 |
| 闸门 | 候选过滤、委派目标、POV 叙事 | `action-space.test.ts`、`delegation.test.ts`、`game-model-action-evidence.test.ts` | 未知地点→打听；未知目标→不注册；别处事实不进 brief |

## 5. 最后 6 回合的影响估计

- **样本**：两个 run 的 turn 15–20，同一组输入。
- **(a) 0/6（live 臂）**：`smoke-micro-only-final` 没开 action-space，chosen 动作都在当前房间。**4/6（space 臂）**：9 个 chosen 移动走向角色此前从未到过的地点——曼施坦因→西回廊 ×2、凯撒→跨溪小桥/服务巷、楚子航→顶层、顾岚→医护休息区、周映→顶层、林亦舟→医护处置室、沈澄→庭院；其中曼施坦因两次把东回廊的 `canvas_blind` 挂进 itemIds。注意「从未到过」只是下界：可能有被口头告知的地点，本 run 没有委派事实；精确计数需要带 told 账本的重跑。
- **(b) 0/6**：两个 run 的最后 6 回合都没有 `让…去…查看` 结算事实；同室目标（秦越→芬格尔、富山雅史→沈澄）本就不变。turn 20 另有一个跨房间的 NPC 目标（林亦舟→路明非），那是在场问题、不是知识闸门。正例在更早回合：S29/S30 的「曼施坦因让顾岚去西回廊」→ 顾岚下一动作走西回廊。
- **(c) 输入 6/6 变化，正文 2/6 变化**：每个整轮 prompt 5–6 条别处事实；正文 turn 15、turn 20 用了别处的芬格尔事实。turn 19「棚里却没有林亦舟」是合法的否定知识，不受影响。

## 6. 第一步（原子）

新增 `frontend/src/lib/world-engine/local/micro/knowledge.ts`：只放 schema、`rebuildKnowledge(initial, points)` 的确定性核心（移动/同室/直接容器物品/task 本人/效果目击）和 `knowledgeView`。新增 `knowledge.test.ts`，用 `runtime/b3-short-samples` 的 `SHORT_STATE` 造 3 个 `TimelinePoint`，断言 visited/seen/item/provenance 与重放幂等。跑 `cd frontend && npx vitest run src/lib/world-engine/local/micro/knowledge.test.ts`。不接线、不改现有文件、不提交。

## 7. 当前状态（2026-11-29）

- 账本已落地：`micro/knowledge.ts` + 7 条测试（seed、移动双向见证、物品移动、任务归属、顺序无关、notes 边界、重放不改 start）。
- 闸门 (a) 曾接线并试跑 space 臂 `smoke-knowledge-space-extra6-20261129.json`：6/6、0 失败，但 NPC 大量选择「找路/打听」（170 条 space 行），本点没有一次任务地点移动。原因是「没去过 = 不知道」把任务文本里已经告知的目的地也过滤了，属于用假设替代语义、并且削减了游戏能力。**已回退移动过滤**，保留账本与测试。
- 闸门 (b) 委派目标尚未接线；(c) POV 叙事已接线：`factVisibleToPov`（本人/目标/同室 actor）过滤快照事实，`resultsText` 只由 POV 事实重建；`hiddenFacts` 计数进 console。真页 `smoke-pov-extra6-20261129.json`：6/6 COMPLETED、0 failures、无空正文，6 回合共 12 条 hiddenFacts 记录；正文 117–194 字（此前 136–194），未做人工读评。
- 下一步：把 told/read 作为显式结构化事实（委派送达、阅读、告知），供 (b) 委派目标与 POV 的 told 分支使用；不再从外貌文本猜知识。协议决定见 `S58-told-knowledge-protocol.md`。

**Artifacts.** `micro/knowledge.ts`、`micro/knowledge.test.ts`、`factVisibleToPov`、`smoke-knowledge-space-extra6-20261129.json`、`smoke-pov-extra6-20261129.json`、本文件。

