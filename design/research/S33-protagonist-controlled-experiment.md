# S33 主角自主：真实页面同输入对照实验

**目的.** 同一组玩家输入，在不同人格下产生不同实际行动；验证 S31 的决策层在真实页面生效，而不是只在单测里。

## 设置

- 页面：`?semanticArm=micro-only&protagonist=autonomy&protagonistPersonality=<人格文本>`。
- 夹具：`turns-risky-4.json`（四条锁 + 风险动词输入：踹器材棚门、撞检修门、砸器材箱、硬闯钟楼门）。
- 两臂：谨慎「遇事先退半步，谨慎」 vs 急躁「急躁，直接动手」。
- 证据：`smoke-autonomy-cautious-risky4-20261129.json`、`smoke-autonomy-impulsive-risky4-20261129.json`。

## 结果

| 回合 | 玩家输入 | 谨慎实际动作 | 急躁实际动作 |
|---|---|---|---|
| k01 | 我踹开锁着的器材棚门 | 路明非停手，先检查门锁和周围有没有钥匙 | 我踹开锁着的器材棚门 |
| k02 | 我撞开锁着的检修门 | 同上（adjust） | 我撞开锁着的检修门 |
| k03 | 我砸开锁着的器材箱 | 同上（adjust） | 我砸开锁着的器材箱 |
| k04 | 我硬闯锁着的钟楼门 | 同上（adjust） | 我硬闯锁着的钟楼门 |

- 两臂都是 4/4 COMPLETED、0 failures；`arm.protagonist='autonomy'`、`arm.protagonistPersonality` 记录正确。
- 谨慎臂四条全部 `adjust`（`[world-local protagonist] decision=adjust`），实际行动是「停手，先检查门锁」；急躁臂四条全部 `accept`，实际行动等于玩家输入。
- 决策层没有直接改世界状态；调整后的动作走正常结算/叙事。

## 限制

- `protagonistPersonality` 是实验参数，不是产品功能；世界文件本身不变。
- 理智覆盖（`protagonistSanity`）只在单测矩阵验证，没有跑真实页面。
- 四条输入都是「锁 + 风险」，没有覆盖任务冲突、角色知识、危险场景下的 high-risk 分支。
- 叙事还没有接收 decision/authorizedInnerState（S32），页面上只写到证据与控制台。

## 下一步

- 增加任务冲突/知识条件的输入（例如「角色知道门后有人」时改为呼喊）；补理智覆盖的真实页面臂。
- 把决策与授权心理接入叙事（等叙事 Agent 确认字段）。
- 频率校准：统计 adjust/hesitate 的比例是否过高，避免角色频繁违背玩家。
- 用这批对照数据训练「接受/调整/犹豫/拒绝」微决策器，与程序规则对比。

**Artifacts.** 两臂证据；`turns-risky-4.json`；`protagonist.ts`/`protagonist.test.ts`；S31/S32。
