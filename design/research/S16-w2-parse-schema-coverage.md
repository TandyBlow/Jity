# S16 W2 开放语义解析：schema v0 与程序基线覆盖

**Question.** 当前程序解析在真实输入上覆盖了解析 schema 的多少字段？哪些字段只能靠语言模型？

**语料.** `artifacts/goal/semantic-micro/real-inputs.v1.jsonl`：从 `results/**`、`artifacts/**` 与验收夹具里提取并去重的 **394 条第一人称玩家输入**（只保留以「我」开头、非提示词/非叙述文本；33 条属于冻结夹具，已标 `frozen:true`，只用于覆盖统计，不得进训练）。每条记录 `{id,text,frozen,sources}`。

**schema v0**

| 字段 | 含义 | 类型 |
|---|---|---|
| intent | 玩家表达的意图（原话） | string |
| intentChange | 意图是否改变（放弃/改为/转而） | enum: none/abandon/switch |
| cause | 改变原因（门锁/受伤/看到…） | string? |
| action | 实际行动（走进/询问/递/守住…） | string? |
| object | 动作对象（物品 id 或名称） | string? |
| interactor | 交互对象（人物） | string? |
| request | 请求内容（找其他入口/帮忙看…） | string? |
| negation | 否定约束 | bool + 作用域 |
| condition | 条件（如果/若/在…前/等…再） | string? |
| sequence | 复合动作顺序 | string[] |
| locationChange | 位置变化（未发生/发生+目的地） | enum + id? |

示例（用户给的句子）「我本来想进去找诺诺，但看到门被锁上了，于是请芬格尔帮我看看有没有其他入口」：intent=进入房间找诺诺；intentChange=abandon；cause=门被锁上；action=请求协助；interactor=芬格尔；request=寻找其他入口；locationChange=未发生。

**程序基线覆盖（394 条，`parse-coverage.probe.test.ts`）**

| 字段 | 覆盖率 | 说明 |
|---|---|---|
| action | 81.5% | `category != other` |
| object | 75.9% | 命中注册物品 |
| interactor | 12.4% | 命中在场人物 |
| sequence | 11.7% | 子动作拆分 |
| locationChange | 30.7% | 解析出去向 |
| negation | 17.3% | 仅是关键词检测，未解析作用域 |
| condition | 1.0% | 若/如果/在…前/等…再 |
| cause | 0% | 未实现 |
| request | 2.5% | 请/让/帮 |
| intentChange | 0% | 本来/改为/放弃等关键词 |

**结论**

1. 程序解析只覆盖了「动作/对象/交互对象」的一部分；条件、原因、请求、意图变化、顺序基本为零。继续堆正则的边际收益很低，且每加一条都在制造新的误伤（S10/S11 已出现「有没有人」「有没有备用电池」被当成否定）。
2. 语料足够支撑第一版解析模型：394 条第一人称真实输入，冻结夹具已标记，可按场景/来源分组切分。下一步是分层抽样 50 条（否定/条件/复合/代词/请求/意图变化各占一定比例）做人工标注，训练共享编码器 + 多任务/跨度头，对比程序基线与 0.6B replay。

**注意**

- 本文件的否定/条件/原因等百分比是「关键词命中」，不是解析正确率；只用于说明字段缺口。
- 解析结果只作为输入；世界状态仍由结算规则/结果模型决定，意图不等于事实。

**Artifacts.** `real-inputs.v1.jsonl`；`parse-coverage.probe.test.ts`；S14 W2。
