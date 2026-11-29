# 危险理解（T51 batch 1+2）

160 条自然中文短叙述，六类切片各 20（前 120 条）：显性威胁、隐含威胁、否定、假设、
时间、程度；第二批 40 条专补 high/imminent。
标签是**当前对人身安全的威胁**，不是情绪、紧张感或任务难度。助手撰写，程序只校验
结构与 basis 子串。

## 格式

`{"id","text","danger":"none|low|moderate|high|imminent","target":"self|other|both|none","basis","slice"}`

- danger：none 无可信威胁；low 远/不确定；moderate 可信但可避；high 立即且可能受伤；
  imminent 正在发生或下一瞬不可避免。
- target：受威胁的人；none 用于无威胁。
- basis：支持判断的原文精确子串。

## 分布

danger none 34 / low 29 / moderate 33 / high 36 / imminent 28；target 前 120 条为
self 46 / other 26 / both 14 / none 34。按 id 哈希约 131 train / 29 test。

## 核验

- `pipeline/validate.py`：0 problems；六类各 20；basis 均为原文子串。
- 盲标抽样 30 条：danger 完全一致 17/30、相邻档以内 29/30；target 20/30。
  档位边界（low/moderate）是主要分歧；imminent 已补到 28 条。

## 与伤情数据的关系

伤情（`injury-v1`）回答“现在是否受伤”；危险回答“当前是否有威胁”。两者分开标注，
不互相推断；S40 的 `dangerKnown` 不应由伤情或场景常识补全。
