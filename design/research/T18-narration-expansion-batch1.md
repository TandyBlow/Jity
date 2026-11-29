# T18 叙事扩充：6 个新真实点 + 3 个第二参考，N16 检查器 0 problems

**Question.** 除了现有 20 个 gold，能否为没有参考正文的真实 point 主动写出可训练、
可核验的自然叙事？结果约束与选择策略能否同时满足？

**Setup.** 从 `pairs.jsonl`/`inputs.jsonl` 的 59 个无 gold、带结果、非冻结场景的 point
中，选 6 个结果行完整的点：法律失败、挥拳失败、询问失败、部分推动、交还/等待、观察。
按 N16 schema 写子句与来源片段；delta 风格：写新事件与相关状态，省略未变化的场景事实。
`check_batch1.py` 跑 N16 检查器。

**Results.**

| point | 事件 | 子句 | 省略 | 字数 |
| --- | --- | --- | --- | --- |
| s06-legal-failure:0 | 递电台被拒/法律失败 + 诺诺部分 | 4 | 5 | 189 |
| s10-strike:0 | 挥拳未成功 | 4 | 3 | 220 |
| s11-task-ask:0 | 问立场与规则未成功 | 5 | 3 | 229 |
| s07-partial:0 | 推箱只完成一部分 | 4 | 3 | 242 |
| s15-handback:0 | 原地等待/交还 | 4 | 2 | 234 |
| s02-act-observe:0 | 观察，诺诺不行动 | 4 | 3 | 193 |

- **检查器 0 problems**：每条结果都在带角色/动作/结果线索的子句里；引用的每个事实属性
  都被覆盖；没有编造人名/数字。
- 均值 4.17 句/point、省略 3.17 条事实、218 字/point；来源拼接 → 子句的 verbatim
  相似度 0.839（gold 20 是 0.812，口径接近）。
- 覆盖了 gold 里较少的失败/部分/交还结果类型。

**Batch 2（第二参考）.** 给 3 个已有 gold、结果完整的点写第二份表达（同事实、不同合并/
顺序）：

| point | 子句 | 省略 | 字数 |
| --- | --- | --- | --- |
| s08-joint-move:2 | 9 | 0 | 283 |
| g8-t2-move-shed:0 | 8 | 0 | 302 |
| s09-confront:1 | 11 | 0 | 367 |

28 条子句，0 problems；均值 9.33 句/point、317 字、verbatim 0.852。A 参考 6–8 句、
B 8–11 句，覆盖同一事实集的不同组织；用于多参考训练/评价，不是新事实。

**Batch 3（新 delta 点）.** 4 个新点，补三种动作与一个无玩家动作点：

| point | 内容 | 子句 | 省略 | 字数 |
| --- | --- | --- | --- | --- |
| s04-act-wait:0 | 按枪声间隔估算时间，失败 | 3 | 9 | 96 |
| s09-confront:0 | 示意不介入、从对峙两人中间穿过，失败 | 5 | 3 | 209 |
| g8-t3-talk-lin:0 | 问脚踝与蓝布带，秦越未答、提问部分完成 | 8 | 0 | 328 |
| g8-t2-move-shed:3 | 无玩家动作：芬格尔/秦越各查看，均部分 | 3 | 11 | 94 |

19 条子句，0 problems；均值 4.75 句/point、182 字、verbatim 0.881。三批合计 13
个参考、72 条子句；跨批有 6 条子句文本重复（7 次多余出现，均来自 batch1–2 的同场景
事实复述），计数曝光前需去重。

**Data defect.** 20 输入 bundle 里有些 `:1` 点的 `resultLines` 被截断（例如
`s01-act-move:1` 的结果以“林亦舟在西回廊的”结束），无法写有依据的参考。batch 1 避开了
这些点；它们应从 evidence 的完整回合重新生成后再用，不能直接进训练。

**Interpretation.**
- 新叙事训练数据可以主动生产：每个真实点约 4 条 delta 子句，结果覆盖由构造保证；
  与 20 个 gold 的 7.6 句/point 相比更短，适合 delta/选择训练。
- 这批 6 点补的是失败、部分、交还、观察等结果形态；下一批应优先补不同场景与不同人物，
  并继续避开截断点。
- 单标注者（本会话）手写；需要第二标注者/人工读评才能当质量金标。

**Conditions.** 6 个点、一个 20 输入会话、单标注者；delta 风格；N16 检查器 0；
未做人工盲评；不是 sc01-08 冻结场景。

**Artifacts.** `artifacts/goal/narration-expansion/{batch1.json, batch2.json,
batch3.json, check_batch1.py, check_batches.py, README.md, fragments.txt,
fragments2.txt, gold_fragments.txt, batch3_fragments.txt}`。T18。
