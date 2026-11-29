# T46 正文事实一致性审查数据（结构基线）

> 2026-11-29 架构约束：程序规则不得承担开放语义理解与主观判断。本套受控行的标签来自
> `check_freetext` 结构检查器，只作**结构基线/对照**，不是开放语义审查的金标；语义
> 错误（因果、知识越权、未结算事件等）见 `prose-complex/`（T50）。

给叙事方向的 review 子任务（`data-request-narration-v3.md` 第 7 项）：给定回合 facts 与
一段正文，判断 `accept`/`reject`，指出被违反的事实 id 与问题类型。正负例各半目标 200+
对、困难负例 50+；本套超出该规模。

## 文件

| 文件 | 行数 | 内容 |
| --- | --- | --- |
| `rows.jsonl` | 714 | 受控注入，单缺陷；含 `violated`（结果类）与 `problems` |
| `real-rows.jsonl` | 112 | 七个适配器在 harbor 点上的真实输出，检查器标注 |
| `review-pairs.jsonl` | 714 | v3 审查格式（facts 带 id） |
| `review-pairs-real.jsonl` | 112 | 同上，真实输出 |
| `summary.json` / `check.json` / `real-summary.json` / `review-summary.json` | — | 计数与核验结果 |
| `build.py` / `build_real.py` / `check.py` / `export_review.py` | — | 构造、独立核验、导出 |

## 审查格式

```json
{"id":"synth-harbor-t001-wrong_actor","pointId":"synth-harbor-t001",
 "facts":[{"id":"action-0","kind":"action","text":"周砚包扎伤口"}, ...],
 "prose":"林鸥包扎伤口，鞋底全是泥。...",
 "label":"reject","types":["归属错"],"violated":["result-0"],
 "defectType":"wrong_actor","source":"<factsText>"}
```

`types` 取值：`未结算动作`、`归属错`、`结果矛盾`、`新增事实`、`元数据`、`无依据复述`、
`长度不合格`。`violated` 只对结果类缺陷给出事实 id；新增内容与无依据复述没有单一被违反
事实，留空。

## 受控部分（714）

源正文为 69 条 4B 教师正文 + 45 条助手正文，全部先过 `check_freetext`。每点注入一种缺陷，
再用同一检查器核验；只有检查器恰好报出该缺陷、且不报其它问题的行才保留（714/782）。
`check.py` 重新逐行核验：714 行、114 点、0 不一致。

| 类型 | 行数 | 注入方式 | 核验 |
| --- | --- | --- | --- |
| accept | 114 | 原正文 | 检查器 0 问题 |
| result_missing | 55 | 删去绑定结果的句子 | `result_unbound` |
| wrong_actor | 109 | 把结果句主语换成同场另一人 | `result_unbound` |
| invented_name | 112 | 在首句接一个不在 facts 的人名从句（4 种句式） | `invented_name` |
| invented_number | 113 | 在首句加一个不在 facts 的分钟数（4 种句式） | `invented_number` |
| contradiction | 48 | 在成功结果句尾加失败短语（4 种） | `success_with_failure_cue` |
| metadata | 49 | 在成功句尾加 `（达到目的）` | 检查器 0 问题 + 括号规则 |
| low_grounding | 114 | 追加一句与 facts 无二字重合的泛语（4 种） | `low_grounding_sentence` |

困难负例 = `result_missing` + `wrong_actor` = 164，均为“只差一处未结算/归属”。

## 真实部分（112）

`eval-{A2,A,B,S1,C,H,M}-harbor.jsonl` 七臂 × 16 点；检查器标注，多标签保留。
60 accept / 52 reject；类型：长度 42、未结算 35、无依据 16、新增事实 2。真实失败集中在
长度与结果绑定，与 T45 的失败类型一致；没有 invented_name。

雪站（T45）与 n3 的输出不进入本套，避免污染封存测试。

## 使用建议

- 按 `pointId` 分组切分训练/开发；真实部分可按 `arm` 留一臂，检验跨臂泛化。
- 正负例都保留：review 模型不能只学“见到括号就拒绝”。
- 受控缺陷是注入的，句式有限；它训练的是结构核对能力，不等于开放语义审查。评价必须
  同时看真实臂输出与未见世界，不能只报受控集的准确率。
- 本套标签来自程序检查器，属于结构约束核验，适合做 review 的基线或辅助头；语义层面的
  错误（因果错、语气错、人物动机错）不在标签范围内。

## 复现

```bash
cd /d/others/Jity
PYTHONUTF8=1 python -X utf8 artifacts/goal/prose-defects/build.py
PYTHONUTF8=1 python -X utf8 artifacts/goal/prose-defects/build_real.py
PYTHONUTF8=1 python -X utf8 artifacts/goal/prose-defects/check.py
PYTHONUTF8=1 python -X utf8 artifacts/goal/prose-defects/export_review.py
```
