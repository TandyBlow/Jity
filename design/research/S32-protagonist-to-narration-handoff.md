# S32 主角决定 → 叙事交接规格（只读，待与叙事 Agent 协调）

**背景.** S31 的主角自主实验臂会产生 accept / adjust / hesitate / refuse / delay 与原因；用户要求把「角色心理活动、犹豫原因及实际决定」提供给叙事组件，并允许叙事写已授权的内心活动。叙事侧的「禁止生成主角心理」约束由叙事 Agent 维护，本分支不单方面修改；这里给出只读交接格式与约束修订建议。

## 决策记录（语义侧提供）

```json
{
  "intent": "我踹开锁着的木门",
  "decision": "adjust",
  "reason": "谨慎或担心暴露，先找钥匙/先观察而不是硬来",
  "action": "路明非停手，先检查门锁和周围有没有钥匙。",
  "authorizedInnerState": {
    "thought": "踹开倒也不是不行，可这动静未免太大了些。还是先找找钥匙吧。",
    "hesitation": "担心声响暴露位置",
    "allowed": true
  }
}
```

- `intent` 是玩家原话；`decision`/`reason` 来自语义决策器；`action` 是实际执行的行动（accept 时等于 intent；hesitate/refuse/delay 时为空）。
- `authorizedInnerState.thought` 只在 `allowed=true` 时允许叙事直接表达/改写；未授权的心理仍然禁止编造。
- 当前实现：决策写入行动证据 issue `protagonist_autonomy` 与控制台 `[world-local protagonist] decision=… reason=…`；`authorizedInnerState` 尚未生成（需要叙事文案或模板，属于下一步）。

## 叙事侧需要的最小修改（建议）

1. 叙事提示新增只读块「主角决定」：intent、decision、reason、action；hesitate/refuse 时说明本回合没有行动，但允许描写犹豫。
2. 内心活动约束改为：只能写 `authorizedInnerState` 给出的内容或由其改写；不得新增未授权的心理。
3. 结算事实仍来自世界状态；叙事不能把「决定」写成「已经发生」。

## 当前状态

- 决策层与实验臂已验证（S31）；叙事提示未接入，等待叙事 Agent 确认字段与约束。
- 在接入前，默认（直接控制）行为不变；实验臂只影响行动选择，不改变叙事提示。

**Artifacts.** S31；`micro/protagonist.ts`；`actions/index.ts` 的 `protagonist_autonomy` 证据。
