# 真实运行数据生产线（T110）

目标：主动运行 Jity /world-local，采集完整回合过程，作为待标注原料，而不是把
程序或模型输出当正确答案。

## 运行方式

- 驱动：`frontend/scripts/product-acceptance/accept-world-local.mjs`
  （Playwright + Edge headless），只操作页面可见控件，不注入状态。
- 服务：当前工作树的 `/world-local`（本机 3178 dev 服务；3177 是旧构建，
  缺 `__worldSnapshot` 等证据全局，不用）。
- 模型：浏览器本地 wllama；语义 Qwen3-0.6B、叙事 qwen3-1.7b-narr-lora（默认臂）。
- 互斥：脚本启动前取 `resources/local-inference.lock`，运行期间独占本地推理。
- 证据：每次会话一个 JSON（`accept-world-local.mjs` 的 out 文件），每回合结束
  即落盘；崩溃保留已完成的回合。

## 每回合采集字段

| 需求字段 | 证据来源 |
| --- | --- |
| 玩家原始输入 | `turns[].input` |
| 行动前世界状态 | 上一回合 `snapshotAfterTurn`；第 1 回合用静态世界 `initial` |
| 人格/理智/任务/近期经历 | 快照 `transport.state.characters[]`（sanity、personalityChanges、tasks）；近期经历=历史回合正文 |
| 知识 | 世界 schema 没有显式 knowledge 字段；只能从已结算事实与历史正文推导，标注时单列并注明推导来源 |
| NPC 候选与实际行动 | `turns[].actions`（决策行 source/decision/value/issues）+ `submission.calls` 提示 |
| 结算与状态变化 | `turns[].submission.calls`（task/key/stage/prompt/raw/fallback）与前后快照差分 |
| 叙事模型实际输入 | `turns[].product.narration.prompt`、`pointPrompts` |
| 正文与问题 | `turns[].text`、`problems`、`narrationRejections`、`console` |
| 耗时/资源 | `turns[].timings`、`engines[].lastGeneration`、`jsHeap` |

`extract_session.py` 把证据规范化为逐回合 JSONL：保留 before/after 状态视图、
状态差分、NPC 决策、结算调用、叙事输入、正文与问题；只复制，不判断。

## 第一批会话（2026-11-30）

6 个会话 31 回合全部 COMPLETED、0 failures：smoke 5、push 5、talk 5、
ops 5、plan 5、abnormal 6；接受耗时 4.4–28.5 s，整回合 47–87 s，正文
54–128 字。原始证据（约 11 MB/5 回合）在 `.local/real-runs/raw/`，规范化
逐回合 JSONL 在 `sessions/`。前 10 回合已由 10 个独立标注 agent 完成五组
任务，结果在 `annotations/batch1/`。

## 测试玩家计划

首批 6 种倾向，每种至少 3 个会话（约 7 回合/会话）：

1. 谨慎探索：先观察、少移动、频繁确认。
2. 主动推进任务：围绕当前任务连续行动。
3. 频繁交流：优先向 NPC 问信息、交涉。
4. 复杂操作：复合动作、物品组合、条件行动。
5. 计划改变：中途换目标、放弃或改道。
6. 异常输入：无关动作、重复动作、越权尝试、无意义语句。

首批目标 300 回合，约 40–45 个会话；分批交付，每批 50 回合左右。
优先覆盖缺失行为（人格/理智变化、任务演化、NPC 协作、结算失败），
不重复采集普通移动和物品检查。

## 世界

当前只有 `dragon-raja-free-day` 一个可玩静态世界。跨世界采集需要新增静态
世界文件与多世界加载；静态世界路径与注册哈希目前写死在产品页
（`static-world-registration.ts`），属于产品改动，需与产品分支协调后再做。
第一批先在龙族世界跑通，世界 2/3 作为下一批交付。

## 首批观察（待复核）

- 位置更新任务在 2 个回合输出占位符 `containerId: "地点id"`、`slotId: "lower_stairs"`，
  位置没有真正变化；随后正文写“走到诺诺身边”，与结算事实不符。
- 双评委对 smoke+push 10 回合正文 **0/10 接受**（一致 10/10）：未结算的移动、
  问话回答、递物被写成已发生；结算事实块只有状态与 NPC 事件时尤其明显。
- 结算调用在证据里只有 promptChars，没有 prompt 原文（叙事 prompt 有）；需要
  产品侧暴露 settlement 任务输入，或在采集壳里加模型调用钩子。

## 标注与评价边界

- 采集记录是原料：程序解析、模型决策与正文都可能错，标注必须独立判断。
- 双人独立标注 + 分歧复核；AI 评价与真人评价分栏。
- 开发侧不得用独立评价样本调参。
- 真实运行记录保留完整原文，供用户直接阅读比较。
