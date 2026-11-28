# S13 额外自由交互场景（已冻结，待运行）

**目的.** 冻结八场景与二十输入之外的独立场景，覆盖装备确认、信息获取、NPC 求助、朝向/否定、共同移动、物品放置与退出，检查 micro-only 的泛化能力，而不是重复固定夹具。

**夹具.** `frontend/scripts/product-acceptance/turns-extra-6.json`（6 条，冻结，不用于训练/阈值调整）：

| id | 输入要点 | 检查点 |
|---|---|---|
| x01-kit-check | 戴护目镜并确认镜片、识别带、弹匣 | 多事实条件累计；位置不变 |
| x02-route-map | 翻路线图找替代路线、小桥位置 | 信息事实；子任务触发或明确不触发 |
| x03-ask-fingel | 请芬格尔找路线并问电池 | 目标 fingel；NPC 反应不空转 |
| x04-hesitate-outside | 朝器材棚走但停在门外、不进入 | 「方向/停在」不得移动位置；否定约束 |
| x05-joint-enter | 和诺诺一起走进器材棚 | 共同移动：主角与诺诺都到 shed |
| x06-exit | 演习枪放到领用台、说明退出 | 物品位置；任务/退出状态合法变化 |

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
- x04 结束后 `lu` 仍在 `west_arcade`；x05 结束后 `lu` 与 `nono` 都在 `shed`；
- x03 的 targets 包含 `fingel`；x02 若产生子任务，其目标必须由信息事实支持且不与父任务重复；
- 记录被跳过的合法变化（appearance/personality/sanity 保守无变化）。

**状态.** 夹具已冻结；因系统低内存要求，浏览器运行未执行，证据待补。
