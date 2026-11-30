# E2 事实选择器（2026-11-30）

**任务.** 叙事输入 brief 的每个事实片段三分类：`must`（本回合事件，必须可写）、
`optional`（场景/人物描述，可略）、`forbidden`（意图行/结算元数据，不得作为正文断言来源）。
实现器只许写 must+optional 中被选中的子集；forbidden 被断言即权限错误。

## 数据

`labels-abn.jsonl` / `labels-abn2.jsonl` / `labels-abn3.jsonl`：T111 batch1
全部 28 个带结算段的玩家回合，按 `protocol.md` 标注；每条 = 玩家输入 + 片段文本
+ 角色 + 三值轴（result 片段）。标注由本 Agent 完成，尚未做第二人复核。

## 评价（`train_selector.py` → `selector-report.json`）

- 6 个会话（abn/ops/plan/push/talk/smoke）**留一交叉验证**；每次重训。
- 指标：must 召回/精确率、forbidden 被预测为 must 的比例、全标签准确率，
  并对照"全部 optional"的多数类基线。
- 片段文本保留运行时标记（"玩家这回合让…"/"这一回合的结算结果"），运行时
  brief 同样带这些标记，属于合法输入；但需在结果解读时注明。

## 注意

- 28 回合样本小，push-01/02 两回合的结算缺玩家行动结果、smoke-05 含
  被阻止动作（action_exists=no），已按 note 字段记录。
- 选择器通过后，下一步才接实现器受限生成（E3）。
