# S43 开放行动理解：模型端口、输出 schema 与数据需求

**约束.** 程序不承担理解；解析器是模型端口。程序只校验结构、解析 id、执行依赖与合法性。

## 输出 schema（`ActionStructure`）

```json
{
  "subActions": [
    {
      "id": "sa1",
      "text": "戴上护目镜",
      "category": "use",
      "targetIds": [],
      "itemIds": ["goggles"],
      "destination": null,
      "dependsOn": [],
      "condition": {"placeId": "yard", "state": "门锁着"},
      "negatedObjects": ["crate"],
      "reference": {"pronoun": "它", "antecedentId": "goggles"},
      "intentChange": "none",
      "implicitGoal": "进入交火区前保护眼睛"
    }
  ]
}
```

- `subActions` 1–6 条；`order` 由数组顺序决定；`dependsOn` 只能引用更早的 id；缺省链到前一条。
- `category` 取 `move/observe/communicate/assist/guard/hide/use/wait/other`。
- `destination.entityId` 与 `containerId` 必须是世界里的角色/物品/地点；未知 id 丢弃，形状非法则整条拒绝。
- `condition.placeId` 必须是已注册地点；`state` 是文本谓词（由结果模型判断是否满足）。
- `negatedObjects` 只列被否定的实体；被否定对象不得出现在 `itemIds`/`targetIds`。
- `reference` 必须解析到先行词 id；`intentChange` 为 `none/abandon/switch`；`implicitGoal` ≤40 字。

## 端口与接线

- `micro/action-parse.ts`：`readActionStructure(value, state, actorId)` 做 id/依赖/形状校验；`ActionParser` 端口输入 `{text, state, actorId}`。
- `ActionHandlerOptions.actionParser`：存在时先调用模型；合法则用模型结构，记录 `[world-local parse] source=model subActions=N`；非法/异常/空则记录 `source=program fallback` 并用程序结构（对照臂，不是目标产品）。
- 结算消费：`dependsOn` 已由 results 的 `priorBlocked` 使用；`itemIds/targetIds/destination` 直接进入结构化结算；`condition` 与 `negatedObjects` 进入结果模型输入（`；条件：…；否定：…`），`reference` 已解析为 id；`intentChange/implicitGoal` 保留给叙事与决策。
- 结果边界：`semantics/settlement/results.ts` 的 `parseActionStructure` 已携带新字段，不再在线上边界丢弃。
- 已知限制：模型生成的行动文本（action 模型输出）仍在同步 check 回调里由程序结构器处理；下一步把该路径改为异步解析或后置解析。

## 数据需求（给数据 Agent）

- 规模：300–500 条自然输入；按能力切片：复合（≥2 动作）、顺序/依赖、条件、否定、指代、意图变化、隐含目标、多对象。
- 输入：原句 + 世界实体/地点表（名称与 id）+ 可见/在场；输出：上面的 JSON schema；标签必须独立于程序结构器（人工或独立标注），不得用 `buildActionStructure` 的输出当金标。
- 困难样本：同一句在不同对象绑定下歧义；条件未触发；否定对象与操作对象同现；代词跨句；意图中途改变；隐含目标无显式标记。
- 独立测试集另建，按世界/场景切分；报告端到端执行结果（对象绑定、顺序、依赖、条件是否被遵守），不只报字段准确率。

## 对照实验

1. 整体解析：一个 seq2seq/结构化解码器输出完整 JSON。
2. 多任务共享编码器：动作切分、对象绑定、条件、否定、指代多头共享。
3. 专用头分工：切分器 + 每类字段头。
指标：整条结构 exact、对象绑定 F1、顺序准确、依赖准确、条件遵守率、端到端结算成功率；程序基线并列。

## 输入表示实验（2026-11-29）

同一批 60 条模板、四个 flag，比较 char n-gram TF-IDF 与 MiniRBT-H256 多任务头（4 logits、BCE、24 epoch、lr 2e-5，单配置，无外部调参）：

| 外部集 | 字段 | TF-IDF | MiniRBT |
| --- | --- | --- | --- |
| v2（24 条条件/意图） | 否定 | 0.875 | 0.917（预测 0 正例） |
| v2 | 条件 | 0.75（2/8） | 0.75（2/8） |
| v2 | 复合 | 0.042 | 0.0 |
| v1（50 条真实） | 复合 | 0.38 | 0.34 |

T38 训练集上 MiniRBT 条件/指代/复合全 1.0、否定 0.8，说明它记住了模板；换到自然输入后没有迁移增益。结论：瓶颈是数据与输入表示（复合标签来自标注切分、条件需要显式标记），不是编码器容量；不采用该头，先解决自然改写数据与可操作标签。

**Artifacts.** `micro/action-parse.ts`、`action-parse.test.ts`、`actions/index.ts`（端口）、`artifacts/goal/open-semantics-adapt/{train_minirbt.py,report-minirbt.json}`、本文件。

## T63 真实输入解析基线（2026-11-29）

数据 Agent 的 `open-action-real` 给出 50 行真实玩家输入（38/12，按 sha 采样自 186 个证据文件），两名助手各 25 行独立标注，共 81 个谓词；程序解析在旁边作基线，不是金标。

| 指标 | 值 |
| --- | --- |
| 真实谓词 / 程序动作 | 81 / 47 |
| 复合动作：标注 / 程序漏 | 22 / 22 |
| move 无程序 destination | 9 |
| target 无程序 target | 28 |
| 无程序解析 / 只有 other | 3 / 11 |
| 否定 / 条件 | 1 / 1 |
| 结构检查 | 0 问题（数据 Agent 修过 1 个 span） |

- 程序解析在真实输入上覆盖很低：复合全漏、大量 destination/target 缺失；这是实验基线，不是产品能力。
- 解析端口仍无模型；T63 是小规模单世界真实集（条件/指代稀有），可作后续解析模型的真实评价集，但不能当训练金标；扩展仍按数据请求。
- S41 的 T38 模板训练不迁移与此一致：瓶颈在数据/输入表示与任务切分，不是编码器容量。
