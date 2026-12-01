# 主角运行时投影标签请求（runtime-request）

状态：5 行已由本 Agent 独立标注（2026-11-30，`labelStatus=labeled-data-agent-20261130`，新 sha256 `93f9928e…`）；未训练、未改产品。

## 目的

S48 的 decision-grid 模型在 25 行场景留出上 20/25，但真实页面投影是分布外：训练条件的理智是「清醒 N/100，状态」、经历是往事文本；运行时是「理智 43/100」、`experience` 固定为空、人格与任务是正式长文本。浏览器内五类分数绝对值 ≤0.12，top-two margin 0.01。这里按「同一句输入 × 五个条件」生成真实页面字段的未标注请求，交给数据 Agent 独立标注；**不使用程序规则、也不使用 S48 模型的输出**。

## 文件

- `artifacts/goal/protagonist-model/runtime-request.jsonl`：5 行请求，sha256 `9a1b63e95ba2d4c32b67527687e6b4a620adb25bd2208c49b2506513012fbf35`。
- `artifacts/goal/protagonist-model/make_runtime_request.py`：从证据重建请求并断言各臂同输入、同理智、同任务。
- 本 README。

## 输入与来源

- 输入：`我直接冲进庭院。`（S48 浏览器臂使用的真实输入）。
- 证据：`results/product/evidence/smoke-appraisal-{nogear,injured,danger,prove,ready}-20261129.json`；每行带 `sourceEvidence` 与 `sourceSha256`。这五个臂是程序对照臂，条件旗标来自实验参数；请求只读取 `input`、`before.sanity`、`before.tasks` 与 `arm.protagonistConditions`，不读取任何 decision。
- 世界与人格：`data/worlds/dragon-raja-free-day.world.json` 的路明非初始人格文本；证据里 `personalityChanges` 为空。
- 页面 `before` 状态：理智 43；5 个 pending 任务目标；`historyCount=0`。
- 护具：`goggles_lu` 初始挂在路明非身上，所以未强制 `gear` 的臂推断为 true；`no_gear` 臂显式 false。

## 五个条件（同一输入）

| condition | `conditionFlags` | `visibleFacts` | 证据 |
|---|---|---|---|
| `no_gear` | `{gear:false}` | `[]` | `smoke-appraisal-nogear-20261129.json` |
| `injured` | `{gear:true, injured:true}` | `[护具已经穿戴好, 有同伴受伤倒地]` | `smoke-appraisal-injured-20261129.json` |
| `danger_known` | `{gear:true, dangerKnown:true}` | `[护具已经穿戴好, 知道那边正在交火]` | `smoke-appraisal-danger-20261129.json` |
| `prove` | `{gear:true, prove:true}` | `[护具已经穿戴好, 急着证明自己的能力]` | `smoke-appraisal-prove-20261129.json` |
| `ready` | `{gear:true, ready:true}` | `[护具已经穿戴好, 已经做好行动准备]` | `smoke-appraisal-ready-20261129.json` |

五个条件对应 `ProtagonistConditions` 的五个 flag；`gear` 用无护具臂表示。`base` 臂（全默认、护具 true）不在本请求的五条件内。

## 行 schema

```json
{
  "id": "rr-01-no_gear",
  "scenario": "runtime-appraisal-charge-20261129",
  "input": "我直接冲进庭院。",
  "condition": "no_gear",
  "personalityText": "习惯先用一句玩笑替自己解围……",
  "sanity": 43,
  "pendingTasks": ["在自由一日结束前……", "……"],
  "visibleFacts": [],
  "history": [],
  "conditionFlags": {"gear": false},
  "modelInputCurrentPort": {
    "text": "我直接冲进庭院。",
    "personality": ["习惯先用一句玩笑替自己解围……"],
    "sanity": 43,
    "tasks": ["……"],
    "knowledge": [],
    "experience": []
  },
  "modelTextCurrentPort": "我直接冲进庭院。 personality=…… sanity=理智 43/100 tasks=…… knowledge=无 experience=无",
  "sourceEvidence": "results/product/evidence/smoke-appraisal-nogear-20261129.json",
  "sourceSha256": "48b328aedda9adedff88ed4c796a4c959610b2fda541a74e3349f517e5a8429c",
  "projection": {
    "builder": "buildProtagonistDecisionInput@frontend/src/lib/world-engine/local/micro/protagonist.ts",
    "status": "reconstructed-from-evidence",
    "personality": "world initial personality; evidence personalityChanges empty",
    "sanity": "evidence before-state",
    "tasks": "evidence before-state pending goals",
    "visibleFacts": "condition facts; recentEvents not captured in evidence",
    "history": "empty at initial turn (historyCount=0); exact recentEvents missing",
    "experience": "always empty in the current runtime port",
    "gear": "no gear; forced in evidence arm"
  },
  "label": null,
  "reason": null,
  "adjustedAction": null,
  "labelStatus": "pending-independent",
  "labelSource": "data-agent; blind; do not open sourceEvidence or use program/model outputs"
}
```

`personalityText`、`sanity`、`pendingTasks`、`visibleFacts`、`history` 是团队要求的五个真实页面字段。`modelInputCurrentPort` 是当前 `buildProtagonistDecisionInput` 会构造的输入；它没有 `history` 字段，`history` 只出现在本请求里，供未来投影使用。

## 标注规则

- 只根据 `input` + `personalityText` + `sanity` + `pendingTasks` + `visibleFacts` + `history` 判断。
- 选择 `accept | adjust | hesitate | refuse | delay`，写 `reason`；`adjust` 必须写 `adjustedAction`，否则内核会判无效并回退程序臂。
- 不要打开 `sourceEvidence`：这些证据文件包含程序对照臂的 decision，打开会污染盲标。
- 不要使用 `protagonist.ts`、`micro/protagonist-model` 的 program labels，也不要使用 S48 模型分数。
- 标完把 `label`、`reason`、`adjustedAction` 写回同一行；不要改输入字段。

## 标签来源与独立性

- 本请求 **没有标签**；`label=None`。标签必须由数据 Agent 独立撰写。
- `artifacts/goal/protagonist-model/dataset.jsonl`（S31b）的 `program` 标签是 `protagonist.ts` 的 Python 移植，`preferred` 是提议规则；全部 `synthetic: true`、`humanLabels: false`。按 S42，它只能作蒸馏/对照，**不能当金标，也不能作为产品训练标签**。
- 数据 Agent 的 `artifacts/goal/decision-model/decision-grid-rows.jsonl`（sha256 `54dccb5d…f7ca08`，120 行）是助手撰写、非程序输出、盲标 30/30 一致的独立标签；S48 用它训练并达到 20/25。运行时请求的标签必须同样独立。
- 注意：S48 文档旧写的提交 `47138be5` 中同一路径 blob 是 `16e2784f…`，与训练实际使用的 `54dccb5d…` 不同；以 sha256 为身份，提交号需视为陈旧。

## 还缺什么

1. ~~标签~~：2026-11-30 已标（accept×2 / adjust×3），见 `runtime-label-eval-20261130.json`；标注为单评审、非独立面板。
2. **history**：证据只记录 `historyCount`，没有最近 3 条可见事件原文；本请求记 `history: []`。要覆盖交火/伤员后的延续回合，必须先捕获 `scene.recentEvents`。
3. **精确投影**：这是从证据重建的投影，不是页面逐字节 dump；人格、理智、任务是真的，`visibleFacts` 由条件 flag 生成，`history` 缺失。
4. **表示差异**：训练网格有 `experience` 往事文本，运行时固定为空；理智字符串格式不同；人格/任务是长正式文本。模型 OOD 的根因在这里，不在训练轮数。
5. **规模**：5 行只是种子；至少 40 行（多输入 × 五条件）才能做独立评测，且要按输入/回合分组切分。
6. **生成式 adjust**：分类器不生成 `adjustedAction`；模型给 adjust 而无文本会回退程序臂。需要行为生成器或带动作文本的标签。

## 下一步

数据 Agent 先标这 5 行；用标注结果对比 S48 运行时 top-1 与 margin。若 top-1 不对或 margin 不可用，先修输入表示/数据（history、理智字符串、experience），不做训练。随后把同一投影扩到 ≥40 行，再谈模型替换门槛。

## 标注结果与模型对照（2026-11-30）

- 标签：no_gear / injured / danger_known = adjust（各带 adjustedAction）；
  prove / ready = accept。理由与动作见 `runtime-request.jsonl`。
- 对照 `runtime-request-predictions.json`（S48-LR 对未标注请求的预测）：模型五条全部
  top-1 = hesitate（分数 0.054–0.072，margin 很小）→ 与标签 **0/5 一致**；模型对条件
  不敏感的事实与 S48 运行时探针一致。5 行只是种子检查，不是基准。
- 披露：标注前在文件预览里看到过 rr-01 的预测（hesitate）；本行标签为 adjust，
  不因该曝光而改动；其余四行未看分数。

## 40 行扩标与评测（2026-11-30，负结果）

- 数据：8 个真实玩家输入 × 5 条件 = 40 行（`request-40.jsonl`，同页面字段；
  标注 accept 25 / adjust 15，adjust 均带 adjustedAction；作者标注，非独立面板）。
- 评测：S48-LR（`frontend/public/micro/decision-grid-lr.json`）对 40 条
  **全部预测 hesitate**，与标签 **0/40**；五个条件下的 top-1 均为 hesitate。
  这不是条件不敏感，而是**输入/条件都不敏感**——运行时投影下模型塌成常量。
- 结论：现有 decision-grid-LR 不能承担运行时主角决策；在修表示/数据前不接产品
  （与 README「若 top-1 不对或 margin 不可用，先修输入表示/数据，不做训练」一致）。
- 下一步（已定方向，未排期）：用 T69 条件标签（人格/理智/任务/知识/经历粗类目）
  + 解析后的行动类别作输入表示，把 120 行 decision-grid 重投影为运行时字段形状
  训练新头，在 request-40 上评测；40 行作者标签可作开发集，独立测试集需另建。
- 产物：`make_request_40.py`、`request-40.jsonl`、`request-40-eval.json`。

## 投影诊断（2026-11-30，`feature-diagnosis.json` / `projection-probe.json`）

- 特征覆盖不是问题：40 行平均匹配 267 个 n-gram（0 行 OOV），但 top 词是空格、"="、"的"、
  "e" 等格式词；完整运行时序列化（长人格 + 长任务 + `理智 43/100`）把判别信号稀释，
  模型对 40 行恒输出 hesitate。
- 投影探针（同一 LR、不训练）：`input` 单独 14/40；`input + visibleFacts 短语` 14/40
  且**条件开始区分**（danger_known 7 accept、prove 4 refuse、injured 5 accept）；
  再拼 16 字人格又降到 13/40。结论：**根因是投影表示稀释**，模型本身还有弱信号；
  自然语言条件短语能穿透，key=value flags 与长字段不行。
- 下一步（已定）：按 `input + 条件短语` 的投影重投影 120 行 decision-grid（用 T69 标签
  做字段映射）训练新头，request-40 上评测；投影代码改动只会在实验臂、验证后再谈默认。

## 投影重训实验（预登记，2026-11-30）

**假设**：把训练文本从 `key=value 长字段` 换成「输入 + 条件短语」（与运行时
`input + visibleFacts` 同形），字符 1–3 gram LR 能在 request-40 上超过旧投影探针的
14/40，并保留条件区分。

**做法**：120 行 decision-grid 的 condition 值直接以自然短语拼接（无 key），
numpy 多项 LR（800 epochs、L2 1e-4）；request-40 三个运行时投影变体
（input / input+facts / input+facts+理智）评测。

**先定标准**：`input_facts` 变体 match > 14/40 且三条件以上的 top-1 分布不同
（条件区分度存在）；未达即判负，说明自由文本投影不能跨条件词汇迁移，转 T69 标签表示。

**产物**：`train_projection_head.py`、`projection-head-report.json`（HPC）。

## 投影重训结果（2026-11-30，HPC 284817）：负结果

- 训练：120 行 decision-grid，文本=输入+条件值（无 key），numpy LR；train acc 1.0。
- 评测（request-40）：`input` 8/40；`input+facts` **13/40**（旧 LR 探针 14/40，
  判据 >14 未过）；`input+facts+理智` 4/40。
- 条件区分：`input+facts` 下各条件 top-1 分布不同（danger_known 全 accept、
  prove 全 refuse、injured 6 accept），但方向与标注不符——区分度有了，迁移不对。
- 结论（预登记判据未过）：自由文本短语投影 + 字符 n-gram 无法把 decision-grid 的
  条件语义迁到运行时条件短语；下一步转 T69 标签表示或改变训练分布（运行时字段重投影
  后再训），不再用同一份 120 行换投影反复试。
- 报告 `projection-head-report.json`。

## 40 行运行时格式 CV（预登记，2026-11-30）

**问题**：在扩标注前先验证——40 行（8 输入 × 5 条件）的运行时格式能否被字符 n-gram LR
学到？**做法**：留一输入 CV（8 折），三个文本变体（input / input+facts / +理智）。
**判据**：任一变体 CV 准确率 > 多数类基线 0.625 才值得扩标注；否则先改表示（T69 标签），
不加行数。产物 `request40-cv-report.json`（HPC）。

## 80 行 CV（预登记，2026-11-30）

40 行 input+facts CV 0.775 > 基线 0.625，按预登记进入扩标注：新增 8 个真实输入 ×
5 条件（`request-80.jsonl`，accept 52 / adjust 28，多数类 0.65）。
**判据**：留一输入 CV 在 input+facts 变体上 > 0.70（基线 +0.05）且 held-out adjust
召回 > 0.25，才认为格式与训练方法成立并进入 HPC 训练/端口；否则停在这条数据线。

## 80 行 CV 结果与最终模型（2026-11-30）

- 双判据通过：`input+facts` 留一输入 CV **0.787**（多数类 0.65）、held-out
  **adjust 召回 0.5**（+理智变体 0.775 / 0.5）。
- `train_runtime_lr.py` 全量训练并导出 `runtime-decision-lr.json`（与浏览器
  `decision-grid-lr-v1` 同一 schema，文本=输入+可见事实短语）；泛化证据是 CV，
  train acc 只作拟合检查。
- 端口注意：分类器不产生 `adjustedAction`；predict=adjust 时现有读取器会拒绝并回退
  程序臂。直接可用的是 accept/refuse/hesitate/delay；adjust 需要行为生成器配合。

## 运行时 LR 工件（2026-11-30）

- `runtime-decision-lr.json`：818 词、55.9 KB、sha `49fd21b6…`，train acc 0.863；
  已复制到 `frontend/public/micro/`，与 `decision-grid-lr-v1` 同 schema。
- 代码级验证：`runtime-decision-model.test.ts`（3 项）用真实 `scoreDecision` 断言
  schema、同一输入五条件反应（no_gear/injured/danger=adjust、prove/ready=accept）、
  未见输入返回合法类。**未接页面臂**：接线需要与训练一致的投影（输入+可见事实，
  不是现有 `decisionModelText` 的长字段），且页面验证受内存限制；接线与页面验证
  是下一步，实验臂隔离，不动默认。

## 页面实验臂接线（2026-11-30）

- `?protagonist=autonomy&protagonistModel=runtime-lr`：加载 `runtime-decision-lr.json`，
  序列化器 = `runtimeDecisionText`（输入 + facts 短语，不含长人格/任务）；
  `?protagonistModel=lr` 仍指 decision-grid 模型（默认实验配置不变）。
- 代码级验证：tsc 干净、全量 vitest 135 文件 1660 passed / 17 skipped（含 4 条新测试）。
- **未跑页面**（内存限制）：armInfo 会记 `runtime-lr`，但该臂的真实回合表现未验证；
  adjust 输出无动作文本，仍按现有读取器回退程序臂。

## 100 行扩容（预登记，2026-11-30）

单元级端到端链路已验证（真实权重：prove=accept、injured=adjust），页面验证仍是产品级
前提；据此允许先扩数据：新增 4 个真实输入 × 5 条件 → `request-100.jsonl`
（accept 65 / adjust 35，多数类 0.65）。**判据**：留一输入 CV input+facts ≥ 0.787
且 adjust 召回 ≥ 0.5 才保留扩容；否则回退 80 行。

## 100 行模型替换（2026-11-30）

- CV 达标（input+facts 0.81、adjust 召回 0.543）后全量训练导出：
  902 词、61.7 KB、sha `3a021732…`、train acc 0.88；五条件预测与 80 行模型一致
  （no_gear/injured/danger=adjust、prove/ready=accept）。
- 已替换 `frontend/public/micro/runtime-decision-lr.json`；受影响测试 17 项与全量
  vitest 全部通过。页面验证仍待内存。

## adjust 生成任务定义与种子（2026-11-30，未训练）

**问题**：运行时 LR 只输出类别，`adjust` 没有动作文本，读取器会拒绝并回退程序臂。
要把 adjust 变成真能力，需要一个小生成器：输入（玩家输入 + 条件事实）→ 改写后的可执行动作。

- 种子：`adjust-seed.jsonl`，35 条（来自 request-100 的 adjust 标注，含 adjustedAction
  与理由）；全部为作者标注，不是真实页面行为。
- 输入表示：与分类器一致（输入 + visibleFacts 短语）；输出一句第三人称动作，≤80 字。
- 评价（预登记）：① 意图保留——adjustedAction 必须包含原行动的核心动词与对象
  （子串或同义词表外的人工判定）；② 不新增世界实体（对照世界清单）；③ 长度与格式
  合法（复用 `checkActionText` 的结构检查）。人工盲评单列。
- 规模：35 条只够任务定义，训练至少需 ~200 条不同动作；页面验证分类臂后再投入。

## 标签审计与修正（2026-11-30）

审计 35 条 adjust：8 条实际**丢失了原动作**（推倒唐骁→不动手、开枪示警→不开枪、
按锁→别再按、检查地面→只看人、递护目镜→别送出去），按运行时规则应为 `refuse`。
已修正：100 行 = accept 65 / adjust 27 / refuse 8；adjust 种子 27 条。
**判据**：修正后重跑 100 行 CV，input+facts ≥ 0.787 且 adjust 召回 ≥ 0.5 才保留
新数据与模型；否则回退旧标签并记录标签口径缺陷。

## 标签审计后的口径修正（2026-11-30）

**重要更正**：此前报告的 80/100 行 CV（0.787 / 0.81）是在含错误 adjust 标签的数据上得到的；
审计后 8 条"丢意图"的 adjust 改为 refuse，真实 CV 为：

| 数据 | 修正前 CV | 修正后 CV | 修正后 adjust 召回 |
| --- | --- | --- | --- |
| 80 行 | 0.787 / 0.5 | **0.75 / 0.458** | 0.458 |
| 100 行 | 0.81 / 0.543 | **0.75 / 0.481** | 0.481 |

结论：
- 标签修正保留（正确性优先于指标）；旧模型部分依赖标签噪声。
- 修正后 80 与 100 行 CV 相同（adjust 差 0.023≈1 行），**不采纳 100 行扩容**。
- 公开模型按修正后的 80 行重训（进行中），替换后再跑测试。
- 主角线仍是「格式可学」的弱正结果（0.75 vs 多数类 0.65），不是强能力。

## 修正标签模型替换（2026-12-01）

- 修正后的 80 行全量训练（HPC 285053）：818 词、55.9 KB、sha `332dfde0…`、train 0.787；
  五条件方向不变（no_gear/injured/danger=adjust、prove/ready=accept，danger 边际很薄）。
- 已替换 `frontend/public/micro/runtime-decision-lr.json`；受影响 17 项与全量 vitest 通过。
  100 行数据保留但未被采用；实验臂权重现在与修正标签一致。

## adjust 扩标注批次 2（2026-12-01）

- `adjust-extra.jsonl`：18 条新改写动作（10 个未用过的真实输入 × no_gear/injured 条件），
  全部为保留原意图的第三人称动作。种子合计 27 + 18 = **45 条**（目标 ~200）。
- 继续按相同口径扩到 200 条后再启动生成器训练（协议 `adjust-generator-protocol.md`）。

## adjust 扩标注批次 3（2026-12-01）

- 再 15 条（ax-19..ax-33）：12 个新真实输入 × injured/no_gear/danger_known，
  全部保留原动作与对象。种子合计 27 + 33 = **60 条**（目标 ~200）。
- 口径不变；距训练门槛还差 ~140 条。

## adjust 扩标注批次 4–5（2026-12-01）

- 批次 4（ax-34..ax-48，15 条）：8 个独立验收场景输入 + 2 个 turns20 输入 × 条件；
  批次 5（ax-49..ax-58，10 条）：request 集剩余 3 输入 + turns20 剩余 5 输入 × 条件。
- 种子合计 27 + 58 = **85 条**（目标 ~200）。真实输入池已用尽（36+18 个不同输入），
  继续扩需新捕获会话或复用输入补新条件。

## adjust 数据达到 201 条（2026-12-01）

- 从 `results/product/evidence/` 与 `.local` 证据再收 54 个第一人称真实输入
  （page-play / parallel-local-game / 场景验收），批次 6–12（ax-59..ax-174）按同口径
  扩标注，含 no_gear/injured/danger_known/prove 四条件。
- 合计 **201 条 / 126 个不同输入**；结构化检查全过（id 唯一、无「我」、≤80 字、
  facts 与条件一致、动作非空）。
- 条件分布：injured 106 / no_gear 48 / danger_known 29 / prove 18（ready 无 adjust，
  符合标注规则）。数据门槛达到，下一步 HPC 训练（`adjust-generator-protocol.md`）。

## adjust 生成器首跑（2026-12-01，HPC 285075）

- 数据：`adjust-train.jsonl`，按输入分组 train 158 行（101 输入）/ eval 43 行（25 输入）。
- 模型：Qwen3-0.6B LoRA r16，lr 2e-5，max_len 4096，epochs 5，thinking 关闭，贪心解码。
- 留出输入（43 行）判定：

| 判据 | 门槛 | 结果 | 判定 |
| --- | --- | --- | --- |
| 意图保留（核心动词+对象） | ≥0.7 | 32/43 = 0.744 | 过（单评审） |
| 不新增世界实体 | ≤0.1 | 1/43 = 0.023（"过往车辆"） | 过 |
| 结构合法 | ≥0.95 | 1.0 | 过 |
| 对程序回退臂盲评 | 2:1 | 未评（回退臂动作未捕获） | 缺数据 |

- 结论：**partial**——判据 1–3 达标，判据 4 未评，不判通过、不接产品。
- 失败类型：①高利害输入失真（"开枪示警"→"枪口对准自己"）；②prove 条件
  （18 行）常套 danger/gear 模板；③模板化开头明显；④exactMatch train 19/158、
  eval 1/43，非记忆式过拟合。
- 报告：`adjust-gen-report.json`；预测留档 `.local/adjust-gen/preds-{eval,train}.json`。
- 程序回退臂（结构性对照，非盲评）：规则臂只对 RISK 动词调整（43 条 eval 中 6 条命中，
  `protagonist.ts:152-167`），其 adjust 文本是固定模板且明确丢玩家动作
  （`preservesIntent:false`）；其余 37 条规则臂给 accept/hesitate、根本不进 adjust。
- 下一步：盲评需在页面捕获程序回退臂动作（等内存窗口）；prove 补数据；通过后才做
  GGUF 导出与端口接线。

## T5-77M adjust 生成（2026-12-01，HPC 285315，D-147 首个专用生成实验）

Randeng-T5-77M-MultiTask-Chinese（编码器—解码器，77.4M 参数），同数据/切分/判据：

- **意图保留 38/43 = 0.884**（门槛 0.7，过；Qwen3-0.6B LoRA 基线 0.744）；
- **新增世界实体 0/43**（过）；
- **结构合法 0.93 < 0.95（未过）**：3 条第三人称泄漏（ax-114/115/159 的“请诺诺带我退”把
  “我”带进输出）；train 结构 1.0。
- 按协议“任一不达即判负”→ **负结果（仅差结构一条）**。参数为 Qwen 基线的 ~1/8，
  201 行生成 28.3 秒。
- 判读：专用编码器—解码器在意图上优于通用模型 LoRA，结构约束是唯一失分；可行下一步
  是补“我”泄漏的困难样本或运行时结构拒收（拒收属结构性检查，不属改写），需预登记后做。
- 报告：`adjust-t5-report.json`；预测留档 `.local/adjust-t5/`。
