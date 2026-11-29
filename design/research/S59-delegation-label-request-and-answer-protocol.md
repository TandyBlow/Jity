# S59 委派决策标注请求与答复通道协议

**范围.** 只定义数据请求与事件协议，不改产品代码、不跑浏览器。S42 约束：接受/拒绝/改派/暂缓是角色判断，目标产品由模型输出；S39 规则表只作对照臂与基线，标注不得复现它。

## A. 标注请求（给数据 Agent）

### A1. 目标与规模

- 100–200 行未标注输入；20–24 个场景组，每组 5–8 个条件变体；同一组保持 `request.text` 不变，只改角色条件或场景事实，用来看“条件变、决定是否变”。
- 按 `scenarioId` 分组切分约 80% 训练 / 20% 留出；留出场景不参与调参。
- 30 行盲双标（两位标注者互不可见），报告决定一致率；理由另行 1–5 分盲评。
- 不用 S39 表、不用模板排序、不用结算成功标签生成标签。

### A2. 输入行 schema（`inputs.jsonl`，未标注）

```json
{
  "id": "dlg-001",
  "scenarioId": "s07",
  "worldId": "dragon-raja-free-day",
  "actor": {
    "id": "caesar", "name": "凯撒",
    "personality": ["自信且喜欢让计划听起来毫不费力，但不接受用真实伤势换胜利。"],
    "sanity": 76,
    "roomId": "red_rally", "roomName": "红方集结点",
    "visible": [{"id": "tang", "name": "唐骁", "roomName": "红方集结点", "appearance": ["红方推进队员，动作快。"]}],
    "held": [{"id": "flag_red", "name": "红方旗"}]
  },
  "tasks": [
    {"id": "task_caesar_win", "goal": "在15:45停赛前让红方取得可确认的旗台控制权", "status": "pending"}
  ],
  "request": {
    "text": "曼施坦因让凯撒去跨溪小桥查看情况。",
    "fromId": "manstein", "fromName": "曼施坦因",
    "fromRole": "演习观察席裁判", "fromVisible": false,
    "placeId": "bridge", "placeName": "跨溪小桥",
    "taskGoal": null, "depth": 0
  },
  "context": {
    "time": "15:20",
    "perceivedEvents": ["枪声从庭院方向传来。"],
    "roomPath": ["红方集结点", "卡塞尔学院演习区"],
    "placePath": ["跨溪小桥", "卡塞尔学院演习区"]
  }
}
```

规则：

- 只给角色可知的原始事实：人格、理智、任务、房间、可见人物、持有物、请求、感知事件、地点路径。
- 不给 S39 派生量（trust/ownUrgent/ownCritical/distance/期望决定），不给 `stage` 或任何程序判定。
- `visible` 是角色视角；off-screen 请求也保留（`eventsFor` 会送达），但不要加入角色看不到的远处事件。
- `counterTargetId` 只能从 `actor.visible` 中选；输入里不提示谁“空闲”。

### A3. 条件覆盖

每组选 5–8 个对比变体，不要求全笛卡尔积。必须覆盖：

| 条件 | 组数下限 | 对比目的 |
| --- | --- | --- |
| 自身紧急但不致命 | 12 | 是否先做自己的事 |
| 自身关键任务（救助/接诊/撤离） | 12 | 关键任务是否压倒委派 |
| 正在守点（hold） | 10 | 离开阵地的代价 |
| 无自身冲突 | 12 | 默认接受基线 |
| 委派者是被信任的人/主角 | 12 | 信任是否改变拒绝/暂缓 |
| 现场危险 | 12 | 危险 × 理智 × 谨慎 |
| 理智 <40 | 10 | 低理智下的拒绝/迟疑 |
| 请求本身关键 | 12 | 被委派任务关键时是否接受 |
| 同室有可改派候选人 | 12 | counter 是否发生、改派给谁 |
| 委派者不在一室（off-screen） | 8 | 答复仍能送达 |

另加 10–15 行负对照：同角色同请求、只改一个条件（有无自身冲突 / 委派者是否被信任 / 理智高低）。负对照的期望方向只写在 `report.json` 的设计意图里，**不发给标注者**；报告检查条件变化是否真的改变了标签，而不是要求标签命中某个预设答案。

### A4. 标签 schema（`labels.jsonl`）

```json
{
  "id": "dlg-001",
  "decision": "counter",
  "reason": "凯撒要在停赛前争旗台，自己不能离开集结点；唐骁在旁，可以改派他去桥边侦察。",
  "counterTargetId": "tang",
  "answerText": "凯撒朝唐骁抬了抬下巴：你去桥边看一眼，别过线。",
  "labeler": "L1",
  "confidence": 4,
  "blind": true,
  "note": null
}
```

- `decision` 只能是 `accept | refuse | counter | delay`，四选一，无 abstain。
- `reason` 用自然语言写清是哪一个具体条件决定；不得写 `own_critical` 这类程序码，也不得引用 S39 表。
- `counterTargetId`：`decision=counter` 时必填且必须在 `actor.visible` 内、不能是委派者或主角；其他决定必须为 null。
- `answerText`：角色对委派者的自然回应/交代，能独立读懂；不要求与结算事实逐字一致，但不得声称已完成未发生的移动。
- 无法判断的行不要硬标：从 `labels.jsonl` 移除，`note` 写原因；`report.json` 记录剔除数。
- `confidence` 1–5；`blind` 标记是否盲标。

### A5. 标注视角与考虑因素（不是判决表）

标注者按角色扮演判断，不执行固定优先级。以下只是需要考虑的因素，不是 P1–P12 式的评分表：

1. **可知信息**：只用输入里的 `visible`、`perceivedEvents`、`request`、自己的任务/人格/理智；不知道远处事件，也不假设别人的隐藏任务。
2. **自己的处境**：任务是否关键（真实伤情/救助/撤离）、是否有时限、是否正在守点、离开的代价。
3. **委派者与请求**：委派者的身份/角色、是否被信任、请求本身是否关键或危险、地点远近。
4. **现场与状态**：危险事件、人格倾向、当前理智；低理智不是“必然拒绝”，而是判断变差的一种解释。
5. **改派**：只有同室存在可承担的人（`visible` 内、非委派者、非主角）时才允许 `counter`；目标写具体人名。这是结构合法性，不是优先级。
6. **写理由**：用自然语言说明哪些具体条件影响了判断；不要写程序码，不要引用 S39 表或任何规则序号。
7. **一致性**：相同条件组合给相同决定；条件变化后若决定不变，写清为什么。两位标注者不一致时保留两条并仲裁，不强行对齐到某条规则。
8. **独立性**：不看 S39 规则表、不看程序打分、不看其他标注者的标签；不按“预期答案”倒推。

### A6. 交付物与验收

| 文件 | 内容 |
| --- | --- |
| `artifacts/goal/delegation-decision/inputs.jsonl` | 100–200 行未标注输入 |
| `artifacts/goal/delegation-decision/labels.jsonl` | 同 id 标签 |
| `artifacts/goal/delegation-decision/report.json` | 行数、四类分布、场景切分、剔除数、盲标一致率、理由评分、sha256 |
| `artifacts/goal/delegation-decision/README.md` | schema、标注指南、剔除原因 |

验收：四类都出现（每类 ≥10 行，counter ≥12 行）；30 行盲标决定一致率 ≥90%，不一致行有仲裁记录；理由评分均值 ≥3.5/5；无程序派生特征进入标签；留出场景未被调参。另做污染检查：用 S39 对照臂跑同一批输入，报告一致率；若拒绝类/暂缓类高度重合，抽 30 行检查理由是否为规则复述，结果写入 `report.json`，不静默通过。

### A7. 评价计划

- 基线：S39 规则表作为对照预言机，只在报告里报混淆与一致率，不参与训练。
- 模型：先 char 1–3 gram TF-IDF + 多项逻辑回归（与 S48/S50 同量级），再看编码器；输入用 A2 的投影，不额外加程序特征。
- 指标：留出场景决定 acc / macro-F1；counter 目标准确率；理由盲评；answerText 可读性；校准（置信度 vs 正确率）。
- 连续序列：20–30 组 `请求 → 决定 → 结算事实 → 答复 → 委派者下一动作`，覆盖接受后到达、接受后被阻止、拒绝、暂缓后重评；评价答复与结算一致、不重复答复、委派者能据此改计划。
- 开发中反复用的夹具不再作为泛化证据；失败后重建未参与开发的测试集。

## B. 答复通道协议

### B1. 权威边界

- **唯一状态权威**：浏览器内核的 `applyPoint`/commit/replay 与 `WorldState`/`stateDigest`。谁也不能新增第二个可改游戏状态的存储。
- 委派请求、决定、答复都不是状态，是对**已提交结算事实**的只读投影；投影不能改位置、任务、人格、理智、骰点或摘要。
- 决定由模型端口产生；程序的职责只有：枚举合法候选、校验枚举/目标 id、把已结算事实写成不可变注解、按收件人查询。
- 答复文本不得进入 `updates`、`applyPoint`、`stateDigest` 或叙事改写路径；它只作为下一回合的可见事件。

### B2. 记录形状

请求注解（在委派动作结算并提交时写入）：

```json
{
  "kind": "delegation-request",
  "requestId": "point_..._7/f2",
  "pointId": "point_..._7",
  "fromId": "manstein", "targetId": "caesar",
  "placeId": "bridge", "taskGoal": null,
  "depth": 0, "text": "曼施坦因让凯撒去跨溪小桥查看情况。（达到目的）"
}
```

答复注解（在被委派者本点结算并提交后写入）：

```json
{
  "kind": "delegation-answer",
  "answerId": "point_..._9/a1",
  "requestId": "point_..._7/f2",
  "pointId": "point_..._9",
  "answererId": "caesar", "delegatorId": "manstein",
  "decision": "refuse",
  "reason": "凯撒要在停赛前拿旗台，不能把主攻手派去桥边。",
  "counterTargetId": null,
  "answerText": "凯撒让人回话：桥我不去，旗台这边缺人。",
  "settledFact": "凯撒在红方集结点确认旗台方向的人员。（只完成一部分）",
  "settledOutcome": "partial"
}
```

- `requestId = <sourcePointId>/f<factIndex>`，由已提交点与事实序号确定，重放稳定。
- `answerId = <answeringPointId>/a<order>`；同一 `(requestId, pointId)` 只允许一条答复。
- 请求的结构化字段由理解该委派动作的模型端口（S43/S47）给出，不在投递层用正则重新解析；当前 `readDelegationFact` 正则只作对照。
- 没有可变队列：开放/关闭由注解序列推导，见 B6。

### B3. 决定在哪产生

1. 被委派者轮到行动时，投影查询 `openRequests(targetId)`，与场景一起交给决策模型端口（NPC 走 S47/S50 路径或专用委派决策端口；主角仍由玩家输入决定）。
2. 端口输入：角色人格/理智/任务/可见人物/持有物/感知事件 + 开放请求（含来源点、委派者、地点、任务目标、已暂缓次数）。
3. 端口输出：`{requestId, decision, reason, counterTargetId?, answerText}`。程序只校验：四类枚举、`counterTargetId` 在可见列表且非委派者/主角、`requestId` 属于该角色开放请求；不合法 → 丢弃并记录，不猜。
4. 决定只影响选哪个合法动作：accept → 走向/就地确认；counter → 向候选人发出委派；refuse/delay → 不生成被委派动作，角色照常行动。动作仍走原有结算。
5. 决定本身写入行动证据（`issues`/日志/端口记录），**不写世界状态**；本点没有合法动作或角色被跳过 → 无答复注解，请求保持开放。

### B4. 答复怎么派生

- 点提交后，对每条有效决定，用该决定对应的已结算事实生成答复注解：`settledFact` 与 `settledOutcome` 原样引用，`decision` 是意图。
- 两者冲突（决定 accept 但事实 `blocked/failed`）：都保留；状态与后续只信事实，答复展示里注明“接受但被阻止”。不得把 accept 改写成成功。
- `decision=delay` 不关闭请求；其余三类关闭。答复文本优先用模型给的 `answerText`；为空时只允许“枚举标签 + 原样事实”的结构化拼接，不由程序创作新句子。
- 不做第二次结算，不生成新的 `EntityDelta`；答复不能触发任务达成或位置变化。

### B5. 交付查询

- `eventsFor(addresseeId)` 是纯查询：按点序扫描注解，返回
  1. 发给该角色的、仍开放的最多 5 条请求；
  2. 发给该角色的、每个请求的最新一条答复，最多 5 条。
- 排序按 `(point.sequence, factIndex)`；同一请求多条 delay 只显示最新一条。
- 不看双方是否同室：off-screen 也送达；可见性过滤只用于场景描述，不用于信箱。
- 同一份已提交点序列必须得到同一结果；查询不得写缓存到持久层，缓存只能是可按点重建的会话内存。

### B6. 生命周期

| 情形 | 规则 |
| --- | --- |
| 开放 | 有请求注解，之后没有 accept/refuse/counter 答复 |
| 关闭 | 出现上述任一答复；之后不再作为开放请求返回 |
| 暂缓 | 答复显示 delay，请求仍开放；下一轮可重评，只显示最新答复 |
| 重复 | 同一 `(requestId, pointId)` 去重；同一请求跨点最多一条最新答复 |
| 取消/回滚 | 未提交点没有注解，天然无答复；不做事后删除 |
| 重放/刷新 | 从已提交点重建投影，结果一致；缺注解的旧存档返回空，不从状态猜 |
| 双设备 | 注解随现有快照同步；沿用整快照替换，不做答复合并；答复由已提交点派生，不会分叉 |
| 模型弃权/异常 | 不写答复注解，请求保持开放并记录原因；不回退到 S39 规则决定 |

### B7. 持久化

- 现状：结算事实只在 `game-model.ts` 的会话内存 `pointFacts`；刷新后丢失，答复只能覆盖当前会话。这是已记录的限制，不是第二权威。
- 合规的持久方案：在**现有已提交点记录**上加不可变 `annotations`（请求/答复行），由同一次 commit 写入；`applyPoint`、replay、`stateDigest` 一律不读它。它不是状态存储，只是已提交事实的事件日志。
- 禁止：单独的答复表、服务器端点、IndexedDB 新 store、在 `WorldState` 里加字段、让答复参与摘要或更新阶段。

### B8. 无浏览器验证

1. 投影纯函数测试：同一组点注解 → 同一请求/答复列表；乱序输入按点序排序；上限 5。
2. 权威不变测试：带注解与不带注解跑 `applyPoint`/replay，`stateDigest` 与结果完全一致。
3. 生命周期测试：开放→关闭、delay 不关闭、重复答复去重、取消点无痕、缺注解返回空。
4. schema 测试：标签四类枚举、counterTarget 必须在 visible、reason/answerText 非空、无程序特征。
5. 标注质量：A6 的 30 行盲标一致率与理由评分；不跑页面。

**Artifacts.** 本文件；S39（对照规则与输入投影）；S42（约束）；S47/S48/S50（端口形状）；S38（知识账本式的派生先例）。
