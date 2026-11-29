# S30 委派结算门控与学习行动价值（v0）

## 委派结算门控（修复上一轮的问题）

用户指出：委派事件在行动被选中时就发送，结算失败也会送达；事件只保留 5 条，没有消费确认与持久化。

修复：

- 委派只在**结算事实**为 `达到目的/只完成一部分` 时登记（`micro/delegation.ts` 的 `readDelegationFact`）；失败/受阻/无变化不登记。
- 登记点在 `LocalGameModel` 包装 results 端口：从事实文本「让X去L查看」解析目标，按名字解析 id；只保留最近 5 条。
- 消费：被委派者选中 `delegated` 移动时，`onActionChosen` 删除该目标的委派，避免永久重复。
- 测试：`delegation.test.ts` 覆盖成功/失败/目标不存在；`actions.test.ts` 覆盖 `eventsFor` 交付与 `onActionChosen` 回报。
- 复跑 `smoke-space16-extra6-20261129.json`：6/6、0 failures、无 KernelViolation；仍出现委派与 `delegated`（顾岚走西回廊）。

## 学习行动价值 v0（负面结果）

- 数据：16 个 space 运行的控制台记录，按角色顺序把动作与下一结算结果配对，得到 **1074 条**样本（partial 为主；completed 次之；failed/blocked/unaffected 少量）。导出为 `action-value-dataset.v0.jsonl`，训练脚本优先读它，可复现。
- 特征：动词 one-hot、ranker reasons（task/benefit/personality/urgent/danger/stage/delegated…）。
- 模型：多项逻辑回归（sklearn），按运行文件做时间切分：训练 854 / 测试 220（space14–16）。
- 结果：**准确率 0.709，多数类基线 0.605**；completed recall 0.35、partial 0.94、failed 0.12（只抓到 3/25）；macro F1 0.49。模型几乎只会猜 partial，无法识别失败。
- 结论：用当前「近似配对 + ranker 自身特征」学不出可靠行动价值；不能拿它替换规则打分。下一步需要更可靠的标签（事实与动作 id 对齐、人工评分）和更丰富的上下文特征（任务条件、距离、历史），再对比同分布基线。

**Artifacts.** `smoke-space16-extra6-20261129.json`；`micro/delegation.ts`、`game-model.ts`、单测；`action-value-dataset.v0.jsonl`、`train_action_value.py`、`action-value.v0.json`。
