# S42 全局架构约束审计：程序不得承担理解、判断与生成

**约束（2026-11-29）.** 程序只负责确定性游戏机制：组件调度、行动顺序、骰点、结构校验、权限控制、状态提交、存档恢复。理解、判断、决策、生成由模型负责：行动理解、人物行为、行动结果、环境变化、任务演化、人格与理智变化、叙事内容与表达。现有程序方案可留在独立实验中作对照，但不得作为目标产品实现或长期回退；模型不足时研究任务拆分/输入表示/数据/预训练/蒸馏/规模/多模型协作；数据 Agent 提供独立语义标签，不得复现程序规则当金标。

## 违规组件清单

| 组件 | 承担的职责 | 违规形态 | 现角色 |
| --- | --- | --- | --- |
| `semantics/actions/structure.ts` | 行动理解：复合拆分、对象绑定、地点、依赖 | `splitSubActions` 逗号+顺序词；`CATEGORY_RULES` 动词表；`matchItems`/转移/放置正则；固定的 `dependsOn` 链 | 产品路径 + space 臂 |
| `micro/results.ts` | 行动结果与环境/去向/信息解释 | `destinationHint`、`environmentHint`、`informationHint`、失败/在场词表 | micro-only 产品路径 |
| `semantics/settlement/fact-destinations.ts` | 位置/移动/外貌/失败的语言匹配 | `MOVEMENT_WORDS`、`FAILURE_WORDS`、`APPEARANCE_WORDS`、`matchLocation` 后缀匹配 | 产品路径 |
| `semantics/settlement/fact-environments.ts` | 环境状态变化 | `EFFECTS` 动词→状态映射、`environmentPhrase` | micro-only 产品路径 |
| `semantics/settlement/projection.ts` | 哪些实体受行动影响 | 词表驱动的受影响集合 | 产品路径（部分确定性） |
| `semantics/settlement/updates.ts` | 位置/外貌/任务/子任务/人格/理智六阶段 | `programScenePositions`、`programEnvironmentPatches`、`programPersonality`、`programSanity`、程序任务/子任务路径 | micro-only 产品路径 |
| `micro/action-space.ts` | NPC 行为生成 | 固定候选模板（走向/查看/递给/守住/委派…） | space 实验臂 |
| `micro/action-policy.ts` | NPC 行动选择 | 程序打分与优先级 | space 实验臂 |
| `micro/protagonist.ts` | 主角决策 | 程序 accept/adjust/hesitate 规则与人格词表 | autonomy 实验臂 |
| `micro/delegation.ts` | 委派理解与决定 | `让X去Y查看` 正则；S39 计划中的规则决策 | 部分接线 |
| `micro/task-proposer.ts` / `micro/goal-verifier.ts` | 子任务提议、任务达成理解 | 程序分解条件、模板提议；模型只做支持分 | micro-only 产品路径 |
| `micro/personality-ledger.ts` + `programPersonality` | 人格变化决策 | 3 点阈值/6 点衰减完全由程序决定 | micro-only 产品路径 |
| `programSanity` | 理智变化决策 | 严重度词表与固定增量 | micro-only 产品路径 |
| `micro/continuation.ts` / `behavior.ts` / `judges.ts` | 继续/行为/判定中的程序策略 | 程序阈值与词表 | 产品路径的部分分支 |
| `micro/targets.ts` | 目标识别 | 规则目标解析 | 默认 targets=rule |
| `local/game-model.ts` 叙事门 | 叙事内容选择 | `supportNarration`/`gateBeat` 丢弃或挑选句子 | 视 narrationMode；需逐模式确认 |
| `local/prompt.ts` 叙事投影 | 叙事可见事实 | 按同室/主角过滤 | **允许**：权限/可见性；但不得按“写得好不好”挑选内容 |

## 合规的确定性组件

调度与组冻结（`controller.ts`/`schedule.ts`）、骰点准入、`transport.ts` 校验/提交/租约、`state.ts` apply/merge/replay/digest、持久化与恢复、ID 分配、知识账本（从已提交点推导状态）、POV 可见性过滤、schema/结构校验。这些不产生理解或生成。

已有模型端口（应扩大）：existence/extraction/judges/behavior/continuation/goal-verifier、micro results 头、action-space 的价值头（未上线）。它们是对照与替换的起点。

## 替换研究方案

1. **行动理解**（最高优先）：输入原句 + 世界实体/地点表；输出 `ActionStructure`（subActions、order、dependsOn、condition、negation、reference、intentChange、隐含目标、多对象）。方案：整体 seq2seq、多任务共享编码器、按字段专用头三臂对照；数据格式与数据 Agent 共同定义（含复合/条件/否定/指代/意图变化的困难样本）。验证：端到端执行结果（对象绑定、顺序、依赖），不是 flag 准确率。
2. **环境/外貌状态变化**：输入行动意图、对象属性、当前世界状态、结算结果；输出结构化的环境/外貌增量（entity、属性、旧值、新值、证据）。数据来自真实运行 + 对象属性表；独立标注。程序只做合法性校验与提交；`EFFECTS` 规则冻结为对照。
3. **NPC 行为**：候选生成模型（不是模板）+ 价值模型；记录未选候选与反事实；输入任务/知识/场景/历史，输出行动与多步计划；验证多样性、任务推进、重复率、失败后策略变化、协作/委派。
4. **主角决策**：输入意图、人格、理智、任务、知识、身体状态、近期经历、现场；输出五类决定 + 保留/说明意图；数据由数据 Agent 独立标注；真实运行验证五类都能合理出现。
5. **任务/子任务**：提议模型 + 验证模型；跨回合、多条件、时间约束；结构化守卫只管父子/归属合法性；独立标签。
6. **人格/理智**：变化决策由模型给（依据、方向、幅度、历史）；程序只提交合法记录与执行游戏规则定义的时间衰减；连续行为验证其作用。
7. **叙事**：模型选择内容与表达；程序只提供已验证事实、结构化事件与权限/可见性；不再按支持度丢句或改写。

## 对照臂候选空间实测（2026-11-29，`smoke-candidates2-space-extra6`）

79 次决策、每次 5 个候选、共 12 种动词；求助 60、报告 59、询问 55、查看 52、检查 52、提醒 46、走向 27。38/79 次 top1 与 top2 分数相同（平均差 1.05），排序在并列时由顺序决定；qin 有 4 次、fingel 有 3 次重复同一 top 签名。这证明对照臂的候选空间窄、社交动词过多、平局任意——是需要用生成模型替换的实证，而不是继续扩展模板的理由。

## 分阶段

- **P0（立即）**：冻结全部词表/正则/模板（不再新增同义词或场景特判）；在代码与证据中标注“对照臂”；新失败案例写入能力测试与数据需求，不改规则。
- **P1**：行动理解 + 环境/外貌增量模型；与数据 Agent 定 schema 与独立测试集；程序基线并列报告。
- **P2**：NPC 行为生成与价值、主角决策模型；真实运行对照直接控制/程序臂。
- **P3**：任务/子任务、人格/理智模型；连续序列与跨回合验证。
- **P4**：目标产品臂移除程序实现，仅保留实验对照；验收看真实游戏中的输入→决定→NPC 行动→结算→任务进展→状态变化。

## 数据需求（给数据 Agent）

- 行动理解：自然输入 × 结构化 `ActionStructure`，复合/条件/否定/指代/意图变化/隐含目标/多对象/依赖各切片；独立测试集另建。
- 环境/外貌：行动 + 对象属性 + 前状态 → 后状态增量，含失败/部分成功/无变化反例。
- NPC 行动价值：未选候选、反事实、多步计划；不得用结算成功标签代替价值标签。
- 主角决策：五类决定 + 意图保持/改变原因的人工标签。
- 人格/理智：连续序列的模型判断与依据，独立于 S36/S37 的程序规则。

## 迁移状态（2026-11-29）

已建模型端口：行动解析（S43，`actionParser`）、理智（S44，`sanityModel`）、人格（S45，`personalityModel`）；消息/知识侧已有知识账本与 POV 投影（S38）；NPC 候选记录与 ε 探索（S30b）。这些端口的程序路径均改为记录在案的对照，等待数据/训练。

仍只有程序实现：NPC 行为生成（模板候选）、行动价值（规则打分）、环境/外貌变化（`EFFECTS`）、任务/子任务决策、叙事内容选择。对应数据需求见 S40/S43/S44/S45 与 S41。

**Artifacts.** 本文件；S40/S41；代码对照臂标注在后续提交中完成。
