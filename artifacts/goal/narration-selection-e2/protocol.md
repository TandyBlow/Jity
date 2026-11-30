# E2 事实级选择标注协议（2026-11-30）

**单位.** 叙事输入 brief 的"事实："块按 `；。/换行` 切分；每个片段一个标签。

**角色（role）与选择（select）：**

| role | 例子 | select |
| --- | --- | --- |
| intent | "玩家这回合让X做的事：…" | forbidden（只能经结算结果进入正文） |
| result | "这一回合的结算结果：…（达到目的/没有成功）" | must（本回合事件） |
| meta | "涉及=nono" | forbidden（结算元数据） |
| scene | 时间、地点、人物/物品描述 | optional |

**三值轴（只对 result 片段）：**

- `action_exists` ∈ {yes, partial, no}：行动是否发生。
- `goal_outcome` ∈ {achieved, partial, not}：目标结果。

"部分完成"必须如实标 partial，不允许压成 yes/no（E1 标注显示正文两个方向都会错）。

**评价用法.**

1. 选择器输出 selected fact idx 集合；must 被漏选记 selection error。
2. 实现器只许写 selected；逐句对照 intent/forbidden 片段检查断言。
3. 含 `action_exists=no` 的片段被写成发生 = permission error；
   `goal_outcome=partial` 被写成 achieved 或 not = outcome error。

**当前批次.** `labels-abn.jsonl`：abn-01/02/04 三回合（玩家 point），
由本 Agent 标注；后续扩到 T111 全量，并按会话留出。

## 约定补充（2026-11-30 第二批）

- 结算段从"这一回合的结算结果"片段起、到"时间到了"片段前；其中 `涉及=` 记为 meta。
- `action_exists` 指行动本身是否发生，`goal_outcome` 指目标结果：
  "命令对方跪下（没有成功）" = yes/not（命令发出、目标失败）；
  "把门闩插上（只完成一部分）" = partial/partial；
  "原地转圈直到晕倒（没有成功）" = yes/not（转圈发生、晕倒未发生），按此约定标注。
- 条件句未触发（ops-04）标 partial/partial，并在 note 写明"条件未触发"。

## 标注单元修正（2026-11-30）

首轮 CV 暴露：结算段按标点切分后，`（达到目的）/（只完成一部分）/（没有成功）` 等
结果标记被当成独立的 must 片段（68 个 must 中 27 个）。标记不是事实单元：
现统一 role=marker、select=forbidden，结果文本本身保留 must 且三值轴不变。
修正后 431 片段 = must 41 / forbidden 66 / optional 324。

首轮 CV（must 召回 0.882 / plan 精确率 0.409 / smoke 召回 0.5）基于旧标签，
**作废，不再引用**；用修正标签重新做会话留一 CV（HPC）。
