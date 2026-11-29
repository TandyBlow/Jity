# 危险理解（T51 batch 1）

120 条自然中文短叙述，六类切片各 20：显性威胁、隐含威胁、否定、假设、时间、程度。
标签是**当前对人身安全的威胁**，不是情绪、紧张感或任务难度。助手撰写，程序只校验
结构与 basis 子串。

## 格式

`{"id","text","danger":"none|low|moderate|high|imminent","target":"self|other|both|none","basis","slice"}`

- danger：none 无可信威胁；low 远/不确定；moderate 可信但可避；high 立即且可能受伤；
  imminent 正在发生或下一瞬不可避免。
- target：受威胁的人；none 用于无威胁。
- basis：支持判断的原文精确子串。

## 分布

danger none 34 / low 29 / moderate 27 / high 22 / imminent 8；target self 46 / other 26 /
both 14 / none 34。按 id 哈希 96 train / 24 test。

## 核验

- `pipeline/validate.py`：0 problems；六类各 20；basis 均为原文子串。
- 未做第二轮盲标；下一批抽 40 条复核，重点看 implicit/negated 切片。

## 与伤情数据的关系

伤情（`injury-v1`）回答“现在是否受伤”；危险回答“当前是否有威胁”。两者分开标注，
不互相推断；S40 的 `dangerKnown` 不应由伤情或场景常识补全。
