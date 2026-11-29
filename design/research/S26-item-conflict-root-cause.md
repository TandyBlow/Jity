# S26 物品移动冲突：候选层修复不足，点级根因与处置

**来源.** 独立验证 workflow（5 个 agent，read-only）复核 S25 的「物品安全」结论。verdict：**refuted=true**——只在候选枚举层过滤非持有物品，不能保证一个结算点内同一物品只有一个位置。

## 验证要点

1. **接力路径**：A 组「A 把物品递给 B」stage 后，preview 把物品位置应用到 working state；B 的下一组在自己的回合里看到自己持有该物品，新的 held-only 规则允许 B 再「递给 C」。同一结算点里 A 记 item:B、B 记 item:C，`pointEntityDeltas` 仍抛 `position_invalid`。
2. **其他行动臂**：template/behavior 与 LLM 行动臂的「递给」不检查持有；`structure.ts` 的去向由文本解析；`results.ts` 的 `destinationHint` 零持有/零房间校验；`programTransferAllowed` 把「同房间另一人持有的物品」当成可从房间取用。
3. **分类头**：即使程序守卫 false，int8 分类头给 `achieved` 时 `settledDestination` 仍会写 `去向=`。
4. **放下是空操作**：`放下` 在 structure 的转移/放置正则里没有对应目标，destination 永远是 null。
5. **同组内**：两个成员移动同一物品时 `readDestinations` 用 Map 后写覆盖，静默丢弃一个去向。

## 本轮处置（保守、可验证）

- **space 臂不再移动任何物品**：删除 `递给` 与 `放下` 候选；物品只做查看/检查；任务物品若持有则「拿在手里查看」（不产生去向）。这一臂的物品冲突路径关闭。
- **结算守卫**：`programTransferAllowed` 拒绝「物品由另一个角色持有」；`destinationHint` 同样拒绝；`structure.ts` 的转移去向也拒绝外来持有。覆盖 template/LLM 臂的直接路径。
- **测试**：新增「同房间他人持有的物品不能递送/不能生成去向」三处单测；space 候选不再出现递给/放下。

## 仍未关闭

- **点级根因**：同一结算点内顺序结算 + preview 仍允许合法的接力（A→B 然后 B→C）。需要 transport 层在 stage/preview 前按已 staged 的位置去重（首个移动生效、后续对同一实体的移动改为 no_change/abstain），或让后续组读取已 staged 的实体锁。属于内核改动，需要单独工作包与回归。
- **分类头写入去向**：`settledDestination` 只按 label 判断；需要把「去向必须有程序守卫或同一实体事实」作为约束。
- **同组 Map 覆盖**：`readDestinations` 对同一实体多条去向取最后一条；应改为冲突即拒绝并记录。

**Artifacts.** 验证 workflow 输出（5 agents）；`action-space.ts`、`results.ts`、`structure.ts` 与对应单测；S25。

**后续（S34）**：点级冲突已在结算合并层改为「先到者生效 + 记录冲突」，space 臂恢复物品移动；残留「后一组事实仍写去向」的不一致待 results 层抑制。
