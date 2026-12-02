# 结构化事件真实验收（2026-12-01）

**运行.** 真实 `/world-local` 页面（production build，3182 端口），同一回合
（`turns-smoke1.json`，s01-act-move），两轮 A/B：

- `real-run-events-20261201.json`：`?narrationCandidate=rules&events=1`
- `real-run-baseline-20261201.json`：`?narrationCandidate=rules`

**结果（已核对原始证据）.**

| 项 | events 轮 | 基线轮 |
| --- | --- | --- |
| head point | `point_round_3_2` | `point_round_3_2` |
| `transport.events` | **13 条**（p1: 1，p2: 12） | `{}` |
| `eventIssues` | `{}` | `{}` |
| lu 位置 / 时间 | `lane/slot_wall` · 15:21 | 相同 |
| 运行耗时 | 首段 ~3.5 s；整回合 waitMs ~39.5 s | 相同 |

事件示例：`ev_group_5_lu`（lu，occurred=yes，goalOutcome=partial，kind=other）。

**臂与限制.** 两轮都是 `narrationCandidate=rules`（程序旁白，未加载 1.7B 模型），
因此 harness 状态为 FAILED，problems=`program_text_not_model / no_streaming_stage_observed /
source_program`——这是规则臂的预期标签，不代表事件缺陷；本对拍验证的是**事件开关与结算
一致性**，不是模型叙事质量。默认仍关闭 `events`；开启门槛＝多回合（≥10）与默认旁白臂的
同口径对拍。

## ≥10 回合默认旁白臂 A/B（2026-12-01，pi 子进程）

同一 10 回合夹具（含 t6 结算中刷新），默认旁白臂 `qwen3-1.7b-narr-v3`，两轮：

| 项 | events 轮 | 基线轮 |
| --- | --- | --- |
| `transport.events` | **16 点 / 105 条** | `{}` / 0 |
| `eventIssues` | `{}` | `{}` |
| head / version | `point_round_178_2` / 17 | 相同 |
| lu 位置 / 时间 | `foyer` · 15:29 | 相同 |
| 失败回合 | t7（t6 仅带 `mid_settle_refresh` 标记） | 相同 |

**结论（事件开关）**：10 回合、默认旁白臂下事件与状态零差异，事件持久化正常（105 条，
无 eventIssues）；事件开关的门槛达成。但两轮 **harness 状态均 FAILED**：t7（刷新后第一回合）
稳定复现 `turn_timeout, prose_not_identical_to_record, no_entry_added, internal_note_in_prose,
very_short_text, history_delta_0, over_300s`——正文显示“这一句没有结算成功；已结算的部分
仍然保留，可以重试。”并挂起 330 s；t8–t10 恢复正常提交。该缺陷与事件无关（两臂一致），
是**刷新后首回合**的产品缺陷，需单独立项。

证据：`real-10turn-events-20261201.json` / `real-10turn-baseline-20261201.json`
（各 21.9 MB / 21.8 MB；1.6 MB 的两份是单回合 rules 臂）。臂记录不含 `events=1` 查询串，
两轮 `__worldArm` 相同；唯一可观察差异是 `transport.events`。JS heap ready ≈ 74–78 MB
（WASM/GGUF 不在 JS 堆内）。

## t7 修复（2026-12-01，提交 `59cc0730` + `f63968bd`）

根因：中局刷新后 `advance` 留在存档、已提交点的正文仍是 pending；load 时
`cancel('restored_unfinished')` 被 `narration_blocked` 拒绝并空转 20 次，下一句被判
`turn_in_progress`；同时 command→point 映射停在 null（submit 的 finally 未执行），
历史显示“这一句没有结算成功”。另发现：同一回合两个点的 `trigger` 都是 `player`，
恢复历史以“下一个 player 点”为边界，刷新后每回合丢掉同回合另外 12 人的正文。

修复：该 cancel 原因允许丢弃随页面死掉的 narration claim；restore 用 open advance
与“每命令一 advance”的计数规则重建映射；按 advance 分组成回合；ready 前补写该点正文并
清掉旧注记。

复跑（默认旁白臂，与上表同口径）：

```bash
cd frontend && npm run build
npx next start -p 3182
node scripts/product-acceptance/accept-world-local.mjs \
  --base http://127.0.0.1:3182 --turns scripts/product-acceptance/turns-10.json \
  --out ../artifacts/goal/events-acceptance/real-10turn-recoveryfix-20261201.json --intent 10-turn
```

验收点：t7 无 `turn_timeout / internal_note_in_prose / history_delta_0`，history 6→7；其余回合不变。

### 验收结果（2026-12-02，pi 子进程，同构建两臂）

同一 `frontend/.next`（BUILD_ID mtime 2026-12-02 10:22）各跑 10 回合：

| 项 | 默认旁白臂 | `?events=1` |
| --- | --- | --- |
| harness 状态 | COMPLETED，10/10，failures 0 | COMPLETED，10/10，failures 0 |
| t7 problems | `[]` | `[]` |
| t7 waitMs / accepted | 79.7 s / 19.2 s | 66.5 s / 13.2 s |
| t6 刷新恢复 | restored=true，history 5→6 | restored=true，history 5→6 |
| t7 historyDelta | 1（6→7） | 1（6→7） |
| `transport.events` | 0 | **119 条 / 18 个点** |
| `eventIssues` | `{}` | `{}` |
| head / version | `point_round_197_2` / 19 | `point_round_196_2` / 19 |
| 最终 `stateDigest` | `2797bf8f…52c56` | **相同** |
| lu 位置 / 时间 | `foyer` · 15:30 | 相同 |

证据：`real-10turn-recoveryfix-20261201-2026-12-02T0223-2281.json`（21.9 MB，base 路径上有 12-01
的旧文件，harness 自动加了 runId 后缀）、`real-10turn-recoveryfix-events-20261202.json`（22.2 MB）。

- 逐回合 accepted 可读时间 6.0–21.8 s，全部 <60 s；无 >300 s 回合。`summary.turnsOver60sAccepted=1`
  是刷新回合 `acceptedMs` 为 null 被计成 Infinity 的口径假象，不是超时。
- `proseIdentity.equal=false` 但 `normalizedEqual=true`：基线轮只差模型输出开头的两个换行
  （存档 202 字 / 页面 200 字）；events 轮是同一段内两句顺序对调，字符内容相同。harness 未记问题。
- **事件开关门槛达成**：≥10 回合、默认旁白臂、同口径对拍；两臂最终 stateDigest 完全一致，
  事件 119 条无校验异常，t7 两臂均正常。
- 构建 provenance 注意：`integration.json` 没有 `product.serve`，harness 默认读 `.next-prod`
  的旧 BUILD_ID 并告警“head 比 build 新”；实际服务的是 `.next`。证据里的 `productState.buildId`
  指向错误目录，`servedChunk*` 未记录。修法是给 `integration.json` 补 `product.serve`。
- 12-01 14:37 的首跑（构建早于计数规则/暂停修复）同样 COMPLETED 且 t7 problems 空；文件留在本地
  未入库（`real-10turn-recoveryfix-20261201*.json`）。

## S5 逐事实事件验收（2026-12-02，pi 子进程）

（该轮用 `?events=1`；默认已在 2026-12-02 切换为开启，`?events=0` 为文本标记对照臂。）

results 任务本来就有逐事实 `facts[]`（text/outcome/actor/target）；之前 `normalizeResults`
把它压平成文本，事件端再用 `readOutcomes` 解析标记。S5 首步把事实行接入事件构建器
（`82fe1040`/`cf86ddf3` + 子动作配对 `cbf0c2b4`/`5cfa9dd0`），仅 `?events=1` 臂。

| 项 | 结果 |
| --- | --- |
| harness | COMPLETED，10/10，failures 0 |
| 最终 `stateDigest` | `2797bf8f…`（与基线一致；事件去向进门禁未改变状态） |
| `transport.events` | 119 条 / 18 点 |
| `eventIssues` | `{}` |
| 复合成员 | `point_round_23_1` 路明非：sa1 achieved（去向 lu→shed/slot_counter）、sa2 partial |
| t7 | problems `[]`，accepted 12.1 s，done 71.3 s |
| t6 刷新恢复 | restored=true，history 5→6 |

证据：`real-10turn-s5-memberdir-20261202.json`（22.3 MB）。判据与三次跑的过程见
`../structured-events-s5/protocol.md`。模型行为不稳定：首两次跑多数成员只写一条成员级
fact（子动作方向无法拆分，已按“未验证/模型未拆分”记录），本次对路明非写了两条后配对生效。
逐子动作方向要稳定，需要模型遵守“按子动作分别写 fact”或在输出端 schema 约束（S5 后半）。
