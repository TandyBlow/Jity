# S11 micro-only 下 NPC 行动与目标识别的能力账

**Question.** 去掉 0.6B 后，NPC 自主行动与目标识别还剩多少能力？0.6B 在二十输入里实际贡献了什么？

**方法.** 对比 `smoke-micro-only-pj-turns20-20261129.json`（micro-only + 程序裁决）与 `09-turns20-pi.json`（混合臂）的 `semanticCalls`，按调用来源、动作文本去重、非空目标数统计。

**动作理解（20 回合）**

| 指标 | micro-only | 混合臂 |
|---|---|---|
| action 调用总数 | 286（program 20 + micro 266） | 428（program 20 + micro 249 + model 159） |
| 0.6B 有效动作文本 | — | 23/159（85.5% 的 0.6B 调用返回 null） |
| 去重后动作文本 | 34 | 46 |
| `lu`（玩家） | 20 条，全部不同 | 20 条，全部不同 |
| `nono`/`qin`/`caesar`/`chu` | 各 1–2 条，20 回合基本重复 | 同左；`qin` 多 1 条 |
| `fingel` | 1 条重复 | 12 条（0.6B 生成，部分含子任务提案/幻觉文本） |

结论：NPC 行动在混合臂里本来就有 249/286 走微模型，且多数角色 20 回合只有 1–2 种动作（模板塌缩）。0.6B 的边际贡献是 `fingel` 等 23 条多样化动作文本，其中包含把子任务提案当动作的幻觉。micro-only 去掉它后动作总量与重复度基本不变，`fingel` 退化为单一模板——这是现有微模型的质量上限，不是 micro-only 配置造成的回归。

**目标识别**

- micro-only：287 次 targets 调用，非空 25（8.7%），全部来自程序，且只覆盖 2 个键（`qin→fingel` 20 次、`lu→nono` 5 次，均为跨回合粘滞）；27 次 `fallback` 空目标（`targetsNoLlm`），235 次程序空目标。
- 混合臂：328 次调用，非空 51（15.5%）；其中 0.6B 非空 29 次，也以粘滞为主（`tomiyama→shen` 每回合重复）；0.6B 还有 34 次空目标。
- 结论：程序目标只抓住少量稳定关系，micro-only 的非空目标率约为混合臂一半；0.6B 的 29 次非空里有多少是真实新目标尚未验证。这是 micro-only 目前最明确的能力缺口（对应 OpenSpec 6.3）。

**后续推进**

两个臂的 continuation 都是微模型，决策分布相同（19 次 handback、1 次 policy_stop `continuation_policy_no_progress`）。micro-only 产生了 7 个自动推进点（s01/s02/s08/s09），混合臂 13 个；两者都没有少到不推进，差异来源尚未逐回合归因。

**下一步**

1. 目标识别补程序候选 + 微模型排序（6.3），优先处理「动作文本点名在场角色」的显式目标；
2. NPC 动作多样性属于微模型训练问题（现有模型跨角色塌缩），需要新的动作候选数据，不能靠 0.6B 回退掩盖；
3. 粘滞目标（`qin→fingel` 20 回合）已确认是动作文本本身 20 回合完全相同导致，不是目标缓存缺陷；根因仍是 NPC 动作模型的模板塌缩。

## 修复：规则臂保留点名目标（2026-11-29）

**问题.** `targetsNoLlm` 分支在微型打分器未确认时直接返回空目标，即使动作文本明确点名了在场角色（如「富山雅史把红色识别带递给沈澄」被打分器拒绝后目标丢失）。

**改动.**

- `semantics/actions/index.ts`：`targetsNoLlm` 分支先调用 `resolveRuleTargets`；规则给出非空且 `checkTargets` 无 error 时保留为程序目标，记录新 issue `rule_targets_kept`（source `program`）；无点名仍回退空目标。
- `micro/targets.ts`：否定/假设词表补 `不要|不用|不必|别把|别让|别告诉|别再|如果|要是|若`，避免「别告诉阿宁」这类句子被规则误判为目标。
- 单测（`actions.test.ts`）：点名递物 → `{targets:[ally]}`、source program、含 `rule_targets_kept`；无点名和「别告诉阿宁钥匙在哪」→ 空目标 fallback。

**预期.** 二十输入里的点名型目标（tomi→shen 等）恢复；最终效果待 S10 的二十输入重跑一并验证。
