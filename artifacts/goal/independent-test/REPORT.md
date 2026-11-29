# 独立叙事测试集（雪站）

状态：已合并，8 条。两名写手互不可见，各写 4 条；合并只做拼接与校验，未改写任何点或参考。

## 来源
- agent-A：snow-A-p1..p4（铲雪、检查缆绳、启动发电机、包扎冻伤）
- agent-B：snow-B-p1..p4（发信号弹、修闸门、搜寻背包、拉缆车）

## 点与动作覆盖
| id | actor | action | outcome | 参考长度 |
|---|---|---|---|---|
| snow-A-p1 | 岑野 | 铲雪 | 没有成功 | 101 |
| snow-A-p2 | 老葛 | 检查缆绳 | 达到目的 | 93 |
| snow-A-p3 | 小满 | 启动发电机 | 只完成一部分 | 114 |
| snow-A-p4 | 罗晴 | 包扎冻伤 | 达到目的 | 114 |
| snow-B-p1 | 罗晴 | 发信号弹 | 达到目的 | 110 |
| snow-B-p2 | 老葛 | 修闸门 | 只完成一部分 | 115 |
| snow-B-p3 | 小满 | 搜寻背包 | 没有成功 | 104 |
| snow-B-p4 | 岑野 | 拉缆车 | 达到目的 | 112 |

动作覆盖 8/8：铲雪、检查缆绳、启动发电机、包扎冻伤、发信号弹、修闸门、搜寻背包、拉缆车。points.jsonl 与 refs.jsonl 的 id 集合一致且互不重复。

## 检查器输出
```
$ cd /d/others/Jity && PYTHONUTF8=1 python -X utf8 artifacts/goal/independent-test/check_set.py
{"points": 8, "problems": [], "maxRatio": 0.284, "maxSpan": 10}
```
problems 为空；泄漏 maxRatio 0.284、maxSpan 10（阈值 maxSpan < 20，对照 synth-points、teacher-checked、me-teacher batch1-3、cross-world）。check_freetext 逐点通过：结果绑定、grounding ≥0.2、无虚构人名/数字、长度 60-500、参考无阿拉伯数字。写手目录单独运行时 check_set.py 会报 actions:[...]，因为 ACTIONS 是全局 8 动作断言而单目录只有 4 条；合并到根目录后通过，不是数据缺陷。

## sft.jsonl
8 行，字段 id/prompt/target。prompt 用 `artifacts/goal/narration-teacher/build_sft.py` 的 TEMPLATE.format(actor=<playerLine 中的 actor>, facts=facts_of(point)) 生成，target 为参考正文；build_sft.py 未修改。

## 测试专用声明
本集只用于评价，从未参与任何训练；写手与合并评审均未据其逐条修改实现。开发中反复使用的旧测试集不得继续充当独立泛化评价集；如需迭代应重建未参与开发的新测试集。

## 文件
- `artifacts/goal/independent-test/points.jsonl`（8 点）
- `artifacts/goal/independent-test/refs.jsonl`（8 参考）
- `artifacts/goal/independent-test/sft.jsonl`（8 prompt/target）
- `check_set.py` / `score_arms.py`
