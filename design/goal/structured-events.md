# 统一事件表示（D-148/D-149 修订版）

状态：**修订稿，按用户 2026-12-01 意见重写**。方向：保留细粒度能力拆分，模型之间用
共享的结构化事件协作，消除重复语言理解；自然语言仍用于对白、知识内容、人格、任务
目标与开放式事件细节。

## 1. 三种数据的分工（不再混在一个 WorldEvent 里）

| 概念 | 含义 | 现有类型 / 产出者 |
| --- | --- | --- |
| **Action（行动）** | 人物**准备**做什么（声明、意图、结构化行动） | `ActionStructure`（action lane），已有 |
| **Event（事件）** | 实际**发生了什么**：行动是否发生、目标是否达成、参与者、对象、顺序与因果 | 本方案新增 `SettlementEvent`；由**结算组件**在对点确认后产出 |
| **Delta（状态增量）** | 世界**如何变化**：位置、外貌、任务、知识、人格、理智 | 复用引擎既有 `EntityDelta` / `TimelinePoint` / `SettlementGroup`；由**各状态更新模型**按各自字段产出 |

原则：结算组件只产出**已确认事件**；**不要求结算模型预测全部状态变化**。位置、任务、
知识、外貌、人格、理智的增量分别由对应更新模型读取“事件 + 世界状态”后输出。
不新建第二套状态表示。

## 2. SettlementEvent（草案）

```ts
export type ActionOccurred = 'yes' | 'no' | 'blocked' | 'unknown';
// 目标达成与行动发生分开记录：推门发生了，门没开（occurred=yes, goalOutcome=failed）。
export type GoalOutcome = 'achieved' | 'partial' | 'failed' | 'no_change' | 'unjudged';

export interface SettlementEvent {
  id: Id;
  pointId: Id;
  groupId: Id;                 // 共同结算组
  sequence: number;            // 点内顺序（复合/多人共享结算）
  memberId: Id;                // 结算组成员（被结算的 actor）
  actorId: Id;
  participants?: Id[];         // 协助、阻挡、被交付对象等
  action: {
    kind: string;              // 由行动解析给出（transfer / move / observe / …）
    text: string;              // 展示与叙事材料，不供字段模型再解析
    objectIds: Id[];
    targetIds: Id[];
    locationId?: Id;
  };
  occurred: ActionOccurred;    // 行动是否发生
  goalOutcome: GoalOutcome;    // 目标是否达成；unjudged ≠ no_change ≠ failed
  relatedEventIds?: Id[];      // 复合行动/因果链（推门 → 门开）
  details?: string;            // 开放式细节：对白、知识内容、事件描述
}
```

- 顺序与因果：事件按 `sequence` 排序；`relatedEventIds` 表达复合行动的依赖。
- 多人共同结算：同一 `groupId` 下多个事件；`participants` 记录交互对象。
- 三个否定状态必须区分：`unjudged`（尚未判断）、`no_change`（判断过，无变化）、
  `failed`（明确失败）；`occurred=no` 与 `occurred=blocked` 亦分开。

## 3. 持久化（已确认事件）

- 已确认事件**随对应时间点持久化**：`PersistedRecord` 增加可选
  `events: Record<pointId, SettlementEvent[]>`；**不写入 `WorldState`**，不改
  `TimelinePoint.entityDeltas`，不改变 `stateDigest` 口径——避免两个世界状态来源。
- **临时模型候选不进入正式历史**：只有通过校验并随点提交的事件才写入记录。
- 旧存档兼容：缺 `events` 的记录按 legacy 点处理（消费端走既有文本路径，可正常游玩）；
  不为旧点伪造事件。新点必须带事件。
- 历史回放、存档恢复、叙事重生成可读取事件；事件不是状态权威，状态权威仍是提交的
  WorldState 与 EntityDelta。

## 4. 消费端迁移（统一规范，逐个组件）

顺序：**结算与位置更新优先**，再任务、知识、外貌、人格、理智，最后叙事。

- 位置更新模型：读 `event.occurred`、`action.objectIds/locationId`、`participants`
  与相关状态 → 输出位置增量（`EntityDelta.positionSet`）。不再从文本解析 `去向=`。
- 任务模型：读 `goalOutcome`、`action.*`、`details` 与任务台账 → 输出任务增删。
- 知识模型：读 `details`（知识内容本身可以是开放式文本）→ 输出知识增量。
- 外貌/人格/理智：读事件与状态 → 各自输出增量。
- 叙事：读事件 + 增量 + 状态；事件文本与 `details` 作为文学材料。

短期允许**双写**：结算同时产出事件与旧文本标记；旧文本只作展示与兼容。最终旧文本与
标记由结构化数据派生，不再作为语义信息来源。**迁移期不扩充任何自然语言匹配规则**，
现有文本解析只减不增。

## 5. 实施阶段

| 阶段 | 内容 | 验收 |
| --- | --- | --- |
| S1 | `SettlementEvent` 类型 + 校验器 + 单测 | 结构校验、三否定状态、顺序/因果字段 |
| S2 | 结算产出已确认事件 + 双写文本 + 持久化 `events` | 事件与文本一致性（过渡期断言）；旧存档可载入 |
| S3 | 位置更新消费事件字段（程序路径 + micro port） | 与文本路径同集对照：位置错误不增 |
| S4 | 任务/知识/外貌/人格/理智逐个迁移 | 各字段对照不劣化 |
| S5 | 结算模型直接输出事件字段；文本由事件派生 | 文本/标记不再作语义来源 |
| S6 | 共享编码器 + 多输出头（独立研究，不预设采用） | 各头准确率差 ≤2pp 且参数/耗时下降 |

## 6. 验收指标（不只查回归）

迁移前后对比：模型输入长度、重复解析次数、推理次数、实际耗时、内存占用、语义错误
（位置/任务/知识逐字段）。真实会话证据重放（`engine-differential` 264 点）必须保持
一致；全量 vitest 通过。

## 7. 范围限制

- 不借此重写整个引擎；复用 `EntityDelta`/`TimelinePoint`/`SettlementGroup`。
- 不减少游戏能力、不合并微模型；因果依赖顺序执行，独立职责共享输入。
- 不在迁移期新增自然语言匹配规则；旧解析器只用于临时兼容并逐步删除。

## 8. 实施状态（2026-12-01）

- **S1 完成**：`semantics/settlement/events.ts`（`SettlementEvent`、`readOutcomes`、
  `buildSettlementEvents`、`buildPointEvents`、`validateSettlementEvents`）+ 单测
  （occurred/goalOutcome 分离、顺序、因果引用、未知实体/容器、重复事件、悬空引用）。
- **S2 机制完成（默认关闭）**：`commit_point` 请求可选 `events`；`LocalWorldTransport`
  校验后持久化到 `record.events[pointId]`，非法事件记入 `record.eventIssues` 并
  `console.warn`；旧存档缺省为空。`ControllerDriver` 新增 `events` 选项（默认关闭）：
  开启时在 preview 阶段由暂存组结果构建事件、对工作态校验后附加；关闭时请求与既有
  冻结 fixture 完全一致（147 个测试文件全绿，1669 通过）。
- **S3 机制完成（默认关闭）**：`SettlementEvent.action` 增加可选 `destination`
  （来自行动泳道的结构化去向）；暂存单元保留 `actions`；`events` 选项开启时 schedule
  把事件注入 updates 输入，`parseUpdatesInput` 解析并丢弃畸形条目（告警），`StageContext`
  携带事件；位置程序路径与 micro 端口优先读事件去向，文本标记仅作回退；事件与文本去向
  不一致时告警。关闭时行为不变（138 文件/1672 测试全绿）。
- **S3 脚本级阶段验收（2026-12-01）**：`events-acceptance.test.ts`——
  (a) 控制器级：同一回合 events 关/开，位置一致（hall/hall）、updates 调用数一致（1/1），
  updates 输入长度 2166 → 2510（双写期事件进入输入，预期内）；(b) runner 级 programScene：
  无事件时文本标记照常驱动位置且不调用模型；有事件时结构化去向优先生效（与冲突文本
  标记对照，位置取事件值）且不调用模型。**真实会话对照仍待页面窗口**；默认保持关闭，
  通过真实会话验收后开启并进入 S4。
- **S4 首个消费端（2026-12-01）**：任务核验器读取事件字段——`VerifierContext.events` +
  `eventBasisLine`（kind/occurred/goalOutcome/对象/目标/去向/细节先于原文），事件开启时
  进入 verifier prompt；micro 任务核验与知识/外貌/人格/理智待迁移。
- **S4 范围澄清（2026-12-01）**：外貌/人格/理智/知识是 **Delta 生产者**，其输入文本
  与 `event.action.text` 相同；迁移它们的收益在于渠道统一而非新增字段，随 S5 一起做
  （文本由事件派生后，这些阶段直接读事件文本，不再读 results Record）。知识备注
  （told/read）目前无运行时生产者（`knowledgeNotesOf` 从未接线），需要独立的知识模型
  任务，单列研究。
- 既有的 `local/structured-events.ts` 是无消费端的兼容视图，已标注由 D-149 的
  `events.ts` 取代（按仓库规则不删除）。
- **S5 增量（2026-12-01）**：事件存在时，事件覆盖的成员交给 delta 阶段的文本改为
  `cleanEventText(event.action.text)`（剥离 `去向/环境/信息/涉及` 标记子句），字段只来自
  事件——文本不再作为这些成员的语义来源；叙事路径仍读 resultsText（后续阶段）。
- **S5 源侧前置（2026-12-01，真实 10 回合证据）**：本次 105 条事件仍由文本标记派生
  （`readOutcomes`）；简单行动事件的 `action.text` 是该成员的完整结果文本（含 `去向=`），
  子行动事件 0 条。此时把叙事改成读事件只是换个通道，不减少解析；叙事迁移的前置是结算源
  直接输出结构化字段（S5 源侧）。在此之前叙事继续读 resultsText。
- **复合事实的结果归属（2026-12-02）**：真实 105 条事件中 1 条（`point_round_23_1` 的
  路明非）成员文本含两个不同结果标记（`达到目的` 与 `只完成一部分`），事件按首个标记记为
  achieved；有子行动时所有子事件也共享成员级结果。逐事实/逐子行动结果无法从文本无损恢复，
  需结算源按事实输出（S5）；文本转换器不再增加解析规则。
- **S5 管线接入（2026-12-02，预登记）**：results 任务已输出逐事实 `facts[]`
  （text/outcome/actor/target/action），`settledFacts()` 也已保留；丢失点是
  `normalizeResults` 压平成文本、事件端再用 `readOutcomes` 解析。S5 首步把逐事实行送进
  事件构建器（不改提示词/schema，仅 `?events=1` 臂），协议与判据见
  `artifacts/goal/structured-events-s5/protocol.md`；若模型未给逐事实 outcome，再进入
  输出端 schema 调整。
- **默认开启（2026-12-02）**：同构建 10 回合 A/B（默认旁白臂）两臂 COMPLETED、最终
  `stateDigest` 相同、eventIssues 0、t7 正常；S5 逐事实臂同判据通过（复合成员 lu 得到
  achieved/partial 两条事件）。页面默认改为事件开启，`?events=0` 保留文本标记对照臂，
  `__worldArm.events` 记录实际开关；冻结 8 场景门禁结果记入 ledger。
- **评审缺陷修复（2026-12-01）**：①子行动拆分为逐条事件（order 排序、dependsOn→
  relatedEventIds、共享 sourceFactId），不再按成员压缩；②位置只接受 `occurred=yes 且
  goalOutcome=achieved` 的去向，行动发生但目标失败不再提交位置；③`cleanEventText` 只剥离
  事件已承载的 `去向`，`环境/信息/涉及` 保留在文本中直到事件承接（防信息丢失）；④任务
  核验器按支持事实的 `fN` 源绑定事件（组内过滤），不再按演员取第一条。
- **S6** 未开始；独立研究。
