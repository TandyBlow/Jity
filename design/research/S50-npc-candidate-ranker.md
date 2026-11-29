# S50 NPC 候选排序模型：合法候选由程序枚举，选择由模型决定

**背景.** S47 的 `behaviorGenerator` 端口没有训练模型；程序模板仍决定 NPC 做什么。数据 Agent 的 `npc-value`（T49）给出 100 个世界状态 × 3–4 个候选行动，助手标注合理性/可执行性/任务收益/风险与选择，正好对应「合法候选 + 行为选择」的分解：程序只枚举合法动作，模型排序。

## 数据

- 来源：`artifacts/goal/npc-value/rows.jsonl`（agent 分支），sha256 `456ff0be…e01f`，100 组 / 400 候选。
- 按 id 哈希 79 train / 21 test；盲标 30 组 choice 24/30 一致，四维 ±1 一致 82–89%。
- 候选是自由行动文本（非模板），标签独立于程序评分。

## 模型

- char 1–3 gram TF-IDF（19,657 词表）+ 二分类逻辑回归（19,658 参数），输入 `世界/状态/角色/目标/候选`，训练目标是该候选是否被选中。
- 21 组留出：top-1 选择准确率 **0.714（15/21）**，随机 0.25；6 个错误见 `report.json`（如 nv-040 选“低温焊裂缝”而人是“烧炭锻新箍”）。
- 排序分数与 Python 导出逐组一致（TS 测试）；模型只排程序给出的候选，不生成文本。

## 运行时端口

- `ActionHandlerOptions.behaviorRanker?: (input) => {order: string[]} | null`；input 含 actor 场景、任务、可见人物/物品、事件、房间、worldId 与候选 `{id,text,category,taskGoal}`。
- 只排序 `checkActionText` 合法的模板候选；未知 id 忽略，缺失 id 保持模板相对顺序；排序后取第一条；端口 abstain/异常 → 模板原顺序（记录）。
- 页面臂：`?behaviorRank=lr` 加载 `/micro/npc-ranker-lr.json`（1.0 MB）；启用排序器时停用行为分类头 `microBehavior`，避免它先返回类别。armInfo `behaviorRank=npc-ranker-lr`。
- 程序模板顺序仍是默认产品与对照；该臂不改变合法性与结算。

## 浏览器证据（2026-11-29）

- 真实页面臂：`?semanticArm=micro-only&behaviorRank=lr`，`turns-extra-2.json` 两回合，`--header-shim --fresh`。
- 结果：COMPLETED、0 failures；两回合正文 99/82 字；刷新恢复 tasksStable/historyStable/overallRestored 全为 true。
- 每回合 12 名 NPC 调用排序器。模型顺序与模板顺序不同：`nono order=bc6,bc4,bc5,bc7,bc1,bc3,bc2`（模板首条是 bc1/bc2 的等待/观察），`chu` 顶层 bc4，`fingel` bc4，`lin` bc5，`shen` bc5；内核日志 `[world-local behavior-ranker] <actor> top=<id> model=<id>`。
- 分数绝对值仍很小（−0.05…0.10），真实场景投影与训练集分布不同；这条证明排序端口、合法候选约束、执行与刷新恢复在浏览器里跑通，不证明排序质量。
- 证据：`results/product/evidence/smoke-npc-ranker-20261129.json`。

## 附带发现：物品冲突的页面触发仍不可达

同轮的复查：`turns-conflict-1.json`「我把赛区路线图从墙边拿起来，摊开看了一眼，再放回墙边。」在 micro-only 臂 1 回合 COMPLETED、0 失败、正文 161 字；结算事实写了「拿起来（只完成一部分）；放回墙边（达到目的）」，但**没有 `去向=` 行、没有 `map` 位置增量、没有 `[world-local conflict]`**。`pointEntityDeltas` 的 first-wins 合并修复与单测仍在；缺口在上游 facts 层不表达物品移动，不在合并层。证据 `smoke-conflict-20261129.json`。下一步：让结算 facts 对物品移动输出结构化目的地（模型/头的表示问题），再用两段移动或双组移动触发页面冲突。

## 局限与下一步

- 运行时场景是结构化投影，候选是短模板；训练集是长篇自述与自由行动文本，分布不同，排序质量不能按 0.714 直接外推。
- 需要真实回合的候选与助手排序（同一场景的模板候选），以及 reasonable=1 的负例；排序器阈值/校准要在独立集上做。
- 排序器只解决“选哪个”，不解决“生成候选”；生成仍由 S47 端口承担。

**Artifacts.** `artifacts/goal/npc-value/{train_ranker.py,rows.jsonl,report.json}`、`frontend/public/micro/npc-ranker-lr.json`、`micro/{npc-ranker.ts,npc-ranker.test.ts,npc-ranker-test-fixture.json}`、`semantics/actions/{index.ts,types.ts}`、`game-model.ts`、`app/world-local/page.tsx`。

## S56 扩展：结构化 space 候选（含委派）

- `actionSpace` 臂的程序候选（`structuredActionCandidates`，含 `delegated` 行）在没有 `behaviorGenerator` 时也可由同一 `behaviorRanker` 排序；日志 `[world-local space-ranker]`。
- 这样 `?action=space&behaviorRank=lr` 首次让「委派候选」和「模型排序」同时存在；此前 space 臂在 ranker 之前返回，委派候选没有模型选择。
- 单测：反转排序后选中最后一条 space 候选，0 次 LLM 调用（actions.test 66 条通过）。页面未跑（内存约 0.7 GB）。
- 委派答复通道、accept/refuse 决策模型、委派专用标签仍缺（S39 设计的控制表不能作为产品机制）。
