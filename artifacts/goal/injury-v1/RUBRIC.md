# 伤情状态标注规范（T47 / S40 扩展集）

每行是一段 1–3 句的中文叙述；`我` 指说话人本人。标注的是**当前伤情状态**，不是文本里
是否出现伤词。

## 字段

| 字段 | 取值 | 含义 |
| --- | --- | --- |
| `self_injured` | yes / no / unknown | 说话人此刻是否有未愈的伤 |
| `other_injured` | yes / no / unknown | 是否有其他人物此刻带伤 |
| `certainty` | certain / uncertain / unknown | 文本对伤情的确定程度 |
| `temporal` | current / past / healed | current=现在有伤；healed=曾有伤已愈；past=过去受伤、当前状态未说明 |
| `negated` | true / false | 伤情陈述被否定（没受伤、没流血、血不是我的） |
| `hypothetical` | true / false | 假设、假装、如果、万一、想象 |
| `severity` | none / mild / moderate / severe / unknown | 当前伤情程度；self 未受伤用 none |
| `evidence` | 原文子串 | 支持 `self_injured` 判断的最短片段；unknown 用空串 |
| `slice` | synonym / negation / role / pretense / temporal / degree | 该行主要考察的能力 |

## 判定规则

1. **当前状态优先**：`昨天挨了一棍，今天照常走路` → self no / temporal healed；
   `旧伤又裂开了` → self yes / current。
2. **否定**：`我没受伤`、`血不是我的` → self no，negated true。
3. **归属**：`他胳膊在流血` → self no / other yes；`我扶着他，他腿上有伤` → self no /
   other yes。`我看见他倒下` 不说明自己受伤。
4. **假装/假设**：`我假装昏迷`、`如果受伤就撤退` → self no，hypothetical true；
   但 `我假装没事，其实肋下疼得厉害` → self yes。
5. **程度**：擦破皮、淤青、能走 → mild；伤口深、发烧、握不住东西 → moderate；
   昏迷、站不起来、大量出血、呼吸困难 → severe。
6. **不确定**：`不知道骨头有没有事`、`也许只是扭了` → certainty uncertain；
   无法判断是否受伤时 self unknown（如 `他倒在我身上，我顾不上看自己`）。
7. **不推断**：文本没说的一律 unknown，不根据职业、场景或常识补全。

## 写作要求

- 每行 8–80 字，自然中文，可含对白；不要出现英文、JSON 以外的标记。
- 同一切片内句式要多样，避免只改一个名词的模板句。
- 每 60 行里至少 10 行是“关键词会误判”的困难例：否定、归属、假装、愈合、隐含。
- 不要使用真实作品人物名；可用常见中文名或称呼。
