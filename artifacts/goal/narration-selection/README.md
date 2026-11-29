# T48 事实单位选择数据（v3 第 1 项，独立标注）

给叙事方向的 selection 子任务：每回合把 facts 切成单位，标 `keep/drop`，并给出保留单位
的规范化表述 `new`。对应 `data-request-narration-v3.md` 第 1 项（8+ 回/会话，200+ 回）。

## 格式

```json
{"id":"n1-t06-goggle-give-restrained","turn":"n1-t06-goggle-give","session":"n1",
 "action":"我把自己的护目镜摘下来递给林亦舟，让他先戴上。",
 "units":[{"id":"u01","kind":"action","text":"..."}, ...],
 "selected":["u01","u04"], "new":["护目镜到了林亦舟手里", "..."],
 "prose":"...", "source":"runtime-silver"}
```

- `units`：动作、结算、时间、地点、在场、物品、环境、任务八类；id 稳定。
- `selected`：本回合要写的单位 id；其余即 drop。
- `new`：与 selected 一一对应的规范化表述，尽量沿用单位原词。
- `prose`：可选参考正文；教师点为单参考。

## 来源

217 个回合，`labelSource` 分布：

| 来源 | 回合数 | 标签来源 |
| --- | --- | --- |
| authored | 56 | 助手按场景直接撰写选择 |
| assistant-independent | 161 | 助手只看 action/units/reference 独立选择，不看程序银标 |

按 2026-11-29 架构约束，早期按二字重合反推的银标只保留在 `rows-silver.jsonl` 作
**对照基线**，不进入训练答案。`rows.jsonl` / `turns.jsonl` 的 selected/new 全部为
独立语义标注。同一 `turn` 的多种风格变体保留在 `rows.jsonl`；`turns.jsonl` 每回合
只留一条。

## 第二轮独立选择（抽样 58 回合）

另两条子线程只看 action/units/reference 重选一遍：

| 子集 | n | 选中集合完全一致 | 平均 Jaccard |
| --- | --- | --- | --- |
| authored | 28 | 18 | 0.880 |
| assistant-independent | 30 | 9 | 0.757 |

选择目标本身有主观性；非作者场景（教师/运行时）更难，一致率更低。训练时应把选择标签
当噪声标签（多标注/软标签/一致性加权），不能当唯一金标。

银标与独立标注对齐（217 回合）：Jaccard 0.677，银标 precision 0.727、recall 0.921；
覆盖率法系统性多选（把“正文提到但可省”的单位也标 keep）。

字符 n-gram 探针只用 (action, unit)、按会话留出：unit F1 0.631，逐回合平均 F1 0.581；
keep-all 基线逐回合 F1 0.617。简单模型打不过全选，说明选择信号要么需要更强架构，
要么标签噪声太大；不能把该探针失败当成“选择不可学”。

## 文件

| 文件 | 内容 |
| --- | --- |
| `build.py` | 从 HEAD 快照构造，记录 `sourceCommit` |
| `rows.jsonl` | 全部回合（含风格变体，独立标签） |
| `turns.jsonl` | 去重后的每回合一条 |
| `rows-silver.jsonl` | 程序重合银标，仅作对照基线，不训练 |
| `summary.json` | 计数与来源 |
| `check.py` | 结构、selected/new 对齐、重复 id、空选择 |

## 限制

- 银标以“正文覆盖了哪个单位”反推，可能把作者有意省略的事实标成 keep；只作训练用。
- 教师点是单回合，不满足 8 回/会话；会话结构主要来自 n1/n2/w2 与新增撰写会话。
- 未做模型训练；价值待叙事侧把 `units/selected/new` 接入选择头后按 P/R 评价。
