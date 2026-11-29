# T61 运行时跨回合叙事：40 条真实回合 + prev 上下文，盲评 40/40

**Question.** N91 要更多运行时回合、跨回合上下文、正文中名字不止出现在首句。
用真实运行时回合的结算事实作输入、附上一回合已提交正文作上下文、由助手重新撰写
目标正文，能否在不看参考正文的前提下产出可训练且可核验的跨回合数据？

## Setup

- 来源：`narration-data/points.jsonl` 六个真实运行时会话（n1/n2/n4/n5/n6/n7）的
  t02–t08。`action`/`facts` 逐字复制；`prev` 为上一回合已提交正文的最后两句。
- 撰写：三名助手各 14 行，只看 `id/session/turn/prev/action/facts`；不看 points.jsonl
  与当前回合参考正文。目标为第三人称、2–3 段、90–260 字，且首句之后必须再出现人名。
- 核验：共享 schema、确定性检查（长度/元数据/prev 复制/数字/人名位置/结果绑定）、
  以及独立盲评（只看 facts/prev/prose，不确定即 reject）。

## Results

| 轮次 | 行数 | accept | reject |
| --- | --- | --- | --- |
| v1 初稿 | 42 | 32 | 10（新增微动作/占用/丢掉部分结果） |
| v2 修 10 行 | 10 | 8 | 2 |
| v3 再修 2 行 | 2 | 0 | 2（删除） |
| 最终 | **40** | **40** | 0 |

- 最终 40 行，按会话 20/20 切分（train n2/n5/n6，test n1/n4/n7）；schema 0 问题。
- 确定性检查：9 行硬报、17 行软报；软报均为“失败提示词与检查器词表不同”（如
  「只做到一半」「没有做完」），不是事实缺陷。盲评覆盖了 8 个硬报行并接受。
- 目标与参考正文相似度：max 0.458、mean 0.215；首句之后有人名 40/40；长度 90–128。
- 两行被删：`nr-n6-t05-up-ladder`（facts 状态块在服务巷检修口，动作在通道尽头，输入
  自相矛盾）、`nr-n7-t04-nono-answer`（「只完成一部分」没有可支持的具体写法，改两轮
  仍被判为添加未述内容）。

## Observation

运行时 facts 的「现在在」是回合结算前的位置。多个真实回合的动作文本描述了移动，但
结算没有记录位置变化：

- `n2-t03-lane-rest`：输入「我离开器材棚，回到服务巷…」被解析为 `move`，但
  `destination = shed`（起点），`positionSet` 仍是 shed。
- `n1-t04-yard-cross`：解析为 `move` 且 `destination = west_arcade`，但该回合所有
  point 都没有 `lu` 的 `positionSet`。
- `n1-t05/t07/t08`：移动子句落在 `communicate`/`assist`/`observe` 动作里，未被建模
  为移动，位置停在服务巷。

因此叙事 prompt 的 facts 会显示旧位置；本批正文只写结算支持的内容，不声明未结算的
到达。这些是语义/结算侧的真实缺陷，需另行汇报，不在数据侧修。

## Interpretation

- 真实回合 + prev 上下文可以批量生产：40/40 盲评接受，且与参考正文不相似，说明不是
  复述现有正文。
- 盲评对“新增微动作/占用/解释部分结果”非常敏感；这类内容在自然写作里常见，但在
  事实约束训练里会教模型编造。数据交付应保留这种严格度，而不是放宽检查器。
- 跨回合的价值需要 N91 做带/不带 `prev` 的消融才能证；本数据集提供了同一批行的两种
  视图（有 prev / 无 prev）。

## Conditions

单世界、单构建、无人工金标；每行一名作者 + 一轮盲评；test 按会话留出，只测同世界
跨回合泛化；5 行无结算结果，只练状态叙述。

## Principle

跨回合数据必须同时提供上下文与独立目标；用参考正文当目标会把“复述”误当“生成”。
盲评的拒绝理由应作为数据缺陷记录，而不是通过扩词表让检查器闭嘴。

## Artifacts

`artifacts/goal/narration-runtime-ctx/{rows.jsonl,check.py,merge.py,verification.json,README.md}`；
schema `artifacts/goal/pipeline/schemas/narration-runtime-ctx.json`。
