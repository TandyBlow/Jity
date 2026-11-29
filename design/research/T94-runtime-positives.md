# T94 运行时正例补齐：T60 留出从 0/6 命中正例到 1/6 精确命中，准确率 1.0

**Question.** T88 的门在运行时安静但漏掉唯一运行时正例（sanity-003）。加入 20 条
运行时格式的强冲击正例，能否恢复检测且不重新过度触发？

## Setup

- 正例：`runtime-pos.jsonl` 20 条，第一人称行动句，4 条 severe_threat、4 death、
  4 injury、4 loss、4 other；delta −1..−5；独立助手审计 **20/20 OK**。
- 训练臂：T88 混合门（T56 110 + T60 train-run 27 负）vs 再加 20 条运行时正例。
- 测试：T56 留出 60；T60 test-scenario 6（1 正、5 负）；T64 60。

## Results

| 臂 | T56 留出 | T60 test-scenario（6，1 正） | T64 |
| --- | --- | --- | --- |
| T88 混合门 | 0.650 | 0/6 是，准确率 0.833 | 0.867 |
| + 20 条运行时正例 | 0.633 | **1/6 是，准确率 1.0** | 0.867 |

- 命中的正是 sanity-003（唯一真实运行时正例），5 条负例保持不触发。
- T56 损失 1.7 点；T64 不变（仍 60/60 全判更新）。

## Observation

- 运行时正例稀缺是检测缺失的直接原因；补 20 条合成的运行时格式正例就能恢复
  留出正例的命中。
- 但这是 6 行留出、1 个正例上的单点命中，不能当作强证据；只能说方向成立。
- 门仍不是通用事件检测器：T64 仍全判更新，说明它学到的是“运行时冲击句式”，
  不是事件语义。

## Interpretation

- 打包版本已用 157 行重训（T56 + T60 负例 + 20 正例），`gate.joblib` 与
  `metrics.json` 更新为 T60 1/6 命中、准确率 1.0。
- 下一步要更多运行时正例（真实运行或压力回合）与阈值校准；单条命中不足以让
  S49 依赖检测，但仍可作为运行时阻尼 + 定向触发。
- 正例应继续独立审计，不能由生成器自产自评。

## Follow-up (T97)

T61 的 40 条真实运行时行动上，打包门触发 **33/40**（无标签；多为查弹匣、走路、
问路）。T94 的 0/6→1/6 只在 T60 的 6 行上成立，不能外推到更广的真实输入；
包的运行时安全性被推翻，只能作研究件。

## Conditions

scikit-learn TF-IDF + 逻辑回归；157 行训练；T60 6 行留出；标签为助手撰写 + 助手
审计；单次拟合。

## Principle

缺失类的少量高质量正例可以改变留出行为；但单点命中必须标注样本量，不能包装成
稳定的检测能力。

## Artifacts

`artifacts/goal/sanity-runtime-transfer/{runtime-pos.jsonl,
runtime-pos-verify.jsonl, probe_runtime_pos.py, probe-runtime-pos.json}`；
打包模型 `artifacts/goal/sanity-gate-runtime/{gate.joblib, metrics.json}`。T94。
