# S30b 行动价值 v1：精确配对、分组评估与否决结论

## 结论

v1 **不能作为排序器上线，也还不能作为失败否决上线**。按诚实的签名留出评估，failed recall@P≥0.7 只有 **36.4%**（precision 82.1%，flag 39/1153），blocked 18.5%；turn/run 分组的 96% 主要来自同签名重复（94.9% 测试行在训练折有完全相同的签名），整类签名留出后掉到 82%。更根本的问题：标签是 micro results 分类器的输出，不是任务进度。唯一可考虑的是影子模式：只记录 veto 命中与后续结果，不改选择。

## 配对修正

控制台顺序是：`space` 动作 → 该动作自己的 results 组 → 组内该 actor 的事实 → `results group_N`。按「ACT 与下一个 RES 之间、同 actor 的唯一 OUT」精确配对，16 个 run 得 **1242** 个动作，**1153** 个有唯一事实，**89** 个（7.2%）组返回空（弃权）。

v0 的近似配对（同 actor 第 i 个动作配第 i 个事实）在 1074 行里有 **169 行不可用**：57 行（5.3%）对应动作根本没有事实，112/1017（11.0%）拿到的是别的动作的标签；v0 的 153 个 failed 里只有 **73** 个在精确配对下仍是 failed/blocked（precision 47.7%）。v0 还漏了 run 17（79 行）。S30 的 failed recall 0.12 主要来自这里，不是模型能力上限。

## 指标

全部为 out-of-fold 预测。`failed@P70` = failed 概率阈值扫描中 precision≥0.70 时的最大 recall；`pairwise` 为同一 (file, turn) 内按期望进度排序的成对准确率；`NDCG@5` 用 achieved=2/partial=1/blocked=failed=0。多数类基线 0.655。

| 分组 | 同签名在训练折 | 模型 | acc | macro F1 | failed P/R | blocked P/R | failed@P70 | pairwise | NDCG@5 |
|---|---|---|---|---|---|---|---|---|---|
| turn 6 折 | 1094/1153 | logreg | 0.963 | 0.960 | 0.912/0.943 | 1.00/1.00 | 0.955 | 0.988 | 0.982 |
| turn 6 折 | 1094/1153 | hgb | 0.966 | 0.957 | 0.879/0.909 | 1.00/1.00 | 0.977 | 0.990 | 0.983 |
| run 留一 | 1076/1153 | logreg | 0.963 | 0.960 | 0.912/0.943 | 1.00/1.00 | 0.943 | 0.986 | 0.981 |
| run 留一 | 1076/1153 | hgb | 0.968 | 0.960 | 0.908/0.898 | 1.00/1.00 | 0.943 | 0.987 | 0.981 |
| 签名 5 折 | 0/1153 | logreg | 0.821 | 0.613 | 0.821/0.364 | 1.00/0.185 | 0.364 | 0.824 | 0.923 |
| 签名 5 折 | 0/1153 | hgb | 0.820 | 0.598 | 0.500/0.364 | 1.00/0.185 | 0.364 | 0.837 | 0.928 |
| 签名 5 折，去身份特征 | 0/1153 | logreg | 0.659 | 0.324 | — | — | 0.000 | 0.674 | 0.796 |
| 签名 5 折，去身份特征 | 0/1153 | hgb | 0.589 | 0.286 | — | — | 0.000 | 0.707 | 0.802 |
| 动词先验（turn 分组） | — | 查表 | 0.736 | — | — | — | 0.136 | 0.792 | 0.840 |

逐类 P/R（同一批 out-of-fold 预测）：

| 模型/分组 | achieved | partial | blocked | failed |
|---|---|---|---|---|
| turn 6 折 logreg | 0.937/0.944 | 0.977/0.971 | 1.00/1.00 | 0.912/0.943 |
| run 留一 logreg | 0.940/0.940 | 0.976/0.972 | 1.00/1.00 | 0.912/0.943 |
| 签名 5 折 logreg | 0.855/0.689 | 0.812/0.947 | 1.00/0.185 | 0.821/0.364 |
| 签名 5 折 hgb | 0.927/0.675 | 0.817/0.950 | 1.00/0.185 | 0.500/0.364 |

现规则分数作为排序器：pairwise 0.530、NDCG 0.706（跨 actor；本来就不是它的目标）。签名留出时 actor-turn 只有 56 对，logreg 0.857、hgb 0.214，样本太小，不能当排序证据。

「同签名」= (verb, task, planStage, object, target, location, 全部 flags) 完全相同。turn/run 分组下 94.9% 的测试行在训练折有同签名行；run 留一里 77 行未见签名也有 0.96，但这些只是差一个 flag 的近邻。签名分组把整类签名留出后，failed@P70 从 0.94 掉到 0.36，去掉 task/地点/目标身份特征后再掉到 0，这才是新组合的估计。LR 权重也印证：failed 前三是 `task=task_fingel_help`、`task=task_doctor_signal`、`loc=control`，achieved 第一是 `task=task_chu_hatch`。

## 三个数据缺陷

**1. 标签是结算分类器的意见，不是任务进度。** 1153 个标签里 870（75.5%）只可能来自 micro results 模型——对 space 的单子动作，程序规则只能产出 achieved（priorBlocked 需要 dependsOn，而 space 动作没有）。blocked 27/27 全落在 检查，示意 12/12 failed，等待 32/64 failed，询问 183/192 partial：这些是分类器的动词先验，不是游戏事实。480 个标签的模型输入还含未记录的骰点（result 1–20），但各点数仍以 partial 为主，骰点不是主要噪声源。证据里的 `turn.after.tasks` 只有玩家任务，NPC 任务状态差分不存在，所以 achieved 是否推进任务无法验证。

**2. v0 配对与缺失有偏。** 见上：169/1074（15.7%）行不可用，failed precision 47.7%，漏 run 17。精确配对后仍有 89/1242（7.2%）动作因整组弃权没有标签；它们 100% 带任务，集中在 提醒（42/170，24.7%）、委派（5/17，29.4%）、求助（11/54，20.4%）、走向（31/282，11.0%），正好是 ranker 最偏好的 coordinate/approach 动作。缺失不是随机的，训练集系统性丢掉了最难判的那批。

**3. 只有被选中的动作，且指标是签名记忆。** 1001/1153（86.8%）带任务、1024/1153 带 new_verb；15 个 ranker 特征里 6 个在数据中从未出现（scene_danger、critical_task、recent_signature、recent_failed、delegated_own_urgent、stage_done）。每个 actor 每回合只记录 argmax 一个动作，actor-turn 内 ≥2 个动作的只有 36 个单元（56 对），没有任何反事实结果。结论：模型学的是「这个候选签名在其它 run 里被结算分类器判成什么」，不是「这个动作在这里值不值得选」。

## 若强行接入 action-policy.ts 的确切改动与风险

位置：`frontend/src/lib/world-engine/local/micro/action-policy.ts`，`rankStructuredActions` 的 map 末尾、`new_verb` 块之后、`return` 之前（此时 `reasons` 已含全部特征）：

```ts
const risk = valueRisk(row, reasons);   // 移植 logreg 的 P(failed)，78 维二值特征
if (risk >= 0.52) { score -= 4; reasons.push('value_veto'); }
```

`valueRisk` 必须按训练时的编码逐位对齐：benefit 只用「有无」（证据里没有数值），task/地点/目标 id 用冻结词表，表外映射 other。

风险：阈值 0.517 是在「被选中的动作」上按 P≥0.70 标定的，对占多数的未选候选没有精度估计；36% 的 recall 会漏掉三分之二的失败；标签源是 results 分类器，它一换这个头就过期；`-4` 会压过 task(+2)+goal(+1) 的组合，可能把 NPC 推离任务。**不建议现在合入。**

## 下一步原子动作

在 `semantics/actions/index.ts` 选择点（`rankStructuredActions` 返回后）每次机会记录 top-5 候选的完整结构字段与分数（id、verb、taskId、planStage、数值 benefit、delegated、object/target/location、score、reasons）到一行 `[world-local space-candidates]`；重跑 6 回合，算 v1 价值头的 argmax 与现规则 argmax 的翻转率。翻转 <2% 就放弃学习排序；翻转显著再开 ε=0.1 探索臂，让未选候选也拿到结算结果。这比继续调模型便宜，且直接回答「值不值得接」。

## 候选记录实测（2026-11-29，`smoke-candidates2-space-extra6`）

- top-5 记录已上线（紧凑行 `[world-local space-candidates]`）。79 次决策、平均 5.0 个候选、12 种动词；求助 60、报告 59、询问 55、查看 52、检查 52。
- **38/79 次 top1 与 top2 同分**（平均差 1.05）：现规则在近一半机会上靠顺序决胜，价值头只需打破平局就可能改变选择。
- 重复 top 签名：qin 4 次、fingel 3 次；13 名角色中 5 名有重复。
- 下一步：在这 395 条候选上算 v1 价值头的 argmax 翻转率；翻转显著再开 ε 探索臂，用未选候选的真实结算补齐反事实。

## 翻转筛查（2026-11-29）

- 用同一候选日志的 7 个可重叠特征（verb/task/object/target/location/stage/delegated）在 1153 条精确配对上训练 Ridge（progress = achieved 2 / partial 1 / failed 0），再给 79 次决策的 top-5 打分。
- **60/79 次（75.9%）模型 argmax 与规则 top-1 不同**，19 次两模型分数完全相同；按规则 top 动词分布：询问 13、走向 9、检查 9、提醒 8。
- 这不是「模型更好」：特征含身份、标签是结算分类器意见（S30b 三项数据缺陷不变）。它说明规则 top-1 在价值近似下高度不稳定，值得开 ε=0.1 探索臂收集未选候选的真实结算，而不是直接上线排序器。
- Artifacts：`artifacts/goal/npc-candidates/{rank_flip.py,flip-report.json}`。

## 探索臂首跑（2026-11-29，`smoke-explore-space-extra6`）

- `?action=space&explore=0.1`：6/6 COMPLETED、0 failures；78 次决策，7 次探索（ε=0.1），72 次可配对结果。
- 探索选中的动作：查看 2、检查 3、放下 1、求助 1；结果 completed 3 / partial 2 / blocked 1。
- 规则 top：completed 18 / partial 44 / failed 3 / blocked 1；top 动词以走向 19、提醒 10、询问 9 为主。
- 样本太小，不能据此说非 top 更好；机制已工作——未选候选开始获得真实结算标签。下一步：ε 扫描与更长回合，把探索标签并入价值训练，并给探索动作单独记录候选排名/分数。

Artifacts：`artifacts/goal/npc-candidates/analyze_explore.py`、`smoke-explore-space-extra6-20261129-explore.json`。

## Artifacts

`artifacts/goal/action-value-v1/build.py`、`train.py`、`action-value-v1.jsonl`、`audit.json`、`metrics.json`；证据仍来自 `results/product/evidence/smoke-space*-extra6-*.json`。训练全程约 1 分 28 秒，CPU，无浏览器。
