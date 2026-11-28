# N23 句组模型资产：32.7KB、2,231 个非零权重、Python 119/119 与 TS 20/20 一致

**Question.** N21 的句组模型能否像 N14 的句界模型一样，打包成浏览器可用的资产，并用
独立实现复算出完全相同的判定？

**Setup.** `export_grouping_model.py`：在 20 个 gold point 的 247 个相邻片段对上拟合
逻辑回归，导出 4,096 维哈希权重与截距；Python 端用 `murmurhash3_32` 独立复算；
TS 端 `grouping-model.ts` 复用 `boundary-model` 的哈希与特征函数，对 20 个夹具逐条
比较分数与判定。

**Results.**
- 资产 **33,530 字节**：4,096 维权重（**2,389 个非零**）+ 截距 + 特征说明。
- Python 独立复算 **247/247** 与 sklearn 一致；TS 实现 **20/20** 与导出分数一致
  （`toBeCloseTo(…, 3)`）。
- 模型只回答“两个相邻片段是否同属一个子句”，不参与产品默认渲染；与 N14 的句界资产
  共用同一套特征与哈希，只换权重表。

**Interpretation.**
- 两句间组织模型（句界、句组）现在都有了可部署资产与浏览器实现，且都通过了独立一致性
  验证。这满足了“训练代码、模型资产、浏览器实现、可复现证据”的形式要求，但**不满足
  质量要求**：20 个 point 仍不足以跨世界泛化，资产不应接入默认路径。
- 资产的价值在于把“训练 → 导出 → TS 复算”的管线打通；等 gold 扩到 20–30 个 point，
  只需重跑导出脚本与一致性测试，不用再改管线。
- 与 N14 的区别：句界模型学的是 1.7B 的句界（漏写一半片段），句组模型学的是人工 gold
  （结果必写、属性完整），后者才是产品目标。

**Caveats.** 20 个 point、同一世界；247/247 与 20/20 是一致性验证，不是泛化；模型
未接入产品；未做 ONNX（纯 TS 线性打分，不需要 ONNX）。

**Artifacts.** `artifacts/goal/narration-standalone/{export_grouping_model.py,
renderer-grouping-model.json,grouping-model-fixture.json}`；
`frontend/src/lib/world-engine/local/{grouping-model.ts,grouping-model.test.ts,
grouping-model.json,grouping-model-fixture.json}`。N23。
