# T93 运行时理智门打包：可直接试用的 gate.joblib 与 predict.py

**Question.** T88 的混合门（T56 正例 + T60 train-run 负例）能否打包成 S49 可直接
试用的组件，而不是一份实验报告？

## Package

- `train_package.py`：重训并保存 `gate.joblib`（TF-IDF + balanced 逻辑回归）、
  `metrics.json`、`fixtures.json`。
- `predict.py --text "..."`：单条运行时上下文 → `{"pUpdate", "label"}`。
- 训练 137 行（T56 110 + T60 train-run 27）；无外部依赖，仅 scikit-learn + joblib。

## Metrics（重建，与 T88 一致）

| 集 | n | 真实是 | 预测是 | 准确率 |
| --- | --- | --- | --- | --- |
| T56 留出 | 60 | 24 | 45 | 0.650 |
| T60 test-scenario | 6 | 1 | 0 | 0.833 |
| T64 跨世界 | 60 | 52 | 60 | 0.867 |

- 冒烟：`predict.py --text "我沿庭院西侧退回服务巷…"` → pUpdate 0.381、label no。

## Contract

- 输入：一条运行时行动/事实行；输出 P(update) 与 0.5 阈值标签。
- 定位：抑制过度更新的阻尼器，不是事件检测器；静默不等于能检出真实冲击。
- 运行时正例仍缺（T60 只有 1 条 test-scenario）；在补齐前不得用它决定更新，只用
  它避免每回合更新。
- 不要复用 T56-only 模型（T86：运行时 33/33 全触发）。

## Next

- S49 可用 `gate.joblib` 做离线/浏览器旁路试验，比较“每回合更新”与“门控更新”的
  行为差异；接入仍由 S49 决定。
- T94：加入 20 条运行时格式正例后重训（157 行），T60 留出 1/6 命中（正是
  sanity-003）、准确率 1.0；`gate.joblib` 与 `metrics.json` 已更新。
- 采集运行时正例后继续重训；eventType 不能由词面分类器提供（T87）。

## Artifacts

`artifacts/goal/sanity-gate-runtime/{README.md, train_package.py, predict.py,
gate.joblib, metrics.json, fixtures.json}`。T93（T88 的打包）。
