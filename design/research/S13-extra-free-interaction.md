# S13 额外自由交互场景（已冻结，待运行）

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

**运行方式（待执行）**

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
- x03 的 targets 包含 `nono`（她在起始地点在场；芬格尔在器材棚，跨地点点名按弃权处理）；x02 的信息事实应生成「查看赛区路线图上的内容」子任务（父任务 `task_lu_route`）；若没有信息事实，则记录为未触发而不是编造。
- 记录被跳过的合法变化（appearance/personality/sanity 保守无变化）。

**已知限制.** 主角与伙伴的联合移动不会把伙伴一起搬到目标地点；伙伴位置取决于她自己的行动模型（两臂都有）。这属于 NPC 行动模型的限制，不是本夹具的判定标准。

**状态.** 夹具已冻结；因系统低内存要求，浏览器运行未执行，证据待补。
