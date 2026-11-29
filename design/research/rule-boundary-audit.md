# 全局规则边界审查：程序退出开放语义、决策与创作（2026-11-29）

**约束.** 程序只负责确定性机制：调度、行动顺序、骰点、结构校验、权限、状态提交、存档
恢复。理解、判断、决策、生成由模型承担。禁止关键词、正则、词表、固定句式、枚举行为、
场景特判承担上述职责。既有程序方案可留作独立实验对照，不得作为产品实现或长期回退。
模型不足时研究拆分、输入表示、数据、预训练、蒸馏、规模与协作，不扩大规则。

**方法.** 两路只读扫描：浏览器产品路径（`frontend/src/lib/world-engine/**`、
`frontend/src/app/world-local/**`、`frontend/scripts/**`），以及 Python/历史栈与数据
脚本。按“职责是否确定性”分类；实验开关（`?micro=1`、`?candidate=rules`）单独标注。

## 一、产品默认路径中的违规（优先替换）

| # | 位置 | 职责 | 违规点 | 替代研究 | 验证 |
| --- | --- | --- | --- | --- | --- |
| 1 | `local/game-model.ts:523,546` | 行动理解/目的地 | 移动动词正则决定是否问模型；单地点名覆盖模型选择 | 结构化行动解析模型（intent/target/destination + schema），目的地只用注册 id；删除名字覆盖 | 改述集目的地 exact match；否定/未移动反例；与正则对照 |
| 2 | `local/game-model.ts:919,932` | 逐 beat 正文 | 模型失败时程序写场景/动作句；N89 已把默认路径改为不发布，代码仍留对照 | 失败返回空/显式错误或专用重试写手；禁止程序成文 | 故障注入断言无程序句进入提交；状态隔离测试 |
| 3 | `local/game-model.ts:1104,1107` | 结果/NPC 反应 | 硬编码“没有新结果/对方没有反应” | 结果与反应必须由模型给出；失败是未提交错误 | 无 fallback 产生 delta；状态摘要对比 |
| 4 | `local/game-model.ts:1318,1333` | 正文筛选 | `CLAIM_WORDS` 按伤/血/接触词删句 | 句级 entailment/审查模型；结构化事实替代正文巡查 | 人工句-事实对 P/R；改述误删率 |
| 5 | `runtime/narration-alignment.ts:89,594` | 正文门禁 | `EVENT_VERBS` 判事件/施动/方向并裁剪 | 审查/NLI 头；数字/注册名/位置保留为结构检查 | 人工标签一致率；改述 FPR；仅结构检查消融 |
| 6 | `local/semantics/actions/structure.ts:41,93,127` | 行动解析 | 动词表 + 正则 + 最长重叠切子行动/物品/目的地 | 结构化 action parser（seq2seq/token 分类 + schema + 注册 id） | 冻结行动集字段 exact/F1；歧义弃权校准 |
| 7 | `local/semantics/actions/candidates.ts:28` | NPC 行为 | 模板生成“走向/查看/救助”候选 | 行为策略模型输出 intent/action；模板仅评测脚手架 | 人工合理性/合法性；产品零模板文本 |
| 8 | `local/semantics/actions/index.ts:363,493,525` | NPC 决策/反应 | 模型复制任务目标时程序替换模板行动；失败变“没有反应” | 约束 schema 的模型行动/反应；失败显式报错或交还玩家 | 状态中无程序行动；人工评分 |
| 9 | `local/semantics/settlement/updates.ts:40,56,60,1795` | 位置/移动结算 | `MOVEMENT/FAILURE_WORDS` 解析正文决定移动并跳过模型 | 位置阶段模型输出注册地点/slot；程序只应用 | move/no-move F1、目的 exact、否定注入 |
| 10 | `local/semantics/settlement/fact-environments.ts:44` | 环境变化 | 动词→状态短语表直接改环境 | 环境变化模型预测 (entity,state)；程序校验 id/房间 | 环境变化 F1；无模型不产生变化 |
| 11 | `local/semantics/settlement/fact-informations.ts:42` | 信息读取 | 最长公共 n-gram 选外观子句决定“读到什么” | 检索已提交外观 + 抽取模型；程序只验 verbatim 证据 | 子句选择准确率；零非原文内容 |
| 12 | `local/semantics/settlement/results.ts:1327,1335,1394` | 结果措辞 | `sanitizeFactText` 用机制词/完成声明正则改写模型事实 | 模型返回结构化 fact/outcome；程序校验 schema/实体并带反馈重试 | schema 合规；被程序改写事实数=0；矛盾率 |
| 13 | `local/semantics/settlement/projection.ts:43,50` | 任务影响范围 | `TIME_WORDS`/名字匹配决定哪些任务受影响、其余不变 | 模型对 (fact,tasks) 判影响；程序只记账 | 影响任务 P/R；静默 unchanged 计数=0 |
| 14 | `local/narration-quality/review.ts:442,610,718` | 正文主观审查 | 2.5k 行词表判内心/理智语气/人格复述/道具 | 训练 critic/reward 或 LLM rubric；程序只留结构项 | 与人工评分相关；结构项分离 |
| 15 | `local/narration-quality/gate.ts:47` | 正文放行 | 启发式 finding 组合决定 accept/hold/regenerate | 校准的模型 critic 阈值或人工；程序只拦硬结构失败 | accept/reject P/R；金标误拒率 |
| 16 | `local/narration-candidates/best-of-n/select.ts:47` | 候选选择 | 覆盖率/重复/回声排序选正文 | 模型 reranker/reward；程序只在同分时确定性 tie-break | 与人工选择胜率；排序相关 |
| 17 | `local/semantics/settlement/projection.ts` / `updates.ts` 的 `source:'program'` 回填 | 结算缺省 | 模型缺失时程序补 delta | 模型重试/弃权/显式错误；程序只提交模型结果 | 程序回填计数=0；真实会话状态不变量 |
| 18 | `runtime/committed-narration.ts:150,169`；`runtime/rule-session.ts:116,139` | `/world` 规则页正文 | 模板句选择并决定模型文本是否替换 | 仅作旧页对照；产品 `/world-local` 不接 | 产品路由无引用；页面验收 |

实验开关内、可留作对照但不得进产品默认路径：`micro/targets.ts:31`、`micro/reaction.ts:29`、
`micro/task-progress.ts:76`、`micro/task-proposer.ts:52`、`micro/results.ts:22`、
`micro/continuation.ts:57`、`rules-narration.ts:97`、`narration-quality/lexicon.ts`。
N89 已把程序正文改为 control-only（`allowProgramNarration` 默认 false）。

## 二、Python/历史栈中的同类实现（非产品路径，但不得作权威或标签源）

| 位置 | 职责 | 处置 |
| --- | --- | --- |
| `backend/app/services/agents/examiner.py:18-42,90-166` | 正则解析自由行动并判 PERMISSIBLE/BLOCKED | 历史 CAMP；隔离为对照，不接产品 |
| `backend/app/services/game_state/inference.py:41-89`；`manager.py:79` | 关键词触发世界事实并写入状态 | 历史；删除/隔离，事实抽取只留模型+证据 |
| `backend/app/services/commit_turn.py:195-301` | 名字/依据子串判 grounding，422 拒绝 | 历史 oracle；保留 ID/证据结构校验，语义交模型 |
| `backend/app/services/evaluation.py:15-40` | 连贯/设定/创意/可控等启发式评分，creativity 硬编码 4 | 只作旧评测；新评测用人工/模型 rubric |
| `backend/app/services/health_monitor.py:62-94`；`campaign_context.py:155-213` | 阈值判节奏/张力/线索并写指导 | 历史；不得作为叙事判断 |
| `backend/app/services/memory/state_extractor.py` | 3,600 行手写中文语义解析 | 仅测试引用；删除或隔离研究 |
| `backend/app/services/scripted_story.py:29-46` | 关键词匹配预设剧情 | 无调用点；删除 |
| `backend/app/services/campaign_anchors.py:122-171` | 程序发明动态锚点/地点子串匹配 | 历史；改作者锚点或模型提案+类型条件 |

## 三、数据标签：程序规则不得冒充开放语义金标

| 数据 | 标签来源 | 处置 |
| --- | --- | --- |
| `prose-defects` 714 受控 + 112 真实 | `check_freetext` 词重叠/词表/正则 | 只作结构基线；N89 实测受控可学但真实 OOD 不迁移；T50 自然复杂错误补位 |
| `narration-selection` | 早期 coverage 银标 1174 keep | 已重标 217 回合：161 assistant-independent + 56 authored；`rows-silver` 仅对照；`rows.jsonl` 0 coverage-silver |
| `injury-v1` | 助手撰写 + 360 条盲标（self 0.986） | 训练/开发；规则只作基线 |
| `open-action` / `npc-value` / `decision-grid` / `narration-planning` / `continuity` / `expression` | 助手独立撰写 | 训练种子；待第二轮盲标 |
| `narration-teacher` 4B 行 | 4B 生成 + 助手 229 条逐条复核（188 accept） | SFT target；不是语义金标 |
| `subtask-contract` / `personality-contract` / `sanity-contract-v2` | 程序结构验证 | 结构约束/对照；开放语义需另标 |
| `npc-actions` / `support-hardneg` | 程序解析/匹配 | 硬负例/对照，不作金标 |
| `check_freetext` / `check_natural` / `sanity` 规则 | 程序 | 仅基线、夹具、对照臂 |

## 三·五、违规 → 数据 → 验证映射

| 违规组件 | 替换所需数据 | 已有数据 | 验证 |
| --- | --- | --- | --- |
| 移动正则/地名覆盖、action structure、targets | 开放行动、目标、目的地 | `open-action/` 120；`targets-corpus`（旧，控制） | 字段 exact/F1、否定/条件切片 |
| 结算位置/外观/环境/信息/结果 | 结构化 delta 与证据 | `env-change/` 120；`injury-v1/`、`danger/`；T46/T50 审查 | 每阶段 exact、程序改写数=0 |
| NPC 候选/反应/任务进展 | 同状态多候选、决策条件矩阵、任务演化 | `npc-value/` 100；`decision-grid/` 120；`task-evolution/` 64 | 人工 choice/合理性、条件敏感性 |
| 人格/理智 | 是否更新、幅度、恢复 | `psyche-transition/` 120；`injury-v1/` 360 | update 一致、区间 P/R |
| 叙事选择/规划/表达/审查 | 单位选择、规划、分型表达、复杂错误 | `narration-selection/` 217；`narration-planning/` 80；`expression/` 113；`continuity/` 64；`prose-complex/` 120 | 选择 P/R、order 一致、分类型 rejectR |

## 四、分阶段替换

**阶段 0（已完成/进行中）**：本清单；N89 程序正文 control-only；数据侧独立重标选择；
T50 自然复杂审查数据。

**阶段 1（研究/数据）**：为每个能力建独立数据与评价切片：行动解析、目标/目的地、结算
（位置/外观/结果/环境/信息）、任务进展、NPC 行动/反应、人格/理智、叙事选择/规划/
表达/审查。每项同时保留规则基线，报告分片指标而非总通过数。

**阶段 2（模型端口，默认关）**：在 `LocalGameModel` 增加按能力的模型端口与 schema；
程序只校验 id/枚举/范围/权限/状态不变量。与规则臂在未见世界、真实会话、独立测试上
对照；未达阈值不进默认路径。

**阶段 3（切换与删除）**：默认路径不再调用语义规则；规则脚本移出产品目录，只作
oracle/回归夹具。模型失败显式报错/重试/交还玩家，不写假正文、不补假 delta。保留游戏
能力，不以删功能规避。

## 五、验证矩阵

| 能力 | 数据 | 指标 | 独立集 |
| --- | --- | --- | --- |
| 行动/目标/目的地 | `open-action`、真实输入 | 字段 exact/F1、弃权校准、否定/条件切片 | 新世界 + 新动作 |
| 结算四阶段 | 真实会话 + 作者场景 | 每阶段 exact、状态不变量、程序改写数=0 | 未参与开发的会话 |
| NPC 行动/反应 | `npc-value`、`decision-grid` | 人工合理性/合法性、choice 一致 | 新角色/新处境 |
| 人格/理智 | `injury-v1`、T29/T31 | 分片 P/R、真实转移对照 | 新事件类型 |
| 叙事选择/规划/表达 | T48/T49、`continuity`、`expression` | 选择 P/R、规划一致、人工多维 | 新会话/新世界 |
| 正文审查 | T46 结构、T50 语义 | 分类型 rejectR/acceptR、人工 κ | 真实臂输出 |

## Caveats

- 行号是 2026-11-29 审查时快照；并发提交可能移动。
- 部分组件受实验开关保护；本表标了默认路径与对照臂，严重度取决于是否计划发布。
- 未逐行读完 `review.ts` 2.5k 行、全部测试/夹具与 174 个 `frontend/scripts`；存在遗漏
  风险，下一轮按目录补扫。
