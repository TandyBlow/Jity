# S58 told/read 知识协议（决定，2026-11-29）

**范围.** 决定 S38 账本里「点重放推不出」的 told/read/heard/delegation/briefed 由谁产出、程序能校验什么、怎么持久化。世界状态协议（`WorldState`/`TimelinePoint`/`stateDigest`/服务器端点）不变；只动模型任务输出与浏览器本地 sidecar。本轮不写代码、不接线、不做门控。

## 1. 产出者

| 通道 | 产出者 | 载体 |
|---|---|---|
| told | results 模型 | results 顶层可选 `knowledge[]` |
| heard | results 模型 | 同上；`objectId` 是听见声音的房间 id |
| read | results 通道 | 既有 `信息=entity:clause` marker 机械映射；目标路径只接受模型决定的 marker |
| delegation | results 模型 | fact 上可选 `delegation:{targetId, locationId}`，替换 `micro/delegation.ts` 的正则 |
| briefed | task 阶段（仅运行期新建/指派的 task） | task 输出可选 `knowledge[]`，`subjectId`=owner |

- 初始静态世界（turn 0）**不产出**知识：S0 静态世界封存、加载期没有模型调用，程序不得从 task 文本推知识。初始 task 文本只作行动上下文；v1 门控是投影型（§3），不会因此拦动作。
- `knowledge[]` 只允许注册实体 id（location/character/item）；heard 只绑房间 location；事件内容只进 `text` 审计，不解析。
- confidence 不由模型给，按通道固定：read 1.0、briefed 0.9、told/delegation 0.8、heard 0.4。
- 同一个可选字段加在 LLM results 的 `RESULTS_SCHEMA`（`results.ts:130`）和 micro 端口 `MicroResultsAnswer`（`types.ts:224`）上；旧输出（无字段）仍合法。
- `信息=` 的来源（模型 decider vs 程序 overlap）记进 results detail 的 `source`；程序产出的 marker 只作实验证据，不进产品账本。

## 2. Note 形状

```ts
interface KnowledgeNote {
  id: string;              // `${pointId}:${channel}:${subjectId}:${objectId}`，程序生成
  worldId: Id;
  pointId: Id;             // 产生它的已提交点（task 阶段用创建 task 的点）
  sequence: number;        // 程序从 point 填
  subjectId: Id;           // 学到的人
  kind: 'location' | 'character' | 'item';
  objectId: Id;
  channel: 'told' | 'read' | 'heard' | 'delegation' | 'briefed';
  viaId?: Id;              // 告知者/委派者/被读实体
  text?: string;           // 审计用，不解析
}
```

`rebuildKnowledge(initial, points, notes)` 把 note 按通道映射成 `KnowledgeFact`（role：read→read、told/delegation→told、heard→witness、briefed→told）。

## 3. 结构校验 vs 投影

允许的程序校验（只针对 note 记录本身）：

1. 形状/枚举/非空 id；subject 是注册角色；objectId、viaId 可解析且 kind 与注册表一致。
2. 锚定：pointId 属于本次结算/任务提交；results note 至少 subject 或 via 是该 group 成员（或 fact 的 actor/target）；briefed note 的 subject=task owner。
3. delegation：outcome ∈ {completed, partial}，target/place 可解析，委派者=fact actor。
4. 上限：每个 group 最多 8 条；溢出记 evidence 后丢弃，顺序确定。
5. 恢复：pointId 不在点表或 sequence > head.sequence 的 note 丢弃并计数。
6. `信息=` 只做 marker 格式解析；目标路径只接受模型 decider 的 marker。

**不允许**：从 fact 散文扫 `让…去…`、`告诉`、`枪声` 等关键词；从 task 文本推知识；用 known set 拒绝角色已选动作（v1）。

**v1 投影型**：known set（账本）只进 action/targets prompt 作上下文，不拦动作。理由：知识源不完整（初始 task、旧存档、off-screen 事件）；gate (a) 试验把 task 地点按「没去过=不知道」过滤后出现 170 条找路/打听、0 次任务地点移动（`smoke-knowledge-space-extra6-20261129.json`），是用程序假设替代语义、削减能力。位置/所有权/在场等既有机械校验保留，它们不是知识。

## 4. 持久化（不改世界协议）

- `LocalGameSnapshot.knowledgeNotes?: KnowledgeNote[]`，与 `goalTaskLedger` 同模式：`session.snapshot()` 从 settlement/task port 收集，`LocalGameSession.restore` 交给 `rebuildKnowledge(initial, points, notes)`。
- note 永不进入 `WorldState`、`TimelinePoint`、`stateDigest` 或服务器端点；整个 `LocalGameSnapshot` 是同步的 opaque payload（`progress-sync/product.ts:19`），notes 随快照到第二设备。
- 分支/DAG 选择后，point 不在所选分支的 note 丢弃并计数；没有 notes 时只重建机械核心，投影型门控不受影响。

## 5. 开放问题

1. 初始 task 的 briefing：turn 0 没有模型调用。以后加会话启动的 briefing 任务，还是静态世界可选 `briefed` 字段？（后者是独立 schema 决定）
2. 1.7B results 模型能否稳定产出 `knowledge`/`delegation` 字段？需要未见样本评测；缺失时安全降级。
3. heard 只绑房间 id 是否够用？若以后需要事件内容，需要 event id 分配决定。
4. 同一 (subject, kind, object) 多来源冲突：提议保留最高 confidence、平手最早 sequence，审计保留全部。
5. results note 锚定放宽到「subject 或 via 在 group」是否覆盖 radio/off-screen 告知？
6. 未来行为门控（known set 拒绝动作）需要什么证据才允许开启？完整知识源 + 未见样本评测 + 有界回退。

## 实现状态（2026-11-29）

- S57 只读访问器已落地（`8ee4b13a`）；本轮落地快照持久化：`LocalGameSnapshot.knowledgeNotes` 可选字段、恢复时按 `pointId` 缺失或 `sequence > head` 丢弃、`knowledgeView` 把 restored+live notes 传给 `rebuildKnowledge`；单测 told `hall` 恢复可见、stale note 丢弃、transport 状态不变。
- 未实现：results/task 模型的 `knowledge[]`/`delegation` 产出、record-level 校验、投影型输入接入；notes 目前只在测试/未来生产者提供时才有内容。
