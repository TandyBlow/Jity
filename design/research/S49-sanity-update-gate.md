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
