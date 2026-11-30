# S31b 主角微决策模型：数据集、蒸馏基线与真实标签计划

状态：数据集 v0 + 蒸馏基线。全部标签为合成，无人类标签；文件未提交。2026-11-29。

## 结论

- 程序策略可以由 schema 特征精确重建：留出 20% 条件组合后，决策树 100% 一致（2808 条，混淆矩阵对角）。但这不是「学到决策」，只是把 `protagonist.ts` 的规则换了一种表示。
- 从原始意图文本 + 上下文的线性模型在同一个留出集上只有 94.69%；文本留出时降到 76.95%。真正的瓶颈是文本→风险/锁/危险特征的抽取和标签，不是分类器容量。
- 蒸馏不产生新能力。任务冲突翻转、近期结果翻转、世界锁翻转后，决策树预测改变 0%；线性模型反而学到伪相关（世界锁翻转改变 29.27% 的预测）。没有任何模型在 `preferred` 标签上超过程序本身（条件留出：程序 88.0%，树 88.0%，线性 85.4%）。
- 程序从不输出 `refuse`/`delay`（0/13832 行）。`adjust.lock_check` 有 1828 行，其中 577 行目标不是门（箱子/窗）；按目标改写的偏好模板在这 577 行上 100% 不同。S33 的「砸箱→检查门锁」不是模型问题，是标签问题。
- 最弱类是 `hesitate`。线性模型留出召回 92.56%；在「谨慎+急躁同时为真」的人格留出压力测试里，20 个随机种子有 6 个把 `hesitate` 召回归零（整组预测成 accept，总准确率 72.22%）。训练集缺少两者同时为真的行，树选择「谨慎优先」还是「急躁优先」是任意的；程序靠代码顺序定义优先级，数据里看不出来。

## 数据 schema

一行一个 JSON 对象，字段如下（完整样例见 `dataset.jsonl`）：

```json
{
  "id": "pm-……",
  "dataset": "protagonist-micro-v0",
  "synthetic": true,
  "humanLabels": false,
  "scenario": "dragon-raja-free-day",
  "intent": {
    "id": "h03", "text": "我朝红方人群开枪", "verbClass": "high",
    "target": {"kind": "crowd", "name": "红方人群", "location": "yard"},
    "lockInText": false, "dangerInText": false
  },
  "scene": {"danger": false, "events": [], "time": "自由一日 10:20"},
  "actor": {
    "name": "路明非", "personalityText": "急躁，直接动手", "personalityId": "impulsive",
    "traits": {"cautious": false, "impulsive": true}, "sanity": 60,
    "task": {"id": "task_lu_match", "goal": "……安全离场", "criticality": "critical", "conflict": "critical"},
    "recentOutcome": {"kind": "none", "text": null}
  },
  "world": {"locked": false},
  "labels": {
    "program":   {"decision": "accept", "reason": "……", "templateId": null, "policy": "protagonist.ts@de427e9d"},
    "preferred": {"decision": "refuse", "templateId": "refuse.live_fire", "rule": "critical_task_v0", "policy": "proposed-task-policy-v0"}
  },
  "permutation": "impulsive|60|calm|task_lu_match|none",
  "s33Anchor": false
}
```

- `intent.verbClass`：`none|mild|high`，等价于 `RISK`/`HIGH_RISK` 正则；生成时断言与正则结果一致。`lockInText`/`dangerInText` 是政策实际能看到的文本证据；`world.locked` 是场景真值，政策不读，只作为更好模型可用的输入。
- `actor.traits`：从人格文本按 `CAUTIOUS`/`IMPULSIVE` 正则抽取的两个布尔位。`sanity` 保留原始数值（40/39 是 `<40` 边界两侧）。
- `actor.task.conflict`：`none|compatible|conflict|critical`。`compatible` 表示任务活跃但意图不威胁它（含无关动作），不是「有利」。这是**提议映射**，当前程序不读任务。
- `labels.program`：`protagonist.ts` 的逐字 Python 移植；`templateId` 是调整模板 id（`adjust.lock_check` / `adjust.observe_danger` / null）。
- `labels.preferred`：提议的 `proposed-task-policy-v0`，只用于量化标签缺口，**不是真值**。规则：程序 accept 且任务 critical → `adjust.task_guard`（实弹/射击 → `refuse.live_fire`）；程序 accept 且任务 conflict → `hesitate`；程序 adjust.lock_check 且目标是箱/窗 → 目标模板；其余沿用程序。`refuse`/`delay` 在程序中无样本，`delay` 在偏好标签中仍为 0。
- 来源字段：`synthetic: true`、`humanLabels: false`、每条标签带 `policy`；这是程序标签 + 受控排列，不是人类标注。

## 生成计划

- 36 条意图目录：10 条普通、16 条 mild 风险、10 条 high 风险；覆盖门/箱/窗/护栏/器材车/人群/区域/房间/人物，全部取自 `dragon-raja-free-day` 的地点与人物。
- 全因子：36 意图 × 4 人格（cautious/impulsive/neutral/mixed）× 4 理智（60/40/39/25）× 2 危险场景（无/枪声+受伤）× 4 任务上下文（none/task_lu_kit/task_lu_choice/task_lu_match）× 3 近期结果（无/同目标失败/无关成功）= 13,824 行；另加 8 行 S33 精确回放（理智 43、无人格之外的条件），共 13,832 行，386 个条件组，17.4 MB。
- S33 回放：谨慎 4/4 `adjust`，急躁 4/4 `accept`，与 S33 页面观察一致；生成时断言通过。
- 任务冲突显式生成：`task_lu_kit` 与进入交火区/开枪冲突（先拿护目镜的前提）；`task_lu_choice` 与开枪/进交火区冲突（保持中立）；`task_lu_match` 与 high 风险冲突（critical），与 mild 风险冲突（conflict）。冲突计数：none 3464 / compatible 6624 / conflict 2784 / critical 960。
- 一致性断言：`verbClass`、`lockInText`、`dangerInText`、traits 必须与政策正则完全一致；S33 锚点决策必须等于观察值。两项均通过。
- 重生成命令：`PYTHONUTF8=1 python artifacts/goal/protagonist-model/generate.py`。数据集 sha256 `0b6390f6df83a4f8584e2a6a3ce4029c3cee17dd394ab71f9321f50629c30c95`。

## 训练

- 目标：`labels.program.decision`（蒸馏，不是真值）。
- Model A：`DecisionTreeClassifier(max_depth=10, min_samples_leaf=5)`，特征为政策可见的 schema flags（风险类、锁文本、危险场景/文本、cautious/impulsive、sanity、任务冲突、近期结果、目标、地点）。
- Model B：`LogisticRegression`，特征为意图文本 char_wb 1–3 TF-IDF + 上下文 one-hot（人格、任务、结果、目标、危险场景、世界锁、sanity）。**不给**风险/锁/危险正则 flag，用来测「从原文能学到多少」。
- 三个切分：条件组留出 20%（386 组，主结果）；意图文本留出 20%（36 条中 8 条完全未见）；人格 `mixed` 整体留出（训练集没有两者同时为真的行），另做 20 个种子的树稳定性扫描。
- 运行：`PYTHONUTF8=1 python artifacts/goal/protagonist-model/train.py`；全程约 5 秒，无 GPU、无浏览器。

## 结果

### 类别分布

| 标签 | accept | adjust | hesitate | refuse | delay |
|---|---:|---:|---:|---:|---:|
| program | 8164 (59.0%) | 2884 (20.9%) | 2784 (20.1%) | 0 | 0 |
| preferred v0 | 6616 (47.8%) | 3136 (22.7%) | 3972 (28.7%) | 108 (0.8%) | 0 |

### 主结果：条件组留出（2808 条）

- Model A：准确率 1.0，macro F1 1.0；混淆矩阵对角 `[1534, 656, 618]`（accept/adjust/hesitate）。无最弱类。
- Model B：准确率 0.9469，macro F1 0.9451；最弱 `hesitate`，召回 0.9256。混淆矩阵（行真值、列预测，accept/adjust/hesitate）：

```text
[[1431,   0, 103],
 [   0, 656,   0],
 [  46,   0, 572]]
```

错误集中在 accept↔hesitate：103 条真 accept 被判 hesitate，46 条真 hesitate 被判 accept；adjust 全对。线性的 sanity/人格交互边界不够，树可以精确表达。

### 压力切分

- 意图文本留出：Model A 0.9297（adjust 召回 0.7143；168 条 adjust 判成 accept、24 条判成 hesitate），Model B 0.7695（hesitate 召回 0.4783）。留出的 8 条文本里包含仅有的「mild 动词 + 文本内危险词」（m15 危险品仓库、m16 交火区警戒带）和 high-risk 实弹文本；训练集从未见过 `dangerInText=true` 的 mild 行，树没有学到该分支。
- 人格 `mixed` 留出：Model A 在 seed 20261129 上是 1.0，但 20 个种子中 6 个只有 0.7222（`hesitate` 召回 0，960 条全判 accept），中位数 1.0。Model B 0.5906（`hesitate` 召回 0.125）。这证明「谨慎优先于急躁」的优先级没有被数据识别，只是某些树恰好先切 cautious。
- 模板模型：在 656 条调整行上准确率 1.0（lock_check 393 / observe_danger 263 全对）。留出集中 126 条 lock_check 行的目标不是门，模型 126/126 继续输出「检查门锁」，与目标改写模板 100% 不一致。

### 反事实探针（条件留出集）

| 翻转 | Model A 改变 | Model B 改变 | 程序标签改变 |
|---|---:|---:|---:|
| 任务冲突 compatible→critical（n=212） | 0 (0.0%) | 18 (8.49%) | 0 |
| 近期结果 none→同目标失败（n=792） | 0 (0.0%) | 6 (0.76%) | 0 |
| 世界锁 true↔false（n=2808） | 0 (0.0%) | 822 (29.27%) | 0 |

Model B 的 29.27% 是伪相关：`worldLocked` 与文本里的「锁着」高度共线，模型把它当成锁证据的代理；只改世界锁、文本不变时预测就漂移。它既没有忠实于程序，也没有学到任务语义。

### 是否学到了程序标签之外的东西

没有。Model A 是纯粹的规则重编码：所有非政策特征的翻转都不改变预测，特征重要性只落在 cautious/lockInText/risk/danger/sanity/impulsive 上。Model B 的额外敏感性来自共线伪相关，不是任务理解；在 `preferred` 标签上它还比程序低 2.6 个百分点（0.854 vs 0.880）。在当前数据上，唯一比程序多的东西是 `predict_proba`，但它没有经过人类校准，不能算能力。

## 真实标签下一步

1. **页面臂采集**：用现有 `?semanticArm=micro-only&protagonist=autonomy&protagonistPersonality=…&protagonistSanity=…` 跑一批任务冲突输入（如「我朝红方人群开枪」「我冲进交火区」对 `task_lu_match`/`task_lu_kit`），同时记录 scene packet、程序 decision、实际动作和结果。现有夹具在 `frontend/scripts/product-acceptance/turns-risky-4.json`，新增 `turns-task-conflict-*.json` 即可，不改产品代码。
2. **盲标界面/表单**：每条展示意图、角色人格/理智、活跃任务、现场事件、目标；隐藏程序 decision。标注者选 5 类之一（accept/adjust/hesitate/refuse/delay），写调整动作或模板，再给程序 decision 打 1–5  appropriateness。两名标注者至少 120 条，报告 Cohen's κ；κ≥0.6 才作为训练目标，分歧条目仲裁。
3. **切分**：按回合/条件组切分，不按行；同一意图的不同人格/理智版本不能跨训练和测试。
4. **银标签**：可以先用强 LLM 按同一表单标一批，标 `silver`，只用于预训练/提示迭代，不能混进人类评估。

## 上线门槛

程序策略是确定性、零延迟、可解释的。微模型只在这些条件同时满足时才值得替换：

- 在留出的人类标注回合上，决策一致率比程序高 ≥10 个百分点（或加权 κ 高 ≥0.15），且 95% 置信区间下界 >0。
- 「玩家意图被不合理违背」的比例不高于程序的 5%，同时「角色该拒绝却照做」的比例下降；两类错误分开报。
- 任务 critical 冲突下 non-accept 率 ≥70%（程序在 accept 行为上是 0%），compatible 任务下 non-accept 率相对程序上升 ≤5 个百分点。
- 目标模板正确率 ≥90%：箱子/窗不再输出「检查门锁」。
- 校准 ECE ≤0.10，才能在不确定回合回退到更大模型。
- ONNX int8 ≤2 MB、CPU 单回合 ≤10 ms、无远程调用；否则保留程序规则。

只达到「复现程序标签」不算达标：那说明模型没有带来任何新信息，直接用规则更便宜。

## 下一步原子动作

在 `frontend/scripts/product-acceptance/` 新增 `turns-task-conflict-6.json`（6 条与 `task_lu_match`/`task_lu_kit` 冲突的输入），用现有页面臂跑谨慎/60、急躁/60、普通/30 三档共 18 回合，导出 scene packet 与程序 decision，隐藏 decision 后让用户盲标 18 条。这是第一个非合成标签基线和程序的人类一致率分母。

**Artifacts.** `artifacts/goal/protagonist-model/generate.py`、`train.py`、`dataset.jsonl`、`dataset-summary.json`、`train-report.json`；S31、S33、`protagonist.ts`、`protagonist.test.ts`。
