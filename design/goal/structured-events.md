# 统一结构化事件（D-148 实施方案草案）

状态：**草案，待用户确认**。目标：模型之间用结构化事件协作，自然语言只保留给对白、
人格、任务描述与文学表达；已结算的行动、实体关系、结果与状态变化不再序列化成句子
供下游模型重新解析。

## 1. 现状盘点（自然语言再解析点）

| 位置 | 现状 |
| --- | --- |
| `semantics/settlement/types.ts:224` `MicroResultsAnswer.facts[]` | 事件只以 `text` 字符串承载（含 `去向=/环境=/信息=` 标记），另有零星结构化字段 |
| `semantics/settlement/types.ts:233` `MicroUpdatesRequest.results: Record<Id, string>` | 位置更新模型的输入是结算文本 |
| `micro/updates.ts:24-34` `factsText` | 把文本截断到 50 字拼进模型输入 |
| `micro/updates.ts:76` `readDestinations(...)`、`:101-105` `destinationOfFact` | 从文本正则解析去向后再喂模型 |
| `micro/results.ts:29` | 构建事实时其实已有结构化 `destination: {entityId, containerId}`，随后被拍平成文本 |
| `semantics/settlement/results.ts:661-662` | 结算提示要求模型在文本末尾写 `环境=`/`去向=` 标记 |
| `semantics/settlement/fact-destinations.ts:18`、`fact-environments.ts`、`fact-informations.ts` | 下游用正则从文本重建这些字段 |
| `semantics/settlement/updates.ts:2462` `readPositionChanges` | 已有结构化 `positions/changes` 入口（可承接事件字段） |
| `local/prompt.ts`（叙事 brief） | 以文本呈现事实——对叙事是合理消费，不在本方案改造范围 |

结论：结构化信息在**生成端存在**（micro results 已算出 destination、outcome、
memberIds），在**传递端被拍平**，在**消费端被正则重建**。这是可消除的重复语言理解。

## 2. 事件 schema（草案）

```ts
export type EventOutcome = 'achieved' | 'partial' | 'failed' | 'blocked' | 'unaffected' | 'unknown';

export interface WorldEvent {
  id: Id;                // 事件 id（点内唯一）
  pointId: Id;
  memberId: Id;          // 结算组成员
  actorId: Id;
  action: { category: string; text: string };   // text 仅作展示/叙事材料
  objectIds: Id[];
  targetIds: Id[];
  outcome: EventOutcome;
  effects: {
    positions?: Array<{ entityId: Id; containerId: Id; slotId?: Id | null }>;
    environment?: Array<{ entityId: Id; state: string }>;
    appearances?: Array<{ entityId: Id; text: string }>;
    tasksAchieved?: Id[];
    subtasksAdded?: Task[];
    knowledge?: Array<{ holderId: Id; entityId: Id; text: string }>;
    sanity?: Array<{ entityId: Id; value: number }>;
    personality?: Array<{ entityId: Id; text: string }>;
  };
  notes?: string;        // 残余自由文本，不供字段消费
}
```

约束：
- `WorldEvent` 是**结算期派生表示**，首版不写入 `WorldState`、不进快照、不改
  stateDigest；仅随证据落盘。是否持久化见开放问题。
- 校验器 `validateWorldEvent(event, state, scanned)`：实体存在、位置合法、outcome
  合法、effects 与 state 一致；不合法的事件拒绝，不修补。
- `action.text` 与 `notes` 供叙事/日志；字段模型禁止读取它们做判断。

## 3. 迁移阶段（每阶段独立提交与测试）

S1. 定义 `WorldEvent` + `validateWorldEvent` + 单测；无运行时行为变化。
S2. 结算双写：结果组件在产出文本的同时产出 `events`（先把现有结构化字段与文本标记
    解析结果提升为事件）；证据同时记录 events 与文本；加一致性断言（事件字段 vs
    文本标记解析）在测试与证据中，任何不一致必须记录。
S3. 消费端切换：位置更新（含 micro movement head）先读 `events[].effects.positions`；
    文本标记路径仅在事件缺失时作过渡回退（同一函数内、有测试），模型输入不再截断
    自然语言事实。任务/知识消费者同理。
S4. 源头结构化：结算模型（LLM 或微模型）按 schema 直接输出 effects；文本标记只作
    展示。此阶段把 S3 的文本回退删除。
S5. 共享编码器 + 多输出头实验：位置/环境/任务等独立任务共享一份事件+状态投影编码，
    各自出字段；与独立模型对照（参数量、耗时、错误累积）。

因果顺序：outcome 判定 →（位置/环境/任务/知识等并行读取同一事件）→ 叙事。
彼此独立的字段任务并行共享输入。

## 4. 验收与判据

- 每阶段：全量 vitest 绿、真实会话证据重放（`engine-differential` 264 点不受影响）、
  结算字段与文本标记一致性 100%（过渡期）。
- S3 效果：movement head 的错误率不高于文本路径（同一冻结集对照）；调用耗时与
  输入长度记录。
- S5 判据：共享编码器各头不劣于独立模型（准确率差 ≤2pp），总参数与耗时下降。

## 5. 开放问题（需用户确认）

1. **持久化**：事件只进证据（推荐，digests 不变），还是写入快照（可重放事件，
   但改存档格式与摘要）？
2. **迁移范围**：先做 S1–S3（结算→位置更新一条链，最快见效），还是六类任务一次
   性统一 schema？
3. **源头结构化时机**：S4 的结算模型输出 schema 是走结构化解码/JSON 约束，还是先
   用现有文本解析双写一段时间再切换？
