# S39 委派决策：接受 / 拒绝 / 改派 / 暂缓

**背景.** S30 的结算门控和 `eventsFor` 目标事件让被委派者会出发，但 `delegated +6` 是硬优先级：acceptance 1/2，没有接受/拒绝判断，答复也不回到委派者。本文只定决策模型与答复闭环，不改产品代码。

**架构约束（2026-11-29，S42）.** 接受/拒绝/改派/暂缓是角色判断，目标产品必须由模型输出（S47 行为生成 / S50 候选排序 / 专用决策端口）；下面规则表只作对照臂与候选/数据生成器，不作为产品实现或长期回退。程序只保留：枚举合法候选、结构校验、提交答复事实。本文的输入表可直接当模型输入投影，规则表当基线。标注请求与答复通道协议见 S59。

## 1. 输入（浏览器内核当前真实可得）

| 输入 | 来源 | 状态 |
| --- | --- | --- |
| 自己的任务（id/goal/status） | `scene.actor.tasks`，取**全部** pending，不是候选前 3 条 | 有 |
| 期限 | `Task` 无 deadline 字段；只能从 goal 文本取 `TIME`/`URGENT` 词 | 词法近似 |
| 当前计划阶段 | 由 `action-space.ts:151-176` 派生：地点不同→approach；在场且守住/护住/挡住→hold；在场→confirm；持物→support | 有 |
| 人格 | `scene.actor.personality` = initialPersonality + active changes | 有 |
| S36 长期倾向 | 精确文本 `愿意照护同伴` / `遇事先退半步` | 有（仅 active changes） |
| 理智 | `scene.actor.sanity` 0–100；低 <40，高 ≥80（S37） | 有 |
| 谁委派 | 从事实文本 `X让Y去Z…` 解析；X 的人格从 `scene.visible/absent` 取 | 有 |
| 距离 | 无出口/图结构，只有 `parentLocationId` 树；用 `roomChain` 比：同室 0，祖先/后代 1，同根 2，其他 3 | 近似 |
| 危险 | `DANGER` 正则扫 `scene.recentEvents` | 仅场景级 |
| 关系/知识 | `WorldState` **没有** relationship 字段，也没有角色知识库 | 无 |
| 信任代理 | 主角=2；委派者名字出现在被委派者人格文本=1；同「红方/蓝方」=1；否则 0 | 代理，不是关系 |

关系与知识不发明。需要真实关系强度时先改 schema，属另一项。

## 2. 规则表（首个匹配生效）

预计算：`ownCritical`（goal 匹配 `救助|伤员|受伤|救护|接诊|撤离|救援`）、`ownUrgent`（匹配 `URGENT`（`action-policy.ts:30`）或 `TIME`（`task-progress.ts:17`））、`ownHold`（任务地点=当前房间且含 `守住|护住|挡住`）、`requestedCritical`（request.taskGoal 匹配 `CRITICAL`，或含时间词且含 `伤|救`）、`danger`、`sanity`、`dist`、`trust`。

| # | 条件 | 决策 | reason |
| --- | --- | --- | --- |
| P0 | `request.delayAnswered && ownUrgent` | delay，不再发答复 | still_busy |
| P1 | `ownCritical && !requestedCritical && trust<2` | refuse | own_critical |
| P2 | `ownCritical && !requestedCritical && trust==2` | delay | own_critical_trusted |
| P3 | `requestedCritical` | accept | requested_critical |
| P4 | `dist==0` | accept（就地确认，不走） | on_site |
| P5 | `ownUrgent && leader && depth==0 && counterTarget` | counter | own_urgent_counter |
| P6 | `ownHold` | delay | holding_position |
| P7 | `ownUrgent && trust==2` | accept | trusted_delegator |
| P8 | `ownUrgent && ((caution && !care) 或 sanity<40)` | refuse | own_urgent_cautious |
| P9 | `ownUrgent` | delay | own_urgent |
| P10 | `danger && sanity<40` | refuse | fear |
| P11 | `danger && dist>=2 && caution` | delay | cautious_far |
| P12 | 其他 | accept | default |

`leader=/带领|指挥|队长|负责|带队|安排/`，`care=/愿意照护同伴|热心|帮忙|配合|照顾|帮助|安抚|救护|救人/`，`caution=/遇事先退半步|谨慎|小心|先确认|先退|保守|担心|规则|不能冒险|安全/`，`danger` 同 `action-policy.ts:34`。

并列规则：
1. 每个角色每点最多 1 个 accept、1 个 counter。多条请求按 `requestedCritical` > `trust` > `dist` 升序 > 登记顺序取第一条，其余 delay（只答复一次）。
2. `counterTarget`：`scene.visible` 中排除自己、委派者、主角，且无 `ownUrgent`；按 pending 任务数升序、id 升序取第一。无候选则不 counter。
3. 地点无法 `matchLocation`（locationId=null）→ 不生成候选、不答复，请求留在队列到 5 条上限。
4. delay 保留请求（下一轮重评）；accept/refuse/counter 在**结算后写答复时**消费。删除现有 `onActionChosen` 的提前消费（`game-model.ts:334-336`）。
5. 同一角色有多个 accept 请求时，未选中的那条降为 delay，不能连走两次。

## 3. 输出与答复事实

```ts
type DelegationDecision = 'accept' | 'refuse' | 'counter' | 'delay';
interface DelegationVerdict {
  request: DelegationRequest; decision: DelegationDecision;
  reason: string;            // reason code + 具体值，如 own_critical:接诊
  counterTargetId?: Id;      // 仅 counter
  stage: 'approach' | 'confirm';
}
```

动作文本：
- accept 且 dist>0：`${actor}走向${place}，查看被委派的情况。`（沿用 S30 文本）；dist==0：`${actor}在${place}确认现场情况。`
- counter：`${actor}让${counterName}去${place}查看情况。`（现有委派句式，可被 `readDelegationFact` 再次登记，depth+1 后不再 counter）
- refuse/delay 不单独占一个动作；角色照常做自己的任务。答复在结算后写入。

答复事件（写给委派者，`eventsFor(fromId)` 交付）：
`委派答复：${接受|拒绝|改派|暂缓}。${reasonText}；${该角色本点结算事实}`
例：`委派答复：暂缓。顾岚要先完成接诊；顾岚为可能送来的脚踝扭伤者留出空床与冷敷材料。（只完成一部分）`
`委派答复：` 前缀用于和请求区分；请求正则要求 `让…去…查看`，不会误收答复。

## 4. 决策发生的位置与答复写回

1. 登记：`game-model.ts` `settledResults` 包装（254-274）调 `readDelegationFact` 后补 `fromId`（解析 `X让`）、`locationId`（matchLocation）、`taskGoal/depth`（取 `onActionChosen` 记录的 pendingChosen）。`SETTLED` 必须加 `'completed'`：micro results 发的是 `completed`（`micro/results.ts:54-56`），当前集合只有 `achieved/partial/达到目的/只完成一部分`，真实 achieved 委派会被丢掉，S30 能成立靠的是 partial。
2. 交付：`semantics/actions/index.ts:232` 的 `eventsFor` 改为返回 `DelegationRequest[]`；`buildScene` 的 events 用 `.text`（236）。
3. 决策：`index.ts` 在 buildScene 后、actionSpace 分支前，对每个 request 调 `decideDelegation({request, scene, state})`；打 `[world-local delegation-decision]`；调新端口 `onDelegationDecided(actorId, verdicts)`。offscreen skip（291-298）不决策，请求留队。
4. 候选：`action-space.ts:110-121` 的文本扫描替换为按 verdict 生成；accept 行带 `delegation: verdict`，counter 行带 `answersRequest: request.text`。
5. 打分：`action-policy.ts:70-74` 改成 accept 平铺 +6（决策已仲裁，不再需要 `ownUrgent ? 3 : 6`）；counter 行 +3；答复事件命中 `row.locationId` 对应地名时 +1.5 `delegation_answer`，让委派者下次自己走向该地。
6. 答复：`game-model.ts` 在 `baseResults` 返回后，对每个 `fact.actorId` 有 pendingAnswers 的角色，写答复到 `delegationAnswers`（上限 5）并打 `[world-local delegation-answer]`；accept/refuse/counter 删除对应请求，delay 保留并置 `delayAnswered`。无事实（skip）则丢弃 pendingAnswers。
7. `eventsFor(actorId)` = 该角色的请求 + 答复；`beginTurn` 清空上一轮未结算的 pendingAnswers，防串点。
8. 候选切片 `pending.slice(0,3)` 改为 urgency 优先再 slice，否则被委派者可能看不到自己的紧急任务（顾岚前 3 条不含 `task_doctor_treat`）。

## 5. 测试矩阵

两人：凯撒（ownUrgent 15:45，leader）、顾岚（ownCritical 接诊）。两委派者：曼施坦因（trust 0/1）、路明非（trust 2）。

| 角色 × 委派者 | 自身紧急 | 场景 | 期望 |
| --- | --- | --- | --- |
| 凯撒 × 曼施坦因 | 有 | 唐骁同室 | counter（唐骁去） |
| 凯撒 × 曼施坦因 | 有 | 无同室候选 | delay |
| 凯撒 × 路明非 | 有 | 唐骁同室 | counter |
| 凯撒 × 路明非 | 有 | 无候选 | accept |
| 顾岚 × 曼施坦因 | 有（critical） | 普通请求 | refuse |
| 顾岚 × 路明非 | 有（critical） | 普通请求 | delay |
| 顾岚 × 任一人 | 有 | requestedCritical | accept |
| 顾岚/唐骁 × 任一人 | 无 | 无危险 | accept |
| 唐骁（sanity 38） × 任一人 | 无 | danger | refuse |
| 楚子航（caution） × 凯撒 | 无 | danger 且 dist≥2 | delay |

连续用例：accept→结算 achieved→答复含 `去向=`→委派者下轮 `delegation_answer`；accept→blocked（脚本 results）→答复含「被阻止」且请求不重发；refuse→委派者下轮自己 approach；delay→自身任务结算完成→下一轮重评转 accept；delay 连发只答复一次。回归：`completed` 登记、`failed/blocked` 不登记、答复上限 5、请求消费/保留。

## 6. 真页面证据

- 夹具 `frontend/scripts/product-acceptance/turns-delegation-6.json`：
  1 我让凯撒去跨溪小桥查看情况。/ 2 我让顾岚去西回廊查看情况。/ 3-6 玩家留在服务巷做低风险动作（听动静、查护目镜、数弹匣、系鞋带），让 NPC 回合跑满。
- 命令：`node scripts/product-acceptance/accept-world-local.mjs --turns scripts/product-acceptance/turns-delegation-6.json --out ../../../results/product/evidence/10-delegation-acceptance.json`
- 在 `accept-world-local.mjs` 的 `evidence.summary` 加一个 `delegation` 块，从 `turns[].console` 统计：`requests`、`decisions.{accept,refuse,counter,delay}`、`delegatedRows`（`[world-local space]` 含 `reasons=delegated`）、`answers`、`reactions`（后一回合 `reasons` 含 `delegation_answer`）、`arrivals`（答复事实含 `去向=`）。
- 通过条件：6/6 有正文、`failures=0`、无 KernelViolation、`requests>=2`、`accept>=1`、`refuse+delay>=1`、`answers>=2`、`delegatedRows>=1`；`reactions/counter` 出现则记录，不出现不声称。决策是纯程序，模型调用数不变，`acceptedMs` 不应退化。

## 7. 要改的文件

| 文件 | 改动 |
| --- | --- |
| `local/micro/delegation.ts` | `SETTLED` 加 `completed`；`DelegationRequest`；解析 `fromId`；`decideDelegation` + 距离/信任/阶段辅助函数 |
| `local/micro/action-space.ts` | 删除 110-121 文本扫描；按 verdict 生成 accept/counter；urgency 排序后 slice |
| `local/micro/action-policy.ts` | accept 平铺 +6、counter +3、`delegation_answer` +1.5；删除 `ownUrgent` 分支 |
| `local/semantics/actions/types.ts` | `eventsFor` 返回请求；`onActionChosen` 带 `delegation`；新增 `onDelegationDecided` |
| `local/semantics/actions/index.ts` | 决策调用、日志、候选透传、答复元数据上报 |
| `local/game-model.ts` | 请求元数据登记、答复通道、消费时机、`beginTurn` 清理 |
| 测试 | `delegation.test.ts`、`action-space.test.ts`、`action-policy.test.ts`、`actions.test.ts`、`game-model-plan.test.ts` |

## 8. 第一步（原子）

改 `micro/delegation.ts:8`：`SETTLED` 加 `'completed'`，并把 `delegation.test.ts` 的三条用例改成 micro results 真实发出的英文 outcome（`completed/partial/failed/blocked`）。验证：`cd frontend && npx vitest run src/lib/world-engine/local/micro/delegation.test.ts`。不加 `completed`，后面所有真页面计数都偏低。

## 9. 限制（不要声称）

- 关系/知识不存在，只有信任代理；不把代理写成「关系值」。
- 无任务 deadline 字段，紧急/期限是词法；危险只有场景级，无地点风险表。
- counter 需要 leader 与空闲下属同室；静态开局没有这种组合，真页面六回合可能不出现，只作单测证据。
- `LEADER` 有误命中：曼施坦因人格「不必负责任」含「负责」，他因此成为委派者；属输入质量问题，本设计不修。
