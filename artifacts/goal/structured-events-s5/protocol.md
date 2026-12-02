# S5 逐事实结构化事件：管线接入（预登记，2026-12-02）

## 问题

结算模型（results 任务）的 JSON 已按事实输出 `facts[]`，每行带 `text`/`memberIds`/
`actorId`/`targetId`/`action`/`outcome`；`judgments[]` 也带每成员方向。管线随后做两件事：

1. `normalizeResults` 把逐事实行压成 `Record<memberId, text>`（同成员事实用换行拼接）；
2. 事件端 `buildPointEvents` 用 `readOutcomes(text)` 重新解析文本标记。

后果：同成员多事实只能得到一个事件与一个方向；真实 10 回合证据中 1/105 条事件因此取到
首个标记（`point_round_23_1` 的路明非：达到目的 + 只完成一部分 → achieved）。子行动事件
共享成员级结果也是同一原因。

## 假设

模型输出端已经有逐事实方向，**不需要改提示词或 schema**；把逐事实结构化行送进事件构建器，
就能让事件方向与复合事实一致，且不改变世界状态。

## 方案

- **A（对照）**：现行文本标记解析（`readOutcomes`），2026-12-02 的 119 条事件/18 点为已录对照。
- **B（实验）**：结果任务输出同时携带逐事实行（`{results, facts}`，旧输出形状仍接受）；
  controller 按 group 暂存事实行，`buildPointEvents` 优先用事实行：
  - 每事实一条事件，`occurred/goalOutcome` 由 `outcome` 映射：
    completed→yes/achieved、partial→yes/partial、failed→yes/failed、
    blocked→blocked/failed、unaffected→yes/no_change；
  - `sourceFactId` 仍按成员行号 `fN` 绑定（任务核验器不变）；
  - 动作类别/对象/目标/去向仍取行动泳道；去向只挂到该成员的首条事实事件（保持现有位置行为）；
  - 无事实行时回退现行文本解析（脚本模型、旧存档、micro 输出）。
- 仅在 `?events=1` 臂生效；默认开关与提示词不动。

## 数据与评价

- 单测：复合事实两事件且方向不同；outcome 映射全覆盖；无事实行回退；`sourceFactId` 绑定；
  现有 events/acceptance 测试不变。
- 真实页面：10 回合 events 臂重跑（`turns-10.json`，默认旁白臂）。
- 判据（全部满足才算通过）：
  1. 最终 `stateDigest` 与 2026-12-02 基线相同（`2797bf8f…`）；
  2. `eventIssues` 为空；
  3. 事件总数 ≥ 119（每事实一条，不低于按成员压缩的数量）；
  4. 复合成员（`point_round_23_1` 路明非）出现两个方向不同的事件；若模型只写一条
     成员级 fact，该条记为“未验证/模型未拆分”，不计通过；
  5. 逐回合可读正文 <60 s，整回合 <300 s。
- 失败处理：任一不满足则回退到文本解析并记录原因；若问题是模型未给逐事实 outcome，
  再进入 S5 后半（模型输出端 schema 调整），不靠文本规则补。

## 不做

- 不改 results 提示词、JSON schema、模型权重；
- 不加新的文本匹配规则；
- 不切默认 `?events`，不合并主干。

## 实跑观察（2026-12-02）

1. **首跑**（`real-10turn-s5-facts-20261202.json`，构建缺 `settledFacts` 委托）：事件全走子动作/文本，119 条；stateDigest 与基线一致。仅作控制组。
2. **配对跑**（`real-10turn-s5-paired-20261202.json`）：事实行已进构建器——无子动作成员走事实分支（如 `ev_group_25_nono_1`，fact outcome blocked→failed）；lu 的 2 个子动作只拿到 1 条 fact，数量不匹配走文本标记，而该轮 fact 没写标记 → 事件 `unknown/unjudged`，其去向（lu→shed）被“achieved 才生效”的门禁挡掉。121 条事件、eventIssues 0、stateDigest 与基线一致、t7 正常。
3. **成员级回退跑**（`real-10turn-s5-memberdir-20261202.json`）：**通过全部判据**——COMPLETED、10/10、failures 0；最终 `stateDigest` 与基线一致（`2797bf8f…`，sa1 的去向进门禁未改变状态）；119 条事件 / 18 点、eventIssues 0；`point_round_23_1` 的路明非得到两条方向不同的事件（sa1 achieved 带去向 lu→shed/slot_counter，sa2 partial）；t7 problems 空（accepted 12.1 s，done 71.3 s）；t6 刷新恢复 history 5→6。该轮模型对 lu 写了两条 fact，配对生效。
4. **模型行为**：Qwen3-0.6B 在多数成员上只写 1 条 fact（即使 action lane 冻结了多个子动作），提示词已要求“按实际发生的子动作分别写”；逐子动作方向要模型遵守该要求，或在输出端 schema 约束（S5 后半）。
5. **证据**：harness 现记录 `calls[].facts` 与 `submission.settledFacts`（`6db71576`），后续可从证据文件直接核对逐事实方向。

## 后续实验（未开始）

**问题**：0.6B 在多子动作成员上常只写一条 fact（3 次跑中 2 次），逐子动作方向不稳定。
**候选**：动态结果 schema——当成员冻结了子动作时，`facts.minItems` 取各成员 `max(1, 子动作数)`
之和（JSON 语法层施压），提示词不变；URL 臂 `?factsPerSubAction=1` 隔离，默认不动。
**对照**：现行 schema。
**评价**：子动作与 fact 数匹配率、事件方向与文本/判断一致率、stateDigest 与基线一致、
eventIssues、耗时；先 2–3 回合小批验证，再 10 回合。
**判据**：匹配率 ≥0.8 且 stateDigest 不变、无新校验异常，才谈默认；否则记录模型能力不足，
转专用 results 模型/训练数据方向，不改文本规则。
