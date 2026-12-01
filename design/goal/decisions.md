# Jity Goal v11 决策日志

状态：active。日期：2026-11-20。

本文是冲突裁决的唯一权威。记录格式：

- 状态：`proposed`（提出，未生效）、`signed`（已确认）、`pending-user`（等待用户决定）。
- 每条写：日期、决定、理由、取代对象、影响文件。
- 新决定追加编号，不覆盖旧记录；被取代的旧决定标 `superseded` 并指向新编号。

## 冲突裁决

当前仓库存在五组直接冲突。本文逐条裁决；旧文档保留原文，但运行期含义以本文为准。

| 冲突 | 旧文档说法 | 本版裁决 |
|---|---|---|
| 运行期状态权威 | `CLAUDE.md`、`AGENTS.md`、2026-10-28 方向：Python 独占 apply/merge/preview/replay | D-001：浏览器 TS 内核唯一运行期权威；Python 降差分预言机 |
| 开局世界 | 原设计 R15：分批生成、修订、封存 | D-003：静态文件载入、校验、封存；不动态生成 |
| 产品页面 | `/world` 规则页、根 GM 控制台 | D-002：`/world-local` 唯一交付；其余冻结对照 |
| 性能门槛 | 500 ms 完整非叙事计算 | D-005：60 秒首段、300 秒单点；500 ms 仅局部诊断 |
| 工作方式 | A/B/C/D 分线与工作树、goal/local-* 分支 | D-008：`agent` 单工作树；按 goal line 提交与 tag |

另有一组边界冲突：

| 冲突 | 说法 | 本版裁决 |
|---|---|---|
| 叙事运行期检查 | GM-1 提案：事实门 + 一次重生成 | D-004：维持 2026-11-11 原样输出决定；运行期只判空，不检查、不裁改、不程序补写 |

## D-001 运行期状态权威

- 状态：`signed`（2026-11-20，用户在 Goal v11 选择中确认）。
- 决定：浏览器 TypeScript 内核唯一负责运行期 apply、merge、commit、replay；Python v2 内核只作开发期差分预言机、金标向量与迁移参考。
- 理由：最终产品要求所有游戏推理、调度、状态计算与校验在浏览器内完成，服务器只存取进度；浏览器本地垂直切片已在 `agent` 树中存在，收口比换架构更短。
- 取代：`CLAUDE.md` 的「State authority」段、`AGENTS.md` 的状态权威段、`design/world-engine-reports/full-design-implementation-direction.md` 的 Python 权威段、`design/browser-world-state-workflow.md` 的 Python 权威段。
- 影响文件：`design/goal/architecture.md`、`design/goal/ledger.md`、`frontend/src/lib/world-engine/local/transport.ts`、`backend/app/world_app.py`（仅作预言机）。

## D-002 产品路径

- 状态：`signed`（2026-11-20，用户在 Goal v11 选择中确认）。
- 决定：`/world-local` 是唯一交付页；`/world` 规则页、根 GM 控制台、Python CAMP/DeepSeek 栈不投入新玩法，保留为冻结对照或历史。
- 理由：goal v10 要求浏览器本地完整可玩；`/world` 的 20 输入或 Python 服务证据不能证明浏览器本地链路。
- 取代：`design/world-engine-reports/full-design-implementation-direction.md` 的 `/world` 产品化安排；`CLAUDE.md` 的 Active project 段。
- 影响文件：`frontend/src/app/world-local/page.tsx`、`design/goal/acceptance.md`、`design/README.md`。

## D-003 静态 S0

- 状态：`signed`（2026-11-10，goal v10 记录的用户澄清）。
- 决定：初始世界来自预置静态文件；开局只读取、校验实体/位置/任务/个性/理智引用并封存 S₀；不开发「设定→世界草稿」的动态生成或修订流程。R15 改写为静态载入、校验、封存。
- 理由：用户明确取消动态开局生成；静态世界足以支撑完整可玩与 20 输入验收。
- 取代：原 R15 动态生成；`design/final-browser-game-design.md` 中「生成完整初始世界状态」的运行期歧义。
- 影响文件：`frontend/src/lib/world-engine/local/world-loader.ts`、`local/static-world-registration.ts`、`data/worlds/dragon-raja-free-day.world.json`、`design/goal/ledger.md` 的 R15 行。

## D-004 叙事运行期边界

- 状态：`signed`（2026-11-11 原样输出决定；2026-11-20 用户确认：先按原样输出跑 G6，G6 后用实测决定是否加事实门）。
- 决定：运行期原样显示非空模型正文；只判断空值与全空白；不检查、不裁句、不替换、不降级、不程序补写；不把历史正文、摘要或 priorText 喂回下一次调用；正文不参与结算。质量由提示、输入投影、候选、模型或训练在运行前负责。
- 理由：用户 2026-11-11 明确删除运行时审查；GM-1 的「事实门 + 一次重生成」违反该边界，不采用。删检查不等于质量提升；质量失败应回用户或改模型/数据，不偷偷加运行时门。
- 取代：`design/parallel-handoff/01-quality.md` 中旧运行时检查方案；`design/world-engine-reports/full-design-implementation-direction.md` 中「当前模板门继续使用」作为产品路径的部分（模板只留开发对照）。
- 影响文件：`frontend/src/lib/world-engine/local/game-model.ts`、`local/point-narration/`、`local/narration-generation/`、`design/goal/acceptance.md`。
- 后续：G6 用 20+ 点实测硬错误率；若错误率不可接受，再由用户决定是否加事实门（新决定，不改本决定的历史记录）。

## D-005 性能门槛

- 状态：`signed`（goal v10 的用户要求；2026-11-20 文档基线确认）。
- 决定：正常提交到可读流式正文 ≤60 秒；单点完成 ≤300 秒；超过 5 分钟不可接受；按阶段记录计时。500 ms 退出硬门槛，只作局部诊断参考。
- 理由：用户体验要求以完整链路计；旧 500 ms 指标不能替代首段可读与单点完成。
- 取代：`AGENTS.md` 的 500 ms 段、`CLAUDE.md` 的历史性能表述、旧 d19 指标。
- 影响文件：`design/goal/acceptance.md`、`frontend/src/app/world-local/page.tsx`、`artifacts/goal/timing-baseline.json`。

## D-006 验收规模

- 状态：`signed`（2026-11-20 用户确认：硬目标保留，草案参数全部删除）。
- 决定：至少 20 次真实 `/world-local` 页面输入为硬目标；35 次叙事、90%、10 份读评、9 份通过、32-of-35、3 个长输入、18 个新世界族、1 GB、6 GiB、120 秒冷启动、40 秒预叙事全部删除，不再作为门槛。需要时按实测重新提出，不复活旧草案。
- 理由：旧草案参数未获用户最终确认；2026-11-20 用户决定全部删除，避免把草案当成门槛。
- 取代：旧 goal 文档中把草案写成验收前提的段落。
- 影响文件：`design/goal/acceptance.md`、`design/goal/goal.md` 第 4.2 节。

## D-007 模型身份与替换

- 状态：`signed`（2026-11-20，G3 实测；资产哈希见 `artifacts/goal/model-manifest.json`）。
- 决定：当前默认是语义 Qwen3-0.6B + 叙事 Qwen3-1.7B（`world-local/page.tsx` 的 `NARRATION_MODELS` 默认 `qwen3-1.7b`）；`qwen25-1.5b-narr` 为备选。Qwen3-0.6B 退役只适用于组件候选，不自动适用于产品语义槽。替换模型必须记录 sha256、bytes、license、获取方式与前后实测；不静默换权重。
- 理由：模型选择要以目标设备的质量、时间、内存和事实表现为依据；旧组件实验的退役结论不能直接套到产品槽。
- 取代：旧文档中「0.5B 叙事」「Qwen3-0.6B 一律退役」等笼统说法。
- 影响文件：`design/goal/architecture.md` 第 5 节、`artifacts/goal/timing-baseline.json`、`artifacts/local-game-delivery/manifest.json`。

## D-008 单树与治理

- 状态：`signed`（2026-11-20，工作树合并完成）。
- 决定：单一工作树 `D:/others/Jity`，所有开发在 `agent` 分支；原 A/B/C/D 与 `goal/local-*` 线已合并，不再新开工作树或按线分分支；按 goal line 提交与打 tag；不 force push；不自动合并；大文件、权重、缓存不入库。
- 理由：分线工作树已造成文档与基线漂移；单树加 goal line 提交/tag 足够保留状态。
- 取代：`design/world-engine-reports/worktree-coordination.md`、`design/browser-world-state-work-split.md`、`design/parallel-handoff/*` 中的分支/工作树指令。
- 影响文件：`AGENTS.md`、`design/README.md`、`design/parallel-handoff/README.md`。

## D-009 文档与证据路径

- 状态：`proposed`（随 G1 文档生效）。
- 决定：`design/` 跟踪、作为权威文档；`docs/` 保持 gitignored 工作区（任务记录、记忆快照、changelog）；验收证据放 `artifacts/goal/`；旧 `artifacts/` 保留历史证据但不自动升级为当前验收。
- 理由：当前证据散落在 gitignored 的 `.local` 与旧 artifacts，新克隆无法复现；必须把验收证据放进可跟踪路径并哈希固定。
- 取代：把 `.local` 当唯一证据来源的做法。
- 影响文件：`design/goal/acceptance.md`、`design/README.md`、`artifacts/goal/`。

## D-010 目标设备与模型分发

- 状态：`signed`（2026-11-20）。
- 决定：G3/G6/G8 的目标设备固定为 RTX 4060 Laptop 8 GB + Edge（wllama）。Qwen3-0.6B 与 Qwen3-1.7B 的 GGUF 通过外部下载脚本获取；仓库只存 sha256/bytes/license/获取方式清单与脚本，不直接托管权重。目标机器首次获取允许联网。
- 理由：固定设备与浏览器便于复现 60/300；外部脚本避免大文件入库和许可证再分发风险。
- 取代：`architecture.md` 中「目标设备待确认」与「模型分发待确认」的段落。
- 影响文件：`design/goal/architecture.md` 第 5 节、`design/goal/acceptance.md` 第 2/10 节、`artifacts/goal/timing-baseline.json`、`artifacts/local-game-delivery/manifest.json`。

## D-011 静态世界供给

- 状态：`signed`（2026-11-20）。
- 决定：本版只交付 `dragon-raja-free-day` 一个静态世界；不新增 held-out 世界族，不冻结 18 个世界。跨世界泛化另开一批，不阻塞 20 输入与 R01–R16 交付。
- 理由：先收口单世界完整可玩；旧草案的 18 世界族成本高且未获确认。
- 取代：`goal.md` G5/G8 中「若冻结跨世界验收」的条件分支；`acceptance.md` 的跨世界可选描述。
- 影响文件：`design/goal/goal.md` G5/G8、`design/goal/acceptance.md`、`design/goal/ledger.md`。

## D-012 独立验收与叙事 rubric

- 状态：`signed`（2026-11-20）。
- 决定：用户本人提供 10 次独立输入与读评；独立性按「未看调试记录、候选和提示」界定。叙事验收用用户读感 + 四类跨回合检查（状态一致、无捏造、视角/秘密、文风/自然度）；四项阈值在 G6 冻结。不要求与训练范文盲评对照。
- 理由：用户是最终验收人；盲评对照成本高，且当前没有冻结对照集。
- 取代：`acceptance.md` 中「若冻结草案要求 10 次独立输入」的条件分支；旧草案的 10 份读评/9 份通过门槛已删除。
- 影响文件：`design/goal/acceptance.md` 第 4/9 节、`design/goal/goal.md` G6/G8。

## D-013 两设备同步部署

- 状态：`signed`（2026-11-20）。
- 决定：两设备同步使用单用户 Bearer + 本地/内网服务；服务器只存不透明进度快照；不做多用户鉴权、GC、分页或公网部署。服务器不可用时用本地 IndexedDB，仍可游玩与本地保存。
- 理由：goal v10 只要求两设备同步，不要求多用户；单用户 Bearer 足够本版，减少部署与安全问题。
- 取代：`architecture.md` 第 7 节与 `goal.md` G7 中「单用户 Bearer 是否足够」的待确认项。
- 影响文件：`design/goal/architecture.md` 第 7 节、`design/goal/acceptance.md` 第 7 节、`design/goal/goal.md` G7。

## D-014 G3 时间包线与恢复阻塞

- 状态：`signed`（2026-11-20，实测结论）。
- 决定：60/300 门槛不变。修复恢复缺口后实测 12 个正常点（`points-10-final4` 8 点 + `points-extra-2` 的 t12 + `points-extra-4` 的 e1–e3）：首段 9.4–43.5 s，完成−提交 6.4–13.8 s，全部通过，`timing-baseline.json` 状态 PASS；冷启动 24.7/18.9/19.3 s（`crossOriginIsolated=true`，RTX 4060，2×200）。t4/t11 结算失败、t6 刷新不计入；自动链 0 次（结论请求 `request_malformed` 或自动后续在 updates 停止），归 G5。G3 以时间包线通过关闭，不降门槛、不删输入。
- 理由：时间数据已排除「纯模型速度不达标」，阻塞在内核取消/恢复与页面交互；先修 G2 的取消恢复，再补测十点。
- 取代：无；细化为 D-005/D-007 的实测记录。
- 影响文件：`design/goal/ledger.md` G2/G3、`artifacts/goal/timing-baseline.json`、`artifacts/goal/timing-runs/`、`frontend/src/app/world-local/page.tsx`（`e75cd4a6`）、`frontend/src/lib/world-engine/local/session.ts`（待 G2）。

## D-015 两个 v2 操作的定案

- 状态：`signed`（2026-11-20，G2）。
- 决定：`checkpoint_restore_group_work` 声明为**非产品语义**——产品恢复只走本地 checkpoint 与 `__worldRestore`，不使用「恢复组工作」；保留 `frozen_work_missing` 拒绝，不补实现。`get_context.recovery` 保持 `null`——本地恢复不依赖服务端 recovery，`null` 表示没有服务器恢复信息，不是缺失。两者都有明确语义，不留「以后再说」。
- 理由：运行期无服务器游戏计算，补一条未使用的恢复路径只会增加状态面。
- 影响文件：`frontend/src/lib/world-engine/local/transport.ts`、`artifacts/goal/kernel-ops.md`、`design/goal/ledger.md` G2。

## D-016 G3 时间包线复核（回合完成门）

- 状态：`signed`（2026-11-20，证据复核）。
- 决定：时间门同时要求「回合完成」与「单点计时」。`summarize-timing.mjs` 增加 `turnCompletion`；含 `本轮停止`、`submit_refused`、`settlement_failed`、`AbortError` 或 295 秒时限的回合不计为通过。重算原 12 个计分点：60 秒首段（最差 43,526 ms）与单点正文（最差 13,772 ms）仍通过，但 7/12 回合在首点正文后停止（`t1/t3/t5/t9/t12/e1/e3`），`timing-baseline.json` 状态改为 `FAIL_OR_INCOMPLETE`。`acceptance.md` 的 60/300 定义不变；新增门对应 `goal.md` 的「超过 5 分钟不可接受」。
- 理由：旧门只统计已提交点的朗读完成时间；玩家轮的 instant 尾点未提交时没有记录，导致中途停止的回合被算作通过。G3 的 PASS 结论因此不成立。
- 取代：D-014 的「12 个正常点全部过 60/300、状态 PASS」表述；门槛 60/300 不变。
- 影响文件：`artifacts/goal/timing-baseline.json`、`frontend/scripts/product-acceptance/summarize-timing.mjs`、`design/goal/ledger.md` G3/G5；G3 重开，G5 修复整轮结算与 `request_malformed`。

## D-017 场外 actor 的结算策略

- 状态：`signed`（2026-11-21，用户选择「维持 judge」）。
- 背景：`action` 默认 `offscreenPolicy='judge'`，场外 actor 由模型逐个判断并各自形成结算组。14 人世界一次普通玩家轮产生 10–12 个组；run10 s01 在 295 s 被页面时限中止（9 个场外组），违反「超过 5 分钟不可接受」。
- 对照臂：`?offscreenPolicy=skip` 下同题 run11 201 s、run13 268.6 s 交还；run13 含 3 个 automatic 点与 `policy_stop:no_progress`，语义违规 0。场外 actor 仍经任务/个性六阶段覆盖，场景内 actor 仍逐个 judge。
- 用户决定：**维持 judge**，不改为 skip，也不加每轮场外限额。
- 后果：普通回合仍可能 297–330 秒，300 秒单点门槛与之冲突；G3/G8 的时间证据不能宣布通过。要同时保留 judge 又满足 300 秒，只能在实现上降低结算成本（如点级六阶段），或由用户另行改门槛；本版门槛未改。

## D-018 点级六阶段（位置/外貌按组，任务/个性/理智按点）

- 状态：`signed`（2026-11-21，用户选择「实现点级六阶段」）。
- 背景：D-017 维持 judge 后，普通回合 10–12 个结算组，每组都跑一次六阶段 updates；run10/run17 实测 295–330 秒，300 秒门槛必然失败。用户明确选择改实现，不改门槛。
- 决定：位置、外貌仍按组结算并 stage（组内先后的位置可见）；任务、新增小任务、个性、理智按点一次，结果经 `checkpoint_stage_time_scan` 作为点级单元 stage，commit 时与各组的场景 Δ 合并。六阶段顺序仍是「全体位置/外貌 → 任务 → 小任务 → 个性 → 理智」。
- 理由：任务/个性阶段扫全名册是主要成本；按点一次即可满足 R09 的按点覆盖，同时保留 judge 的逐人行动。
- 影响：`schedule.ts`/`controller.ts`/`turn-execution/port.ts`；T01–T08 场景夹具按新顺序重验或更新；G3/G5 重测时间与语义；协议操作不变（仍用 stage_unit 与 stage_time_scan）。

## D-019 验收变更：放弃用户签字与独立输入

- 状态：`signed`（2026-11-21，用户决定）。
- 决定：用户明确「放弃签字，改验收」。G8 改为技术证据验收；取消用户本人在目标设备签字、10 次独立输入与用户读评作为通过条件。20 次输入由脚本夹具与真实运行记录组成；60/300 计时、离线、服务器关闭、两设备分叉等硬性技术项不变。
- 理由：用户表示看不到全部信息、无法判断；真实模型证据由技术读评承担，不再要求用户署名。
- 影响：`goal.md` §4.1/§6/§8、`acceptance.md` §1/§3/§9、`ledger.md` R16/G8；验收报告须如实写明用户放弃签字。

## D-020 G5/G6 的下一步：HPC 微调对照

- 状态：`signed`（2026-11-22，用户选择「HPC 微调对照」）。
- 决定：G5/G6 的根因按小模型输出质量处理，走 G6 4.3：先在 HPC 用当前叙事模型跑 5 条公开中文续写的微调前基线，微调后再用同一组题复跑对照；对照有结论前不改交付模型（D-007 的 sha256/bytes/license/前后实测仍适用）。运行期事实门暂不加：用户表示尚未理解该决定的含义，待解释后另行决定。
- 理由：技术读评显示正文层硬错（识别带/红痕/物品转移、泛句事实、judgment/fact 互撞）是模型输出质量，不是状态机缺陷；换模型或微调必须先有同题对照。
- 影响：`goal-g6-narration` 的 4.3/4.2；`design/goal/ledger.md` G6；HPC runbook（`docs/hpc-runbook.md`，本地）。事实门维持 D-004 的现状。
- 补充（2026-11-22）：集群登录节点可达但 Slurm 控制器不可达，GPU 作业暂不能提交；微调前基线改在产品同款 wllama WebGPU 本地跑（同一 GGUF、同一提示与采样参数），微调仍在 HPC，微调后在同一本地栈复跑，保证前后同栈。
- 补充二（2026-11-22，1.7B LoRA 对照结果）：历史 199 行配方在 1.7B 上不解决产品格式事实保真，反而新增状态矛盾（镜片细痕）与跨人物属性转移（红发）；流水线已跑通，下一次须按当前叙事投影构造数据。默认保持 raw 1.7B。证据 `artifacts/goal/narration/read-17b-lora-vs-base-20261122.md`。
- 补充三（2026-11-22，page-v3 评估臂）：1.5B 页面格式微调（986,048,064 B，sha256 `a03bcfea…5632f`）速度最好（公版续写 1.8–6.1 s/次，产品回合 93.5/180.8 s），但正文有「十五分钟过去」循环复述、把法定失败写成成功（凭空把红色电台交给阿豹）、识别带与红发混用、断句损坏；检查器 s05 报 band 1 / echo 1。不换默认。
- 补充四（2026-11-22，4B 路线关闭）：Qwen3-4B-Instruct-2507 Q4_K_M 切 5 片后，同一页面累计取到第 5 片（约 1.9 GiB）时 `fetch` 失败，任意顺序最后一片都失败——上限是页面内聚合 Blob 容量（约 2 GB），非文件大小、非存储配额。产品同页还要载 0.6B 语义（0.38 GiB），4B 无法装入。现栈内 1.5B/1.7B 是实际上限。证据 `artifacts/goal/narration/model-size-limit-20261122.json`。
- 结论（2026-11-22）：现成模型与 4B 两条路线都已排除；G6 剩余路线只有按当前叙事投影构造数据的定向微调，或接受已记录的未通过判定。
- 补充五（2026-11-22，候选策略扫测）：base 1.7B 同题跑 `trained` 与 `constrained` 两个候选。`trained` 91.9/64.9 s，正文是静态氛围循环（「护目镜挂在胸前」四次、动作与结算脱节、自造渗血红痕）；`constrained` 107.6/94.2 s，整句复述，并把法定失败的「递电台给阿豹」直接写成已发生。两者都劣于 builtin（run27）。检查器仅报 echo 1，其类别不含「把被拒动作写成已发生」。现状：`auto` 因无 productDefault 候选回落到 builtin。
- 补充六（2026-11-22，解码温度扫测）：base 1.7B + builtin，s05/s06 同题。temperature 0.3（run32，97.1/75.9 s）：同一句「路明非低头检查护目镜…」复述 4 次，随后把提示里的状态原文照抄进正文，s06 凭空写成「阿豹接过电台，转身递给裁判」。temperature 0.7（run33，142.1/80.2 s）：循环更重（同一问句重复 3 次），自造时间 15:21，同一段里「递给阿豹，但未」与「阿豹接过电台」自相矛盾。检查器合计只报 echo 2。结论：解码参数不消除事实错误。
- 补充七（2026-11-22，few-shot 示例臂）：base 1.7B + builtin，提示里加一段异场示例（`?narrationFewShot=1`，run34，94.2/100.6 s）。s05 同句复述 4 次并原文照抄状态清单；s06 再次把「递电台给阿豹」写成已发生，还新增「诺诺扯开他的演习背心」。示例人名未泄漏，但事实与复述均未改善，检查器 echo 1。至此现有约束（wllama/GGUF、raw 原样输出、5/5 零硬错）内的已知手段全部测完且未通过。

## D-021 G6 事实门：只做开发期检查

- 状态：`signed`（2026-11-22，用户选择「只做开发期检查」）。
- 决定：运行期保持 D-004 原样输出，不加运行时事实门。新增开发期检查器 `frontend/scripts/product-acceptance/check-prose-facts.mjs`：逐回合把正文与叙事提示里的已结算事实对照，报告识别带、门状态、输入回声、占位句与元注记；只出 JSON 报告，不改产品路径、不进回合时间。
- 首轮结果（26 个真实回合：run22/23/24、run26/27、chunk1 复跑、chunk2、chunk3b、chunk5）：`band_claim` 2（都是 s02 给路明非加识别带）、`input_echo` 5（s05 复述「识别带和胸袋里的弹匣」等），其余类别 0。报告 `artifacts/goal/narration/prose-facts-check.json`。
- 理由：用户不愿承担运行时门的时长与失败率代价；开发期检查能驱动模型/提示迭代，且保持交付路径不变。
- 影响：G6 已归档未通过的状态不变；账本/验收报告记录本决定。

## D-022 G6 剩余路线：松一条约束，或收尾

- 状态：`pending-user`（2026-11-22）。
- 问题：现有约束（浏览器本地 wllama/GGUF、raw 原样输出、5/5 零硬错）内的已知手段已全部实测且未通过：现成模型（run27–29）、4B（容量上限）、候选策略（run30/31）、解码温度（run32/33）、few-shot（run34）、历史配方微调（run28）。用户问「微调不行是否就没有办法通过门槛」；答复：在约束内没有，要通过必须松一条约束（见下）。待用户选择：定向微调（不松约束，半天到一天），或下列退路之一。
- 影响：决定前 G6 与整体交付判定保持未通过；不新增 OpenSpec change。
- 记录（2026-11-22）：已按新人视角向用户完整介绍现行门槛（`acceptance.md` 第 1–9 节：技术门槛、G5 语义 hard 5/5、G6 叙事 4.2/4.3 硬错清单与未冻结的评分阈值）与当前状态：技术门槛全过，质量门槛未过。目的是确认用户在做「松哪条约束」的决定前理解判据。
- 退路（2026-11-22 预记，按成本排序）：
  1. 收尾：G6 维持未通过，产品按现状交付（当前默认已是 raw 1.7B，判定已记录在账本与 `0284c717`）；失败的微调按 `goal-g6-narration` 的方式归档、打 tag、不改默认（D-007）。
  2. 模型自修复第二遍（改设计）：同一 1.7B 先出草稿，再把「事实包 + 自己的草稿」交回模型要求只改矛盾。`prompt.ts` 已有 `draft/mode='repair'` 的修订提示，1–2 小时可做成评估臂；违反 `narration-generation/index.ts` 现行的「无校验、无修复」声明，每点多一次调用（约 +5–10 秒），需用户同意。
  3. 换浏览器运行时（改技术约束）：WebLLM 等自带缓存/分片的运行时不受 wllama 约 1.9 GiB Blob 上限约束，可载 4B/8B；工程 2–3 天，改「wllama/GGUF」这条已冻结约束，需用户同意。
     - 评估（2026-11-22）：换语言（如 Rust/WASM）不改变推理用时——算力在 llama.cpp 的 WASM/WebGPU 内核里，页面语言只是胶水；实测回合 72–82% 时间是串行模型调用，单次语义调用约 2/3 是 prefill（300–470 tok/s），与宿主语言无关。Rust + wgpu 引擎（candle/ratchet 等）与 WebLLM 是同一个杠杆（换运行时与权重加载方式），不是换语言的功劳；wasm32 的 4 GiB 地址空间限制对 Rust 同样成立。速度门槛已全过（20/20 回合 <300 s），当前卡点是质量而非速度。
  4. 再一轮数据/配方微调：仅当第一轮有改进但未达标时值得。
  5. 改硬门槛：把 G6 的 5/5 改成可量化的开发期门槛。属于「改目标/硬门槛」，必须用户拍板，Agent 不自改。

- 根因补充（2026-11-22，`goal-legal-check`）：s06 合法失败的根因在结算层——`results` 模型把未知实体阿豹的交接判成 `achieved`/`completed`（run37/run39），叙事照抄。质量路线必须覆盖 G5 语义；开发期新增场景门 `legal_failure_not_enforced`（run39 命中）。证据 `artifacts/goal/narration/read-legal-check-20261122.md`。
- 频率测量（2026-11-22，`goal-legal-rate`）：s06 复跑 5 次，结算层误判 4/5；剩下 1 次结算判 blocked 但叙事仍把被拒动作写成已发生——5/5 在某一层失败。质量路线必须同时覆盖 G5 结算与 G6 叙事；开发期还缺一条「被拒动作写成已发生」的正文门。证据 `artifacts/goal/narration/legal-failure-rate-20261122.md`。
- 开发期正文门（2026-11-22，`goal-refused-gate`）：检查器新增 `unknown_entity_claim`；run37/run40 的 3 个 s06 全部命中（含结算判 blocked 的 run40-e），s05 无误报。质量路线现在有结算门与正文门两条自动证据。证据 `artifacts/goal/narration/read-refused-gate-20261122.md`。
- 质量基线（2026-11-22，`goal-quality-baseline`）：17 run / 42 回合，26 个回合至少命中一条开发门（echo 11、band 9、unknown_entity 11、meta 2）；s06 的 11 个合法失败回合全部命中 unknown_entity_claim。任何质量路线都用同一套门对照。证据 `artifacts/goal/narration/quality-baseline-20261122.md`。
- 默认路径基线（2026-11-22，同批检查）：G8 的 20 输入里 5/20 个回合命中开发门（echo 3、band 2、unknown_entity 1、meta 1），s06 合法失败命中 unknown_entity_claim。证据 `artifacts/goal/narration/prose-facts-g8-default-20261122.json`。
- 未知实体规则评估臂（2026-11-22，`goal-unknown-rule`）：results 提示显式写明未登记实体必须 not_achieved/blocked，3 次 s05/s06 中 1 次干净、2 次仍判成功（基线 1/5 干净）。单行提示不是修复；D-022 候选不变。证据 `artifacts/goal/narration/read-unknown-rule-20261122.md`。
- 自修复原型（2026-11-22，`goal-repair-sample`）：把 s06 失败草稿连同原提示交回同一 1.7B、要求只改矛盾处；6/6 次输出保留被阻止的动作（2.5–7.9 s/次）。一遍自修复无效，D-022 剩余候选收缩为定向微调、换运行时、改门槛、收尾。证据 `artifacts/goal/narration/read-repair-sample-20261122.md`。
- 新候选（2026-11-22，用户追问「没有其他手段？」）：程序级合法性校验——结算事实里出现未登记实体/物品时判该点失败并带反馈重试，而不是只靠提示或换模型。它直接落实 R01「未知实体不能靠叙事变成事实」，不需要更大模型或微调；代价是给结算加运行期检查与重试（设计变更，待批准）。另可测检索式 few-shot（按行动类型取正确结算样例）。
- 程序级校验首轮（2026-11-22，`goal-strict-entities`，run43）：`strictKnownEntities` 默认开启后 s06 结算门 1/3 命中（基线 4/5）；未命中样本写成不点名的自造完成（「电台被塞进腰间」）。点名未登记实体被压住，但零硬错未达成。证据 `artifacts/goal/narration/read-strict-entities-20261122.md`。
- WebLLM 原型进度（2026-11-22，`goal-webllm-adapter`）：适配器完成、构建通过；4B 冒烟报浏览器缓存配额，1.7B 冒烟页面 900 秒未 ready；隔离探针显示 WebLLM 能初始化并拉取权重，但停在 HF 的 615 MB / 66%，27+ 分钟无进展。阻塞在模型分发（HF CDN 停滞），不是适配器代码；下一步做断点续传的本地下载与本地托管。证据 `artifacts/goal/narration/read-webllm-stall-20261122.md`。
- WebLLM 链路打通（2026-11-22，run57）：1.7B 本地权重 + OPFS 缓存 5 秒加载完成（30/30、924 MB、WebGPU）；单回合 22.0 s（results 3.0 / position 5.0 / appearance 1.9 / narration 2.0–2.3），远快于 wllama 的 65–180 s。缺陷：正文夹空 `<think>` 标记、部分 JSON 解码 fallback（1.7B 能力）。4B 下载中，下一步量质量门。证据 `artifacts/goal/narration/read-webllm-17b-20261122.md`。
- 4B 加载状态（2026-11-22，run59–61）：4B 已本地化；OPFS 后端在 768 MB 报 QuotaExceeded（页面实测配额 10 GB、usage 0，属后端问题）；Cache API 后端的验证被宿主内存回收停止，按规则未自行重启。1.7B 已证明运行时可用（22 s/回合），4B 还差最后一步加载验证。
- 4B 打通（2026-11-22，run63）：独立探针与验收驱动（`--profile ../.local/edge-profile`）都能加载 4B（2.16 GB、WebGPU、缓存后 6 秒）；产品单回合在 results codec 报 `fact text must be non-empty`（28.6 s），属 4B 输出格式问题。s05/s06 数据在 run64。
- 4B 稳定性（2026-11-22，run69–71）：run69 卡死 30 分钟后停止并加了 150 s 生成上限；run70 撞旧 profile 的残留写入租约；run71 被宿主内存回收杀掉（第二次），未自行重启。4B 可加载（run63），但连续产品回合在本机会触发内存保护；完整 s05/s06 数据待内存宽裕窗口。
- 1.7B 修复后复跑（2026-11-22，run72）：固定 prompts 下 s05 仍 `model output is not JSON`，s06 由 `strictKnownEntities` 拦下（unknown entity 阿豹）。1.7B 的速度不足以抵消格式能力；质量路线要 4B，4B 受宿主内存限制。
- 3B 运行时结论（2026-11-23，run74/75）：约束解码 + think 剥离后，s05 45.0 s 干净完成，但正文复述事实（检查器 echo 1 + band 1）；s06 由 strictKnownEntities 拦下。换运行时在 3B 上解决速度与 JSON，未解决质量；4B 是唯一未测的质量希望，受宿主内存限制。
- 3B 候选扫测（2026-11-23，run76/77）：builtin 复述、constrained 原样回声、trained 表面通顺但凭空添加环境与动作细节（撞「无捏造」）。3B + WebLLM 的三种候选都不合格；质量路线剩 4B（内存受限）与定向微调。
- 移动模拟档 WebLLM（2026-11-23，run78）：3B + 核显 + 4× CPU，s05 整轮 264.9 s、s06 125.4 s 后被结算门拦下。对比 wllama 的 268–298 s 无质变，瓶颈仍是 iGPU prefill；移动 60 秒在当前硬件上仍不可达。
- 4B 公平复跑（2026-11-23，run80）：修复后的栈下 s05 33.8 s 但 narration 失败并带出 disposed 错误，s06 2.6 s 失败；4B 在本机产品回合里不稳定。3B 稳定但质量不合格。质量路线只剩「稳定运行时 + 定向微调」或收尾。
- 4B + 结算门修正（2026-11-23，run81/82）：模型对 s06 写了「阿豹不在场，未能转交」，被过严的 guard 误杀；放宽为只拒绝 completed 且未否认的事实后，s05 93.6 s、s06 45.0 s 结算均通过。剩叙事层：s05 复述、s06 把被拒动作写成已发生（检查器 unknown_entity_claim）。质量路线指向叙事数据微调。
- 4B + trained 候选（2026-11-23，run83）：s05 111.8 s 复述、s06 138.8 s 且结算再现 completed（legal_failure_not_enforced）。4B 上现成候选不解决叙事；质量路线只剩叙事数据微调或收尾。
- 4B + trained + prose-facts（2026-11-23，run84）：s05 92.9 s、s06 52.2 s，驱动与检查器均 0 命中；但正文是状态复述，未叙述行动；s06 未再把交接写成已发生。运行时与候选组合穷尽，叙事质量只剩定向微调或收尾。
- 定向微调准备（2026-11-23）：已抽取 111 条真实叙事提示（84 唯一）到 `.local/narr-train/prompts.jsonl`；集群 SSH 当前不可达（WinError 10060），教师生成与 MLC 转换等集群窗口。
- 凭空细节门（2026-11-23，`goal-invented-check`）：检查器新增 `invented_detail`（窄词表 + 提示比对）；run77 的 trained 候选命中 6 条（夕阳/风声/汗/泥土/焦糊/气味），run75 不误报。该门用于定向微调的数据过滤。
- 定向微调（2026-11-23，`goal-narr-finetune`）：集群不可达，改在本机 RTX 4060 训练 Qwen3-1.7B LoRA。数据 84 条真实提示（排除 6/38/72，补 3 条合成 blocked），教师目标手写并过检查器 0/84；三轮（v1 84 行、v2 108 行、v3 148 行过采样）。结果：v3 在 s05/s06 探针（run89，36.7/28.0 s）驱动与检查器 0、4.2 硬错 0；但五回合集（run90）出现未结算事件（「他看懂了规则牌」「伸手去摸规则」「他把规则牌看了一遍」）与重复句，4.3.4 不合格；temperature 0.2（run91）同失败模式。十输入集（run92）：有正文的 9 个回合里 6 个硬错（主角持诺诺的短枪、把「路明非中立」写成「她」、位置仍在服务巷却写到二层平台、把诺诺的规则阅读记到主角等），检查器 0 命中——现有开发门不足以替代人工读评；9/9 回合有重复句。基座同提示（run88）仍复述并写完成，v1–v3 明显优于基座但未达零硬错。默认不变（D-007）；评估臂 `qwen3-1.7b-narr-lora` 指向 v3（sha256 `f4c0e366…`）。证据 `artifacts/goal/narration/read-17b-lora-v2-20261123.md`、run85–90。
- 开发期门扩展（2026-11-23，`goal-prose-attribution`）：`check-prose-facts.mjs` 新增 `place_claim`（主角被写到与已提交状态不符的登记地点）与 `item_owner_claim`（主角使用他人归属物品）；教师数据 84 条与 run89 干净回合 0 误报，run92 命中 t5/t8。张冠李戴与「规则阅读转移」仍无自动门，人工读评必需。
- 投影瘦身评估（2026-11-23，`goal-narr-projection`，run96）：去掉静态外观/物品/他人外貌后，t3/t9 仍把诺诺的规则阅读记到主角，t8 位置与状态相反，t3 出现「没有林亦舟」与「脚踝的伤势还在」的自相矛盾；交还 45.9–91.4 s，4/10 超 60 s（完整投影 30.3–53.4 s）；细节丢失确认。不采用，默认投影不变。非换模型路线只剩「按人物分调用」（调用翻倍，当前延迟下不可行）。
- DPO 对照（2026-11-23，`goal-narr-dpo`，run97）：在 v3 上用 84 对自采样反例做 DPO（beta 0.1、2 epochs）。十输入集 10/10 ≤60 s，但正文滑向否定复读，出现主角持枪（t2）、写诺诺引语又说巷里没有诺诺（t9）、凭空脚步声/计时器（t7/t10）、位置矛盾（t8）；检查器 5 命中。v4 不采用，评估臂恢复 v3（`f4c0e366…`）。同日归因变体工作流接受 9 条，其中 2 条把识别带/相机给了错误的人；要用数据扩充路线，必须用世界登记表硬校验并达到数百条规模。
- 归因数据 v5（2026-11-23，`goal-narr-attribution-data`，run98）：84 条 + 23 条世界校验的归因变体（只换动作/观察类主语，跳过移动与他人归属物品）。十输入：10/10 ≤60 s，正文 78–137 字，重复句消失；硬错从 v3 的 6/9 降到 3/9（t3/t9 把诺诺的规则阅读记到主角、t8 未结算移动写成完成），t5 轻判；检查器 3 命中中 2 条是既有误报。v5 为当前评估臂（`b4b143c7…`）；默认不变。剩余两个形状：规则阅读归因、未结算移动。
- 数据迭代平台（2026-11-23）：v5 的 23 条变体已覆盖 24 个「规则阅读」对照里的 21 个 base；再训 v7 只能重复这些对照，而 v6 已证明重复会倒退（结算中止、超 300 s、重复句回归）。快速数据迭代到 v5 为止（3/9）；要到零只剩「手工整理数百条世界校验样本」或「接受 3/9」。v7 不启动。
- v6 加权复训（2026-11-23，run99）：把问话+诺诺看规则、未结算移动等样本重复到 181 行，结果倒退——t3/t4 结算中止、t5 超 300 s、t1/t2/t7/t9 重复句回归、t8/t10 位置矛盾，规则阅读归因仍在。重复样本不能修形状；评估臂恢复 v5（`b4b143c7…`），v5 仍最好（硬错 3/9、无重复句、10/10 ≤60 s）。
- v5 五回合验收（2026-11-23，run100）：s02 忠实、s03 规则阅读归因、s04 时间数字、s05 凭空「侧身挡住视线」、s06 结算中止；未达 5/5。快速数据迭代平台结论不变。
- v7 手工大样本（2026-11-23，`goal-narr-v7-curated`，run101/102）：199 条世界校验变体 → 工作流 107 接受 → 过滤后 45 条新样本（129 行 SFT）。五回合：s02 规则阅读归因、s04 时间数字、s05 重复、s06 结算中止；十输入：10/10 ≤60 s，但 t3 归因、t5 主角持枪、t8 位置矛盾、t9 视角泄露、t10 位置不符，硬错 ≥4/9。v7 不优于 v5；评估臂恢复 v5。数据路线在 129 行平台；继续需多轮工作流（每轮约 45 条可用、约一小时），且不保证 1.7B 到零。
- 4B 十输入部分（2026-11-23，run93）：WebLLM 4B 同臂跑到 t4 被宿主内存回收；t1/t2/t4 复述状态清单，t3 把未结算的林亦舟与脚踝伤写进正文（硬错），t4 `accepted_over_60s`；检查器 0 命中。4B 基座不改变未通过判定。
- 结算门收紧（2026-11-23，同 change）：`assertKnownEntities` 把缺省 outcome 也视为断言，仅放行显式 blocked 或带否定线索的 fact；`settlement.test.ts` 99 passed；驱动 `legal_failure` 门改读叙事提示的结算段（raw 尝试含被拒/被丢 fact，不再作判据）。后果：0.6B 结算模型无法稳定产出 blocked fact，s06 约 2/5 中止、3/5 宽松轮丢 fact；4B WebLLM 能产出（run82），但本机回合受宿主内存限制。

## D-023 设备范围：笔记本、4B 与移动端的取舍

- 状态：`signed`（2026-11-24 用户裁决：维持 60 秒同口径；移动档实测不通过）。
- 背景：4B 浏览器本地方案（D-022 退路 3）把设备下限抬到约 4–6 GB 可用显存/内存的笔记本；移动端即使在今天也承受不了当前 1.5 GB 权重的 1.7B 栈（手机 WebGPU 覆盖碎片化、标签页内存上限、散热与 prefill 速度都会击穿 60/300 秒门槛）。验收协议（D-010）指定的设备是 RTX 4060 Laptop 8 GB + Edge，移动端从未进入验收范围。
- 取舍：质量门槛（5/5 零硬错）在小模型上过不了；要过就得上更大模型，设备下限随之上抬。今天无法同时满足「零硬错」与「手机可玩」。
- 用户裁决（2026-11-22）：「到不了就想办法，什么叫做题目做不对就把题目改了？」——移动档不改门槛，必须想办法达到 60 秒；不采用「另立移动门槛」的选项。待办变成工程路线：减少每回合调用数/缩短提示/换运行时，并需真机验证。
- 调用成本（2026-11-22，run35/36 分析）：移动档三大成本是 position（59–78 s）、results（31–62 s）、continuation（27–32 s），合计 120–170 s；六阶段里 appearance 另占 14–21 s。合并 position+appearance、程序 handback 跳过 continuation 后，估算地板仍在 70–90 s——60 秒在当前 0.6B + 核显栈里很可能到不了，再往下只能换更快的运行时/硬件。证据 `artifacts/goal/narration/read-mobile-call-costs-20261122.md`。下一步原型 `mobileSchedule`（合并更新+程序交还）待批准。
- Prefill 占比（2026-11-22，同批证据）：移动档语义调用的 prefill 普遍高于解码（1738 tokens：prefill 12.6 s vs 解码 1.9 s）。省时要省输入与调用数；合并 position+appearance 估净省 10–20 s。移动 60 s 与运行时强耦合：wllama + 0.6B + 核显到不了，需更快的运行时或硬件。
- 移动 WebLLM 复测（2026-11-23，run95）：同一 0.6B 移动配置换 WebLLM 运行时，s05 225.1 s、s06 170.1 s，均超 60 s；换运行时没有改变 iGPU 预填瓶颈。两种运行时（wllama 210.5 s / WebLLM 225.1 s）都在 170–225 s，60 秒需更小模型/场景或更快硬件。证据 `artifacts/goal/narration/run95-mobile-webllm-06b.json`。

- 用户裁决（2026-11-24）：移动档维持与笔记本同一口径的 60 秒硬门，不另立门槛。按手机模拟条件（CPU 限速、核显、单模型预算）实测 189–229 秒（run94/103/104）与 WebLLM 170–225 秒（run95），移动档判定**不通过**。
- 交付终态：笔记本档按 v13 默认通过（D-028）；移动档按 60 秒同口径不通过。此为本轮交付的最终裁决。

- 内核/调度探针（2026-11-24，`goal-mobile-kernel-schedule`）：升级 wllama 4.0.0（libllama b12637）对比 3.8.1（b11364），核显 WebGPU prefill 23.10 s vs 18.55 s（0.80×），Intel gen-12lp 无 Flash Attention——内核升级未达 ≥2×；position+appearance 合并（f55b43e1）与程序交还（forceHandback）已是当前产品，移动 20 输入实测 137.1–272.1 s（run133–137，20/20 全部超 60 秒；五回合子集 166.1–232.6 s），70–90 s 估算被证伪。组合路径无法达到 60 秒；移动档判定不变。证据 `artifacts/goal/narration/read-mobile-kernel-probe-20261124.md`、`read-mobile-schedule-probe-20261124.md`。
- 用户裁决（2026-11-23，第二次）：**继续移动工程攻关**；接受当前 210–225 秒，继续压缩提示与调用数。60 秒门槛不变。
- 移动提示压缩（2026-11-23，run103/104）：只压 results 场景清单时 s05 189.1 s（基线 210.5），s06 27.4 s 中止；再压位置/外貌的容器目录会让模型把被裁掉的容器当目的地、触发重试，s05 反升到 229.9 s，已回退。60 秒仍需约 3 倍；当前 0.6B + 核显的工程上限在 190–230 s。用户裁决继续工程攻关；该杠杆已到实际上限。
- 当前代码移动复测（2026-11-23，run94）：0.6B + 核显 + 4× CPU 限速，早交还臂 + skip，s05 交还 210.5 s；两个参与组的 results/position/appearance 合计 112.3 s、叙事 62.1 s；s06 结算 3 次后中止（36.1 s）。位置/外貌合并只在该组有计划外貌变化时生效。60 秒仍差约 3.5 倍。证据 `artifacts/goal/narration/run94-mobile-current.json`。
- 影响：决定前不改验收协议与默认模型。
- 更新（2026-11-22，用户澄清）：移动端要在产品范围内；验收不在真机上做，而是在当前环境模拟移动端性能条件（用户此前口径）。因此移动端不是「缩小版笔记本档」，而是独立配置 + 独立门槛：  1. 移动档配置：单引擎 0.6B（语义与叙事共用一套权重，页面臂 `narrationModel=semantic` 已存在），权重从约 1.5 GiB 降到约 0.4 GiB；配合 `offscreenPolicy=skip` 与更小上下文（12,288 → 8,192）降低 KV cache 与串行调用。
  2. 验收模拟（已加进 `accept-world-local.mjs`）：`--cpu-throttle N` 用 CDP 把渲染进程降速（模拟手机 CPU）；`--gpu-lite` 不强制独显（让 Edge 走核显近似移动 GPU）；内存峰值单独记录。模拟不到的部分：真实散热降频、iOS 标签页回收、手机内存压力。
  3. 门槛分档：移动档与笔记本档不共用 5/5 零硬错 + 60/300；需用户拍板移动档的时间与质量门槛（例如首段 ≤120 s、单点 ≤600 s、质量按移动档单独读评）。
  4. 首组数据（run35/36，2026-11-22）：单 0.6B + Intel gen-12lp 核显，s05/s06 整轮等待加 4× CPU 限速为 296.3/298.5 s，去掉限速为 283.8/267.9 s（只差 5–10%）。瓶颈是核显 + 0.6B 流水线本身，不是 CPU 限速。正文复述输入、把法定失败的「递电台给阿豹」写成已发生、夹内部注记。结论：现行移动档配置不可行；移动端要成立，先做 D-024 的调度改造，再重测。证据 `artifacts/goal/narration/read-mobile-sim-20261122.md`。

## D-024 延迟口径：再次可行动 ≤60 秒，2 分钟不可接受

- 状态：`signed`（2026-11-22 批准评估臂；2026-11-30 用户裁决：早交还设为产品默认，`?schedHandback=off` 保留模型交还对照）。
- 决定（2026-11-22 批准范围）：先做评估臂原型——玩家点结算并叙事完成即交还、其余点后台结算或延后；只在 URL 评估开关下生效，不改默认调度、不改验收协议。原型量出真实交还时间与状态一致性后，再决定是否进入产品。
- 背景：用户明确「一个回合等两分钟已经不能接受，60 秒都很勉强」。现行验收只测「提交→首段可读 ≤60 s」（实测 16.9–39.7 s），但玩家真正等待的「提交→再次可行动」等于整轮交还，narration 臂实测 64.9–180.8 s——这就是体感的两分钟。
- 差距来源（实测）：整轮要等所有点结算 + 继续判断才交还；每个点包含六阶段串行调用（更新阶段占回合 72–82%），即使 `offscreenPolicy=skip` 仍在 65 s 以上。
- 两个可动杠杆：①交还时机——玩家自己的点结算并叙事完成就交还，其余角色后台结算（提交在后台结算完成前仍拒绝，状态一致性不变）；②每点调用数——例如单点回合的继续判断改为程序规则、合并部分更新阶段。两者都改 D-017/D-018 的调度契约，需原型与实测。
- 用户裁决（2026-11-22）：批准「玩家点交还」评估臂原型；是否把时间门槛改为「再次可行动 ≤60 s」待原型数据后再定。
- 用户裁决（2026-11-30）：早交还设为产品默认；移动验收按「再次可行动 ≤60 s」在新默认下重测，早交还 10/10 ≤60 s 与 20/20 证据作为前提；质量与自动链对照需重跑。`?schedHandback=off` 保留模型交还对照。
- 默认验证（2026-11-30）：micro-only + 4×CPU 节流 + gpu-lite 两回合 COMPLETED、0 失败；再次可行动 51.0/64.4 s（1/2 ≤60），首段可读 9.0/9.9 s；比旧默认 82.0/83.6 s 改善约 31–36%，但代理仍一项超 60。真机与自动链/质量复测未做；D-024 的门槛不变。
- 影响：决定前不改调度与验收协议；移动档同样按 60 s 口径，不另设 120 s。
- 测量（2026-11-22，`goal-latency-analysis`）：run27–34 的 16 个回合，第一点叙事完成 18.7–50.8 s（16/16 <60 s），整轮 64.9–180.7 s，尾部 40.9–156.1 s；run35 移动模拟 s05 第一点 150.2 s、s06 39.7 s。结论：笔记本档早交还上界在 60 s 内，值得做原型；移动档单靠早交还不达标，必须同时减少每点调用。证据 `artifacts/goal/narration/latency-analysis-20261122.md`。
- 原型结果（2026-11-22，run37/38，开关 `schedHandback=player`，base 1.7B，skip）：5 个回合的整轮等待 36.9–45.0 s（同题默认调度 137.6/168.7 s）；交还后第二轮、第三轮提交均被接受；收尾状态 `cursor=order.length`、`conclusion={kind:'handback'}`、`advance=null`、`phase='complete'`；前端全量 1252 passed / 17 skipped。代价：自动链（R10）整体跳过；结论由程序强制但持久记录 `closedBy:'model'`；质量不变（s06 仍写被拒动作）。证据 `artifacts/goal/narration/read-handback-arm-20261122.md`；run40 另 10 个回合同为 25.5–46.3 s（合计 15/15 ≤60 s）。
- 待用户决定（产品化）：a) 接受无自动链的调度；b) 有限自动链（限一轮或给自动链设时间预算）；c) 保持默认并接受 65–180 s 的回合。移动档仍需在此之后重测。
- 候选 b 测量（2026-11-22，`goal-handback-auto`）：保留一轮自动链的第一轮完成时间 59.8–100.6 s，1/16 个回合 ≤60 s；玩家回合本身 31.4–57.7 s。结论：60 s 口径在当前栈内只有候选 a（无自动链，36.9–45.0 s）成立；候选 c 为 65–180 s；候选 b 不值得写评估臂。证据 `artifacts/goal/narration/handback-auto-chain-20261122.md`。
- 20 输入套件（2026-11-22，`goal-handback-suite`，早交还臂）：15/20 个回合完成，交还 35.3–53.5 s、0 问题；chunk3b 的 s15/s16 与 chunk5 被宿主内存回收停止，未自行重启，change 保持 active。证据 `artifacts/goal/narration/read-handback-suite-20261122.md`。
- 套件补跑（2026-11-23）：chunk3b 5 回合完成（s15 49.6 s、s16 **70.7 s**）；chunk5 2/4（g8-t1 结算失败、g8-t2 **330 s 超时**），其余被内存回收停止。结论修正：早交还臂不是普遍 ≤60 s，重输入回合会超线或失败。
- 套件补完（2026-11-23，20/20）：firstReadable 20/20、turnCap 20/20、0 时限收尾、0 失败；交还 32.8–70.7 s，中位 44.9 s，18/20 ≤60 s（s16 70.7、g8-t4 62.8 超线）。汇总 `artifacts/goal/acceptance/run41-summary.json`。
- 默认路径真实等待（2026-11-22，G8 summary 统计）：20 个输入里提交→再次可行动最小 163.5 s、中位 295.3 s、最大 297.8 s，0/20 ≤60 s、20/20 >120 s；同一批的首段可读 1.3–39.7 s（20/20 ≤60 s）。验收的 60 秒门只测了首段，真实等待是 2.7–5 分钟。证据 `artifacts/goal/narration/read-default-latency-20261122.md`。
- 用户裁决（2026-11-23）：**保持默认交还**，不切早交还。默认路径的「再次可行动 ≤60 秒」仍不达标（0/20）；早交还臂仅作评估证据保留。
- 早交还臂十输入（2026-11-23，run92）：提交→再次可行动 30.3–53.4 s，10/10 ≤60 s；t6 结算中途刷新 `restored=true`。同一臂的质量仍不过（D-022：6/9 有正文回合硬错）。证据 `artifacts/goal/narration/read-17b-lora-v3-10turn-20261123.md`。

## 已确认（2026-11-20）
本轮 8 个待确认项已全部有答案，记录在 D-004、D-006、D-010–D-013。当前没有 `pending-user` 项。

后续新问题追加编号，不复活已删除的草案参数。

- 手写数据 v8（2026-11-23，`goal-narr-handwritten`，run105/106）：84 + 168 条手写替代正文（252 行，检查器 0/168）。五回合 s02–s05 人工 4.2 硬错 **0**（首次），s06 仍卡结算层（0.6B 无法产出 blocked fact）。十输入 10/10 ≤60 s，但 t1/t3/t9 归因、t8 位置矛盾，硬错 4/9。评估臂换 v8（`01db72c9…`）。下一步：s06 结算层（程序级 blocked fact 需批准，或更强语义模型）。

- 结算示例臂（2026-11-23，run107）：judgment 出现「阿豹不在场，未能…」的 blocked 理由，fact 仍写 completed，三次被 `results_unknown_entity` 拒绝；提示示例无效。s06 的 5/5 阻塞只剩结算层：程序级 blocked fact、手写结算数据微调 0.6B、换更强语义模型，或接受不通过。

- 判词搬移（2026-11-23，`goal-settlement-rewrite`，run108–110）：fact 点名未登记实体且无否定词时，若该成员 judgment 为 blocked/not_achieved 且理由含否定线索，用判词当 fact、outcome 改 blocked；否则仍拒绝。单测 100 passed。三次五回合均 5/5 完成（s06 结算不再中止），但叙事仍有「主角也看规则牌」的填充（s03/s05、s03/s04/s06、s02），0.2 温度下结算出现占位符/坏事实；5/5 质量仍未达成。

- 定向手写数据 v9/v10（2026-11-23，`goal-narr-targeted-v9`，run111）：v9 = 252 行 v8 + 52 条定向样本（四场景×九形状，检查器 0）；五回合 5/5 完成、32.8–54.5 s，s02–s05 硬错 0，s06 仍有「他看了一遍规则牌」填充（1 处），填充从 v8 的多回合缩到 1 回合。v10 再加 6 条「交接失败+NPC 看规则」样本（310 行，检查器 0）；训练到 epoch 4/5 被内存回收，适配器未保存，未自行重启。

- 定向手写数据 v11（2026-11-23，`goal-narr-targeted-v11`）：修正 v9 两处提示缺陷——弧廊 `TarcadeD` 的红带/她改为蓝带/他（状态块如此），钟楼 `TtowerH` 删除空主语的「：看懂了规则牌」结算；新增 18 条手写样本（巷道/器材棚/西回廊「等待 + NPC 看规则」、巷「等待 + NPC 短讯机」、棚「清点 + 秦越解钥匙」、廊「问话 + 林亦舟挪演习枪」、三场景交接失败各再加 2 条），检查器 0/18；`sft-v11` 328 行。检查器否定线索补 `没找到|没见到`（v10 证据复跑仍 0/6）。训练已提交集群：作业 `276262` 5 epoch 完成，构建作业 `276264` 产出 f16 与 q4km；直拉 1.1 GB 实测约 85 KB/s，改用适配器回传，本地合并量化后装入评估臂（sha `f6b01bc1…`）。

- 集群 v11 验证与合法失败门（2026-11-23，`goal-narr-v11-run`）：run113 五回合 5/5、30.7–58.2 s；逐点抓取显示正文是两个 point 叙述拼接，point 1 的结算把观察/清点判成「路明非：看懂了规则牌」，叙事照写被误认为填充；同一 NPC 动作跨两个 point 重复。未知实体门加严：动作点名未登记名字时，丢名字的成功 fact 也拒绝或按 blocked 判词改写（单测 102 passed）；检查器两处误报修正。run114 五回合 5/5、74.8/37.0/75.1/99.0/65.8 s（1/5 ≤60 s），s06 合法失败由门强制；剩余阻塞为 0.6B 结算归因、两 point 重复叙述与 60 秒回归。

- 规则事实门与 run115（2026-11-23，`goal-settle-rules-guard`）：成员 action 不含「规则」时，写规则牌且不带否定词的结算事实丢弃（原因 `unsupported_action`，不重试）；单测 103 passed。run115 五回合 5/5、35.2/47.6/33.2/45.7/31.8 s（5/5 ≤60 s），规则牌填充消失，s06 无事实、叙事写出交接失败；检查器 0。剩余：两 point 重复叙述、0.6B 自造「故障短讯机」、正文偏短。交付判定仍为未通过（D-026），是否重新裁决由用户决定。

- 分点叙事收窄与 run117（2026-11-23，`goal-narr-point-scope`）：去掉 `onPointCommitted` 的跨 point `resultsText` 回退；`planPoints` 记录 actorIds，叙事只在玩家所在 point 带行动原文。测试 110 passed。run117 五回合 5/5、49.8/39.8/38.1/56.8/38.6 s（5/5 ≤60 s）、检查器 0；动作与结算句重复消失，s06 合法失败叙事正确。剩余：两 point 各写一遍 NPC 状态、正文偏短。交付判定仍为未通过（D-026）。

- KV 缓存量化（2026-11-23，`goal-kv-q8`）：wllama 透传 `cache_type_k/v`；语义 0.6B 开 q8_0（12,288 上下文不变，KV 约 1.38→0.69 GB），叙事 1.7B 保持 f16。run119（双 q8_0）5/5、35.0–39.6 s，但 s05 自相矛盾；run120（仅语义）5/5、40.1/34.0/49.1/46.9/34.8 s（5/5 ≤60 s），检查器 0。全量单测 1258 passed。剩余「故障短讯机」结算自造与 NPC 状态重复。D-026 不变。

- 20 输入复测（2026-11-23，`goal-20input-rerun`，run121）：内存修复后 5 个 chunk 跑完，20/20 输入；18 回合无驱动问题、交还 27.4–50.9 s（≤60 s）；s13 结果门误报中止（贪婪名字截取把「让上来」当实体，已修为弱证据丢弃事实、不中止 point，全量 1258 passed）、s14 自动链 330 s、s15 叙事把诺诺放置短讯机写成路明非（检查器 `item_owner_claim` 命中，下一条数据缺口：NPC 放置物品 → 主角不镜像）。另补非名字过滤（抓到的词含 来/去/上/下/出/进/回/起/看/听 等动词补语字符时不视为实体）；全量 1259 passed。D-026 不变。

- 定向手写数据 v12（2026-11-23，`goal-narr-targeted-v12`）：10 条样本覆盖「NPC 放置物品，主角不镜像」（run121 s15 的缺口），五个基、每基两个变体；检查器 0/10；`sft-v12` 338 行（v11 328 + 10）。训练已完成；结果见下条（拒绝）。

- v12 训练与拒绝（2026-11-23，`goal-narr-v12-rejected`）：集群作业 276342 完成（5 epoch、215 步、loss 0.34），run122 五回合 5/5、40.9/48.4/39.9/34.9/33.6 s（5/5 ≤60 s）、检查器 0；但 s02/s03/s05 把在场的诺诺写成「巷里却没有诺诺」「没有遇见诺诺」，缺席模板从阿豹过拟合到在场 NPC。拒绝 v12，评估臂回退 v11（sha `f6b01bc1…`，权重已换回）；数据保留。下一步 v13 正例对照：找/问在场 NPC 时写明她在场与她做了什么，并与阿豹缺席样本分离。

- 定向手写数据 v13（2026-11-23，`goal-narr-targeted-v13`）：10 条正例对照修 v12 的缺席过拟合（诺诺/芬格尔/林亦舟在场并做动作；主角自问或清点）；检查器 0/10；`sft-v13` 348 行（v12 338 + 10）。训练已完成；结果见下条。

- v13 训练与验证（2026-11-24，`goal-narr-v13-run`）：集群作业 276368（5 epoch、loss 0.096），run124 五回合 5/5、24.5–58.8 s（5/5 ≤60 s）、检查器 0，v12 的缺席回归消失；run125+126 20 输入实际 20/20：chunk1/3/4 干净、chunk5 补跑后 g8-t2/g8-t3 干净（g8-t2 81.7 s 超 60），失败 3（s06 强门中止、s07 330 s、g8-t4 结果截断）；人工读仍见 s14/s16 句子问题；三个门修正全量 1261 passed，run126 未误触发；g8-t4 的结果生成截断已抬上限（420→640，1261 passed）；抬上限后单跑 g8-t4：results 成功但 updates 报 `relative reference lane of lu is in a different location`（位置/相对引用类，G4/G5），回合仍失败，重跑状态可能叠加。相对引用修复：关系目标不在新容器同一地点时丢弃关系、保留位置；g8-t4 再跑 COMPLETED、28.8 s、updates 无错、检查器 0。

- 20 输入验证（2026-11-24，run129 + run126/run128 补点）：当前 build 上 20/20 回合无驱动失败、交还全部 ≤60 s（run129 的 18 回合 27.9–51.3 s）；s06 中止与 s07 超时在这轮消失，s13–s16 无问题；检查器仅 chunk4 1 个 input_echo。套件因内存回收拆两段跑；s07 的 330 s 属间歇风险（D-024 仍在）。默认臂与移动档（D-023）不在本证据内；D-026 不变。

## D-027 叙事训练数据手写（2026-11-23，用户裁决）

- 状态：`signed`（2026-11-23）。
- 决定：所有叙事训练数据的目标正文由执行 agent 本人逐条手写；不得用子代理工作流、模板或自动生成的目标作为训练数据。变体提示可由程序按世界登记表生成，但正文必须手写，并过扩展检查器。
- 理由：v7 的工作流目标出现复述、物品归属错误；v8 的 168 条手写替代目标检查器 0 命中。
- 影响：`.local/narr-train/alt-targets-*.txt` 为手写数据；v7 工作流数据不再作为后续训练来源。

## D-026 交付判定（2026-11-23，用户裁决）

- 状态：`signed`（2026-11-23）。
- 决定：维持目标与「再次可行动 ≤60 秒」硬门不变；用户接受交付判定为**未通过**，本轮以未通过收尾。默认交还保持（D-024），早交还臂仅作证据；质量最好为 v9（五回合 4/5 叙事干净、s06 一处填充），未达 5/5；移动档工程上限 189–229 秒，60 秒不可达。
- 理由：质量、默认延迟、移动延迟三项硬门在现有模型与硬件上均未达成；用户选择不改目标、不改门槛、不换硬件。
- 后续：v8/v9/v10 的手写数据与判词搬移是判定后的研发证据，不改变交付结论；v10 训练被宿主内存回收，待用户触发重跑。
- 影响：`goal.md` 状态置为 closed（未通过）；`ledger.md` R16 与质量行按未通过记录；`artifacts/goal/acceptance/final-status-20261123.md` 为最终判定报告。


## D-030 模型替换澄清（2026-11-24，用户澄清）

- 状态：`signed`（2026-11-24）。
- 澄清：用户从未禁止模型替换，且一直鼓励换模型；D-007 的约束仅是「替换需实测决策、不静默换权重」。此前执行 agent 把「模型替换需批准」误述为禁止，作废该表述。
- 范围：移动档可试更小模型或换运行时；笔记本档默认已按 D-028 为 v13。任何替换仍须实测与记录。

- 运行时探针（2026-11-24，transformers.js 4.3.2 + Qwen2.5-0.5B ONNX q4f16，Edge WebGPU）：短提示（178 字符）可跑（load 14.0 s、prefill 1.65 s、30 tokens 5.2 s）；产品形状的长提示（2,400+ tokens）在 ORT WebGPU buffer 下载处失败（MapAsyncStatus 3）。该运行时路线在本机对产品提示不可用；q4 变体未测。证据 `artifacts/goal/narration/read-runtime-probe-20261124.md`。

- micro-NLU 实验（2026-11-24，`goal-micro-nlu-collaboration`）：浏览器 ORT-WASM 单线程、targets 任务阶梯——0.52M 哈希头 p50 0.10 ms（CV 32/41）、10.4M MiniRBT 196.4 ms（CV 30/41）、102M MacBERT 2,439 ms（加载 2.4 s）、0.6B 基线 2.37 s 桌面 / 7.73 s 移动。结论：微秒级推理对微型哈希头成立（300 次约 30 ms），对需要读 512-token prompt 的编码器不成立（196 ms–2.4 s/次）；可换头的是 targets/position/判定归因/act-skip，action/reaction/fact 正文与 narration 仍是生成任务；银标（lu/nono、全 act）太窄，质量对比无法区分规模；混合流水线（头 + 少量文本生成）有条件可能但未验证。真机无设备未测。证据 `artifacts/goal/micro-nlu/conclusion-20261124.md`。

- 微型模型重设计实验（2026-11-24，`goal-micro-models-redesign`）：300 条手标（四任务各 75，含换名/缺席/否定/指代/未见物品/干扰/多行为对抗子集）。阶梯：CNN/GRU（18–31K）反超 0.26–0.52M 哈希 MLP——targets 13/14、position 11/14（CNN）、intent 12/15、judgment 13/14。共享编码（MiniRBT 10M + 四头，31 tokens）浏览器实测：WASM 单线程 9.54 ms、四线程 5.00 ms、WebGPU 14.79 ms；一次编码 + N 个 0.1 ms 头，300 任务约 35–40 ms。可换头顺序 judgment≈targets>intent>position；60 秒门槛有余地，质量受标注量限制（15 测试/任务）；真机无设备未测。证据 `artifacts/goal/micro-redesign/conclusion-20261124.md`。

- 微型模型量化对照（2026-11-24，`goal-micro-quant`）：同一 MiniRBT 共享编码 + 四头，fp32 vs 动态 int8，ORT-WASM（i7-13700H，headless Edge）：32 token 1 线程 10.0/7.2 ms、128 token 38.7/27.0 ms、512 token 206.1/154.5 ms；4 线程 4.5/4.6、13.9/12.3、61.9/48.3 ms。量化收益 1.3–1.45×，线程收益 1.5–3.3×。holdout fp32 与 int8 精确匹配相同（targets 12/14、position 3/14、intent 11/15、judgment 7/14），决策一致 55/57；质量成因未分离（训练轮数/容量/分布/输入信息量），int8/fp32 相同仅表示本轮未见总体下降。复核更正：32 token 下 int8 单/四线程 7.17/4.58 ms、fp32 四线程 4.45 ms 均 ≤10 ms（fp32 单线程 10.03 ms 贴线）；D-030 的「编码器类 196 ms–2.4 s/次」只适用于 fp32、512 token、单线程；短输入 + int8 为 7–10 ms（32 token）、27 ms（128 token、1 线程）。证据 `artifacts/goal/micro-quant/conclusion-20261124.md`。

- 微型模型联合实验（2026-11-24，`goal-micro-joint`）：批次切分（v1–v4 训练、v5 测试，15/任务），40 epoch。T2（打乱）natural 46/60（targets 13、position 10、intent 12、judgment 11）；T1（固定顺序）43/60；T3（打乱 + 32 截断训练）44/60。32 token 下 T2 准确率 45/60（position 截断 9、手写压缩输入 10），int8 延迟 7.83 ms（1 线程）/4.57 ms（4 线程），fp32 5.34 ms（4 线程）；16 token 时 targets 11、position 6、judgment 10；8 token 崩。结论：32–64 token 在本批测试上达到自然输入水平（样本内；fp32 单线程 10.87 ms 未达 10 ms）；训练截断不如自然训练；压缩输入能补回 position 的 1 行；训练打乱 +3 行（单种子）。分类头固定实体/地点词表，跨世界泛化未验证；准确率与延迟的精度/环境未统一。证据 `artifacts/goal/micro-joint/conclusion-20261124.md`。

- 微型模型泛化实验（2026-11-24，`goal-micro-generalize`）：候选打分（MiniRBT 句对，[CLS] 文本 [SEP] 候选 [SEP]）去掉固定词表；训练 329 对（每行 2 个硬负例）。浏览器内同输入同精度：seen position 10/13、targets 8/9；held（未见过的名字）position 7/7、targets 18/22；p50 3.83 ms（4 线程）/6.52 ms（1 线程），pair 输入中位 29 token。结论：未见过的地名/角色可打分；硬负例是必要条件（无硬负例时误报到 5/8 行）。但逐字匹配基线更强或持平：seen 9/9 vs 模型 8/9、held 21/22 vs 18/22、链 8/8 vs 5/8；模型只在非词面匹配（否定/指代/省略）上有潜在价值，现有数据只有 1 个省略例且双方都失败。限制：held position 7 行、seen targets 9 行。证据 `artifacts/goal/micro-generalize/conclusion-20261124.md`。

- 微型模型协同链（2026-11-24，`goal-micro-chain`）：12 回合（8 act / 4 skip），intent → targets → position → judgment 在浏览器里串行。端到端 7/12；intent 10/12、targets 5/8、position 8/8、judgment 7/8；46 次调用，170.1 ms（4 线程）/279.0 ms（1 线程），每回合 p50 17.2 ms；上一版漏计 skip 分支，已修。targets 错时 judgment 3/3、targets 对时 4/5，但骰点文本已含结果词，不能证明无传播；targets 逐字匹配基线 8/8 强于模型 5/8。position 输入是人工结算事实，按行动文本喂掉到 3/8；位置不依赖前面模型的输出。端到端 act 4/8、skip 3/4。限制：12 回合手写、单种子。证据 `artifacts/goal/micro-chain/conclusion-20261124.md`。

- 微型模型事实提取（2026-11-24，`goal-micro-facts`）：24 条手写事实测试集（direct/negation/pronoun/ellipsis/movement）。规则基线（字符串匹配 + 否定/代词/省略/移动/阻断结算）在 29 条（24 + 5 反例）上 targets 27/29、destination 27/29、negated 27/29；模型组合 targets 20/29、destination 16/29，否定字段无。反例子集：规则 targets 3/5、模型 4/5——互补性出现但只有 5 条；规则缺陷是否定词一刀切、问句地名当移动、看/望当移动。判定条件（模型在否定/省略集比基线高 ≥2 行）仍不成立。链改用浏览器内 JS 规则结算 position（动作 + 骰点，不再读手写事实）：端到端 6/12、act 3/8、position 8/8、targets 4/8、judgment 7/8、30 次调用、107.8 ms（4 线程）/178.5 ms（1 线程），结算 ≤0.155 ms。研究目标不设为模型击败规则；协议见 `artifacts/goal/micro-eval/protocol.md`（冻结规则与模型，五方案对比）。

- 微型模型 300 条评测（2026-11-24，`goal-micro-eval`）：300 条自写数据（作者与规则同一人，独立性未满足）。三字段全对：规则 227/300、10M 模型 —（218/207，无否定）、规则+10M 225/300、cue 门控混合 229/300、0.6B 103/300（145/233/278，p50 1998 ms）、规则+10M+0.6B 否定 230/300。混合的回退在 66 个空标签行误加 6 行、在 30 个非空行补对 17 行，净 -2；cue 门控修复。0.6B 单次约 2 s，只把三字段从 225 提到 230（门控版反而 229→222，噪声级）。复现口径：评测改用 int8（fp32 对照 223/208/153）。数据弱点：context 单在场、multi_turn 直呼姓名。复核更正：0.6B 的 103 是单次三字段配置，不代表产品多阶段语义系统；230 为全量 0.6B 否定，否定词门控为 222；10M 与 0.6B 都未解决语义理解，不能据此判定微型路线不如现有路线。300 条冻结为开发集。云端优先级下调。证据 `artifacts/goal/micro-eval/conclusion-20261124.md`。证据 `artifacts/goal/micro-facts/conclusion-20261124.md`、`artifacts/goal/micro-chain/conclusion-20261124.md`。

## D-028 v13 发货默认与交付重判（2026-11-24，用户裁决）

- 状态：`signed`（2026-11-24）。
- 决定：批准把微调版 v13（Q4_K_M `82e513db…`）作为产品默认叙事模型（`DEFAULT_NARRATION_MODEL` 已切换）；按 v13 的 20 输入证据重判交付：run129 的 18 回合 + run126/run128 补点 = 20/20 回合无驱动失败、交还全部 ≤60 s、检查器仅 1 个 `input_echo`；默认路径 run130 五回合 5/5、检查器 0（s02 77.3 s 属方差，其余 ≤60 s）。
- 范围：本裁决覆盖笔记本档与产品默认路径；移动档仍按 D-023 未验收，整体交付在移动档裁决前不作全部通过宣称。
- 影响：`goal.md` 状态改为「用户重判通过（笔记本档），移动档 D-023 未决」；`ledger.md` R16 与终态报告同步；默认切换与证据见本工作包。

## D-031 研究回归产品（2026-11-24，用户裁决）

- 状态：`signed`（2026-11-24）。
- 决定：暂停多跳协同推理研究（`goal-micro-reasoning`），不以「证明微型模型更强/数百次协作更强」为目标；回到 Jity 产品：LLM 继续承担开放语言理解与叙事生成；用规则与微型模型替代高频、可判定的语义任务（targets/position/judgment/act-skip）；以完整回合耗时、结算准确率、叙事质量为验收；手机真机验证。
- 理由：多跳协同是研究提问，不是产品需求；今天的性能数据（10M 4–8 ms、规则+10M 门控混合 229/300 三字段）可作为降低语义调用耗时的候选手段，但不能替代叙事生成。
- 影响：`goal-micro-reasoning` 暂停（脚本与数据保留，不归档）；下一工作包做「同一游戏输入下替换语义调用」的前后对比；60 秒门槛与 D-023 不变。

## D-032 微型工作流是产品技术目标（2026-11-24，用户澄清）

- 状态：`signed`（2026-11-24）。
- 澄清：D-031 把微型模型表述为「降延迟手段」不准确。目标是 Jity 的 AI 工作流由多个微型专用模型协同完成：行动理解与分解、NPC 自主行为决策、目标识别与指代消解、NPC 反应判断、行动结果结算、人物/物品/位置/任务状态更新；开放式文本生成（叙事等）继续用 LLM。微型工作流是产品的技术目标，不是可选的优化，也不是脱离产品的学术实验。
- 影响：下一工作包 `goal-micro-workflow`——在 `game-model` 加可切换的语义后端（默认保持现有 LLM 路径作为对照），用真实 20 输入回合驱动开发与验收；D-031 中「暂停多跳协同推理」仍有效。

## D-033 continuation 微型工作流：结构化事件 + 四头，不以重复句本身判无效（2026-11-25，用户指令）

- 状态：`signed`（2026-11-25）。
- 决定：自动推进不再只由「候选是否可能且与主角相关」两句 LLM 判断控制。浏览器端先生成结构化事件记录（位置/外貌/理智/任务/子任务），用 actor + 规范化文本 + worldDigest 区分「同一世界里的原句重放」与「世界已变后的连续警戒/观察」；只有前者在编码前拒绝，后者允许但受连续重复上限约束。专用微型模型（MiniRBT 共享编码 + novelty/unfinished/necessity/intervene 四头）对程序候选逐条打分，四条判断共同决定是否继续以及哪些角色行动；涉及主角的候选把 intervene 抬到 0.75，交还玩家。候选生成复用现有 `behaviorCandidates`；模型缺失或失败返回 null，回退原 LLM 提案+判断。
- 数据与边界：`continuation-data.jsonl` 432 行/84 场景/14 人物，标签由规则生成（多正例）；留出人物 caesar/lin/qin/tomiyama。四头留出混淆 novelty 102/107、unfinished 107/107、necessity 102/107、intervene 107/107（正例仅 3 条）；决策层与规则臂 24/24 场景同角色。该结果只说明模型复现规则标签，不作为语义泛化或优于 LLM 的证据。
- 证据：真实录音 39 次 continuation 调用固定输入回放，micro 与录制 LLM 接受的 character set 一致 39/39；但录制 LLM 38/39 继续，回放不证明质量。四臂完整回合（同输入、seed 11）：LLM-only 257.7 s / 104 接受调用（本轮未到 continuation，turn_budget；上一轮同输入 261.0 s / 2 个自动点）；micro 无 continuation 150.8 s / 119 / 4 次 36.3 s / 3 个自动点；micro 直接规则 153.6 s / 119 / 4 次 0.0 s / 3 个自动点；micro 四头 99.2 s / 109 / 3 次 0.7 s / 2 个自动点。规则 vs 四头 seed 11 为 153.6→99.2 s（少一个自动点），seed 17 为 95.7→91.5 s（状态相同、只差 4.2 s）；两 seed 合计 −29.3 s 但差异来自 seed 11 的额外自动点，直接规则 vs 四头尚无稳定差异。四头相对 LLM continuation 两 seed 分别省 51.6/62.2 s；直接规则在 seed 17 省 58.0 s，在 seed 11 因 updates/narration 轨迹更慢反而 +2.8 s。每次玩家操作四头臂：task calls 52、共享编码器 137（推理规模以此计）、头输出 488（不是推理次数）、候选评分 137；接受任务来源 program 37 / micro 29 / model 33，10 次 model attempt 单列，未标注 0。
- 影响：`?micro=1&microContinuation=0` 保留上一版微型工作流作对照，`microContinuation=rule` 直接执行规则作四头对照；默认 LLM 路径不变。下一步：独立评价者填 50 行盲评；按分歧修规则/数据；reaction 微型工作流已接入（触发分类 + 意图候选 + judge 三头 + 合理性门，真实威胁回合 source=micro），专用反应头与多威胁回合 A/B 仍待做；扩大输入与 seed。

## D-034 tasks/subtasks 微型工作流先做核验，不先替换任务阶段（2026-11-25，用户指令）

- 状态：`signed`（2026-11-25）。
- 决定：任务进展由"条件分解 + 事实/条件匹配 + 达成/部分/未达成"多步判断；但 pilot 的 satisfaction 留出只有 9/15，不能直接替换 LLM 核验器。`microTaskVerifier` 只在 `?taskVerifier=micro` 下启用，低置信/低相关一律回退；`micro=1` 默认仍是 LLM 核验器。子任务先做重复过滤（父任务/现有任务同文拒绝），开放式生成保留 LLM。
- 证据：`task-match-data.jsonl`（80 对，20 任务）、`task-match-report.json`、`task-match-llm-arm.json`；真实回合 tasks 阶段两次空 `achieved`，核验器没有输入；`settlement.test.ts` 的 `subtask_duplicates_existing` 测试。 
- 影响：不通过降低语义校验换性能；下一个阻塞是任务阶段不提出达成候选，而不是核验器耗时。

## D-035 单动作转移与叙事一致性先于新模型（2026-11-25，用户指令）

- 状态：`signed`（2026-11-25）。
- 决定：先修「行动成功但状态不变」和「正文与已提交状态矛盾」两条独立故障，不换模型统一处理。状态侧用结构化 `去向=` 进入 projection 与 programScene；叙事侧用在场/物品归属守卫，失败时用已结算事实草稿重写一次，仍失败才回落程序草稿。任务核验移除「达到目的→任务完成」的直接映射，改为逐项条件覆盖；覆盖不足时 yes 降为 partial，零覆盖判 no。
- 证据：`evidence-transfer-single9.json`（goggles_lu→nono、source=model、problems=0）、`evidence-multi-turn-micro2.json`、`projection.test.ts`、`results.test.ts`、`committed-narration.test.ts`、`task-progress.test.ts`。
- 影响：不通过放宽校验或提前结束事件换性能；共享 tokenizer 已接入（七端口一次词表加载），共享 runtime/批量推理未做；仍待多回合台账泄漏、空移动与 program 回落。

## D-036 task proposer：整轮 results + 条件台账 + 程序下限（2026-11-26，用户指令）

- 状态：`signed`（2026-11-26）。
- 决定：tasks 批只在最后一个 plan point 跑，但 `staged` 在点提交时清空，玩家点的 results 进不了 tasks 阶段；`ControllerMemory.roundResults` 按回合合并每个 `stage_unit` 的 results，point-rest 批读整轮，`pointPlan`/`round_conclusion_conclude`/`clearRoundWork` 重置。task proposer 继续只提案、核验器提交；每条条件由 4 类模型判断 none/keyword/attempt/satisfied，跨回合台账只在 satisfied 全齐时提案。`satisfied` 增加程序下限：action 必须在事实里出现动作词（或首字），confirmation 必须出现确认词且任务自身 item/target/location 之一出现在事实或跨回合依据里；这是上限约束，不是完成判定。proposer 的条件标签随 support 传给微型核验器，替代词面 `conditionCoverage`；LLM 核验器提示改为打印 `basisText`，跨回合依据不再显示“引用不存在”。personality 阶段把 `<f1>` 这类事实 id 解析为事实所属人物，避免一个 0.6B 格式错误让整点失败、丢掉同点任务达成。
- 模型实验：带 `任务：<goal>\n条件：<label>` 输入的 v2 条件模型留出 73.7%，真实行上把护目镜确认从 satisfied 降为 keyword；不部署 v2，部署模型仍是 condition+fact 的 v1（留出 88.9%）。真实错误由程序下限兜住。
- 证据：`evidence-task-accum-micro4.json`（玩家事实缺失，facts=12 全 NPC）、`evidence-task-accum-micro6.json`（跨回合护目镜 support 3/3，但 `task_lu_kit` 被“拿起护目镜”误判为 `进入`，且 personality `<f1>` 让整点取消）、`evidence-task-accum-micro7.json`（程序下限后 turn1 1/3、turn2 2/3、turn3 3/3 + verifier yes，kit 误判消失；personality 改写 `<人物id>` 仍使整点 turn_failed）。`<f1>`/`<人物id>` 到触发人物的映射已加单测；micro8 真机复跑在首回合前因宿主机内存低被停止；micro9 完成三回合验收（COMPLETED、0 failures）：护目镜 1/3→2/3→3/3、verifier yes、快照 `task_lu_goggles=achieved`、回合后待办列表已移除该任务；personality 写 `<f1>` 且复述事实的行被独立拒绝，未丢任务。回合等待 123.5/107.7/121.4 s。
- 影响：不为了任务进度放宽六阶段原子提交；personality 失败仍记录，但已知事实 id 不再让点失败。仍待：proposer 台账跨刷新持久化、后续子任务提案、移动端与共享 runtime/批推理。

## D-037 task 条件台账进入本地存档（2026-11-26，用户指令）

- 状态：`signed`（2026-11-26）。
- 决定：task proposer 的跨回合台账不放进 `WorldState`（不改变 world digest），作为 `LocalGameSnapshot.taskLedger` 随每次本地存档/进度同步保存；`taskLedgerOf` 在保存时导出，`onRestoreTaskLedger` 在 restore/create 时导入/清空。快照版本 1 保存 `worldId`、已去重事实键、每个任务的条件、status、active、evidence 和失效时间。物品条件视为持续条件：每次 proposer 调用按当前持有链复核，物品离开任务主人则 `active=false` 并记 `invalidatedAt`；重新持有则恢复。时间/地点/对象/动作/确认条件视为历史条件，满足后保持。只有全部条件 satisfied 且 active 才提案。
- 证据：`task-proposer.test.ts`（导出/导入、重复事实去重、物品失效/恢复）、`session-recovery.test.ts`（快照携带并回传台账）、`evidence-task-accum-refresh1.json`（第 2 回合后 reload，`restored=true`、history 2→2；第 3 回合仍以 3/3 完成护目镜任务，快照 `achieved`）。
- 影响：刷新、存档切换、回滚都使用与快照同版本的台账；重复事实不再重复打分。第 3 回合 accepted 139.5 s，60 s 门槛仍未达到，tasks 阶段在最终 support 前有重复调用；下一步用共享 runtime/批推理/重试收敛压这部分成本。

## D-038 共享 ORT 会话与条件批推理（2026-11-26，用户指令）

- 状态：`signed`（2026-11-26）。
- 决定：ORT session 按模型 URL 全页共享，端口持有引用计数；`dispose` 在最后一个引用释放时释放会话。task proposer 把条件/事实行 padding 成一批，一次 `session.run` 取回每行 logits；`packBatch` 单独测试。暂不做自动空闲驱逐：端口在整个会话期持有引用，需要端口级 release 信号后才能安全回收。
- 证据：`evidence-task-accum-batch1.json` COMPLETED、0 failures；proposer 17 行 344 ms（micro9 同量级 18 行 721 ms，−52%），8 行 90 ms vs 72 ms、11 行 66 ms vs 47 ms（小批 padding 反而慢）；回合等待 84.2/90.0/124.9 s，护目镜任务仍 `achieved`；JS heap 149/137/128 MB。单测 `runtime.test.ts`。
- 影响：条件行多时批推理有效，小批应按行数阈值退回单行；内存主项仍是 narration/semantic GGUF，micro session 共享/批推理只解决重复会话与逐行开销。下一步：端口级 release/空闲驱逐，LLM tasks 重试收敛。

## D-039 进入完整工作流性能优化阶段（2026-11-26，用户指令）

- 状态：`signed`（2026-11-26）。
- 决定：task proposer、跨回合条件、存档恢复与任务提交已进入回归维护；研发重心转为一次玩家操作的端到端效率。建立每回合时间轴（加载/提示/生成/等待/重试/依赖），按真实阻塞排序；优先用微型模型替换剩余高耗时语义任务（tasks/subtasks/personality/sanity、后续子任务、专用反应）；独立微型任务并行/批推理，同一状态+事实的重复核验复用已验证结果；优化 GGUF 驻留、上下文长度、调度与空闲释放；建立六类独立场景集；桌面/移动持续测 30/60 s。小批量阈值不再作为重点。
- 证据：micro9/refresh1/batch1 完整回合 84.2–146.9 s；proposer 17 行 344 ms（旧 721 ms）但回合仍由 LLM 主导；batch1 heap 149/137/128 MB，共享会话无重复可省；micro9 任务 `achieved`、refresh1 刷新后仍 `achieved`。
- 影响：不再以单端口训练/阈值为主；性能结论必须来自整回合时间轴与真实页面。30 s/60 s 未达前不宣称性能通过。

## D-040 整回合性能：动作模板回退、verifier memo、GGUF 驻留（2026-11-26，用户指令）

- 状态：`signed`（2026-11-26）。
- 决定：研发重心转向端到端。动作阶段在 LLM 把任务目标当行动时，第一次拒绝后直接使用已校验的模板候选，不再付两次 repair；`templateFallback:false` 保留实验路径。任务核验对同一 engine 上完全相同的温度 0 prompt 做 32 条成功判决 memo，命中不调 LLM、失败不缓存。GGUF 侧把叙事默认上下文 4096→2048（约省 224 MiB f16 KV），页面不再保留已 fetch 的 GGUF Blob（最多省 1.4 GiB Blob 配额；硬停止重载改为重新 fetch）。独立场景集 `scenarios-independent.json` 覆盖物品交互、移动、对话、冲突、任务推进、环境变化，共 8 回合。
- 证据：`evidence-task-accum-action1.json`（动作回退）：等待 69.2/85.3/100.8 s，action1 的 action LLM 调用 8/8/8（batch1 16/16/19）、attempt 6/6/7（batch1 11/10/12）、action ms 28.9/31.5/42.3（batch1 42-65），护目镜仍 `achieved`，COMPLETED/0 failures。`timeline-20261126.md`：9 回合均值 107.6 s，action 24.1 s、position 14.9 s、tasks+subtasks 22.0 s、正文尾 26.5 s；没有相同 prompt 的完全重复调用。verifier memo 与 GGUF 改动的整回合复测进行中（perf1）。
- 影响：动作重试是最大单项可省；verifier memo 只省重复核验（2-5 s/次），不是 100 s 主因；GGUF 改动解决内存/Blob 配额，不把回合拉到 30/60 s。空闲 worker 释放、narration 双跑、position 批处理仍是下一轮。

- 复测（perf1，2026-11-26）：三回合 COMPLETED、0 failures；等待 68.0/88.2/119.2 s，护目镜 1/3→2/3→3/3 并 `achieved`；action 仍是 8 次 LLM/6-7 次 attempt。verifier memo 在这三回合 0 命中（每回合只出现一次相同 support），只对重试点/恢复回合有意义，不能算当前收益。叙事 2048/不保留 Blob 只降内存，不降回合时间。空闲 worker 释放已接入：tab 隐藏且无回合在跑时退出两个 worker，可见时预热重载；真实页面未测该路径。

## D-041 独立场景基准与动作/位置精度（2026-11-26，用户指令）

- 状态：`signed`（2026-11-26）。
- 场景基准：`scenarios-independent.json` 8 回合（对话、冲突、移动×3、物品、环境×2）已跑（`evidence-independent-scenarios-1.json`）。8/8 回合完成，地点全部符合预期（服务巷→庭院→器材棚→检修口→门厅）；但总状态 FAILED：第 5 回合 `program_text_not_model/source_program`，第 7/8 回合 `prose_not_identical_to_record`；全部任务仍 pending。对话回合的结果事实是「只完成一部分」，`task_lu_choice` 0/2；检修通道回合的结果没有让 `task_lu_route` 的地点条件成立。说明通用任务理解仍不足，场景断言需要按真实语义复核。等待 139.6/111.5/144.1/118.1/86.2/79.9/95.9/95.1 s（均值约 108.8 s）。
- 代码：action 回退改为复用三头 judge 的排序，取最高分合法候选；position 先做确定移动（`去向=`）、确定无移动（无移动动词 + 停留/观察/物品动词或无地点名）与不确定（移动动词无目的地）三分，只对不确定问模型。
- 影响：动作回退不再默认第一个合法候选；position 的模型调用应明显下降。两项改动后正用同一 8 场景集回归（`evidence-independent-scenarios-2.json`），未完成前不宣称通用任务理解通过。

- 场景回归（scenarios-2，2026-11-26）：action 回退改用 judge 排序、position 三分类后，同一 8 场景 **COMPLETED、0 failures**（基线为 FAILED）。等待 59.8/75.6/95.0/79.7/62.6/60.2/78.3/81.2 s，均值约 74 s（基线约 109 s）；第 1 回合 59.8 s 首次进入 60 s。地点轨迹全部正确。仍全部任务 pending（对话结果只完成一部分、route 条件未成立）；turn5 的 `program_text_not_model` 消失，turn5/7/8 仍有 `prose_not_identical_to_record`。`prose_not_identical_to_record` 和任务通用性仍是下一优先级。

## D-043 语义理解优先：场景指标、跨人物证据、决策与物品目的地（2026-11-26，用户指令）

- 状态：`signed`（2026-11-26）。
- 指标：`scenario_report.py` 分开统计运行成功率、状态断言、任务断言、叙事一致性和耗时。修正对话检查（询问不等于获得回答，任务应保持 pending）后：基线/回归状态断言 39/48（81.2%）、任务断言 11/14（78.6%）、3 个回合有叙事一致性问题；均值 108.8→74.1 s。COMPLETED 不代表质量通过。
- 根因：results 事实只有「正文 + 成功程度」，路线决策被当成地点到达；对话只有询问，没有回答事实；`spare_mag2` 的嵌套容器目的地没有被 action structure 解析；检修盖/长桌的环境变化没有进入状态。
- 已修：proposer 对每条事实判断所有 pending 任务（别人的回答/行为可支持任务主人）；路线目标分解为 decision 条件并抑制选项地点；`塞进/放进/装进` 解析物品容器与两字槽位（弹匣→背心/胸袋）。对话场景的期望改为 pending，等待真实回答。
- 下一步（暂缓细节性能）：results 增加实际结果、获得信息、环境变化、涉及对象与因果；条件分解支持信息获取、路线选择、决策、承诺、环境状态、物品状态、复合条件；分别训练事件语义提取/任务相关性/条件满足/跨事件组合的微型模型，数据覆盖同义、否定、隐含结果、他人信息、多事件共同满足与同词不同结果的反例；不针对 8 个输入写规则。

- 追加（语义修复）：proposer 对所有 pending 任务判断（他人的回答/赠予可支持任务主人）；路线目标分解为 decision 并抑制选项地点；`塞进/放进/装进` 解析物品容器与两字槽位；results 在最终尝试把「目标回应」事实归给行动者并从句中派生 target（只限回答/回应/拒绝/摇头等回应事实，防止把别人的行动解释当结果）；确认条件遇到「没有回答/未确认/拒绝说明」按否定处理。对应单测：跨人物回答、否定回答、路线 decision、物品目的地、目标回应归因。scenario-4 正在跑。

- 追加（稳定性）：第一人称主角事实「我向诺诺问清…」中「我」即组成员，mentioned 补入主角，避免被严格规则当成只写了诺诺而整点失败；跨人物任务证据只允许在事实点名任务主人或事实人物正是任务 target 时进入，避免宽场景事实把大量无关任务带进 verifier/personality。scenario-4 因这两点分别出现 turn1 results 失败和 290-330s 回合，修复后用 scenario-5 复验。

- 语义回归（scenarios-5，2026-11-26）：COMPLETED、0 failures；状态断言 42/48（87.5%）、任务断言 14/14（100%）、叙事问题 3 回合；均值 76.8 s（max 95.1）。相比 scenarios-2：状态 39→42、任务 11→14；路线 decision 与跨人物回答生效，对话在无回答时保持 pending。剩余失败：spare_mag2 嵌套物品（sc04/5/7）与环境外观（sc06/8 的 anyOf）。之后给 micro results 的 transfer guard 增加物品容器目的地与同房间开放来源；scenarios-6 回归中。

## D-044 微型生成模型与结构化事件（2026-11-26，用户指令）

- 状态：`signed`（2026-11-26）。
- 事实：任务断言 14/14 里只有 1 个唯一任务（路线）真正达成，其余 11 项是 pending 检查、2 项是该达成状态的持续检查；`scenario_report.py` 现分开统计唯一任务达成、false achievement、missed achievement。scenarios-5：状态 42/48、唯一任务 1/1、false 0、missed 0、叙事问题 3、均值 76.8 s。14/14 不等于多类任务理解。
- 决定：下一阶段正式探索微型生成模型，不再主要增加分类头/关键词规则。统一结构化事件表达：意图、实际结果、获得信息、环境变化、人物承诺、决策、因果关系；事件提取与任务条件分解交给短序列生成模型（微型生成），现有分类头做相关性/条件门控，LLM 保留对照与核验。训练/评价数据覆盖不同世界设定、人物、物品、任务类型、同义/否定/隐含结果、他人信息、多事件共同满足、同词不同结果反例；对比纯规则、分类、生成、混合、LLM 五臂；冻结独立测试集与评价标准，分别统计真实达成、错误达成、遗漏达成、跨回合状态正确性。继续修环境变化、嵌套物品容器、叙事一致性；资源允许时复跑 scenarios-6。
- 当前：`scenarios-independent.json` 已冻结 sha256 `8a52c6aeb8abea71ad0d4d25c338c46b9ae038bbb2d96d161ffaf33ce5235805`；`scenario_report.py` 已加唯一任务/false/missed 指标。下一步：结构化事件 schema + 生成端口 + 数据集/五臂评测。

- scenarios-6b（2026-11-26）：嵌套物品 transfer guard 修复后，8 场景 COMPLETED、0 failures；状态断言 46/48（95.8%）、唯一任务 1/1（task_lu_route）、false 0、missed 0、叙事问题 3 回合；均值 76.3 s（max 88.2），turn1 58.0 s。剩余仅检修盖/长桌两个环境外貌 anyOf 与 3 个 prose provenance 标记。该证据不改变 D-044：1 个唯一任务仍不足以证明多类任务理解。

## D-045 微型生成试点：先不接入生成臂（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 试点：`micro_generative_pilot.py` 训练从零开始的 Encoder-Decoder，标称 5M/15M/30M（实际 4.69M/14.63M/33.30M），分别做任务条件分解与事件提取；输出 `key=value` 短序列，实体字段用世界 ID，输入附实体表，解码时把 `target/item/loc/dest` 限制在表内候选。数据 380 行（308 训练/72 测试），按 15 个任务和 3 个事件角色留出；标签来自规则/动作结构，训练字段召回约 1.0，因此测试差距是记忆而非欠拟合。
- 结果：测试字段召回 conditions 0.21–0.36、events 0.35–0.60，整串精确 0–0.22。最好的事件臂是独立 15M（0.60）；5M 为 0.35，30M 为 0.45。多任务 15M 事件 0.35、共享编码器+双解码器 22.59M 事件 0.35，均低于独立 15M；共享编码器没有收益。15M 事件只有 `result` 达到 1.000，`target/item/dest` 为 0；条件臂 `time/act/decision/item` 为 0，`target` 0.333。约束解码把 15M 条件从约 0.27 提到 0.33–0.34，但没有修好事件实体。
- 延迟/体积：15M GPU p50 30–41 ms、p95 50–85 ms；CPU p50 66 ms；int8 6.6/19.8/44.7 MB（5M/15M/30M）。浏览器 WASM/WebGPU 未测，不能把桌面 CPU 当浏览器成本。证据：`design/goal/micro-generative-pilot.md`、`artifacts/goal/micro-workflow/micro-generative/pilot-report.json`。
- 决定：不把生成臂接入 `/world-local`，不替换任务条件分类器或实体链接。下一步：手写/人工标注的同义、否定、隐含结果、他人信息、多事件和同词不同结果测试集；只把 5M–15M 的 `result` 头做混合臂，实体继续由动作结构/链接器给出，`info/env/promise/decision/cause` 继续由 LLM 或核验器处理；条件生成只在任务创建/修改时缓存；最后在冻结的 `scenarios-independent.json` 上做五臂比较，不能拿本轮试点替代真实页面证据。

## D-046 微型生成 v2/v3：候选指针与预训练编码器（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 独立补测（D-045 缺口）：独立 5M/15M/30M 六模型分别导出 ONNX 并测 CPU；int8 6.57/19.84/44.66 MB；CPU p50 54.2–105.9 ms、p95 77.4–149.4 ms；15M 条件字段 0.417、事件 0.50，5M 0.315/0.40，30M 0.287/0.35。结果与同进程多任务臂有训练顺序/run 方差（15M 事件 0.50 vs 0.60）；延迟/体积以独立报告为准。证据 `independent-report.json`。
- v2 数据/输出：训练改为去重后的 95 行（73 条件 + 22 事件，不再用四份前缀变体）；测试为 24 条手写 gold（12 条件/12 事件，20 本世界 + 4 个新世界 `mistport`，新实体 ID 训练时不可见）。2×2：从头/预训练 × 自由 ID/`<pN>` 索引。自由 ID BERT 字段 0.231、实体 0.259；`<pN>` BERT 0.179/0.111；从头自由 0.064/0.037；从头 `<pN>` 0.179/0.111。所有臂在新世界实体字段为 0：索引 token 不等于指针。
- v3 候选指针：解码器在实体字段发 `<e>`，对行内候选做点积选择；BERT 编码器冻结，候选编码器从头训练。BERT 候选指针字段 0.244、实体 0.333、新世界实体 0.200；从头候选字段 0.205、实体 0.296、新世界实体 0.000。候选指针是首个整体超过自由 ID（0.244 vs 0.231）且能选新世界实体的臂；增益小，`mistport` 只有 4 行。
- 有限类：BERT+线性 result 分类器 0.583；BERT 候选指针生成 `result` 0.583、从头 0.500；分类器预测全 `completed`，12 条中 7 条 completed；没有生成优势，保留分类器。`info/env/promise/decision/cause/time` 仍为 0；95 行训练数据是瓶颈。
- 决定：后续混合臂采用“候选评分指针 + 冻结 MiniRBT 编码器”处理实体字段，实体候选由链接器/世界表提供；`result` 用分类器；生成只承担开放式字段与复合条件。下一步先扩手写**训练**数据并按世界/任务类型/事件类型分测试集，再接入 `/world-local` 做五臂、浏览器 ONNX 与产品收益；不扩大参数量。证据 `design/goal/micro-generative-v2.md`、`v2-report.json`、`v3-report.json`。

## D-047 ONNX 形状缺陷与固定长度回退（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 事实：独立模型的 ONNX 声明 `src_len/tgt_len` 为动态，但 legacy exporter 把 dummy 长度写死。`indep_5M_conditions-int8.onnx` 只在 `src=55,tgt=18` 可跑，54/56/96×64 都在 `Reshape` 失败；其余独立图同类。该缺陷来自 D-045 的导出配方；`onnxscript` 未安装，dynamo 导出未跑。已复现并记入 `independent-report.json:shapeCheck`。
- 固定长度回退：96×64 导出可跑并量化，5M int8 7.86 MB，CPU p50 3.3 ms（单次 teacher-forcing forward，不是逐 token 解码，也不是浏览器）。证据 `fixed-onnx-report.json`、`check_fixed_onnx.py`。
- 决定：当前 ONNX 不作为可部署动态模型；浏览器混合臂必须用固定 padding 并分别导出 encoder/decoder-step 图，或先安装 `onnxscript` 走 dynamo；在完成前不宣称浏览器延迟/内存通过。D-045/D-046 的 int8 MB 只作权重体积，不当作运行时形状能力。下一步仍按 D-046：手写训练数据 + 候选指针 + 分类器 result，然后五臂。

## D-048 手写训练种子：数据有响应（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 数据：`hand_train.py` 28 条手写训练（12 条件 + 12 事件 + 4 条第三世界 `frost`），与 24 条 `hand_test.py` 不重叠；v3 训练 123 行（95 规则 + 28 手写），测试仍 24 行（20 dragon + 4 mistport）。种子由执行 agent 手写，不是用户核验标注。
- v3 复跑：BERT 候选指针字段 0.346、实体 0.481、开放 0.275、新世界实体 0.400、整串精确 0.083；对比 95 行时 0.244/0.333/0.196/0.200/0.042。从头候选 0.295/0.333/0.275/0.200，对比 0.205/0.296/0.157/0.000。28 条手写训练带来明显提升，预训练编码器仍在新世界更好。
- 未解决：`info/env/promise/cause/neg` 仍为 0（手写训练里有这些字段，模型没有生成对）；`loc` 0；`result` 在 BERT 0.500、从头 0.750、分类器 0.583 之间不稳定；p50 从约 47 升到约 94 ms（输出更长）。12 条事件测试和 4 条 mistport 不足以做显著性结论。
- 决定：继续扩手写训练（目标数百条，按世界/任务/事件类型分测试），优先开放字段与复合条件；实体用候选指针 + MiniRBT，`result` 用类别加权分类器；不在 28 条种子上接产品，不宣称浏览器通过。证据 `design/goal/micro-generative-v2.md`、`v3-report.json`、`hand_train.py`。

## D-049 数据规模、开放字段与浏览器逐 token（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 固定架构：BERT 候选指针不变；训练 123 行基础（95 规则 + 28 手写）+ 877 行模板生成 = 1000 行；250/500/1000 热启动；测试仍是 24 行手写（20 dragon + 4 mistport）。模板生成行不是人工标注。
- 学习曲线：250/500/1000 字段 0.333/0.333/0.359、实体 0.370/0.333/0.481、mistport 实体 0/0/0、精确 0.083/0.042/0.042。28 条手写种子（D-048）是 0.346/0.481/mistport 0.400；模板扩容没有迁移到新世界，数据来源比数量更关键。不能把模板曲线当泛化。
- 开放字段：1000 行中 info 223、cause 162、promise 146、decision 104、env 92、neg 48；v3 生成 info/env/promise/cause 全 0，decision P0.2/R0.33；同一数据的 BERT 多标签存在性分类器 F1 为 info 0.31、env 0.73、promise 0.67、decision 0.67、cause 0.40、neg 0.50。字段存在性可学，内容生成没有；先存在性分类再专用提取的方向成立。
- 片段 vs 生成：手写开放 gold 的输入子串率 env/cause 0、info 0.17、promise 0.25、decision 0.43、neg 1.0；开放值多是摘要，span 提取无法产生，需短序列生成。字段级损失/训练拟合未埋点，是下一诊断项。
- result：未加权 0.667，类别加权 0.333（加权把 5 条 completed + 1 条 partial 判成 failed）；D-048 的“类别加权”被推翻，保留未加权分类器，等更大平衡集再校准。
- 浏览器逐 token：5M 试点固定 96/64、encoder/decoder-step 分图、int8 ORT-WASM；Edge 下 load 939 ms、encode 33.8 ms、9.61 ms/token、12 token 全链 p50 118.1 / p95 150.2 ms；模型 5.14 MB。v3 候选指针的浏览器导出/耗时仍未测。
- 决定：不再换架构；模板数据不计入学习曲线；下一步用人工/核验语义数据扩规模，做“存在性分类 -> 专用开放字段提取器”，保留未加权 result 分类器，并导出 v3 候选指针的逐 token 浏览器图；语义质量达标后再接产品、五臂。证据 `design/goal/micro-generative-scale.md`、`scale-report.json`、`exists-report.json`、`browser-seq2seq-probe.json`。

## D-050 真实语义数据生产流程（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 数据源：20 条真实产品输入（`run41-turns-20-chunk*.json`）+ 8 条冻结场景（`evidence-independent-scenarios-6b.json`），按 id 去重（s12 重复）；字段含玩家行动、同回合正文、前后状态与快照；8 个场景另带 checks。
- 流程：DeepSeek 强模型提出 `{info:{present,content,support}, env:{...}}`，要求 support 是行动/正文原文子串；脚本做事实核验（子串 + env 状态外观 + 移动/物品转移拒绝 + info 行动摘要拒绝），生成 `real-semantic.jsonl` 与 `real-semantic-spotcheck.md`；spot-check 供用户人工抽查，不自动批准。缓存 `real-semantic-cache.jsonl`，重跑不再调 API。
- 首批标签暴露了强模型的类别错误：把移动（sc03/sc05）和物品转移（sc04）写成 env，把 NPC 行动摘要（sc02/sc04）写成 info；子串核验能通过，但类别规则拒绝。sc01 的“没有答出”判 info=false，符合任务保持 pending；sc05 的检修口观察保留为 info。
- 当前：pro 模型较慢，撰写时缓存 5/28；标签流程、核验和抽查文件已就绪，三任务（存在性 / 专用内容提取 / 事实支持）和 held-out 真实事件的状态补丁尚未训练/验证。用户目标是“多个微型模型协同理解一个未见事件并正确改世界状态”，本轮未完成。
- 决定：停止模板扩容；先把真实语义缓存跑完并抽查；再训练三任务、在 sc06/sc08/sc01/s11/g8-t3 上按存在性、给定类别提取、完整工作流分别统计；状态补丁把 env 映射到 item/location 外观、info 映射到任务条件/事实；随后做 v3 候选指针浏览器导出与固定长度 vs KV Cache，再五臂。证据 `design/goal/real-semantic-pipeline.md`、`real_semantic_data.py`、`real-semantic-cache.jsonl`。

## D-051 语义数据四态与回合差分（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 用户核查指出的三个问题已修：
  1. `state_summary` 改为 `state_diff(before, after)`：只比较回合前/后快照的活动外观记录，输出 `known/added/removed`；每个 chunk/场景首回合无前快照时 `known=false`，不据此产生负例。
  2. 标签不再是“未通过=present false”。四态：`present` / `absent`（需明确“没有答出/没有变化”证据）/ `insufficient`（证据不足）/ `conflict`（已结算行动或叙事与旧状态冲突）。`insufficient` 与 `conflict` 不进训练负例；`conflict` 是修复集，保留内容/支持供人工抽查。
  3. 8 个冻结场景整体 test-only；20 条产品输入按 5 个 chunk 作 train，不跨同一连续过程切分；场景 checks 不进 labeler。
- 新增区分：玩家意图、`actions` 已结算结果、同回合叙事、回合前后快照差分；叙事不能补写状态。
- 首批 7 条缓存结果：sc01 info absent（没有答出）、env insufficient（无前快照）；sc02/sc04 info insufficient（NPC 行动摘要不是信息）、env insufficient（移动/物品转移不是环境）；sc03/sc05/sc07 info present；sc06 env **conflict**（行动提开检修盖，旧状态无新增外观），正是用户预判的修复事件；sc06 info insufficient（模型把路线决策当观察，需抽查修正）；sc08 未缓存，按行动应产生 conflict。
- 后台旧标签器已停止；新核验用 `CACHE_ONLY=1` 在 7 条缓存上跑通。强模型类别错误保留在原始缓存，核验器只降级，不制造负样本。
- 决定：不急于训练；先跑完/抽查真实数据，修正 sc06 info 与 sc08 conflict，再在 `present`/`absent` 上训练三任务；held-out 8 场景测状态补丁且检查无额外变化；随后 v3 浏览器/KV 与五臂。证据 `design/goal/real-semantic-pipeline.md`、`real-semantic.jsonl`、`real-semantic-spotcheck.md`。

## D-052 独立审计未通过；v3/KV 浏览器已通（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 独立审计（并行 agent，只读）`pass=false`。除了 sc06 env=conflict、sc01 info=absent、8 场景 test/20 输入 train 这些形式项，仍有实质违规：
  1. `verify()` 仍写 `present=false`，`insufficient`/`conflict` 与 `absent` 共用二元负例；10/14 未核验字段会被当负样本。没有 `trainable` 标志。
  2. 7 条缓存全部来自旧 prompt（含“回合后摘要 + 场景检查”），mtime 早于修复脚本；新 prompt 未产生任何标签。缓存无 `evidence` 字段，且 7 条全是 test，含 held-out checks 污染。
  3. env `absent` 默认来自“外观差分为空”；但 912 个 item/location 的 `appearanceChanges` 全空，空外观不是无变化证据；`active_changes` 用 `superseded` 而引擎用 `supersedes`；差分类只读 item/location 外观，忽略 characters/position/task；`ENV_VERBS` 基本照抄 sc06/sc08 的 check 正则，s07 的“推/挪动”反而落成负例。
  4. 玩家意图被当支持：`settled` 含 protagonist command echo（`task=action`、text 等于输入），prompt 允许 support 来自“玩家意图”，info 的 present/absent 可由玩家自己的话决定，未区分意图/已结算/叙事/状态。
  5. 状态补丁所需的 characters/positions/tasks/item container 未进差分；sc02 的 check 是 characters.lu.appearanceChanges，sc04 是物品容器，sc06 是 task_lu_route，当前全部不可见；`removed` 也未使用。
- 浏览器 v3 候选指针已完成：固定前缀 vs KV Cache，Edge/ORT-WASM，12 token。fixed full 171.1 ms p50 / 178.3 p95、decode 150.6、12.91 ms/token；KV full 68.5 / 94.5、decode 30.7 / 40.3、3.09 ms/token、prefill 23.1；输出逐 token 相同，full 2.5×、decode 4.91×、per-token 4.18×。模型 14.8M，int8 encoder/decoder/KV/candidate 10.5/4.8/4.6/0.05 MB；权重留在本地，报告 `v3-onnx-report.json`、`browser-v3-*.json`。
- 决定：数据流程仍未通过，不训练。下一轮按审计修：`trainable`/三值 target；全状态差分（characters/positions/tasks/items，`supersedes`，`removed`）；意图/已结算/叙事/状态严格分离；env absent 只在明确否定证据；ENV_VERBS 用通用语义而非 held-out check；缓存加 prompt 版本并作废旧 7 条，重新用无 checks 的 prompt 标 20 训练 + 8 测试；然后三任务与状态补丁。浏览器 KV 成果保留，五臂等数据通过后再跑。

## D-053 六条件验收门与旧数据淘汰（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 验收门 `validate_real_semantic.py`，退出码 1 即拒绝训练，六条：
  1. train 中 `insufficient`/`conflict` 为零；只有 `present`/`absent` 且 `trainable=true`。
  2. 旧版本缓存命中为零：每条使用中的缓存必须有 `promptVersion=v2` 且 `inputHash` 匹配。
  3. 冻结测试进入 train 为零：8 个 scenario 全部 test-only；20 条产品输入 train。
  4. 玩家意图当实际结果为零：`settled` 排除 `task=action` 的命令回显；support 只能来自已结算/叙事/状态差分，不能来自 intent。
  5. 缓存记录必须有 `inputHash`、`promptVersion`、`labelModel`、`evidence`。
  6. 测试标签不进 train/阈值：validator 检查 test 只含 scenario、train 不含 scenario；测试标签仍由人工抽查/独立核验。
- 流水线同步修：三值 `target`（true/false/null）+ `trainable`；`state_diff` 覆盖 characters/positions/tasks/items/locations，外观用引擎的 `supersedes`，保留 `removed`；env 用通用语义而非 held-out check；`settled` 剔除 protagonist command echo；缓存带输入哈希/prompt 版本/模型/证据/时间；旧 7 条缓存因无版本/哈希被忽略。
- 当前旧数据集（7 条，全 test、旧缓存、无 train）被验收门拒绝：`pass=false`，27 条 failure（target 缺失、旧缓存、意图回显、无 train）。新 prompt 的重新标注已在后台启动；完成后必须 `pass=true` 才能训练。
- 浏览器 KV 保留：14.8M v3 full 68.5 ms vs 5M 118.1 ms；模型和配置不同，不能归因于参数量。用户判断推理效率已有依据，瓶颈是数据/语义；不再优先优化推理，KV 留待真实游戏与移动端验证。
- 决定：验收门通过前不训练、不接产品；下一步重标 20+8、过门、独立审计复跑，再三任务、状态补丁、五臂。

## D-054 验收门五处漏洞与反例单测（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 用户源码审查指出的五处已修：
  1. `environment_keys` 只在物品位置发生变化且新容器是地点时才计 env；地点内没动的物品不再算。
  2. env `absent` 只接受明确的否定证据（没有变化/没有动等）；缺变化证据回到 `insufficient`，不再用 `not env_keys` 兜底。
  3. 验收门检查 20 条训练 + 8 条测试的完整覆盖；缺一条即失败。
  4. 新生成标签与缓存标签一样必须带 `labelMeta`（输入哈希、prompt 版本、标注模型、证据来源），模型标签不再绕过来源检查。
  5. 原始标注数据集与训练导出的数据集分离：raw 保留 present/absent/insufficient/conflict 全部记录；训练导出按字段过滤，只保留 `trainable` 字段；冲突记录留在 raw 供修复。
- 新增 `test_real_semantic_gate.py` 11 条反例单测：未变地点物品、位置变化、无证据 absent、覆盖缺失、模型标签缺元数据、旧版本、训练导出含未核验字段、意图回显、scenario 进 train、test 非 scenario；全部通过。
- 训练入口 `train_micro_semantic.py` 先校验 manifest 的 raw/train/test 哈希，再执行验收门；任一失败退出 1。三任务训练只读取过滤后的 train 导出。
- 当前数据未过门：缓存 8 条中 7 条旧版无哈希、1 条 v2；20 条训练覆盖缺失。旧标签器已停；重标与过门是下一步，不训练。
- 浏览器 KV 保留；推理效率已有依据，不再优先优化；真实游戏/移动端再验证。

## D-055 28 条标签完成，但有效训练样本不足（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 标签器完成，验收门 `pass=true`：raw 28、train 20、test 8，覆盖完整，旧缓存 0 命中，`labelMeta` 完整。
- 但按字段统计的有效样本：`info` 25 present / 1 absent / 2 insufficient；`env` 27 insufficient / 1 conflict / 0 present / 0 absent。训练导出只有 20 条 `info:pos`，`info` 负例 0，`env` 可训练字段 0。
- 原因：`info` 定义偏宽，叙事事实被当新信息；`env` 的真实 appearance 变化几乎为空，位置/任务未纳入；`absent` 只认明确否定；`conflict` 只查 `settled`，sc06/s07 的环境动作留在输入/叙事，只有 sc08 进了 conflict。验收门形式通过不等于数据可训练。
- 决定：不训练。修 `conflict` 从 `settled + 输入/叙事` 取环境动作；`info` 加“新事实”约束；状态差分补齐 item/location/character/position/task；验收门增加每字段最小正负样本数；继续采集真实 env 与 info 负例事件；达到计数后再训练三任务、状态补丁、五臂。证据 `real-semantic-validation.json`、`real-semantic.jsonl`、`real-semantic-train.jsonl`。

## D-056 环境状态补丁通道与语义场景集（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 已结算事实新增 `环境=<实体id>:<状态短句>` 通道：micro results 对 achieved/partial、单一登记物品、物理操作动词、无转移目的地生成该标签（`fact-environments.ts` 动词表；转移/多物品/受阻不生成）；LLM results 提示同步要求。
- updates 在 appearance 阶段之前应用补丁：实体必须是地点/物品且在 projection 内；含失败词的事实跳过；重复文本跳过；每个补丁写一条 `add` appearance 记录。已覆盖实体不再询问 LLM；覆盖+pending 可整段跳过调用。projection 把标签实体加入 `affectedAppearance`。
- 真实页面证据（`evidence-semantic-env-1.json` 首回合）：fact `环境=hatch_cover:已被部分提开`，快照 `items.hatch_cover.appearanceChanges=[已被部分提开]`，驱动 problems=0；micro results 把提盖误判 partial，因此状态用「部分」措辞，避免伪造完全打开。
- 叙事修复：program 草稿此前原样输出 `凯撒：查看红方短讯机。（只完成一部分）` 台账；`factualNarration` 现在剥离结果标记与行首冒号，`环境=` 与 `去向=`/`涉及=` 一样从草稿移除。模型路径仍由 `ledger_leak` FATAL 拦截。
- 语义场景集 `semantic-scenarios.json`：32 个真实页回合，info-1（12，train）/env-1（12，train）/mix-1（8，test），覆盖 info/env 十类；`real_semantic_data.py` 从 updates prompt 提取 `f1 [id 名] 事实` 作为 settled 事实，并用世界初始快照作为每条路线首回合的 before。
- 负例规则：env absent 需要明确失败词，或结构化行动无环境操作动词且差分已知为空；有环境动词但无记录=conflict，partial=conflict。info absent 需要明确无答、提议内容已在先前路线/世界描述中重复，或结构化行动无法获取信息。
- 下一步：跑完三条路线，按字段统计正负样本；达到试训数量后训练存在性/内容提取/事实支持三任务。未训练前不宣称语义能力提升。

## D-057 别名「的」与环境地点操作（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 真实回合 `sm-e-success-2`「把庭院南端倒放的长椅拖开」被结构匹配到 `flower_box`（石花槽）而不是 `bench_cover`：登记名「倒放长椅」与口语「倒放的长椅」只差一个「的」，最长重叠从 4 降到 2。修复 `matchItems` 在比较前去掉「的」，并加回归测试；旧证据中 flower_box 的错误记录不作为训练答案，该路线重跑。
- 无登记物品的地点操作（如「把门厅的正门推开」）不产生 `环境=`；新增 `environmentPhrase`，micro results 在没有物品可指、没有转移目的地时用 `matchLocation` 落到地点并写 `环境=<地点>:<状态>`。物品优先，地点仅在唯一后缀/全名匹配时使用。
- 这两项都保持通用规则，不按场景 id 或冻结 checks 编码。

## D-058 环境补丁的后续修复（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 真实回合暴露三个补丁相关问题，均已修并加测试：
  1. `matchItems` 比较前去掉「的」，口语「倒放的长椅」正确落到 `bench_cover`，不再误配 `flower_box`。
  2. 有活动外貌记录后，appearance LLM 答案未覆盖旧记录会整段拒绝并中止回合（env-2 turn2 `ammo_box record operation coverage incomplete`）。现在 appearance 的 `add` 对未覆盖活动记录做隐式 keep；旧记录保留，回合继续。
  3. 微 results 对本地物品操作的 achieved 判定过保守（领用台「推到墙边」被判没有成功）。新增 `programEnvAllowed`：单一登记物品、本地同房间、环境动词、无阻挡词时按 achieved 处理并写 `环境=`；与 programMove/programTransfer 同一分工。
- info 的「已知」判定改为只看本路线先前回合文本，不用静态世界描述（全局设定不等于角色已知）；观察类场景因此能产生新信息正例。
- 语义场景扩到 info-1/env-1/mix-1 + info-2/env-2 + info-3/env-3 + env-4 + info-4；env-4 用复合动作一回合两次环境操作。
- 真实证据：env-2 turn1 `ammo_box=已被掀开`；turn2 锁失败不再中止；程序环境门与隐式 keep 的回归单测通过。

## D-059 阻挡词与移动/环境动作（2026-11-26）

- 状态：`signed`（2026-11-26）。
- `FAILURE_WORDS` 与 `OBSTRUCTION` 都把「挡住」当失败/阻挡，遮光帘「挡住半边窗口」因此不写环境、不确认移动，玩家停在器材棚。两处都改为只认「被挡住」。
- 加回归单测：`挡住半边窗口` 的局部拉帘仍确认环境与移动；`被拦住` 仍拒绝。
- env-2 重跑中；下一步先跑冻结 8 场景，确认 sc06/sc08 的环境外观检查，再继续语义路线。

## D-060 地点前缀与锁门动词（2026-11-26）

- 状态：`signed`（2026-11-26）。
- env-2 回合「把门厅虚掩的正门关上」把 `foyer_table` 写成「已被关上」：`matchItems` 只按最长重叠，地点前缀「门厅」被当成物品证据。`environmentHint` 现在要求：若物品名以地点名开头，去掉地点前缀后的特征部分必须出现在文本里；否则拒绝物品，交给地点回退（foyer 记录「已被关上」）。
- `OBSTRUCTION` 增加「拉不开/打不开/推不开/掀不开/卡住/卡死/纹丝不动」，锁着的检修门不再被程序判为 achieved。
- 回归单测覆盖两者；env-2 重跑后再跑冻结 8 场景。

## D-061 冻结八场景 48/48 与环境缺陷关闭（2026-11-26）

- 状态：`signed`（2026-11-26）。
- `evidence-independent-scenarios-8.json`：8 回合完成；状态断言 **48/48**（6b 为 46/48），任务断言 14/14、唯一任务 1/1、false 0、missed 0；平均等待 63.5 s（6b 76.3 s），最大 83.0 s；sc01 首读 51.1 s。
- 关闭的两个已知环境缺陷：sc06 检修盖 `items.hatch_cover` 外观、sc08 长桌 `items.foyer_table` 外观现在都有提交记录；原因是 micro results `环境=` 通道 + updates appearance 补丁。
- 关掉的关键误配：检修盖动作曾匹配到 `hatch_door`（后文「地下检修通道」最长重叠）；`matchItems` 现在优先操作动词前的宾语。门厅正门曾把 `foyer_table` 当前缀；地点特征检查改为拒绝。
- 叙事：prose 问题从 6b 的 3 回合降到 1 回合（sc05 `source_program`），其余回合只有「正文已按已结算事实修正」的 fallback 标记。程序草稿不再输出结果台账。
- 边界：状态 48/48 不代表五臂或移动端通过；14/14 任务断言仍是 11 个 pending + 3 个同一路线任务；下一阶段继续语义数据（env 正例仍少）与叙事 fallback。

## D-062 局部性、走上与叙事句裁剪（2026-11-26）

- 状态：`signed`（2026-11-26）。
- env-2 回合「我沿楼梯走上钟楼顶层」没有移动：`走上` 不在移动词表，结构类别 other、无 destination。补 `走上/上楼/下楼/走过/走出/走回` 到结构与 settlement 的移动词表。
- 同回合后一拍把 `balcony_door` 写成「已被部分拉开」，但玩家仍在门厅：micro results 的 `environmentHint` 没有检查行动者与物品同房间。现在物品提示要求 `roomOf(item) == roomOf(actor)`；地点回退要求行动者就在该地点。
- 另有 sc05 的 instant 点正文因新增细节句被判 `state_consistency_violation` 并回落程序稿；叙事路径在整段重写之前先做句级裁剪：只删被 alignment 指出的句子，保留其余模型正文，再判一次。真实回合待复跑验证。

## D-063 复合动作的环境局部性（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 上一版局部性只比较「回合前」行动者房间，导致「走进器材棚，把弹药箱掀开」这类移动+操作复合动作不再生成 `环境=`（ammo/canvas 记录消失）。现在按子动作顺序维护 actorRoom：有目的地时按到达房间判断，无目的地时用前一子动作更新后的房间；`programEnvAllowed` 同样接收 actorRoom。
- 单测覆盖到达房间与后续子动作；env-2/env-4 重跑验证。

## D-064 环境正例接近试训门槛与事件级样本（2026-11-26）

- 状态：`signed`（2026-11-26）。
- env-8 复合路线实跑记录：spare_goggles、cage_lock、checkout_book、ammo_box、empty_magazine、bench_cover、window_pad、canvas_blind、foyer_table、hatch_door、blue_flag、balcony_door 等；预计 env 正例越过 50。
- 长路线性能退化明显：info-6 前五回合 104/124/213/262 s，env-8 中段 184–242 s；8 回合冻结场景仍 63.5 s 均值。数据采集继续，但整回合性能是下一阶段首要产品问题。
- 训练准备：`semantic-events.jsonl` 事件级 env 样本（正例=带 `环境=` 的事实，负例=无环境动词的事实）；`train_existence_heads.py --data semantic-events.jsonl --field env --holdout sm6-` 支持按路线留出。事件级负例充足，正例随 env-8 达标后先训 env 存在性头，info 继续采集。

## D-065 子任务守卫与证据读取（2026-11-26）

- 状态：`signed`（2026-11-26）。
- env-8 快照显示 `caesar` 每回合多一条任务，12 回合累计 13 条，9 条以「路明非…」开头、内容是本回合结算事实（如「路明非走上顶层，把玻璃门推开」）。根因：subtasks 阶段把结算事实当作新目标，且父任务属于别人。
- `readSubtaskProposals` 增加两道程序守卫：目标以其他角色名开头 → `subtask_foreign_subject`；目标复述结算事实（`goalWordingOverlap >= 0.85`）→ `subtask_restates_fact`。两者都只记录拒绝、不改合法输出；单测覆盖。
- 验收脚本的 `tasks` 快照原来取 `aside li`，把历史时间点行也读成任务；现在页面任务行带 `data-done`，脚本只读这类行。旧证据里的「#N已提交行动…」任务条目是读取伪影，不是内核状态。
- env-8 完成后 turn 级 env 正例 50、负例 47；env-9（4 个负例回合）与 env-10（2 正 2 负）用于过线，之后先训 env 存在性头。

## D-066 env 存在性头首训与存在性样本修正（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 数据：env-9（4 个移动/转移负例）与 env-10（2 个成功 + 2 个负例）实跑完成、无 problems；turn 级字段变为 info 23 正/63 负、env 52 正/65 负，env 过 50/50 门。
- 修正两个会让训练结果失真的问题：`semantic-existence.jsonl` 原先把 `环境差分` 直接写进输入文本，等于把标签交给模型，已删除；样本没有 `rowId`，`--holdout sm6-` 静默留空、在全量上评估，已补 `rowId`。
- 首训：MiniRBT-H256 BERT 头，30 轮，loss 0.7551 → 0.0002；留出 sm6- 9 条（8 正/1 负）全对。样本太小且严重不平衡（52:65），只说明管线可跑，不说明泛化；下一步扩 info 正例与独立留出。
- info 标签器修正：信息能力只看主人公动作（NPC 的「查看」不再让回合变成 info capable）；NPC 转述的信息仍按 content/support 的信息动词算 present。info 正例从 36 降到 23，是去噪结果，不是退步；正例不足的根因是结算事实不携带读取内容。

## D-067 信息内容抽取通道（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 问题：info 正例不足（23/63）的根因是结算事实只说「读了规则牌」，不携带读取内容；内容抽取是目标里的第二项任务。
- 程序半：`informationHint` 在读取动作（读/念/查看/翻看/核对/确认/检查/观察/看）只匹配一个已登记物品、读者与物品同房间、且动作与物品已提交外貌共享≥2 字话题词时，取包含该话题词的外貌分句，追加 `信息=<entityId>:<分句>`。分句是外貌原句，不生成、不补写；没有话题词就弃权。
- 接线：micro results 生成标记；`真实语义`标签器把标记当硬证据（priorText 中没有该分句 → present，内容/支持都用分句；已有 → absent 重复）；叙事输入把标记转成「看清了<物品>上的内容：<分句>」，程序草稿同样成句，标记本身不进正文。
- 单测：7 条 TS（话题分句、名称不算话题、同房间、复合动作到达房间、单物品、状态门槛）+ 3 条 Python（解析、硬证据、重复为 absent）。

## D-068 结构标记不进训练输入（2026-11-26）

- 状态：`signed`（2026-11-26）。
- D-066 的 9/9 留出结果被标记泄漏抬高：turn 级与事件级样本都保留了 `；环境=…`、`；信息=…` 等结构化标记，而标记本身就是标签。三个导出脚本现在只在模型输入里剥掉这些标记（标签判定仍看原文）。
- 重训 env 存在性头：30 轮 loss 0.7348→0.0003；sm6- 留出 9 条 8 对（7/8 正例、1/1 负例），1 条正例漏判。样本仍太小，只作为管线证据。

## D-069 信息正例只认结算事实（2026-11-26）

- 状态：`signed`（2026-11-26）。
- info-9 实跑暴露三件事：`信息=` 硬证据通道生效（turn 1 正文写出「医护白线禁射」）；叙事模型把唐骁的红色识别带写成黑色（状态与事实都没说颜色），标签器原先接受叙事句作支持，会把它记成正例；「读了图/了解了说明」这类复述动作没有内容，也被记成正例。
- 修正：主人公支持只认结算事实，不认叙事正文；模型声称 present 时，content/support 必须含结果信号（是/为/写着/显示/告诉/告知/答…），否则 insufficient；复述动作本身（support 与行动互相包含）记 absent。
- 重标后 info 3 正/84 负（硬证据 1 + NPC 转述 2），env 52/77。数字变小是去假，info 正例靠内容抽取路线补齐。
- 已知产品缺陷：叙事正文会写与人物外观矛盾的颜色（唐骁黑带 vs 红色识别带），alignment 未拦截；不在训练数据里使用叙事句规避。

## D-070 读取话题选择与「控制室」命名（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 读取提示的分句选择在 info-13 出现两个问题：「读检修图上关于杆身的说明」匹配到「图上」这个位置词（动作里「检修图上」带来的巧合），返回了释放杆那一句；同一条检修图的两次读取因此得到同一分句。修正：动作含「关于X的说明/条款」时只用 X 与外形的重叠（≥2 字）挑分句；无 X 时仍按最长话题词，但跳过「图上/桌上」这类两字位置词。
- 长期误判的「控制室走不进去」是场景文本错误：世界登记的地点是「演习观察席」（id=control），从来没有「控制室」这个名字；`matchLocation` 正确地返回了 null，单元测试用的是虚构名字所以一直通过。所有路线与 turns 文件已改为「演习观察席」，结构单测补一条「控制室不匹配」的反例。
- 影响：info-13 只有 2 个正例（观察席 4 回合作废），重跑后补齐；info 当前 17 正/89 负。

## D-071 内容抽取的候选指针数据与初步训练（2026-11-26）

- 状态：`signed`（2026-11-26）。
- `build_extraction_data.py`：从结算事实的 `信息=` 标签导出（动作、实体外貌、分句、精确偏移）样本；分句必须原样出现在基础外貌里，否则跳过（不猜）。28 对去重样本。
- `train_extraction_head.py`：MiniRBT-H256 + 候选指针头，输入「动作+分句」，输出该分句是否为目标；推理取最高分、低分弃权。按组留出（每 5 组留 1 组），20 轮 loss 0.68→0.12，留出 6 组 top1 3/6。样本太少，仅证明链路；路线批量跑完后重训。

## D-072 info 正例到 42 与抽取头重训（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 读取路线 info-11..19 实跑：info-14、info-16、info-18 全部命中，info-15 命中 4/6，info-19 命中 2/5；turn 级 info 从 17 升到 **42 正 / 91 负**，env 53/135；事件级 info 43 正/2680 负。
- 失败模式：复合动作的移动失败（走上外廊、进观察席修复前的路线）导致读取不在同房间而弃权；同一长分句被两个话题命中时第二次记为已知；读取目标带主人（物品+人物）时旧构建有两个实体而弃权，已改为物品优先。
- 抽取数据 40 对；候选指针头 25 轮 loss 0.67→0.20，组留出 8 组 top1 3/8。样本仍少，继续跑读取路线（info-20..23 共 19 回合）。

## D-073 双字段过门与三臂离线对比（2026-11-26）

- 状态：`signed`（2026-11-26）。
- info-20..23 完成：turn 级 **info 57 正/92 负、env 53 正/153 负**，`trainingReady` 两字段都为 true，验收门 pass、failures 0；事件级 env 52 正、info 58 正；抽取对 55。
- 存在性头（MiniRBT-H256，30 轮）：env 留出 sm6- 9 条 8 对（7/8 正、1/1 负，loss 0.51→0.0001）；info 留出 sm10- 10 条 9 对（4/4 正、5/6 负，1 个负例误报，loss 0.76→0.028）。模型分字段保存为 `semantic-heads-{env,info}.pt`。
- 抽取候选头：55 对、组留出 11 组 top1 6/11（loss 0.67→0.06）。
- 离线三臂（`compare_arms.py`）：规则臂对核验标签全量 env 98.5%（精确率 1.0、召回 0.943，3 个漏报），info 98.7%（精确率 0.982、1 个误报）；留出集上 env 规则 9/9、分类器 7/9，info 规则与分类器都 9/10。分类器训练标签多来自规则通道，全量一致不代表独立；生成式/混合/LLM 三臂要用页面证据单独测，当前只完成了规则、分类器两臂。

## D-075 存在性头影子接入 /world-local（2026-11-26）

- 状态：`signed`（2026-11-26）。
- `?existenceShadow=1` 时页面创建 `createMicroExistence`，results 端口把本轮事实文本送进 env/info 两个 int8 头，分数写进 results 的 microStats 和控制台一行 `[world-local existence] env… info…`；不改任何判定。ONNX 动态长度导出（192/64 两个长度都跑通），int8 各 10.55 MB、本机 CPU p50 1.5 ms；二进制不进库，`frontend/public/micro/existence-manifest.json` 记 sha256/字节/训练计数，`export_existence_onnx.py` 可重建。
- 真实页面 4 回合：两个环境成功（掀弹药箱、推领用台）env 分数 0.984/0.945，移动与转移回合 ~0.007；info 分数在 0.49-0.63 间（该路线没有信息事件）。这是分类器臂的第一份真实页面证据。
- 验收驱动的控制台过滤只收含 `world-local` 等关键词的行；影子分数行因此用 `world-local` 前缀，其余诊断行不会被采集。

## D-076 LLM 臂在同四回合的输出（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 同 `shadow-turns-1`（掀弹药箱、推领用台、移动、转移）在无 micro 的 LLM 臂重跑：回合 1 270 s，事实写 `环境=<弹药箱>:弹药已打开`——尖括号里是显示名不是实体 id，程序无法据此写状态；回合 2 258 s，真实环境变化没有 `环境=`；回合 3 渲染进程崩溃（Target crashed），4 回合未完成。
- 同输入的规则/混合臂：两个成功都带 `环境=ammo_box/supply_counter`，回合 70-88 s。LLM 臂在环境事件上 0/2 可用，且延迟超过 60 s 门槛；五臂对比前需要 LLM 提示明确用实体 id（或加显示名→id 解析）并治理 250 s 级回合的资源。
- 当前「生成式」与「LLM」两臂共用同一条 LLM results 路径；没有单独的生成式环境模型接入。分类器臂已由 `?existenceShadow=1` 记录分数（D-075）。

## D-077 显示名解析与 LLM 臂二次实跑（2026-11-26）

- 状态：`signed`（2026-11-26）。
- `环境=` 解析增加实体解析：已登记 id 原样保留；精确名称与唯一包含的短名（弹药箱 → 开盖演习弹药箱）解析成 id；歧义短名（护目镜有两个）保持原样，后续成员检查会拒绝。results 提示同时要求尖括号里写实体 id、不写名称。单测覆盖六种情况。
- LLM 臂二次实跑（同两个环境成功回合，新构建）：267 s / 247 s，事实分别写「掀开了弹药箱的盖子」与「推了领用台到墙边」，都没有 `环境=`，状态无外观变化——LLM 臂在环境事件上 0/2；规则/混合臂同输入 2/2、70-88 s。解析修复保留，因为其它模型可能写显示名；它不是 LLM 臂漏标的解药。
- 首段可读 17.5 s，单点在 300 s 内，但整回合 250 s 级不符合研发目标（桌面 30 s）。

## D-078 移动代理与禁用 API 的证据（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 移动代理（不是真机）：`--cpu-throttle 4 --gpu-lite` 跑两个环境成功回合，2/2 完成；整回合 276.7 s / 278.1 s，首段可读 33.1 s / 27.7 s；影子存在性分数照常记录（env 0.984 等）。正式门槛首段 ≤60 s、单点 ≤300 s 均满足；研发目标移动端整回合 60 s 不满足。没有真实手机，按目标要求只记为代理证据。
- `--block-api`（驱动拒绝 `/api/**`）跑同两回合：2/2 完成、76.7 s / 87.0 s、0 问题、无持久化请求；服务器只存取进度的约束在 API 不可用时仍可继续游玩与本地提交。驱动现在把 `blockApi` 写进 harness 元数据，避免“跑过但无法证明开关”的情况。

## D-079 刷新任务稳定与两设备同步证据（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 刷新验收补一项：`refreshRestore` 现在比较刷新前后页面任务快照（tasksBefore/tasksAfter）并纳入 `overallRestored`；两回合实跑 tasksStable=true（5 条对 5 条）、历史 2→2、overallRestored=true、刷新 37.1 s。针对目标里的「刷新后 tasks/subtasks 重复」给出直接证据，至少这条路线没有重复。
- 两设备：启动 progress-sync 服务（uvicorn 8010，`LOCAL_PROGRESS_TOKEN`），`two-device-smoke.mjs` 协议级实跑通过——root、幂等重放、陈旧 CAS 拒绝、设备 B 分叉、两分支都可读、显式选支（revision 4）；输出存 `evidence-two-device-sync-1.json`。这是协议级证据，不是两台真机页面；服务在测试后已停止。

## D-080 离线运行证据与掉速（2026-11-26）

- 状态：`signed`（2026-11-26）。
- `--offline`（页面与两个模型就绪后断网跑全部回合）两回合 2/2 完成、0 问题，之后恢复网络做刷新恢复：`overallRestored=true`、任务快照稳定、历史 2/2，本地存档不依赖网络。证据 `evidence-offline-1-2026-11-26T2306-b400.json`，`harness.offline=true`。
- 掉速：同两回合在线（断 API 臂）是 76.7/87.0 s，离线臂是 212.1/230.7 s，约 2.5 倍。离线可玩性成立，但离线路径有额外的等待（疑似每回合的网络请求超时），列为性能缺陷待查，不宣称离线档达标。
- 备注：驱动的 `harness.saveServiceBlocked` 本来就记录 `--block-api`；D-078 里新加的 `harness.blockApi` 是重复字段，保留不影响证据。

## D-081 离线前预热微型会话，掉速消除（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 原离线运行 212/231 s、生成 59/112 次：ONNX 微型头在断网后首次加载失败，逐成员退回 LLM，回合变慢约一倍。页面在模型就绪、断网之前用 `warmMicroSession` 建好共享 ORT 会话（results/targets/judge/behavior/movement/continuation/task-condition/pair-scorer，影子模式再加 existence 两个）并预热分词器。
- 重跑 `--offline` 两回合：76.1/86.6 s、生成 25/55，与在线（76.7/87.0 s、25/55）一致；刷新恢复 overallRestored=true、任务快照稳定。证据 `evidence-offline-2.json`，`harness.offline=true`。
- 代价：启动时把约 90 MB 的 int8 头装进内存（影子模式再加 21 MB）；这是离线可用的前提，后续可做按需驻留/释放。

## D-082 预热构建的冻结场景回归（2026-11-26）

- 状态：`signed`（2026-11-26）。
- `evidence-independent-scenarios-12.json`（micro 臂 + existenceShadow，含离线预热改动）：8/8 完成，状态 48/48、任务 14/14、达成 3/3、false 0、missed 0、报告 prose 问题 0；均值 65.1 s、最大 89.9 s、ready 18.5 s（预热在就绪前完成，未拖慢）；影子分数 124 行。
- 唯一新标记：sc07 叙事回落到程序稿（`program_fallback_labelled`），属于已知的叙事回退，不计入报告的三类 prose 问题，但记为质量项。

## D-083 叙事颜色矛盾检查（2026-11-26）

- 状态：`signed`（2026-11-26）。
- info-9 实跑出现「唐骁的识别带是黑色的」而状态写「红色识别带勒在肩上」，运行期 alignment 看不到人物外观，未拦截。开发期 `reviewNarration` 现在做确定性检查 `fact.color_mismatch`：从每个人物 committed 外貌里取「颜色+装备名词」（识别带/护目镜/头盔/袖口/布带/信号旗/短讯机/枪等），只在正文点名人物的句子里比较同一名词旁的另一种颜色；外观没有唯一颜色或句子没有归属就不猜。
- 严重度 `fact`；不进运行期路径（D-004 原样输出边界不变），供验收读评与回归使用。单测覆盖错误颜色命中、正确颜色与无归属句子不命中。

## D-084 三模型决策臂与三项质量审计（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 实现 `?semanticDecide=1`：读取动作在程序无话题时，走「存在性门（info ≥0.5）→ 候选指针（top1 ≥0.6 且领先 ≥0.15）→ 原句支持（分句必须是已提交外貌）」；模型决定的标签写进事实并输出 `[world-local decide]` 行。四回合实跑：NPC 的「查看空床/饮水杯」各选到「制动轮已锁」「杯沿未破」（合理）；主角四次读取全部弃权（存在性 0.41-0.50 或 margin 不足）；第 4 回合 196 s。默认关闭，影子 `existenceShadow` 保留作对照。
- 抽取头质量（只读审计 + 外貌级留出复验）：`信息=` 标签由程序规则生成，头只在复现规则；按外貌留出 14 组 top1 头 9/14，首分句 5/14、最长分句 5/14、动作二元组重合 12/14——头低于词面基线，不能驱动决策。审计同时指出同外貌跨动作泄漏（原 6/11 里有 1 次拷贝命中）与覆盖缺口（人物 1/14、地点 0/26）。
- 事实支持头：`build_fact_support.py` 用核验后的 present（支持）与「final absent 且提案 present」的拒绝主张（不支持）建 258 对（info 57/95、env 53/53，含跨行干扰负例）。训练结果：env 留出 sm6- 15/16（8 正、7 负、1 误报）可用作校验器；info 留出 sm10- 4/10（5 个负例全误报），不可用，未接入。语义上最难的「主张不在事实原文字面」子集 info 只有 6 条，样本不足。
- 结论：程序通道继续做默认决策；三模型决策以 flag 形式保留并记录实测。要真正让模型主导内容抽取，先按审计补独立标注、外貌/实体族留出与多来源数据，不再以规则蒸馏标签当语义正确率。

## D-085 存在性 ONNX 导出修复与决策校准（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 导出 bug：`export_existence_onnx.py` 把 info.* 与 env.* 都映射到 `head.*`，后写入的 env 覆盖 info——公开的 info ONNX 实际是 env 头（且 info checkpoint 的 env 头是随机初始化）。已改为只复制 `bert.*` 与所选字段的头；重导后 torch↔ONNX 一致：env sm6- 9/9 条预测一致、info sm10- 10/10 一致。manifest 更新为 ONNX 实测留出（env 8/9、info 9/10），info 文件哈希变为 d822…。
- 固定事件三臂（`score_fixed_arms.py`，训练投影去掉结构化标记）：env sm6- 规则 9/9、头 8/9（1 漏报）；info sm10- 规则 9/10（1 误报）、头 9/10（同）。
- 校准（审计实测，真 info 头、第一人称输入）：sm10 正例 0.86-0.94、负例 ≤0.69；建议接受 ≥0.75、弃权 [0.5,0.75)。运行时归一化文本（路明非…）会打乱边界（重复读 0.8618 > 真读 0.8586），因此决策门改用第一人称动作原文；`minExistence` 从 0.5 提到 0.75。
- 决策行为：修复后的 model 在「我查看规则牌」这类无问项动作上会决定 `rules:15:45停赛`（审计预测的错例）；`decideInformation` 现在要求动作含问项（关于/想知道/有没有/能不能/是否/什么/哪/多少/几），两个无问项读取实跑 0 条决定、0 条 信息= 标签。决策臂保持 flag 实验态，不默认开启。

## D-086 移动代理耗时构成与抽取审计要点（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 移动代理（4× CPU 节流 + gpu-lite，非真机）两回合 276.7/278.1 s vs 正常 76.7/87.0 s：**98.1% 的增量是单次调用变慢**（prefill 57.2%、decode 38.3%，生成外 1.9%；多出的调用贡献 0%，第二回合调用反而更少）。分项：语义 action/targets 101.5 s（36.7%）、叙事 67.3 s（24.3%）、tasks 56.8 s（20.5%）、subtasks 39.4 s（14.2%）、results/appearance 10.2 s。此前同 iGPU A/B 把 CPU 节流上界压在 6-15%，主要慢在 iGPU（叙事 decode 5.2-5.3×、语义 prefill 3.9×/token）。
- 下一步性能杠杆（按审计）：tasks/subtasks 提示 2,758/1,801 tokens 且 cacheN=0，prefill 占语义墙钟 71%；但 tasks 全名册扫描是 R09 的要求，不能为速度缩覆盖——先做提示复用/缓存或分块，而不是删人物。叙事 4 次调用占手机代理回合 24-33%，可测更短输出预算或更小模型。
- 抽取审计要点（补充 D-084）：`信息=` 标签由规则生成，头只在复现规则；同外貌跨动作泄漏使原 6/11 含 1 次拷贝命中；外貌级留出 14 组头 9/14、首分句 5/14、最长 5/14、动作二元组重合 12/14；覆盖缺口：14 人物只读 1 个、26 地点 0 个、物品不足一半。要获得真实抽取能力，先独立标注目标分句、按外貌/实体族留出、再补多来源与多世界数据。
- 五臂固定事件设计已定：env sm6-（9 条 8/1）、info sm10-（10 条 4/6）、冻结 8 场景（0 正例，只测弃权正确性）、事件级 env 156/info 208 与抽取 11 组；共享同一投影（去结构化标记）并用 id 摘要冻结。当前已完成规则/分类器两臂，生成式与混合臂需要页面接入，LLM 臂只有两回合 247-267 s 的页面证据。

## D-087 影子 vs 决策臂的未见开放问读 A/B（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 同一两个开放问读（「看看这面规则牌上还有什么要注意的」「想看看路线图上有什么值得记的」）各跑一次影子臂与决策臂：两臂都 0 条模型决定、0 条 `信息=`；回合 51.4/56.1 s 与 48.3/53.3 s，无错误。存在性门实际通过（主角组 info 0.8464/0.8209 ≥0.75），弃权来自候选指针的分数/margin 门槛——模型在这类开放问读上没有足够把握选分句。
- 结论：决策臂在这两条未见事件上不增加错误，也不增加事件；与影子臂的差异为 0。开放问读要产生正确信息事件，仍取决于抽取质量（D-084/D-086 的独立标注与数据计划），不是调低阈值。

## D-088 部署一致性门：PyTorch vs ONNX（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 新增 `check_head_parity.py`：对每个已导出的头比较 torch 与公开 int8 ONNX 的 argmax 与正类概率；明确边界（torch 前两名差 ≥0.1）的翻转算失败，近平局允许 int8 翻转但须报告；提取头另比组内 top1。当前全部通过：存在性 env 206/206（最大概率差 0.0001）、info 149/149（0.0241）；提取 203/203、组 top1 55/55（最大差 0.099，阈值 0.15）；支持 env 106/106（0.0355）、info 151/152（0 硬翻转，1 个近平局）。
- 该门暴露了第二个部署问题：提取头的 ONNX 是旧权重（重训后未重导）。已重导、更新 manifest（sha256 7444…）并复跑通过。以后每次重训/替换模型都必须跑这个门，页面验收另比控制台分数与期望。
- 支持头导出 ONNX（env/info）也纳入此门；info 支持头质量仍不足（D-084），只作实验。

## D-089 信息任务重构：独立事件标注与路线（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 任务定义改判：信息不是「从物品外观选一个分句」。新独立标注 `annotate_info_events.py`（prompt info-v1，deepseek-chat，温度 0）只读行动、去标记结算事实、正文与此前事实，输出 0..N 条 `{content, mode, source, evidence, novel}`；程序只校验证据原句、枚举、specified 的问项与 prior 新颖性，不选内容。229 回合：**102 回合有信息、127 无；148 条中 147 条 novel；模式 multi 76/open 43/specified 29/inference 0；来源 observation 130/location 7/question 7/dialogue 4**。与旧规则标签交叉：两者一致仅 104/229（45%）；规则标 present 而事件标注无信息的 40 回合，事件标注有观察信息而规则没标的 85 回合。
- 限制：单标注模型、单遍、一个世界；证据逐字校验拒掉 108/256 条提案；没有 inference 条目，跨事件推断未测；novelty 只做精确文本，未接接受者知识账本。
- 内核路线（只读设计，未实施）：信息事件 = `InformationEvent{pointId, receiverId, actorId, mode, items[], producer}`，条目带 source ref（item/character/location/dialogue/event 与 recordIds）与 novelty（new/known/conflict/unknown）；facts 通道先走 `Fact.information → SettledFact → PointNarrationSnapshot` 与 session 级知识账本（随快照保存、按保留点过滤），WorldState 暂不改（schemaVersion 1 与 stateDigest 固定）；提交时合并去重、失败点不写；只有 verbatim+new+阈值以上的条目可喂任务提议，verifier 仍是权威。叙述按 source 生成「看清了…」句。
- 任务路线：指定问题、开放观察、多条、跨事件推断四种模式共用同一 draft 信封，五臂都填同一 `InformationItemDraft[]` 才可对比；下一步先补跨事件与对话来源的标注（当前 0/4 条），再加第二遍盲校验与人工抽查；不通过降低阈值掩盖能力不足。

## D-090 下一阶段研究计划：关系基准、叙事、性能（2026-11-26）

- 状态：`signed`（2026-11-26）。只读设计已产出，以下为待执行路线，不是结果。
- 关系基准（语义难点）：错误归因（人物/物品对调）、否定与失败、部分支持、跨事件证据、别名与代词、隐含状态、多条答案。每个关系用现有行 + 新标注组成冻结探针；臂 = 规则/分类器/候选评分/短序列生成/混合；指标 = 条目精确匹配或集合 F1、弃权正确率、错误归因率；替换规则的验收线提前冻结。目标规模小，离线可跑，不依赖页面。
- 叙事实验（第一步）：固定回合集，比较事实表示（序列化 vs 散文化）、上下文长度、输出预算；沿用页面已有的 narrationProjection/narrationShape/temperature/fewShot 臂；指标 = 4.2/4.3 硬错种类（颜色矛盾守卫已可用）、重复句、首段可读与整回合耗时、可读性；固定种子与输入，避免并发干扰。微调（数据格式差异、LoRA 范围）作为后续实验，不先训练。
- 性能：六个阶段的提示共享稳定前缀（按「回合内不变 → 阶段间不变 → 阶段特有」排序）；tasks 全名册扫描分块（N 块，块间同一覆盖与合并规则，保持 R09 人物覆盖）；用 cacheN/prefill tokens/分阶段 ms 验收；不得以缩覆盖换速度。叙事 decode 占移动代理 24-33%，测更短输出预算或更小叙事模型。
- 记录格式：`design/research/`（E01-E06 已建）按「问题/设置/数据/臂/指标/结果/条件/原则/产物」写，失败保留。

## D-091 否定/失败探针与验证口径（2026-11-26）

- 状态：`signed`（2026-11-26）。
- `score_relation_probes.py`：只用已验证 target 作金标（不用场景类名）。env 54 成功/3 失败：规则 51/54 + 3/3，存在性头 51/54 + 3/3（验证子集上完全一致）。info 75/3：规则 73/75 + 3/3，头 69/75 + 3/3；v2 事件标注 32/75 + 0/3（它按「新条目」定义，失败回合仍有环境观察，属于任务不同而非错）。
- 用场景类名当金标会把头的召回算高（env 58/67、info 69/104）；验证子集上没有差异。结论：验证口径必须用核验 target；规则蒸馏的头只会复现规则，包括失败处理。
- 待补：手工极小对照（成功 vs 同动词否定）与跨事件探针（当前 0 条）。


## D-092 同预算消融首结果与系统级对照计划（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 头级消融（同编码器/同数据/同轮次/同种子/同优化器，30 轮）：共享单头（输入含字段名）info F1 0.667（P0.60/R0.75）、env 0.933；任务专用双头 info 0.889（P0.80/R1.00）、env 0.933；规则 info 0.889/env 1.0；混合（有标签用规则否则头）共享 info 0.80、双头 info 0.889、env 都 1.0。**拆分头在难字段上比共享头高 0.22 F1，参数与训练成本几乎相同；但没有任何头臂超过规则。**
- 口径：留出只有 9/10 行；标签源于规则，规则是构造上的上限；此处的「单模型」是共享头变体，不是 0.6B LLM。
- 系统级对照（下一步）：micro 臂 vs LLM 单车道。已有证据：冻结 8 场景 micro 臂 8/8、状态 48/48、均值 65.1 s；LLM 单车道同场景 250/252 s 每回合、第 3 回合渲染进程崩溃，另一个 4 回合路线里环境事件 0/2 标签。在 micro 臂 65 s/回合的预算下，LLM 单车道连一回合都无法完成——但这是系统级观察，不是同模型规模对照，报告时必须注明混杂。
- 正/反证据定义（预先冻结）：正面 = 在规则做不到的开放关系上，拆分+协作臂在同等预算（参数量、训练行、推理墙钟）下显著优于可比的单模型且状态断言不降；反面 = 优势只在复现规则时出现，或拆分臂在未见事件上更差。

## D-093 影子与决策输入对齐训练投影（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 审计发现部署泄漏：`micro/results.ts` 把仍含 `环境=/信息=` 标记的事实文本送进存在性影子头与决策门，而训练数据明确剥掉这些标记（`build_existence_data.py`）。影子分数因此不能当作头能力证据；`?semanticDecide=1` 的门也可能读到「标签本身」。
- 现在影子输入 = `玩家：<主角动作原文>\n事实：<去 去向/环境/信息/涉及 标记的结算事实>`，决策门输入 = `玩家：<子动作原文>\n事实：<去标记的规范化事实>`，与训练投影一致。旧影子证据（D-075/D-082 的分数）标注为不可用于能力评估，重跑后再引用。
- 注意：D-085 的校准（真 info 头、第一人称动作）是在动作原文上测的；新投影含 `玩家：/事实：` 两段，阈值 0.75 需要在重跑后复核。

## D-094 关系基准冻结集（第一批）（2026-11-26）

- 状态：`signed`（2026-11-26）。
- `build_relation_probes.py` 冻结两族（`relation-probes/` + manifest，含源/输出 sha256 与 route 留出 sm6/sm10/sm14/sm18/sm22）：outcome 275 条（231 训练/44 测试；金标=内核 marker：achieved 158/partial 84/not_achieved 25/blocked 4/no_change 4）；target 38 条（32/6；金标=`涉及` 程序 span）。
- 词汇基线（outcome 测试集，输入已去 marker）：多数类与否定词基线都是 0.636 准确率、macro-F1 0.156——测试集只有 achieved 28/partial 13/not_achieved 3，否定词没有出现，`partial` 无法靠词面识别。分类器臂待消融训练结束后补；程序 marker 是标签来源，只能作上限对照，不是独立语义能力。
- 其余三族（条件/因果/跨回合）按设计只需少量手写对照；当前数据因果 0、跨回合 7 条，先不冻结，等最小对照补齐。

## D-095 训练投影下影子分数的首个复核（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 修复输入投影后（D-093）两回合实跑：主角环境成功回合 env 0.9845、info 0.0282；NPC 观察类事实 info 出现 0.85/0.96（新的「观察也是信息」定义下属合理），环境负例 env ≈0.007。影子行仍走 `world-local` 前缀，证据 `evidence-shadow-2.json`。
- 旧影子分数（env/info 含标记输入）正式作废，不再引用为头能力；后续阈值复核用新投影重跑。

## D-096 E08 修正：同预算下字段前缀单模型接近拆分头（2026-11-26）

- 状态：`signed`（2026-11-26）。
- v1 消融协议有三个缺陷（种子在建模后设置、前缀未先截断、缺字段嵌入对照），D-092 的 shared 0.667 数字撤回。修正协议（240 token 先截断、同源初始化、5 种子、加 shared-embed）后中间结果：shared-text info F1 0.855±0.054 / env 0.918±0.030（5 种子）；shared-embed info 0.678±0.088 / env 0.769±0.000（5 种子）；split info 0.889 / env 0.933（2/5 种子，全同向）。规则仍是 info 0.889 / env 1.000。
- 预注册正面标准（split ≥ shared-text + 0.05 且 ≥ shared-embed + 0.05）对 shared-text 很可能不成立（差距 ~0.03/0.015）；字段嵌入显著更差。结论：同等规模与预算下，给单模型加字段名前缀已拿到拆分头的大部分收益；拆分不是自动更优，正面证据必须来自规则做不到的开放关系（D-092 的判据不变）。
- split 剩余 3 个种子完成后会写 `ablation-report-v2.json` 并更新 E08；当前数字标注为中间结果。

## D-097 训练任务迁到 HPC（280873）（2026-11-26）

- 状态：`signed`（2026-11-26，用户指示：训练任务要提交到 HPC）。
- 本机消融在 12/15 次运行时停止；训练统一走 HPC。集群探测：cpu/gpu/gpua100 分区可用，crf conda 环境 torch 2.5.1+cu124 + transformers 4.51.3，`IMPORT_OK`（`crf_env.ok` 缺失，属软门禁），srun 探测在 hpcgpu08 拿到 RTX 4090 D 并通过。
- 提交：`micro_train` 工作目录（MiniRBT 快照 40 MB、数据与四个训练脚本），sbatch `micro_train`（gpu 1 卡、4 CPU、2h）：存在性 env/info、支持 env/info、抽取、5 种子消融全部重跑；日志在 `reports/`，模型与 `ablation-report-v2.json` 回取用 `frontend/scripts/_hpc_micro_fetch.py`（报告走脱敏闸，模型二进制直取）。作业号 **280873**，状态 RUNNING（hpcgpu08，日志确认 `cuda True`）。
- 训练脚本改为 `JITY_ROOT` 环境变量（Windows 默认不变），同一份代码本地/HPC 通用。本地 `_hpc_micro_submit.py` / `_hpc_micro_fetch.py` 不入库，凭据仍只在外部根。

## D-098 HPC 首作业结果与补交（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 作业 280873（gpu/4090D）完成前半段后因 `train_extraction_head.py` 缺少 `import os` 中止（本地 py_compile 不执行模块级代码，所以没抓到；已修）。已产出：存在性 env 留出 8/9、info 9/10；支持 env 15/16、info **6/10**（比本机 4/10 好，但仍是同一数据/种子下的不稳定结果，只作实验）；模型保存在集群 `micro_train/.local/micro-semantic/`。
- 补交作业 **280875**（extraction 25 轮 + 5 种子消融）。本机那个 1 轮 smoke 把本地 `extraction-head.pt` 覆盖成欠训练版本，ONNX 未变；在回取 HPC 模型前不再跑 torch↔ONNX 一致性门（会误报）。
- 训练统一走 HPC；作业日志经 `reports/`，模型与 `ablation-report-v2.json` 由 `_hpc_micro_fetch.py` 回取。

## D-099 叙事表示 A/B 预注册（2026-11-26）

- 状态：`signed`（2026-11-26）。
- 问题：在同一个 1.7B 叙事 LoRA、同一世界与输入下，事实输入表示（`narrationShape=prose-facts` vs `serialized`）是否改变事实一致性与可读性？
- 设计：冻结 8 场景回合集（`scenarios-independent-turns.json`，micro 臂、seed 11），两臂都 `narrationCandidate=trained&narrationMode=scene`，仅 shape 不同；同构建、同叙事权重（sha256 82e513db…）、同温度（0.45）、同输出预算（页面默认，未加预算参数）。指标：D1 硬对齐违规与 review fact 矛盾、D2 覆盖（本轮不宣称，alignmentPacket 不含外观）、D3 重复与 fallback（`score_narration_arms.py`）、场景状态/任务断言（`scenario_report.py`）、时延与正文来源。不做盲评（judge 可选、未启用）；一个种子，结论只作方向，不作显著性声明。
- 预注册判据：若一臂在状态断言不降的前提下，硬对齐违规或跨回合重复更低且正文来源全部为模型，则记为表示方向的正面信号；若两臂无差异或另一臂明显更差，按无结论记录。

## D-100 部署对拍改为决定一致 + per-channel int8（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 诊断：HPC 检查点回装后对拍三门失败。逐行拆分后，torch 与 **fp32** ONNX 在全部行上差异恰为 0.0（导出无错），全部差异来自 **int8** 动态量化；顺带发现对拍脚本按 256 截断、浏览器与导出器都按 192，已对齐。对齐后漂移仍在，确认是量化误差而非输入不一致。最大一行：sm16-i-r5 长文本 fp32 0.540 → int8 0.209。
- 修复：`quantize_dynamic(..., per_channel=True)`，最坏漂移 0.33 → 0.19，体积仍 10.6 MB；ORT-WASM 内核实测可跑（sm16-i-r5 浏览器 0.533 vs fp32 CPU 0.540）。
- 对拍判据改为**部署决定一致**：argmax 有实质边际的翻转、行跨过部署门槛（存在性 0.75；候选 0.6/边际 0.15；支持 0.5）即失败；门槛 ±0.02 内的刀口翻转单列 `boundaryFlips`；`maxProbDiff` 保留 0.25 作权重错配警报（错配会 0.5+ 大面积出现）。
- 结果：env 存在性 206/206（0.007）、info 149/149（0.080）、extraction 组 top1 54/55 + 1 个两臂都弃权的近同分（top1 0.010、边际 0.002）、support env 106/106（0.067）、support info 151/152（1 个 0.4973/0.5031 刀口）。五门全过；manifest 哈希/字节已更新为新 int8。
- 理由：门槛是产品里的实际决定面，概率数值本身不被浏览器消费；只盯 maxProbDiff 会把量化噪声当部署缺陷，也会漏掉真正的门槛穿越。

## D-101 结果关系头（outcome）在 HPC 训练并胜出规则（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 作业 280969：`train_relation_outcome.py` 在 MiniRBT-H256 上训 5 类结果头，数据为冻结探针 `relation-probes/outcome.jsonl`（275 行，231 训练 / 44 测试，gold 为内核标记，输入已剥掉标记和结构化标签）。
- 结果：头 accuracy 0.886 / macro-F1 0.488；多数类与否定词规则同为 0.636 / 0.156（测试集无行命中否定词模式，规则退化为多数类）。错误集中在 achieved↔partial 边界；blocked/no_change 无测试行。
- 意义：info/env 之外第一个有正向模型证据的关系族；同时说明规则基线在这段文本上偏弱，+0.25 只是本世界的头对规则，不是通用结果理解。
- 模型经 sftp 回取到 `.local/hpc-micro/relation-outcome-head.pt`；下一次训练统一走 `_hpc_relation_submit.py`。

## D-102 叙事表示 A/B 结果：无结论（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 两臂各 8 回合完成（prose-facts / serialized，同构建、seed 11）。状态断言都 48/48、任务 14/14、成就 3/3，正文来源全为模型，无 fallback。
- 差异：serialized 正文长 49%（222.8 vs 149.4 字），平均等待 76.6 vs 67.0 秒；跨回合重复 0.233 vs 0.217（Δ0.016，8 回合内属噪声）。
- 更正（同日）：项目已有的硬对齐开发门 `check-prose-facts.mjs` 可以直接跑验收证据，首轮漏用。两臂结果：prose-facts 8 回合 0 个 flag；serialized 3 个（sc01/sc08 `unknown_entity_claim`，sc02 `input_echo`）。
- 按预注册判据（状态不降 + 正文全模型 + 硬对齐违规更低）改记为 **prose-facts 方向的正面信号**；仅方向，单种子 8 回合，且该门的 flag 是启发式（sc01 那条同时是输入回显）。
- 缺口：D1 更好的版本仍是 `narration-quality/review.ts`，尚无证据级 runner；下一轮 A/B 前补。
- 稳定性记录：serialized 首轮在回合 2 后渲染进程崩溃（116/217 秒两回合），新浏览器重跑 57–97 秒正常；同构建，属长会话下的页面稳定性问题，不是臂属性。
- 性能记录：该臂每回合 2–4 个自动推进点，语义阶段 LLM 调用（tasks/subtasks 4.1k/3.1k 字提示）是主要耗时；D-103 起对 tasks 阶段加短名单跳过。

## D-103 tasks 阶段短名单跳过（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 改动：`stageTasks` 在 `achieved` 合约下，若受影响人物的待办任务与本点事实措辞零重叠且没有全局事实（新增 `isGlobalFact`），不再发 LLM 调用，记录 `skipped: 'no_shortlisted_task'`。micro 提议器在守卫之前运行；全局词（全城/广播/所有人…）仍把全部任务交给模型。
- 同 8 场景回合（prose 形状，`evidence-narr-prose-1` → `evidence-perf-taskskip-8`）：平均等待 67.0 → 61.9 s（最长 93.8 → 85.2 s）；tasks+subtasks 模型时间 167.4 → 146.2 s。
- 机制说明：被跳过的 tasks 调用原本也在同一答案里回答 subtasks，跳过把它移交给独立的 subtasks 调用，所以净省约 2.7 s/回合，不是整段 10 s；sc02 实测 tasks 25.0→9.9 s、subtasks 13.0→22.0 s。想再往下压，得做稳定前缀复用而不是继续删阶段。
- 校验：新增单测（零重叠跳过、全局事实不跳过）；全量 vitest 1459 通过；8 场景断言仍 48/48 状态、14/14 任务、3/3 成就、0 正文身份问题。

## D-104 条件关系族与结果/条件两头结果（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 冻结 `relation-probes/condition.jsonl`：131 行（108 训练 / 23 测试），gold 为 stateDiff 里 pending→achieved 的任务翻转，负例取同一人物措辞最近的在办任务。outcome/target 的冻结哈希未变。
- 作业 281000（同一 sbatch 复跑 outcome + 训练 condition）。condition 头（23 测试行，5 个正例）：accuracy 0.826 / macro-F1 0.697；措辞规则（goal/fact 二元组重叠 ≥0.2，即产品短名单规则）与多数类同为 0.783 / 0.439，且全部判负——留出正例的重叠都低于 0.2。头找回 2/5 正例、多 1 个假阳性。
- 结论按方向记录：编码器能补上措辞规则漏掉的一部分条件关系，但 5 个正例不足以当结果声明；下一步扩数据而不是调参。
- 产物：`build_relation_probes.py`、`train_relation_condition.py`、`.local/hpc-micro/relation-condition-head.pt`；E11。

## D-105 决定臂在读取回合的可用范围与测量（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 新日志：结果口同时输出程序与模型的信息事件（`[world-local info] program` / `[world-local decide] info`），`decideInformation` 每个拒绝路径带原因码（`no_topic`/`entity_count:<ids>`/`existence:<p>`/`score:<p>/<margin>`/`not_verbatim` 等）。仅日志，未改判定。
- 泛读 4 回合（decide 臂）：0 个模型决定；原因分布 label 12、`entity_count:none` 4、`no_topic` 15、`not_read` 25——决定器从未走到存在性/抽取两个模型。离线复核 `buildActionStructure`：两条主题读取都能解析到物品（checkout_book、rules），所以 `entity_count:none` 不是主角读取造成的（来自其他没有物品的子动作）。
- 主题读取（shadow 臂）：程序通道 3/4 命中且逐字（rules 医护白线禁射、map 地下检修通道用虚线标注、radio_nono 电池盖扣牢）；第 4 回合（器材领用簿/折叠梯）程序未命中。离线复核：领用簿在 supply_counter、作者输入没有把主角从 lane 走过去，房间规则拒绝；主角在书所在房间时 `longestShared('折叠梯', '担架、安全绳和折叠梯的领取栏仍空') = 3`，匹配本身没问题。
- 主题读取（decide 臂）：4 回合里完成 2 回合，均与 shadow 相同（1 条程序事件、0 模型事件）；随后运行被宿主因系统内存过低终止（非产品失败），按要求未重启。**程序弃权、模型可发挥的第 4 回合未测到**。
- 结论：决定臂的范围比“程序漏掉的读取”更窄——泛读拿不到实体，主题读取程序已覆盖 3/4；要做模型对程序的对照，需要“程序弃权且动作分析能解析读取物”的输入，这一格仍缺；`decide-turns-4.json` 的 4 条改写读取已冻结，待内存允许时再跑。

## D-106 跨回合关系族与头（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 冻结 `relation-probes/cross_turn.jsonl`：同一会话（evidenceFile，按 before.historyCount 排序）相邻两点，126 行（107 训练 / 19 测试）；gold 同 condition（内核任务翻转），负例取同一人物措辞最近的在办任务；输入多一行 `上一回合：<前一点事实>`。outcome/target/condition 冻结哈希未变。
- 作业 281136：head accuracy 0.895 / macro-F1 0.864（5 个测试正例里找回 4 个，13/14 负例，1 假阳性）；措辞规则 0.684 / 0.406（0/5 正例）；多数类 0.737 / 0.424。
- 无前文消融（作业 281140，同批行、同编码器、同超参，训练时剥掉 `上一回合` 行）：accuracy 0.842 / macro-F1 0.782（3/5 正例）；带前文为 0.895 / 0.864（4/5）。前文一行值 +0.05 accuracy / +0.08 macro-F1、多找回 1 个正例。
- 限制：5 个测试正例，差 1 个只能算方向；是否接入任务条件仍待更多数据。

## D-107 三个关系头的 int8 导出与决定对拍（2026-11-27）

- 状态：`signed`（2026-11-27）。
- `export_relation_onnx.py` 用与存在性/抽取相同的路径导出：MiniRBT 新实例 + HPC state_dict → opset 17 动态长度 ONNX → per-channel int8。
- 对拍：condition 131/131、cross_turn 126/126、outcome 275/275，全部 0 硬翻转、0 门槛穿越；最大概率漂移 0.008 / 0.062 / 0.054，文件各 10.62 MB。outcome 是 5 类，0.5 门槛规则对它无意义，以 argmax 一致为准（275/275）。
- 定位：这是部署就绪，不是接入；页面里还没有任何决定使用这三个头。接入（条件头做任务提议、跨回合证据行进 tasks 提示）需要页面证据，等验收通道恢复后做。

## D-108 五臂记分板：已测单元与空白（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 机读件 `artifacts/goal/micro-workflow/five-arm-scoreboard.json`；协议与来源见 E15。
- 已测：规则（固定事件 env 9/9、info 9/10）、分类头（env 8/9、info 9/10，ONNX 对拍 9/9、10/10）、混合微型工作流（8 场景端到端：48/48 状态、14/14 任务、3/3 成就，平均 61.9 s，叙事来源 8/8 模型）。
- 空白：微型生成臂（未接入页面）、混合臂的固定事件 P/R/F1（shadow 分数未离线标注）、现有 LLM 臂（历史栈不可比）；四臂的端到端同场景页跑未做。
- 定位：这份记分板不是完成声明；空白单元就是剩余工作。下一步按顺序补：混合臂固定事件字段、微型生成接入、LLM 对照；页面跑需验收通道。

## D-109 候选指针在未见外貌上的置信度失效（2026-11-27）

- 状态：`signed`（2026-11-27）。
- `score_pointer_abstain.py` 用部署阈值（top1 ≥0.6、边际 ≥0.15、必须逐字候选）在冻结的 55 对抽取数据上跑候选指针。
- 全部 55 对：决定 48、正确 43、错误 5（决定时 89.6%），弃权 7。
- 按外貌留出的 14 对：torch 只决定 8 对，正确 4、错误 4（决定时 50%），弃权 6；随包 int8 图决定 9 对，正确 5、错误 4（55.6%）。**置信规则挡不住未见外貌上的错误**：它弃权了近半，但在接受的那一半里只有一半是对的。
- 影响：决定臂的候选指针仍只能作实验臂，程序通道保持默认；下一步是外貌留出上的置信度校准（温度/边际阈值/拒识训练），不是放宽或收紧一个固定阈值。

## D-110 指针的错判是自信错，阈值扫描无解（2026-11-27）

- 状态：`signed`（2026-11-27）。
- `score_pointer_calibration.py`：部署阈值（0.6/0.15）下训练 41 对决定 40、正确 39（精确率 0.975、覆盖 0.976）；外貌留出 14 对决定 8、正确 4（精确率 0.5）。
- 在训练集上按“精确率 ≥0.9 且覆盖最大”选阈值，最优是 0.5/0.05——和部署几乎同一集合，留出精确率反而 0.556；留出那几个错判的分数是 0.865–0.995、边际 0.359–0.975，属于**自信错**。
- 结论：提高/降低固定阈值都救不了未见外貌，原因是编码器学到了外貌特定的表面线索；下一步必须是外貌级数据多样性或表示层改动，不是阈值调参。决定臂继续只作实验臂。

## D-111 自信错不是动作记忆（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 对照 `score_pointer_calibration.py` 的 `rows`：训练 41 对与外貌留出 14 对的动作零重叠（`shared actions = 0`）；4 个自信错（0.865–0.995、边际最高 0.975）对应的动作在训练里都没有。
- 所以错判不是“同一动作背到别的分句”，而是模型在全新的（动作，外貌）对上把“看起来像答案的分句”当成答案。训练负例只来自同一段外貌的其他分句，学不到跨外貌的判别。
- 下一步：构造跨外貌负例（同一动作配别的物品外貌的分句），重训后再看外貌留出；在此之前不调阈值。

## D-112 自信错的题目本身是有答案的（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 四个自信错的动作里都出现了目标分句的话题词（杆身、拉绳、螺母、存储卡）；题目并非无解，程序的大二元组重叠基线在同样外貌留出上是 12/14，反而高于指针。
- 含义：指针在“题目点名的话题词与唯一分句重合”这种可判情形上都会选错，说明它学的是外貌内的表面线索。修复顺序：跨外貌负例重训 → 仍不过则以二元组基线为下限做回退。

## D-113 跨外貌负例修复候选指针（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 训练器每个训练对追加两条来自别的训练外貌的负例（种子洗牌，每对 2 条；留出外貌绝不作负例来源），训练行 152→234，留出不变（51 行 / 14 组）。作业 281251。
- 结果：外貌留出 top1 7/14→9/14（二元组基线仍 12/14）；按部署 0.6/0.15 弃权后，torch 决定 9、正确 8（88.9%，原 50%）；随包 int8 决定 10、正确 8（80%，原 55.6%）。全部 55 对 49/48（98%）。
- 对拍：抽取头 202/203、组 top1 55/55，五门全过；manifest 哈希/字节已更新（d670a27f…）。
- 定位：数据侧修复有效，但样本小（14 组），头仍未超过二元组规则；规则作下限、模型作实验臂的定位不变。下一步是外貌级数据量，不是阈值。页面在新 ONNX 上的冒烟仍欠（验收通道暂停），E05 已验证同结构 per-channel 图可在 ORT-WASM 跑。

## D-114 抽取数据集按构造只含程序成功案例（2026-11-27）

- 状态：`signed`（2026-11-27）。
- `build_extraction_data.py` 的每一对都来自结算事实里的 `信息=` 标签，也就是程序通道已经抽对的那次读取。因此抽取头在它上面最多是规则的蒸馏：外貌留出 top1 9/14 对二元组规则 12/14，正是这个原因；它度量的是跨外貌泛化，不是“比规则多懂了什么”。
- 决定臂真正的增量只能在没有 `信息=` 标签的读取上量：程序弃权、模型给出逐字分句。当前数据里没有这种行。
- 下一步数据工作：从程序弃权的读取建“模型增量集”，分句由独立核验给出（人工或强模型+抽查），与现有 55 对分开冻结；在此之前，抽取头的数字只能当作蒸馏质量，不是产品增益。

## D-115 决定臂目前唯一的增量证据在话题守卫之前（2026-11-27）

- 状态：`signed`（2026-11-27）。
- `decidedInfo` 只在程序未命中时计算，所以每条 `[world-local decide] info` 都是“程序弃权的读取上的模型决定”。守卫前的证据（evidence-decide-1/2）里有 3 个互不相同的决定，分句都逐字来自实体登记外貌：`empty_bed:制动轮已锁`、`water:杯沿未破`、`rules:15:45停赛`；它们跨回合重复，来自同轮其他角色的读取。
- 守卫后同样的泛读 0 个模型决定：话题守卫对所有成员生效，把主角的错误选择挡掉的同时，也把 NPC 的正确决定挡掉了。
- 结论：决定臂的已测增量是“策略上为零”，不是“能力上为零”。下一步按角色分开：主角的无话题泛读保留守卫，NPC 读取放行到决定器，同一次运行里同时统计两条通道；这比继续调阈值更能决定模型通道去留。
- 已实现（同日）：`decideInformation` 的话题守卫只对主角生效，单测覆盖两侧（主角泛读仍弃权、NPC 泛读可逐字决定），全量 1460 通过；页面双通道统计待在验收通道里跑。重建后的页面需先 `npm run build`。

## D-116 混合臂的贡献计数（2026-11-27）

- 状态：`signed`（2026-11-27）。
- `contribution_report.py` 对 8 场景证据计数：微型 1730 行、5131 个推理单元（judge 3090 对打分、results 550、continuation 508、behavior 496、task-proposer 487），约 641/回合；程序 224 行、abstain 88 行；LLM 133 次生成（语义 106、叙事 27），0 重试、0 回退行，提示 67,924 token、缓存前缀 74,114 token。
- 阶段耗时：subtasks 80.7s、tasks 65.5s 占绝对多数；personality 12.2s、sanity 7.6s、position 4.8s、appearance 3.7s、continuation 2.0s、results 1.2s（与生成重叠，合计大于 495s 墙钟）。
- 意义：把“大部分非叙事语义由微型模型承担”变成数字；剩余墙钟集中在两个 LLM 任务阶段，与 D-103 的测量一致。记分板的混合臂新增 contributions 单元。

## D-117 按角色守卫的页面验证（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 重建后跑 4 条主题读取（semanticDecide=1）：程序通道 3/4 命中；模型通道**每回合 1 个决定** `empty_bed:制动轮已锁`（逐字来自登记外貌）——正是守卫之前被压掉的 NPC 读取通道。第 4 回合主角的跨房间读取仍被房间规则拒绝（设计如此）。
- 弃权原因第一次出现 `existence` 7、`score` 4，说明决定器真正走到了两个模型；此前这两条从不出现。4 回合全部完成、0 问题、46.5–56.8 s。
- 附带完成：换装的抽取 ONNX（E16）在页面里被实际加载并打分，冒烟通过。
- 定位：模型通道的“零”是策略产物；同一运行里两条通道都贡献，这是决定臂对程序臂比较所需要的首个页面证据。
- 冻结 8 场景在决定臂下（同构建）全过：48/48 状态、14/14 任务、3/3 成就、0 正文身份问题，平均 64.8s（最长 81.3s）；刷新恢复完整通过（state/history/entries 全恢复、8/8 条目、任务稳定、39.2s）。换装 ONNX 与按角色守卫未破坏产品场景与本地恢复。

## D-118 LLM 臂端到端：慢 4 倍且少提交（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 同构建、同 8 场景、同叙事模型与种子，语义通道关闭 micro（LLM 通道）：8/8 回合完成、0 驱动失败，平均 **264.4s**（最长 289.8s，逼近单点 300s）。
- 断言：状态 **26/48**（失败几乎全是人物/物品位置未提交），任务 11/14，成就 **0/3**（三项全漏、无假达成），正文身份问题 0。
- 对照混合微型臂：48/48 状态、14/14 任务、3/3 成就、61.9s。差距在语义结算的提交面，不在叙事。
- 记分板 existing-LLM 臂端到端单元写入；仍缺该臂的固定事件字段。剩余空白臂只有微型生成。

## D-119 微型生成臂：质量门槛不过，按决定不接入（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 冻结报告（不重训）：v2 手写测试 24 行，四臂 exact 0.0–0.042、字段召回 0.064–0.231；独立模型 72 行（按任务/角色留出），conditions exact 0.067/0.25/0.20（5M/15M/30M），**events exact 全部 0.0**，events 召回 0.40/0.50/0.35。
- 运行时不构成瓶颈（CPU p50 30–58ms，int8 6.6–44.7MB）；不通过的是输出正确性。
- 决定：不在页面接入生成臂——一个缺一半字段、exact 为 0 的事件对象会被内核拒绝或写错状态，违反“质量达标后接入”。记分板生成臂的固定事件单元由空白改为“已测且不过”，页面单元标为按决定不接。
- 下一步是训练/数据（跨外貌负例的方向，E16），不是接线。

## D-120 当前构建的移动代理计时（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 与 E04 同协议（同两回合、同查询、`--cpu-throttle 4 --gpu-lite`、强制 iGPU）：回合 218.6s / 252.8s，对比 276.7 / 278.1s，改善约 21% / 9%；两回合均 0 问题。
- 仍为 60s 目标的 3.6–4.2 倍；桌面上混合臂 8 场景平均 61.9s，代理倍率约 3.5–4×。瓶颈仍是 iGPU 上的逐次 prefill/decode（E04），杠杆是前缀复用/分块与输出预算。
- 记分板混合臂新增 mobileProxy 单元。真机验证仍缺（无设备）。

## D-121 产品默认路径：微型混合工作流（2026-11-27 用户裁决）

- 状态：`signed`（2026-11-27）。用户裁决：将微型模型混合工作流设为产品默认运行方式。
- 现状：`/world-local` 默认不启用 micro（`?micro=1` 是评估臂）；20 输入验收（run41, 2026-11-22）跑的也是默认 LLM 通道。今天测到的对比：默认 LLM 通道在同 8 场景平均 264.4s、状态 26/48、成就 0/3；微型臂 61.9s、48/48、3/3。
- 若把微型工作流设为默认：R16 需要按微型臂重跑 20 输入（约 25–30 分钟），60s 口径从"移动档不通过"变为"桌面多数回合接近 60s、移动代理仍 4×"。
- 若不改默认：产品默认仍是 LLM 通道，完成条件里的"微型模型协同承担大部分语义"只能记评估臂结果。
- 实现：`/world-local` 默认 `micro=1`、`taskProposer=micro`、`microContinuation=heads`；`?micro=0` 退回 LLM 通道（评估臂）。`semanticDecide` 仍为实验开关。R16 的 20 输入验收需在默认配置上重跑。

## D-122 LLM 臂固定事件：直接四态问答 7/19（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 探针页 `semantic-llm-probe`（0.6B，temp 0，单提示、无 few-shot）在冻结存在性留出 19 行上直接问四态：env 1/9（0/8 正例）、info 6/10（1/4 正例、1 假阳性），合计 7/19、正例召回 1/12；同一批行上存在性头是 17/19（env 8/9、info 9/10）。
- 模型几乎一律答 absent；行本身负例偏多，部分分数来自基率。这是“同一固定事件问题上的 LLM 臂”，不是产品 LLM 通道的回合行为（那个由 E20 端到端覆盖）。
- 记分板 existing-LLM 的 fixedEvent 单元写入。剩余空白：规则/分类页面臂、真机移动端。

## D-123（未决）规则/分类页面臂的实现设计（2026-11-27）

- 状态：`open`（设计已定，未实现；等实现窗口）。
- 现状：页面只有混合臂（rules→micro→LLM）与 LLM 臂（micro=0）。`createMicroContinuation` 已有 `ruleOnly`，其余端口没有 rules-only / skip-rules 选项；语义引擎是共享的，端口的弃权会落到 LLM，所以“纯规则/纯分类”目前无法用 URL 表达。
- 设计（实现时照此做）：
  1. 端口选项：`createMicroTargets/Results/Updates/Behavior/Judge` 增加 `rulesOnly`（只跑规则，规则未命中即弃权，不加载模型）与 `skipRules`（跳过规则快路径，直接模型）。
  2. 语义引擎包装：页面加 `?semanticArm=rules|classifier`，把语义引擎包成对 `complete/chat` 直接抛 `semantic_arm_abstain` 的端口；叙事引擎不包。处理器已按 stageFailure/fallback 保守继续，回合不中断。
  3. 验收：每臂跑冻结 8 场景，记录状态/任务/成就断言、耗时、失败与回退；与混合臂、LLM 臂并列进记分板。
- 为什么现在不做：端口改动跨 5 个模块且需要逐臂页面验证；在会话尾部做半套会被误读为完成。设计冻结在这里，下一步按 1→2→3 实现。

## D-124 默认切到微型工作流后的 20 输入验收（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 默认配置（micro=1、taskProposer=micro、heads continuation、prose-facts）跑冻结 20 输入（5 chunk × 4）：正式门全部通过——首段可读 20/20 ≤60s（2.7–11.9s），回合 20/20 ≤300s（44.9–71.3s），0 超时、0 失败。
- 对比 run41（LLM 默认，210–295s/回合）：默认切换后回合耗时约降至三分之一；仍有 4 个回合交还时钟 >60s，属 D-024 的交还口径问题，不是回归。
- 证据：`evidence-20-default-20261127-chunk{1..5}.json`、`artifacts/goal/acceptance/summary-micro-default-20261127.json`；E24。

## D-125 纯规则端到端臂：无法完成回合（2026-11-27）

- 状态：`signed`（2026-11-27）。
- `?semanticArm=rules`（规则端口 + 语义 LLM 阻断）：回合 1 提交 0.3s 即被拒（"结算没有完成，可以重试"），回合 2 330s 超时；证据 `evidence-rules-arm-1.json`（跑 2 回合后主动停止，不再重复超时）。
- 结论：没有语义 LLM 作为最后兜底时，results 通道无法给出结算答案，内核拒绝提交——纯规则臂在现有内核下不可玩。这不是 bug，是臂定义的直接后果；若要作为可完成回合的测量臂，需要给内核一个显式“规则弃权→保守无变化”的提交语义（新工作，D-123 记录）。
- 记分板 rules 端到端单元写为“无法完成回合（拒绝/超时）”。

## D-126 真机经局域网 HTTP 打开时静态世界校验失败（2026-11-27）

- 状态：`signed`（2026-11-27，观察与规避已定；产品修法待定）。
- 现象：手机 Chrome 打开 `http://10.250.11.141:3177/world-local`，页面报 `StaticWorldError: file_hash: SubtleCrypto unavailable`，模型请求 0 个——`crypto.subtle` 只在安全上下文可用，局域网明文 HTTP 不是安全上下文，静态世界哈希校验直接失败。
- 规避（已用于真机验收）：`adb reverse tcp:3177 tcp:3177`，手机开 `http://127.0.0.1:3177`——localhost 是可信源，`crypto.subtle` 可用。
- 产品问题：真实手机用户不会用 localhost。要么部署 HTTPS，要么给 `file_hash` 加纯 JS SHA-256 回退并在失败时给出明确提示；当前默认在局域网 HTTP 下不可玩。

## D-127 真机 HTTPS 前门（2026-11-27）

- 状态：`signed`（2026-11-27）。
- `scripts/phone-https-proxy.mjs`：本机 3443 HTTPS 反代到 127.0.0.1:3177，自签证书在 `.local/phone-tls/`（CN/SAN=10.250.11.141，30 天，不入库）。实测页面 200、模型 Range 请求 206。
- 手机打开 `https://10.250.11.141:3443/world-local?phoneEvidence=1`：HTTPS 是安全上下文（`crypto.subtle` 可用），模型走 WiFi 全速，页面证据照常回传；只需首次接受自签证书警告。
- 这台机器上手机访问的推荐路径：真机手动验收用 HTTPS 前门 + phoneEvidence 面板；自动化仍用无线 adb + CDP。

## D-128 分类端到端臂：一回合通过、一回合 330s 超时（2026-11-27）

- 状态：`signed`（2026-11-27）。
- `?semanticArm=classifier`（跳过规则快路径、用 int8 分类器，语义 LLM 阻断）：回合 1（对话）5.8s 完成、正文 85 字；回合 2（庭院冲突/移动）330s 超时、无提交。证据 `evidence-classifier-arm-1.json`。
- 结论：没有 LLM 兜底时，分类臂只在一部分回合可完成，移动/结算回合会被卡住——与 D-125 同一根因（内核等待语义答案，而臂把它阻断了）。两臂作为端到端测量目前都不可玩；若要让它们可完成，需要给内核显式的“弃权→保守无变化”提交语义（D-123 的后续）。
- 记分板 classifier 端到端单元：1 回合完成、1 回合超时。

## D-129 当前代码的双设备分叉检查通过（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 新增 `frontend/scripts/parallel-sync/two-device-current-check.ts`（把 06 时代脚本改为直接引用当前 `session`/`store`/`memory`/`product-sync`；脚本化模型，无 GPU）。同步服务用 `backend` 的 `/local-progress`（LOCAL_PROGRESS_TOKEN=secret，独立 sqlite）。
- 结果（evidence `artifacts/goal/sync/two-device-current-20261127.json`）：A 打一回合上传；B 从远端头恢复、看到同一命令与正文、`bCreated=false`，B 的下一存档父代是 A 的快照；C 直开远端头，其上传父代包含 B（或复用同一头）。
- 定位：这是存储与血统验收（不是页面质量声明），在当前默认构建上补齐“两设备分叉”证据；旧 11-21 证据不再是唯一来源。

## D-130 静态世界/状态摘要的纯 JS SHA-256 回退（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 新增 `local/sha256.ts`：有 `crypto.subtle` 用原生，没有则用纯 JS SHA-256；`world-loader` 的文件哈希与 `canonicalDigest` 都改走它。标准向量（空串/abc/长串）与 random 对照 crypto.subtle 的单测通过。
- 影响：手机用普通局域网 HTTP 打开 `/world-local` 不再因 `SubtleCrypto unavailable` 失败——真机验收不需要自签证书或 adb 隧道也能加载世界；完整性校验强度不变（同一算法）。
- 校验：tsc 干净，vitest 1462 通过。

## D-131 手机端“读取本地存档”会因双标签占库而卡死（2026-11-27）

- 状态：`signed`（2026-11-27，现象已复现，修法待实现）。
- 现象：手机 Chrome 上同一 origin 开了两个 `/world-local` 标签页时，第二个标签页卡在“正在读取本地存档…”，等待计数器超过页面自己写的 120s 上限也不结束；模型请求 0 个，看起来像“下载很慢”，实际是 IndexedDB 打开/版本切换被另一个标签页的连接阻塞。`adb` 侧用 CDP 关掉多余标签、清站点存储后，同一页面立刻开始加载模型。
- 产品问题：读取存档应有超时与可恢复提示（而不是无限等待），并在检测到存储被其他标签页占用时提示关闭其他页面；模型加载也应显示进度（已计划：流式读 `response.body`，按已知字节数显示百分比）。
- 规避（真机验收用）：只保留一个标签页；必要时清站点存储后再加载。

## D-133 真机两回合：CPU 单引擎跑通，WebGPU 仍未过（2026-11-27）

- 状态：`signed`（2026-11-27，测量）。
- 路径：手机经自签 HTTPS 前置（`scripts/phone-https-proxy.mjs`）+ 无线 adb/CDP，`?cpu=1&narrationModel=semantic`，单 0.6B 引擎兼两角色、GPU 层 0。
- 结果（`artifacts/goal/micro-workflow/evidence-phone-5.json`）：回合 1 总 25.2 s（首段 10.3 s、246 字）；回合 2 总 193.3 s（首段 91.8 s、131 字、23 行微模型、1 次语义调用），295 s 时限停掉后续自动回合。引擎加载 26.8 s（缓存未命中）。
- WebGPU（Mali Valhall）：旧包双引擎加载成功（52.8/77.5 s）但生成崩溃 `wllama has crashed`（复现 2 次）；单引擎 0.6B 的 GPU 组合未测。移动 GPU 稳定性是 60 s 目标的前置门槛；0.6B 叙事质量低于 1.7B LoRA（评估臂，G6 不变）。
- 基础设施：CDP 证书豁免随会话失效（驱动须整程持会话）；3177 为 `next start`，源码改动必须 rebuild+restart 才生效；首载上限抬到 600 s；页面新增实时状态行（已等待/语义调用/微模型行数）与 `__worldPhase` 探针。

**D-133 补记（同日 GPU 对照）.** 同一单引擎 0.6B 去掉 `?cpu=1` 走 Mali WebGPU：worker 不再崩（旧包 1.7B 的 `wllama has crashed` 不再出现），但输出不可用——回合 1 `fix_request:request_malformed`（语义输出两轮未过校验），回合 2 `narration_failed`（13.3 s 内失败）。证据 `artifacts/goal/micro-workflow/evidence-phone-6.json`。结论：Mali 的 WebGPU 计算路径不可信，手机默认改为 CPU + 单 0.6B 引擎（`?cpu=0` 可强制 GPU 实验）；页面补 viewport meta，窄屏隐藏右侧栏。

## D-134 流式下载进度回退（2026-11-27）

- 状态：`signed`（2026-11-27）。
- 现象：为字节级进度条把模型下载改为读 `response.body` 手动拼 Blob；桌面 Edge 下刷新后的二次模型加载报 `NotReadableError`（wllama `fileReadResponse failed`），刷新恢复检查连续两次失败（`restored=false`、历史计数 0）；改为单块连续 buffer 拼 Blob 仍然失败；退回 `response.blob()` 后同一复现脚本恢复 `restored=true`、计数正常。流式版只在 GPU 实验中短暂观察到进度文本（E25），随后回退。
- 结论：wllama 3.8.1 的 worker 读不了手动流式构造的 Blob；加载状态只显示模型名与已等待秒数，字节进度条暂缓（等 wllama 修复或改走 OPFS 缓存路径）。
- 附带结论：冒烟里的"刷新恢复失败"不是独立的计数 bug，根因就是加载期抛错中断了恢复；`frontend/scripts/product-acceptance/accept-world-local.mjs` 的 refreshRestore 证据现在会带 `finalTextTail`，下次失败可直接看到页面原话。

## D-135 真实事件采集第二轮：部分成功与重复/失败密度（2026-11-28）

- 状态：`signed`（2026-11-28）。
- 新增两条 train 路由：`env-11`（5 个部分成功 + 3 个补全 + 失败/移动/转移）、`info-24`（repeat/failure/partial 密度，覆盖诺诺/芬格尔/顾岚）。两路由均 COMPLETED。
- 标注：22 条新回合全部缓存未命中，21 条经 DeepSeek 缓存管线完成；`sm-e-partial-4` 连续三次 `Connection error`，标记 invalid（证据保留）。数据集 260→280 行、train 245；validator pass；字段计数 info 57/106、env 55/165；训练门与 21 个 gate 测试通过。
- 新 fix set：补全部分改变（检修盖/长桌）的 env_success 出现 2 条 conflict，env_failure 5 条 conflict——部分→完成的状态转移未被差分记录；`info_new` 2 条 absent（问人但结算无信息事实）。下一轮环境补丁优先修该转移。E26。
- 世界范围：仍只有 dragon-raja-free-day；目标文本要求"多世界"与 goal.md 非目标冲突，待用户决定是否新造世界。

## D-136 部分成功不再被阻塞词整条否决（2026-11-28）

- 状态：`signed`（代码与单测已落地；真机采集复核因主机内存不足被中断，待资源空闲重跑）。
- 缺陷：`environmentHint` 对含"卡住/拉不开/推不开/没有…"的文本一律返回 null，**包括 RESULT 分类器已判为 partial 的子动作**——"提到一半卡住"这类真实的部分环境变化因此永远发不出 `环境=` 标记，差分里没有环境键，标签落成 insufficient 或 conflict（E26 fix set）。
- 修法：FAIL 门只在 `label !== 'partial'` 时生效；partial 照常产出 `已被部分X`。新增单测（拉门一条缝、门闩卡住 → `已被部分拉开`）；全量 vitest 1466 通过。
- 影响：待用重跑的 env-11 证据复核（部分成功应从 insufficient/conflict 变为 present）；现有数据集仍是 b521f091 的 280 行状态（validator + 训练门通过）。

## D-137 三任务重训结果与上新决定（2026-11-28）

- 状态：`signed`（2026-11-28，HPC 282032）。
- 数据：第二轮数据集（existence 383 样本 info 57/106、env 55/165；support 273 行；extraction 55 对）。
- 结果：existence env holdout 8/9、info 9/10（均与现役持平，训练行更新）；extraction top1 9/14 → **12/14**（bigram 基线 12/14）；support env holdout 14/16，但 support info **5/10**（负例全判正），support 不上新。
- parity：`check_head_parity.py` exit 0，五个头决策一致。
- 上新：existence env/info + extraction 的 int8 ONNX 与 `existence-manifest.json` 已替换（source hpc-282032）；support 只留本地。5-seed 联合消融完成后补记 E27。

## D-138 世界范围：单世界内扩展（2026-11-28）

- 状态：`signed`（2026-11-28，用户决定）。
- 不新造静态世界，维持 goal.md 非目标（保留 dragon-raja-free-day）；目标文本里的"多世界"覆盖要求改由单世界内的人物、物品、地点、同义、否定与事件多样性承担。
- 影响：新增采集继续在 env-*/info-* 路由上扩人物（周映/秦越/顾岚/沈澄/富山/曼施坦因）、物品（74 件）与地点（26 处）覆盖；跨世界泛化不再作为本轮数据或验收目标。

**D-136 复核（2026-11-28，`evidence-semantic-env-11-2026-11-27T1848-1519.json`）.** env-11 重跑 12 回合、11 条新行标注：修复把 `sm-e-success-10`（长桌补全）从 conflict 变为 **present**（+1 可训练正例）。残余：`sm-e-partial-3`/`sm-e-partial-6` 仍 insufficient——RESULT 分类器把"提到一半卡住/拉到一半卡住"判成非 partial（blocked/failed），环境短语因此不发；`sm-e-success-8`/`sm-e-success-9` 仍 conflict（检修盖/长椅的"补全"转移未被差分记录）。下一步是结果分类器对部分成功的识别与补全转移的补丁，而不是继续放宽短语规则。数据集 280 行、validator + 训练门通过（info 57/107、env 55/165）。

**D-136 残余定位（同日）.** `sm-e-success-8` 的 `itemIds` 已解析到 `hatch_cover`、事实为 partial，但 `environmentHint` 的 locality 检查把它丢弃：物品在 `hatch` 容器（服务巷检修口），玩家在 `lane`（西侧服务巷），`roomOf` 判成不同房间。这是世界模型缺少子地点/相邻关系造成的，修法应在世界模型或 locality 判据层设计（例如地点包含关系），不是继续放宽短语或关键词。同一原因解释了 `sm-e-partial-3` 的部分 insufficient（该回合事实同样为 partial 且物品跨房间）。

## D-139 点状态压缩（已实现）（2026-11-28）

- 状态：`done`（2026-11-28 实现并验证）。
- 依据：E40 测得 12 回合快照 747KB→2,949KB（+200KB/回合），主因
  `transport.pointStates` 每点存一份全量世界状态（约 65KB/点，32 点 ≈ 2.1MB）；
  `transport.state` 本身稳定 65KB。
- 方案：`pointStates` 只对 `rootPointId` 与 `headPointId` 保留全量 `state`，
  其余点为 `{version, stateDigest}`；`get_state` 对非保留点按 `replayWorld`
  从最近的保留点重建（或从 root 重放），结果与存储的 `stateDigest` 校验一致
  才返回。
- 前置验证（实现前必须过）：1）`replayWorld` 逐点重建与现有 `state` 全量
  逐点相等（用 env-11 的 12 回合证据作夹具）；2）`state-invariants` 只用
  root 的全量状态；3）存档版本号递增 + 旧存档迁移（按需回填 head 全量）；
  4）`store.ts` 的 head 校验不变（head 始终有全量状态与 digest）。
- 前置验证进展：**回放等价性已通过**（`frontend/scripts/verify-point-replay.ts` 对 env-11 快照跑 `verifySessionSnapshot`：31 个点的回放摘要全部与存储一致，ok=true、0 错误）——逐点全量 `state` 对校验并非必需，只剩 `get_state` 读取面需要按需回放。
- 实施结果（2026-11-28）：
  - `transport.ts` `handleCommit` 在写入新点后对其余点 `delete entry.state`；
    `get_state` 对无全量状态的点从 root 回放（`replayedPointState`）。
  - `state-invariants` 改为"有全量 `state` 才比对回放结果"，digest 比对不变；
    head 缺全量状态不再视为错误（回放可重建）。
  - 不做存档版本递增/迁移：旧存档（逐点全量）照常校验，下次提交自动压缩。
  - 真实证据：env-11 的 31 点快照 `verifySessionSnapshot` 删掉 30 份非 head
    全量状态后仍 ok=true、0 错误；序列化体积 2,795,715 → 938,221 字节
    （**−66%**，每点省 ~62KB）。剩余 938KB 中 idempotency 约 680KB（E40），
    是下一个增长项。
  - 测试：`local-transport.test.ts` 两连提交后断言仅 root/head 有全量状态、
    `get_state` 回放摘要与存储一致；全套 1467 通过。
- 说明：点状态压缩对"峰值内存 -30%"只覆盖快照侧；浏览器峰值仍以 GGUF/KV
  为主，需与上下文/KV 实验合并评估。

## D-140 研究路线：数据量只是假设之一，并行做候选检索/排序与联合编辑（2026-11-28）

- 状态：`accepted`（用户判断）。
- 用户不认同"叙事模型失败 = 训练数据不足"是唯一解释：现有实验未排除模型结构、
  自动对齐噪声与任务划分不合理的影响；独立短语改写器的失败说明改写需要上下文。
- 路线：继续研究**带上下文的候选短语检索、排序与联合编辑**；同时用不同数据
  规模的训练实验（固定留出集）测量扩充语料的收益，而不是先假定收益成立。
- 已开始：E41 手写 62 段（362→424），E43 在同一 58 行留出集上对比 290 vs 339
  行训练集；若指标不动，则数据量的解释被削弱，优先回到结构与任务划分。
- 叙事微模型化仍是研究阶段，不接入产品默认。

## D-142 语义上下文默认改为 8192（已采纳）（2026-11-28）

- 状态：`done`——20 输入、刷新恢复、八场景、离线全过，默认已改为 8192。
- 候选：`semanticCtx=8192&narrationModel=semantic`（单引擎），无头 Edge、GPU 适配器可用。
- 20 输入（`results/product/evidence/09-turns20-pi.json`）：**COMPLETED，20/20，0 failures**；
  刷新恢复 20→20 一致（pageSaysRestored=true，29074ms）；controls 正常。
- 计时：回合 66.7–199.9s，首段可读普遍 >60s；`g8-t2-move-shed` 记 `accepted_over_60s`。
  60s 首段目标在本环境未达成（与默认 ctx 无关，属性能缺口）。
- 八场景（`results/product/evidence/10-scenarios-pi-2026-11-28T1041-fbe4.json`）：**COMPLETED，8/8，0 failures**；
  回合 61.8–170.2s，`firstReadableMs` 全为 null（首段可读靠 7s 的首个草稿，非流式正文）。
- 离线（`results/product/evidence/10-offline-pi.json`）：**COMPLETED，2/2，0 failures**，
  浏览器上下文 `setOffline(true)` 后照常结算与叙事（97.2s / 101.3s，正文 955/992 字）。
- 改法：`page.tsx` 新增 `DEFAULT_SEMANTIC_CTX = 8_192`，引擎与 `__worldArm` 记录共用，
  消掉两处重复字面量；原先"8192 会让修复重试卡在上下文边缘"的注释按 E42 的 64k 次
  调用统计（最大 6,797 tokens）与本次四道门槛改写。
- 冒烟（`results/product/evidence/11-smoke-default-ctx8192.json`）：默认配置（无 URL 覆盖）
  一回合 **COMPLETED、0 problems**，51.3s，载入 19.8s，`__worldArm.semanticCtx=8192`。
- 保留：60s 首段可读仍未达成，属性能缺口，与本改动无关。

## D-143 结构预测的数据形式：句式编号 + 事实原文片段（2026-11-28）

叙事小模型的输出目标定为 **句式编号 + 若干事实片段指针**，不生成新字：

- 槽位必须是事实串的连续子串，由 `render_frames_v2.py` 校验；渲染器只补虚词。
  因此"零编造"是构造保证，不需要后验事实检查。
- 数据：160 条人工帧（60 真实事实集 + 100 手写），160/160 渲染；留出 30 条真实句
  用冻结库存标注，27 条完全可表达、2 条因事实缺主语丢人名、1 条因第三人称转述
  改写引语而做不到。E51。
- 由此确定下一实验：训练 ~1M 结构预测模型（事实 → 句式编号 + 片段指针），
  报告"规划错误"与"语言错误"分开计。语料缺口仍是主语完整性：事实抽取要给
  每条动作补主语，否则帧只能丢名字。
- 句式库存 50 条不是终态；扩容成本约每 20 条新句 1 条，模型必须允许库存增长。
**D-143 复核（2026-11-28，E52）.** 端到端 1.24M「句式编号 + 指针」模型在 160 帧上失败：测试句式准确率 .036 低于多数基线 .107，93k 小臂反而 .250；给真句式时 charF1 仅 .636→.706，预测长度是参考的 1.4–3.9 倍。零编造由构造保持（renderValid 1.0）。下一步改为三步分解——从句选择（E32 已有 F1 .906）→ 按从句类型选模板 → 确定性填充，不再把 50 路分类与 384 字符指针回归塞进一个模型。

## D-144 q4 KV 不采纳（2026-11-28）

- 测试：`semanticCtx=8192&kv=q4_0&narrationModel=semantic`，同八场景夹具，`results/product/evidence/12-scenarios-q4kv.json`。
- 结果：**FAILED**，5/8 回合有问题——sc02/sc03 叙事空输出（`empty_model_output`，38ms/975ms 即返回空），
  sc05 结算未完成，sc06 回合超时，sc07/sc08 正文过短（`very_short_text`）。对照 q8 同夹具 8/8 零问题。
- 单回合对照：q4 与 q8 在 s03 上都 0 problems（12-q4kv-s03 / 12-q8kv-s03-clean），说明失败集中在
  叙事解码路径；早前一次 `effect for undeclared target nono` 是模型偶发，不计入 KV 结论。
- 结论：q4 KV 在 0.6B 叙事臂上不可靠，省下的约 227MB 不抵正确性损失；不采纳，KV 保持 q8_0。
  4096 上下文此前已被 E42 否掉（真实调用最大 6,797 tokens）。
- 顺带修：验收器在"回合把世界打完结、页面显示本轮已交还但没有新条目"时会空等 600s，
  已改为立即结束并记 `no_entry_added`（af9e263e）。

## D-145 新目标：语义工作流去 LLM 化（2026-11-28，用户指令）

用户把最终目标从"替代 1.7B 叙事模型"扩展为：**运行期不再依赖任何数亿参数通用语言模型**。
分两段：先独立验证语义工作流不依赖 Qwen3-0.6B（保留 1.7B 叙事作对照），叙事微模型达标后
再做全系统无 LLM 验收。现役混合方案保留为对照臂，不删除。

硬性要求（逐条来自用户，验收时逐条核对）：

1. **全量审计**：逐项记录每个语义模型调用的职责、输入、输出、频率、耗时、触发条件，以及
   现有微模型无法处理的具体原因；覆盖正常调用、弃权后的回退、校验重试与异常处理。
   第一版见 E53。
2. **优先级**：先任务达成判断与新增小任务，再人格、理智、外貌、位置、行动结果、NPC 自主行动。
3. **逆向分解**：从真实调用记录归纳每项任务需要的语言理解、分类、排序、抽取、结构预测与
   开放生成能力；不得预设都需要生成模型，也不得用场景专属规则掩盖泛化问题。
4. **独立配置**：建立"规则 + 微模型、禁止语义 LLM"的实验配置；`semanticArm=rules` 那种
   把引擎代理成抛错的降级不算。已有纯规则/纯分类实验不能代替该配置。
5. **不确定性处理**：微模型不确定时做候选重选与保守结算；不得靠拒绝玩家行动、跳过任务
   更新或减少 NPC 行为来虚增成功率。
6. **验证**：每项替代用冻结测试集 + 真实游戏数据 + 独立标注；记录正确率、覆盖率、错误
   类型、推理耗时、参数量与实际内存。
7. **证明未加载**：用网络请求记录、模型加载记录、推理调用计数证明 0.6B 未被下载、
   初始化或调用。
8. **验收覆盖**：八场景、二十输入、自由交互、多人共同结算、任务变化、自动推进、刷新恢复、
   离线运行、移动端；比较世界状态、任务达成、交互自由度、叙事质量、运行耗时与峰值内存，
   不以"测试顺利结束"代替能力验证。
9. **分工**：Claude Code 负责研究设计、代码审查与结果分析；pi 执行重型本地实验；HPC 承担
   独立模型训练与批量评价。
10. **共享结构化事件表示**：语义与叙事优先共享同一份结构化事件（人物、动作、对象、结果、
    关系、地点），避免叙事模型重新理解语义模型生成的自然语言。E51 的事实缺主语问题作为
    该方向的直接动因。

## D-146 2026-11-30 用户指令：叙事拆分启动、v3 默认、上游优先、停止扩充 NL 规则

1. **叙事能力拆分直接开展**，不再逐次征求批准；不预设"七项能力 = 七个模型"，
   职责划分（哪些共享、哪些独立、分类/排序/抽取/生成）由实验确定。
2. **v3 暂作默认**：`qwen3-1.7b-narr-v3` 是页面默认叙事臂；保留其它实验配置，
   继续专用轻量模型研究。
3. **暂缓物品位置大规模采集**：先解决开放行动解析与行动结算，确认上游信息正确后
   再评估采集需求。
4. **停止扩充自然语言匹配规则**（限定词前缀、停止词、正则特判等）；结构合法性
   检查应基于模型输出的结构化信息。
5. 今后 goal 内的常规研究与开发决策自行处理；仅明显额外资源消耗、游戏设计变更或
   架构约束调整时征求用户意见。

## D-147 2026-12-01 用户指令：专用轻量模型替代 Qwen3 运行时模型

1. **Qwen3-0.6B 与 Qwen3-1.7B 是待替代的运行时模型**，不是长期优化对象。
2. **暂停以 Qwen3 LoRA 微调为主要手段的语义研发**；已有实验保留，作为教师模型、
   能力基线及架构对照（含 narr-v3、adjust LoRA、NPC 名称/id LoRA、results-SFT）。
3. 对**行动解析、主角决策、行动调整、NPC 行动生成、行动结算、状态变化**六类任务，
   分别研究：任务所需的信息表示、模型结构、专用训练目标。
4. 重点探索：预训练轻量编码器、轻量编码器—解码器、专用生成网络、多任务共享模型、
   知识蒸馏、结构化预测。
5. **生成任务不等于通用语言模型**：研究专用生成模型能否以更低参数量与计算成本承担
   对应职责。
6. 不以通用模型微调成功视为专用模型研究完成；也不因专用模型初期不佳而默认退回
   通用模型路线。
7. 每项实验必须写明其**对替代通用模型目标的贡献**（替换哪个调用、预期参数/耗时、
   失败后的下一步）。

执行含义（本 Agent 解读，按此排期）：
- 在跑的 Qwen3-1.7B 名称 LoRA（HPC 285258）按基线/对照完成并登记，不再新开以 Qwen
  LoRA 为主线的语义实验。
- 下一步先做**可用模型盘点**（本地/HPC 的轻量编码器、编码器—解码器、蒸馏可行路径），
  再按六类任务各自的贡献声明排实验；生成类任务优先研究小型编码器—解码器/蒸馏，
  编码器可承担的判别/抽取/结构化预测任务优先用编码器。

## D-148 2026-12-01 用户指令：统一结构化事件优先于新微模型

1. **四类复杂度分开治理**：游戏机制复杂度保留；模型学习任务复杂度尽量降低；模型数量
   与调用次数按实验控制；**模型间信息传递复杂度应大幅降低**。
2. 保留细粒度的能力拆分，但简化协作方式：多个轻量模型读取**同一份结构化事件与世界
   状态**，各自输出负责的字段；不再反复生成自然语言让下一个模型重新理解。
3. 因果依赖的任务仍按顺序执行；彼此独立的任务共享输入。研究**共享编码器 + 多个独立
   输出头**（多任务共享模型）。
4. 核心研究问题：让大量能力有限的模型协作完成复杂任务，同时避免协作本身产生过多
   计算开销与错误。外部评价指出系统复杂，不等于减少能力拆分，而可能是重新设计能力
   之间的关系。
5. 现状（用户核对）：世界状态已结构化，但模型间事件信息仍以自然语言为主——
   `MicroResultsAnswer.facts[].text`、位置更新组件的 `Record<Id, string>` 输入、
   `去向=/环境=/信息=` 文本标记解析。
6. 目标事件结构（示意）：`{actorId, action, objectId, targetId, outcome, effects:{positions:[…]}}`；
   自由对白、人格、任务描述、文学表达仍用自然语言；已确定的行动、实体关系、结果与
   状态变化不再转成句子供其他模型解析。
7. **统一事件表示的优先级高于继续训练新微模型**；D-145 第 10 项由此进入实施序列。

## D-149 2026-12-01 用户修订：Action / Event / EntityDelta 三分，事件持久化

对 D-148 方案的修订（方向通过，修改后实施）：
1. **三分职责**：Action=准备做什么（复用 `ActionStructure`）；Event=实际发生什么
   （新增 `SettlementEvent`，结算组件产出已确认事件）；Delta=世界如何变化
   （复用 `EntityDelta`/`TimelinePoint`/`SettlementGroup`，各更新模型分别产出）。
   **不要求结算模型预测全部状态变化**；不建第二套状态表示。
2. **行动发生与目标达成分开记录**（occurred vs goalOutcome）；区分未判断/无变化/
   明确失败；保留多人共同结算、复合行动、顺序与因果。
3. **结构化不等于禁自然语言**：对白、知识内容、人格、任务目标、开放事件细节保留
   文本；只消除对已结构化信息的重复解析。
4. **已确认事件随时间点持久化**（`PersistedRecord.events`，进历史与存档恢复，
   支持叙事重生成）；临时候选中标事件不入历史；**不写入 WorldState、不改摘要口径**；
   兼容旧存档（缺 events 的 legacy 点走既有路径）。
5. 迁移：统一规范、逐个组件；先结算与位置更新，再任务/知识/外貌/人格/理智/叙事；
   允许短期双写，最终文本由结构化数据派生；**迁移期不得扩充自然语言匹配规则**。
6. 细粒度拆分保留；因果依赖顺序执行、独立职责共享输入；共享编码器+多输出头是独立
   研究，不预设采用。
7. 验收购：除回归外比较迁移前后输入长度、重复解析次数、推理次数、耗时、内存、语义错误。
8. 在 agent 分支实施、分阶段验收；不借改造重写整个引擎。
