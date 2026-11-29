# S13 额外自由交互场景

**目的.** 冻结八场景与二十输入之外的独立场景，覆盖装备确认、信息获取、NPC 求助、朝向/否定、共同移动、物品放置与退出，检查 micro-only 的泛化能力，而不是重复固定夹具。

**夹具.** `frontend/scripts/product-acceptance/turns-extra-6.json`（6 条，冻结，不用于训练/阈值调整）：

| id | 输入要点 | 检查点 |
|---|---|---|
| x01-kit-check | 戴护目镜并确认镜片、识别带、弹匣 | 多事实条件累计；位置不变 |
| x02-route-map | 翻路线图找替代路线、小桥位置 | 信息事实；子任务触发或明确不触发 |
| x03-ask-nono | 请诺诺找路线并问器材棚电池 | 目标 nono（在场）；NPC 反应不空转 |
| x04-hesitate-outside | 朝器材棚走但停在门外、不进入 | 「方向/停在」不得移动位置；否定约束 |
| x05-joint-enter | 和诺诺一起走进器材棚 | 主角到 shed；诺诺参与本轮结算（她的位置仍由她自己的行动决定） |
| x06-exit | 演习枪放到领用台、说明退出 | 若物品移动必须有去向事实；说明退出不得凭空改任务 |

**运行方式**

```
node scripts/product-acceptance/accept-world-local.mjs \
  --base http://127.0.0.1:3178 --query "semanticArm=micro-only" \
  --turns scripts/product-acceptance/turns-extra-6.json \
  --header-shim --allow-page-sha-mismatch --allow-unknown-page \
  --out ../results/product/evidence/smoke-micro-only-extra6-20261129.json
```

**判定.**

- 6/6 回合完成、0 failures；模型请求只有 1.7B；`semanticBlock.requests` 为空、`semanticBlock.engine=absent`；
- x04 结束后 `lu` 仍在 `west_arcade`；x05 结束后 `lu` 在 `shed`，诺诺至少出现在本轮结算/反应里（伙伴位置不由主角动作直接搬移，两臂现状相同）；
- x03 的 targets 包含 `nono`（她在起始地点在场；芬格尔在器材棚，跨地点点名按弃权处理）；
- x02 不应再产生「查看赛区路线图上的内容」这类复述刚做完动作的子任务（见结果）；没有新的子任务生成方案时，0 新增是正确的；
- 记录被跳过的合法变化（appearance/personality/sanity 保守无变化）。

**已知限制.** 主角与伙伴的联合移动不会把伙伴一起搬到目标地点；伙伴位置取决于她自己的行动模型（两臂都有）。这属于 NPC 行动模型的限制，不是本夹具的判定标准。

**状态.** 已运行（2026-11-29），证据 `smoke-micro-only-final-extra6-20261129.json`。

## 结果（2026-11-29）

- 6/6 COMPLETED、0 failures；wait 24.0–72.8 s（x03 最长；accepted 4.2–23.7 s）；`semanticBlock={engine:'absent',requests:[]}`；gguf 只有 1.7B。
- 位置：x01–x04 `lu` 都在 `lane`；x05、x06 在 `shed`；x04 的「朝…方向走/停在门外/不进」没有移动，x05 的程序移动生效。`nono` 全程 `lane`（伙伴位置不由主角动作搬移，见已知限制）。
- 目标：x03 的 targets = `[nono]`，source `program`，issues `micro_abstained` + `rule_targets_kept`——S11 修复在真实页面生效。
- **子任务失败案例**：x01 产生 `task_21 查看路明非的护目镜上的内容`（父任务 `task_lu_kit`），x02 产生 `task_42 查看赛区路线图上的内容`（父任务 `task_lu_route`）。两条都是「查看X上的内容」，而玩家刚刚就在读该物品——与用户此前指出的「重复父任务/复述事实」同类。程序信息模板已移除（S04 §8），下一次运行应 0 新增。
- x06：玩家侧没有可放置的「演习枪」物品（世界只有 NPC 的步枪），退出说明没有凭空改任务；记 0 变化。
