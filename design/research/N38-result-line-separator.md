# N38 结算拆行粘连修复：两条结果事实之间补逗号

**Question.** 离线验收 t1 的正文开头是“先把领用台上那张演习规则牌看清楚**抬头打量**巷口和
器材棚方向”，两个动作之间没有标点。这是叙事层还是语义层的问题？

**根因.** 语义结算把一条玩家行动拆成两条结果事实：

```
f1 [lu 路明非] 路明非停在服务巷的墙边，先把领用台上那张演习规则牌看清楚（达到目的）
抬头打量巷口和器材棚方向。（达到目的）
```

持久化的 `resultsText` 是两条直接拼接：`路明非：停在…看清楚（达到目的）抬头打量…（达到目的）`，
两条之间没有标点。规则臂的 `resultLine` 把 `（达到目的）` 整个删掉，于是“…看清楚”和
“抬头…”粘成一句。

**修复（叙事侧防御）.** `resultLine` 把结果括号替换成“，”而不是删除，再折叠连续标点、
去掉首尾标点；结果标签的识别仍在替换之前完成（`body.includes(key)`），不影响
“却没有成功”等措辞。新增单测覆盖“一条行动拆成两条结果行”。

**Evidence.** 重建后单回合 t1 验收 COMPLETED、problems=[]，正文开头为
“先把领用台上那张演习规则牌看清楚，抬头打量巷口和器材棚方向”（`n27-t1-punct-slim.json`）。

**语义侧交接（按 Goal 约定，不在叙事侧改结算）.**

- 复现输入：`我停在服务巷的墙边，先把领用台上那张演习规则牌看清楚，再抬头打量巷口和器材棚方向。`
- 实际输出：`resultsText = "路明非：停在…看清楚（达到目的）抬头打量…（达到目的）"`——两条结果
  事实之间无分隔符；`taskLedger.seenFacts` 同样带 `（达到目的）
抬头…` 的断行。
- 预期结果：两条结果之间应有标点（`，` 或 `；`），或 `resultsText` 保持换行分隔，由叙事层
  决定连接方式。
- 证据：`artifacts/goal/narration-rules/n27-offline3-fixed.json` 的
  `snapshotAfterTurn/narrationInputs/point_round_3_1/resultsText`。

**Caveats.** 叙事侧的标点替换只能兜底；如果结算拆出的两条是“动作 + 结果”而非并列动作，
逗号可能不如分号准确。语义侧补分隔符是更干净的修复。

**Artifacts.** `frontend/src/lib/world-engine/local/rules-narration.ts`；
`artifacts/goal/narration-rules/{turns-t1.json, n27-t1-punct-slim.json}`。N38。
