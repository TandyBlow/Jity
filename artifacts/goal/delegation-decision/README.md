# 委派决策输入种子（未标注）

**目的.** 给数据 Agent 的 S59 标注请求提供 40–60 行真实来源的输入种子。每行是一个“被委派者收到请求时”的场景；**没有 decision / reason / counterTargetId / answerText / 期望标签**。

**规范.** `design/research/S59-delegation-label-request-and-answer-protocol.md`；架构约束见 S42（决定必须由模型输出，本文件只是输入，不是规则答案）。

## 规模

- 46 行；4 个真实请求组，每组 11–12 个单条件变体。
- 组分布：g1-manstein-doctor-west_arcade=11, g2-doctor-manstein-rest=11, g3-doctor-lin-rest=12, g4-chu-nono-top=12。
- 变体分布：baseline=4, counter_visible=4, danger=4, delegator_presence=4, far_place=4, hold=4, low_sanity=4, no_conflict=4, own_urgent=3, requested_critical=4, trusted_delegator=4, own_critical=3。

## 真实来源

| 组 | 请求（真实文本） | 来源文件 | 回合 | 状态快照 |
| --- | --- | --- | --- | --- |
| g1 | 曼施坦因让顾岚去西回廊查看情况。 | `results/product/evidence/09-acceptance.json` | 3 | 回合 2 末（请求回合开始） |
| g2 | 顾岚让曼施坦因去医护休息区查看情况。 | `results/product/evidence/smoke-space17-extra6-20261129.json` | 6 | 回合 5 末 |
| g3 | 顾岚让林亦舟去医护休息区查看情况。 | `results/product/evidence/09-acceptance.json` | 6 | 回合 5 末 |
| g4 | 楚子航让诺诺去顶层查看情况。 | `results/product/evidence/smoke-space10-extra6-20261129.json` | 4 | 回合 3 末 |

每行的 `source.request` 记录文件、回合、turnId、console 行、pointId、文件 sha256；`source.state` 记录状态快照的来源与 `timing=start_of_request_turn`。真实证据里只有 4 种委派请求（23 次投递）；按请求文本去重只有 4 组，同一请求在不同重跑里的目标状态签名只有 5 种，所以没有把重复运行当独立样本。变体是为 S59 的条件对比构造的，不是新的真实投递。g4 的请求文本是真实动作原句，使用简称「顶层」；`placeId/placeName` 用注册地点「钟楼顶层」，不改写原文。

## 变体

| 变体 | 改动 | 合成字段 |
| --- | --- | --- |
| baseline | 无 | 无 |
| own_urgent | 加一条真实世界里的期限任务（医生用停赛通知，林亦舟/诺诺用 15:45 旗台目标；曼施坦因基线已含期限任务，跳过） | 任务归属 |
| own_critical | 加 `task_doctor_treat` 的真实目标（医生组已是真实 pending，跳过） | 任务归属 |
| hold | 加 `task_chu_hold` 真实目标，角色移到钟楼 | 任务归属、房间、可见人物、路径 |
| delegator_presence | 翻转委派者是否同室可见 | 同室关系、`fromVisible` |
| danger | `perceivedEvents` 加真实片段「那边还在交火。」（来自 `smoke-appraisal-danger-20261129`） | 事件借用 |
| low_sanity | 理智设为 29（林亦舟的真实观测值） | 数值借用 |
| counter_visible | 同室加入唐骁（姓名/外貌真实，同室关系合成） | 同室关系 |
| far_place | 地点改为 `tunnel` 或 `top`，重写请求文本 | 地点、文本、路径 |
| no_conflict | 清空 pending 任务 | 任务列表 |
| trusted_delegator | 委派者改为主角路明非，重写请求文本 | 委派者、文本、taskGoal |
| requested_critical | 请求文本改为「查看伤情」，taskGoal 用接诊目标 | 文本、taskGoal |

标注视图 = 整行去掉 `source`；标注者不得读 `source.variant` / `source.syntheticFields`，否则会看到条件名。

## 字段真实性

**真实（来自已提交快照或真实动作文本）**：`actor.id/name/personality/sanity/roomId/roomName/visible/held`、`tasks`（baseline）、`request.text/fromId/fromName/placeId/placeName/taskGoal`（baseline）、`context.time/roomPath/placePath`、全部 `source`。

**合成（逐行写在 `source.syntheticFields`）**：借用任务的目标与归属、理智 29、同室关系、危险事件片段、远端地点与重写文本、清空任务、主角委派。

**未能重建**：
- `request.fromRole`：状态里没有角色字段，留 `null`。
- 决策时刻的精确同室/事件：只有回合末快照；`timing=start_of_request_turn` 是请求回合开始的状态，不是同一回合内目标行动瞬间的状态。
- `context.perceivedEvents`：证据没有按角色保存事件流；baseline 为空，只有 danger 变体借用一条真实片段。
- `request.depth`：证据没有记录；baseline 按 0 处理（当前没有 counter 链），属推断值。
- 角色对委派者的知识/信任：状态里没有关系或知识字段，输入只给名字、是否同室和可见外貌。
- 变体是否真的投递过：没有；只有 baseline 对应真实投递。

## 文件

- `inputs.jsonl`：46 行，sha256 `e36f2ed96e6f40b445858d9f4164458d4e2497e381abdef367b11908589932c6`。
- 生成脚本：`artifacts/goal/delegation-decision/build_inputs.py`（只读取证据并写本目录）。
- 证据文件 sha256：`09-acceptance.json` `16ace35228faa404e8409b89d66b3cda477d0fc9e9acd7ec93478172f4ec168c`；`smoke-space17-extra6-20261129.json` `401faa60193ba723348883a10aba2c0c2295c363af5bf61047d6fef3fe339e12`；`smoke-space10-extra6-20261129.json` `c5f7776dda496dba826df9f74335ac8a501039ac371e45a745db91a37bffe364`。

## 校验

```bash
python -X utf8 -c "import json; rows=[json.loads(l) for l in open('artifacts/goal/delegation-decision/inputs.jsonl',encoding='utf-8')]; print(len(rows), sorted(rows[0]))"
```

预期：46 行；无 `decision/reason/counterTargetId/answerText` 顶层字段；每行 `source.request.file/turn/fileSha256` 与 `source.state` 齐全。
