# S52 子任务有效性模型：程序提议、模型判定

**背景.** 子任务职责要求区分目标/行动/事实，并验证父任务关联、人物归属与实际必要性。micro-only 页面仍由程序提议器（`micro/subtasks.ts`）用事实标记生成子任务，`readSubtaskProposals` 只用结构/措辞规则过滤。数据 Agent 的 T59 `subtask-validity` 给出 120 行独立助手标注，四类各 30：valid / restatement / wrong_owner / parent_conflict；92 train / 28 test。这正是「验证」部分的监督信号。

## 模型

- char 1–3 gram TF-IDF + 逻辑回归对照：4 类 acc 0.750 / macro-F1 0.752（多数类 0.25）。
- MiniRBT-H256 四类头，3 seed：acc **0.976 ± 0.017**（0.964 / 1.0 / 0.964），macro-F1 0.976 ± 0.017；28 行留出未参与训练/调参。
- 混淆（seed 0，行真值列预测，valid/restatement/wrong_owner/parent_conflict）：7/0/0/0；0/7/0/0；1/0/6/0；0/0/0/7。唯一错误是一个 wrong_owner 被判 valid。
- 导出 int8：PyTorch↔ONNX 28/28 一致，int8 留出 acc 0.964，10.6 MB。

## 运行时端口

- `createSubtaskJudge`：MiniRBT 编码器 + 四类头；输入 `父任务/状态/事件/提议/执行者`，事件取提议的 basis 事实文本，状态投影为 `房间=…；在场=…`。
- `createJudgedSubtasks(base, judge)`：程序提议器照常生成候选；判定为 confident 非 valid（阈值 0.5）的候选被丢弃并记录；judge 返回 null、置信度低或异常时保留程序候选，绝不静默删除。日志 `[world-local subtask-judge] proposed/kept/dropped`。
- 页面臂：`?subtaskJudge=minirbt` 加载 `/micro/subtask-validity-int8.onnx`；默认程序提议器与过滤规则仍是对照。
- 程序只负责枚举与结构校验；「是否值得加入/归属是否正确」由模型判定。

## 浏览器证据（2026-11-29）

- 真实页面臂：`?semanticArm=micro-only&subtaskJudge=minirbt`，`turns-subtask-2.json`（「我确认了从服务巷到西回廊的通行情况」→「我在巷口等着」），`--header-shim --fresh`。
- 结果：COMPLETED、0 failures、两回合正文 156/151 字；armInfo `subtaskJudge=subtask-validity-minirbt`。
- 回合 1 程序提议「确认西回廊是否仍能通行」，模型判 `restatement:0.84`，`proposed=1 kept=0 dropped=1`——子任务未写入状态；回合 2 无提议，未调用模型。提议复述了刚完成的“确认通行情况”动作，与 T59 restatement 的定义一致。
- 这是模型判定改变已提交状态的真实页面证据（不是只跑链路）；证据 `results/product/evidence/smoke-subtask-judge-20261129.json` 与 `smoke-subtask-judge2-20261129.json`。

## 局限与下一步

- 程序提议器用事实标记生成候选；模型只做有效性判定，不生成子任务。目标架构需要生成式提议模型。
- 真实投影是紧凑场景（房间/在场）＋basised 事实；T59 的场景是长篇叙述，分布不同。0.976 是对 T59 留出的成绩，不能直接外推到页面提议。
- 需要数据 Agent 用真实回合的提议与助手判定做独立测试；下一步再考虑把判定接到任务账本的父任务/归属更新。

**Artifacts.** `artifacts/goal/subtask-validity/{train_minirbt.py,export_onnx.py,minirbt.json,export-report.json}`、`frontend/public/micro/subtask-validity-int8.onnx`、`micro/{subtask-judge.ts,subtask-judge.test.ts}`、`app/world-local/page.tsx`。
