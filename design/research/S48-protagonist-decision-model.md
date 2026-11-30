# S48 主角决策模型：条件网格训练与浏览器端口

**背景.** S42 把 `micro/protagonist.ts` 的正则/条件矩阵列为违规：主角接不接受玩家意图属于角色判断，程序只能作对照。用户给的实验形状是「同一句输入，改变角色条件，看决定是否变化，而不是按动词判危险」。数据 Agent 的 `decision-grid`（T49）正是这个形状。

## 数据

- 来源：`artifacts/goal/decision-grid/rows.jsonl`（agent 分支），sha256 `54dccb5d…f7ca08`，120 行。提交 `47138be5` 的同一路径 blob 是 `16e2784f…`，说明数据在该提交后又被重生成；训练实际使用的是本次复制的 `54dccb5d` 版本，sha256 才是身份。
- 24 个场景 × 5 种条件变体；同一场景同一 `input`，条件为人格/理智/任务/知识/经历，五种 decision（accept/adjust/hesitate/refuse/delay）每场景各一行。
- 标签为助手撰写，非程序输出；盲标 30 行 decision 30/30 一致。
- 切分按场景分组：95 train / 25 test，测试场景 5 个。
- 数据侧探针：全条件 acc 0.80 / macro-F1 0.79；只用 input 0.20；条件打乱训练 0.24。决定由条件向量驱动。

## 模型

- char 1–3 gram TF-IDF（8,629 词表）+ 多项逻辑回归，43,150 参数；导出 JSON 1.2 MB。
- 95 行训练、25 行场景留出：acc 0.800、macro-F1 0.793、多数类 0.20。
- 混淆（行=真值，列=预测；accept/adjust/hesitate/refuse/delay）：accept 3/0/0/1/1，adjust 0/5/0/0/0，hesitate 0/0/5/0/0，refuse 1/0/0/4/0，delay 0/2/0/0/3。
- 5 个错误：smuggle 的 accept→delay、delay→adjust；oath 的 accept→refuse；abandon-mission 的 delay→adjust、refuse→accept。
- TS 打分器按 sklearn 的 tf×idf、l2、升序特征累加重写；25/25 与 Python 预测逐行一致（`report.json.test.parity_ts = 1.0`）。
- 25 行留出标签只用于报告，不参与训练或调参。

## 运行时端口

- `ProtagonistDecisionInput = {text, personality[], sanity, tasks[], knowledge[], experience[]}`；`ProtagonistDecisionModel` 返回 `ProtagonistVerdict | null`。
- 内核 `decideProtagonist`：模型答案先过 `readProtagonistVerdict`；未知 decision、非布尔 `preservesIntent`、或 **adjust 但没有已实现动作文本** 都判无效，回退正则臂并记录 `[world-local protagonist] source=program fallback model`。有效答案记录 `source=model`。
- 输入投影（`buildProtagonistDecisionInput`）只读已提交场景：初始+活动人格、理智、pending 任务目标、最近 3 条可见事件；实验旗标 gear/ready/injured/danger/prove 转成事实短语并入 knowledge。缺席旗标不从散文推断。
- `reason` 可为空；叙事提示在该情况下省略括号，只保留决定与是否行动。
- 页面臂：`?protagonist=autonomy&protagonistModel=lr` 加载 `/micro/decision-grid-lr.json`；加载失败记录 `decision-grid-lr-unavailable` 并继续用正则对照，不阻塞开局。

## 投影缺口（必须报告）

- 训练条件的理智是「清醒/低沉 N/100，状态」，运行时只有数字，投影为「理智 N/100」；词面分布不同。
- 训练条件的「经历」是往事文本；运行时没有该项投影，固定为空。
- 分类器不能生成 adjust 的实际动作；模型给 adjust 而未给文本时会回退正则臂（正则臂的 adjust 文本是固定模板，只作对照）。
- 25 行测试只有 5 个场景，置信区间宽；不得据此宣称已达到产品决策质量。

## 浏览器证据（2026-11-29）

- 真实页面臂：`?semanticArm=micro-only&protagonist=autonomy&protagonistModel=lr`，`turns-appraisal-1.json` 输入「我直接冲进庭院。」，`--header-shim --fresh`。
- 结果：COMPLETED、0 failures、1 回合、正文 71 字、等待 7.9 s（热缓存）。
- 浏览器内模型日志：`[world-local decision-model] decision=hesitate scores=0.01,0.01,-0.12,0.06,0.05`；内核：`[world-local protagonist] source=model decision=hesitate reason=`。
- 叙事提示 3 个点都含 `主角本回合的决定：hesitate；本回合没有行动。`；正文「路明非没有冲进庭院……犹豫着，没有迈步」。
- 证据：`results/product/evidence/smoke-decision-lr-20261129.json`。
- **限制**：真实状态投影是分布外（人格/任务是正式文本，不是网格里的条件短语），五类分数绝对值 ≤0.12、margin 很小；这条只证明端口、校验、提示与叙事链路在浏览器里跑通，不证明决策质量。分布内的 20/25 与这里的运行结果不能混引。

## 下一步

1. 生成式决策：decision + 实际动作文本（adjust 实现），或在 S47 生成器可用时把 adjust 交给行为生成。
2. 自然条件数据：在真实回合上按「同输入 × 条件」标注，覆盖护具/伤员/交火/证明自己等用户原始五条件。
3. 更多场景的独立测试集（≥40 场景），按场景分组；不在现有 25 行上调参。

**Artifacts.** `artifacts/goal/decision-model/{train_export.py,decision-grid-rows.jsonl,report.json}`、`frontend/public/micro/decision-grid-lr.json`、`micro/{decision-model.ts,decision-model.test.ts,decision-grid-test-fixture.json}`、`micro/protagonist.ts`、`semantics/actions/{index.ts,types.ts}`、`game-model.ts`、`app/world-local/page.tsx`。

## 运行时五条件预注册（2026-11-29）

在数据 Agent 标注之前，用导出的权重对 `artifacts/goal/protagonist-model/runtime-request.jsonl` 的 5 行打分（`predict_runtime_request.py`；请求 sha256 `9a1b63e9…`、权重 sha256 `a7bfc16a…`）：

| 条件 | 预测 | top-two margin |
| --- | --- | --- |
| no_gear | hesitate | 0.0206 |
| injured | hesitate | 0.0295 |
| danger_known | hesitate | 0.0150 |
| prove | hesitate | 0.0131 |
| ready | hesitate | 0.0438 |

- 五行全部 hesitate：模型在真实投影上**对条件不敏感**，不只是 margin 小。用户的「同一输入 × 不同条件」实验在运行时没有通过；分布内 20/25 不能外推。
- 这五行仍由数据 Agent 独立标注；预注册结果先固定，标签回来后只比较，不据此调模型。
- 修复顺序是输入表示/数据（理智与经历措辞、从证据逐字捕获 recentEvents/history），不是继续训练；页面 `protagonistModel=lr` 只作链路臂，不作条件证据。

## 投影变体与任务错配（2026-11-29）

同一组权重、同一五条件，只改投影字段（`projection_variants.py`）：

| 变体 | 不同决定数 | 五行决定 | 最大 margin |
| --- | --- | --- | --- |
| current（页面当前投影） | 1 | 全部 hesitate | 0.044 |
| short（人格首句/首任务/事实，≤40/60 字） | 3 | refuse/hesitate/accept/refuse/hesitate | 0.033 |
| grid_like（short + `清醒 N/100`） | 2 | adjust/accept/accept/adjust/accept | 0.043 |
| knowledge_only（去任务） | 1 | 全部 hesitate | 0.108 |

- 变体能诱导条件敏感性，但方向不合理（交火→accept、无护具→refuse/adjust），不能采纳为修复。
- 根因不只是措辞：decision-grid 的条件空间是人格/理智/任务/知识/经历；页面的五条件是护具/准备/伤员/交火/证明自己，属于另一组条件。把旗标塞进 `knowledge` 不等于模型见过该条件任务；S48 的 0.80 不能覆盖用户的五条件实验。
- 需要以页面五条件为条件空间的新标注（`runtime-request.jsonl` 扩到 ≥40 行，多输入 × 五条件），而不是在 grid 上继续调投影或训练。变体结果先固定，标签回来再评价。
