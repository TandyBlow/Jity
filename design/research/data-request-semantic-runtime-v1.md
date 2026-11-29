# 语义数据需求 v1：运行时投影上的独立标注

**背景.** S48–S52 的模型在数据 Agent 的分布内留出上可用（主角决策 0.80、理智 update 0.761、NPC 排序 0.714、子任务有效性 0.976），但页面运行时输入是结构化状态投影，与训练集的自由文本条件不同：S48 五类分数绝对值 ≤0.12，S50 排序分数 −0.05…0.10，S52 的 T59 场景是长篇叙述。共同缺口不是模型结构，而是**运行时投影上的独立标签**。物品位置（S51）则完全没有标签。

以下请求都要求：助手独立标注、程序只校验结构与切分、训练/独立测试分开、测试集不参与开发。

## 1. 物品位置（S51，最高优先）

- 200–300 个真实回合，覆盖：拿起/携带/放置/递交/放回、容器与槽位、单物品/多物品、两角色同点移动同一物品、部分成功/失败/受阻。
- 每行：回合 id、世界、行动文本、行动结构（itemIds/subActions）、结算事实、`WorldState` 中的物品起始位置、最终位置 `{itemId, containerId, slotId}`、结果标记。
- 独立测试另建；用于训练结果/位置模型，再用两段移动或双组移动在页面触发冲突 first-wins。

## 2. 主角决策（S48）

- 40 个场景 × 5 个条件变体，条件字段从真实页面可取：人格文本、理智数值、pending 任务目标、可见事实/知识、经历；同一 input 五种 decision 各一。
- 现有 `decision-grid` 的条件是自述文本；新集用页面投影格式，便于测真实输入的分布。
- 独立测试按场景分组。

## 3. 理智变化（S49）

- 300 行：角色基线（人格、当前理智、关系）+ 结算事实（真实事实串）→ update yes/no、delta 区间与不确定度；覆盖死亡、解除压力、累积、恢复、普通失败。
- 幅度用区间+不确定度，不要求精确值；独立测试另建。

## 4. NPC 候选排序（S50）

- 100 个真实页面状态，每状态取程序枚举的 3–4 条合法模板候选；助手按合理性/可执行性/任务收益/风险排序并给选择；独立测试另建。
- 现有 `npc-value` 的候选是自由行动文本，模板候选分布不同。

## 5. 子任务提议（S52）

- 200 个真实回合中的程序提议（含 valid/restatement/wrong_owner/parent_conflict），助手独立判定；测试集按世界/场景另建。
- 用于检验 T59 模型在真实提议上的迁移，并决定是否把判定接入任务账本。

**交付.** JSONL + 每集 README（字段、计数、切分、盲标协议、sha256）；路径放在 `artifacts/goal/<name>/`，与现有数据一致。语义侧只消费，不修改数据；发现标签问题时回报，不按单条样本改模型。

## 物品位置种子输入（2026-11-29）

`artifacts/goal/item-positions/runtime-inputs.jsonl`（5 个真实回合：携带、放置、拿起/放回）已导出：玩家输入、结算事实、结构化行动、观测到的前后物品位置。`observedAfter` 是当前系统输出，**不是标签**（S51 中它是错的）；请按事实/世界初始状态给出物品的真实 final position，并对连续回合给出正确的 before/after。第 2 项起的其余集仍按上述格式新采。

## 主角决策种子输入（2026-11-29）

`artifacts/goal/protagonist-model/runtime-request.jsonl` 已有 5 行运行时投影（同一输入「我直接冲进庭院。」× no_gear/injured/danger_known/prove/ready 五个条件），字段是真实人格文本、理智 43、5 个 pending 任务目标、由条件旗标生成的 visibleFacts、history 空；无 decision/reason/模型分数，README 记录盲标规则与来源哈希。请按输入+五字段独立标注 accept/adjust/hesitate/refuse/delay 与理由；不要打开源证据（里面含程序决定）。先用这 5 行校准 S48 的 top-1 与 margin，再扩到 ≥40 行并捕获 recentEvents/history。

## 委派与 told 知识请求

- 委派决策：见 `S59-delegation-label-request-and-answer-protocol.md`。100–200 行未标注输入（场景组 × 条件变体），标签 accept/refuse/counter/delay + 理由 + counter 目标；80/20 场景分组、30 行盲双标；不得复述 S39 规则表。
- told/read/heard/delegation 知识的产出协议见 `S58-told-knowledge-protocol.md`：results/task 模型输出结构化 `knowledge[]`，程序只做 id/角色范围校验；该字段的模型输出能力仍需评测与数据。

## 盲结局与自然解析请求表（2026-11-29）

- `artifacts/goal/action-value-v1/blind-outcome-sheet.jsonl`：120 行任务动作（40 achieved/40 partial/40 failed+blocked 抽样），字段只有 actor/actionText/taskGoal/scene，无结算标签、无 outcome；请数据 Agent 独立标注任务进展 advanced/partial/none，并做 30 行盲双标，报告与结算标签的 kappa/每类 P/R。
- `artifacts/goal/parse-v1/data-request-natural.jsonl`：180 行自然输入，四个切片 condition/intent_change/negation/reference 各 45，含 worldId、context（地点/在场/可见物品/相邻地点/事实）与 requiredFields，无标签；请按 S43 ActionStructure 字段独立标注（复合/条件/否定/指代/隐含目标/意图变化），测试集按世界/场景另建。
- 对应协议分别见 `S59-delegation-label-request-and-answer-protocol.md`（委派）与 S48/S43 的字段说明。

## 委派决策种子（2026-11-29）

- `artifacts/goal/delegation-decision/inputs.jsonl`：46 行未标注（4 个真实委派请求 × 11–12 个单条件变体），含 actor 场景/任务、request/from 字段、place/path、时间，以及 `source`（file/turn/point/sha）。无 decision/reason/counter/answer 标签。
- **标注时必须去掉 `source`（尤其 `source.variant`）**；42 行是受控条件变体，不是真实送达记录，baseline 才对应真实 delivery。`fromRole=null`、`perceivedEvents` 仅 danger 变体有真实子句、`request.depth` 假定 0（证据无 counter 链）。
- g1/g3 的 `09-acceptance.json` 当前未入库但哈希记录在 `source`；标签视图不依赖原文件。

## 任务 deadline 抽取（S60）

- 200–300 条任务目标（含「结束前/日落/N 分钟后/明天中午前/守到天黑」等表达）+ 当前世界时间/事件日历 → 具体 `WorldTime`（dateTime + instantOrdinal），独立标注；测试按世界/场景另建。
- 内核已在 `applyPoint` 执行结构化 deadline（S60）；本请求只补「从目标文本得到 deadline」的模型/数据，不用程序词表。
