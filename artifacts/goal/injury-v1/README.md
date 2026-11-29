# T47 伤情理解数据（S40 扩展）

360 条自然中文短叙述，六类能力切片各 60 条；标签是**当前伤情状态**，不是伤词是否出现。
用于 S40 的文本臂训练/开发，以及“结算结构化属性 vs 文本模型”的对照。S40 种子 76 条
（`injury-v0`）是模板句；本集是助手撰写的自然句，并由另一轮盲标复核。

## 文件

| 文件 | 内容 |
| --- | --- |
| `RUBRIC.md` | 标注规范 |
| `parts/*.jsonl` | 六个切片原始 60 条 |
| `injury-v1.jsonl` | 合并 360 条，含 `split`（train 300 / test 60） |
| `merge.py` | 合并、字段/证据/一致性校验、按切片哈希切分 |
| `agree.py` | 作者标签 vs 盲标复核的一致性 |
| `probe.py` | 关键词、关键词+否定、字符 n-gram 基线；切片留出 |
| `verify/input-*.jsonl` / `out-*.jsonl` | 盲标输入（仅 id+text）与输出 |
| `verify/agreement.json` / `probe.json` / `summary.json` | 结果 |

## 标签

`self_injured` yes/no/unknown；`other_injured` yes/no/unknown；`certainty`
certain/uncertain/unknown；`temporal` current/past/healed；`negated`、`hypothetical`
bool；`severity` none/mild/moderate/severe/unknown。`evidence` 是支持判断的原文子串。

分布：self yes 183 / no 168 / unknown 9；other yes 76 / no 268 / unknown 16；
temporal current 317 / past 16 / healed 27；severity none 168 / mild 65 / moderate 92 /
severe 21 / unknown 14。

## 核验

- `merge.py`：360 行、60/切片、字段枚举、evidence 子串、重复文本/ID、伤情-严重度
  一致性，0 problems。
- 盲标复核：另一轮标注只看 id+text，不看作者标签。一致率：self 0.986（355/360）、
  temporal 0.997、hypothetical 0.989、certainty 0.942、negated 0.919、severity 0.903、
  other 0.794。`other_injured` 的分歧主要是约定不同（没提别人时作者记 no、复核记
  unknown），不是事实冲突；5 条 self 分歧在 `verify/agreement.json` 列出并已人工裁定。
- 作者标签不是人工金标；`test` 60 条只用于本线评价，不用于按条修改实现。
- 近重复检查：test 与 train 的最大 4-gram Jaccard 0.25、均值 0.044；无近似重复。

## 基线（train 300 / test 60）

| 方案 | 3 类准确率 | 二分类准确率 |
| --- | --- | --- |
| 伤词关键词 | 0.550 | 0.569 |
| 关键词 + 否定/假装窗口 | 0.600 | 0.621 |
| 字符 n-gram + 逻辑回归 | **0.800** | **0.828** |

切片留出（训练其余五类、测试该类）平均 0.669：degree 0.867、synonym 0.833、
negation 0.717、pretense 0.583、temporal 0.583、role 0.433。规则在否定/假装/归属上
明显低于模型；模型在 role 切片仍失败，说明归属能力没有从其它切片迁移。

## 限制

- 句子短（8–80 字），没有长上下文；多人物长场景的归属仍未覆盖。
- `severity` 主观性最强（一致率 0.903），适合辅助头，不宜作硬标签。
- `other_injured` 的 unknown 约定需与 S40 侧统一。
- 未包含“危险感知”标签；S40 的 dangerKnown 仍需结构化条件或另建数据。
