# S49 理智更新门：T56 数据、MiniRBT 对照与浏览器端口

**背景.** S44 的端口要求模型直接给 delta，但 T22 教师标签不含结算事实。数据 Agent 的 T56 `psyche-transition` 给出 170 行独立助手标注：基线人格/理智/关系 + 事件 → update yes/no、sanityDelta、人格/关系变化。盲标 30 行 update 30/30、delta ±2 29/30。按数据 Agent 的结论：是否更新可学，精确幅度不可学。

## 实验设计

- 标签 A：update yes/no（98/72）。
- 标签 B：按用户给定区间离散成五类——zero / small（−1..−2）/ severe（−3..−8）/ death（≤−9）/ positive（>0）。
- 切分沿用数据侧按角色分组：110 train / 60 test（6 个未参与训练的角色）。
- 对照：多数类、char 1–3 gram TF-IDF + 逻辑回归、MiniRBT-H256 双头（update + severity，3 个种子）。
- 测试集不参与训练或调参。

## 结果

| 指标 | 多数类 | char LR | MiniRBT（3 seed 均值） |
| --- | --- | --- | --- |
| update acc | 0.600（test 全 no） | 0.633 | **0.761 ± 0.016** |
| update macro-F1 | — | 0.623 | **0.761 ± 0.016** |
| severity acc | 0.600（test 全 zero） | **0.733** | 0.700 ± 0.027 |
| severity macro-F1 | — | **0.567** | 0.521 ± 0.013 |

- MiniRBT update 混淆（seed 20261129）：真 yes 21/24，真 no 24/36；说 no 时 24/27 正确（precision 0.89），漏掉 3/24 真更新。
- char LR 的 update 只会对真 no 说 no（no precision 1.0、recall 0.389），因此 acc 低于 MiniRBT。
- severity 不可用：death 只 recall 1/2、severe 3/7、small 在 test 中为 0；MiniRBT 换更大容量没有变好。与数据 Agent 的结论一致，不用幅度头。
- 产物：`psyche-minirbt.json`、`psyche-lr.json`、`export-report.json`（int8 与 PyTorch 60/60 一致，int8 update acc 0.75）。

## 端口与页面臂

- `SanityModelAnswer` 扩展：`update:'no'` → 该角色本轮不改变；`update:'yes'` 且无 delta → 数值幅度仍由程序策略（S37 区间）给；带合法 delta 的行为不变；null/非法 → 记录并回退程序规则。
- 阶段证据新增 `modelAllowed` 与 `source='model_gate_with_program_severity'`。
- 浏览器：`?sanityUpdate=minirbt` 加载 `/micro/sanity-update-int8.onnx`（11 MB，MiniRBT 编码器 + update 头）；输入投影与训练一致（`人格：… 理智：… 关系： 事件：…`）。
- 页面臂与理智端口分离：只有显式参数才启用；默认产品仍是 S37 程序对照。

## T60 运行时投影（2026-11-29，数据 Agent）

数据 Agent 的 `artifacts/goal/sanity-runtime/` 把 S49 要求的「真实运行时投影」落成 33 行：真实事实/人格/当前理智的 33 个 recalc 上下文（27 train-run / 6 test-scenario），助手独立标注。结果：**update yes 1/33**（唯一的 −2 是 test-scenario 的 expected_danger），train-run 27/27 是 no-change；程序 identity 先验 33/33 no-change，独立标注 32/33 一致。

- 这给出理智变化的运行时基率：在观察到的运行上下文里几乎不变；T56 的 98/170 yes 是设计场景的分布，不是运行时分布。
- 因此 S49 页面臂上模型对 4/13 名角色说 yes 的结果**没有得到运行时标签支持**，不能当校准证据；当时程序策略没有事件才没有改状态，属于侥幸保护，不是门控正确。
- 该集只有 1 个正例且在 test-scenario，训练视图 0 正例；只能作基率/校准/负例，不能训练幅度头。正例仍要来自 T56 或压力回合。
- 下一步：在运行时基率上校准 update 门（低阈值否决/弃权带），并补运行时正例；不要用 T56 的 yes 率直接外推。

## 浏览器证据（2026-11-29）

- 真实页面臂：`?semanticArm=micro-only&sanityUpdate=minirbt`，`turns-extra-2.json` 两回合，`--header-shim --fresh`。
- 结果：COMPLETED、0 failures；两回合正文 92/78 字，提交到交还 20.6/19.9 s。
- 每回合 13 次理智门调用（每名有事实的角色一次）：`decision=no pYes=0.016/0.008/0.045/0.011…`，`decision=yes pYes=0.994/0.979/0.537/0.518`；模型文件 `/micro/sanity-update-int8.onnx`，armInfo `sanityUpdate=minirbt-update`。
- 两回合提交状态都没有 `sanitySet` 变化——模型说 yes 的 4 名角色，程序严重度策略没有找到对应事件；模型说 no 的角色也没有变化。**这条只证明端口、投影、校验与阶段证据在浏览器里跑通；抑制语义由单测覆盖（no → 不变；yes → 程序幅度），不是行为改进证据。**
- 证据：`results/product/evidence/smoke-sanity-gate-20261129.json`。

## 局限与下一步

- 训练事件是助手写的短叙述；真实结算是事实串，投影仍可能分布外。
- `update:'yes'` 时的幅度仍由 S37 关键词严重度决定，这是架构审计里的未替换项；需要独立的幅度/事件类型标签，或“决策 + delta”生成模型。
- 需要运行时投影的理智更新标注（真实事实串、人格、当前理智），以及更多 death/relief 正例和幅度不确定度标签。

**Artifacts.** `artifacts/goal/sanity-model/{train_psyche_minirbt.py,train_psyche_lr.py,export_update_onnx.py,psyche-minirbt.json,psyche-lr.json,export-report.json}`、`micro/{sanity-update.ts,sanity-update.test.ts}`、`semantics/settlement/{types.ts,updates.ts}`、`settlement.test.ts`、`app/world-local/page.tsx`。

### T60 门控评估（2026-11-29）

`eval_t60_runtime.py` 用 T56 update 头对 T60 的 33 行运行时投影打分（阈值 0.5）：

| 指标 | 值 |
| --- | --- |
| 预测 yes | 24/33 |
| TP / FP / TN / FN | 1 / 23 / 9 / 0 |
| accuracy | 0.303 |
| neutral pYes 均值 / 最大 | 0.722 / 0.998 |
| 唯一正例 pYes | 0.99 |

- 门在运行时投影上严重过报：32 个 neutral 中 23 个被判 yes；唯一正例虽然抓到（0.99），但 neutral 最大值 0.998 高于它，**没有阈值能分开**。
- 关键区分：S49 端口是**否决门**，不是更新使能器。`no → 0`、`yes → 程序幅度`。按否决口径：门说 no 的 9 行全部是 label no（precision 9/9），recall 9/32；没有误否决，唯一正例没有被否。按使能口径（yes 直接给 delta）才不可用。
- 因此 S49 门可作 **opt-in 否决臂**：在 T60 上安全但覆盖低（9/32）；页面 4/13 yes 不产生更新（程序幅度未触发），9 个 no 可否决。默认仍是 S37 程序；下一步是提高否决 recall 并补运行时正例，不是继续调 yes 阈值。
