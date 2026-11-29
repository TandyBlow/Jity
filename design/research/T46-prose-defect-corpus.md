# T46 正文审查数据：714 受控对 + 112 真实对（结构基线）

> 2026-11-29 架构约束后定位：受控标签由 `check_freetext` 程序检查器生成，只作结构
> 核对基线/对照，不构成开放语义审查金标；自然复杂错误数据见 T50 `prose-complex/`。

**Question.** 叙事方向 v3 请求第 7 项要 (facts, prose) 审查对：accept/reject、被违反事实
id、问题类型；200+ 对、正负各半、50+ 条“只差一处归属或未结算动作”的困难负例。能否用已
核验正文与真实臂输出构造到该规模，并保证每条标签可复核？

## Setup

- 底稿：69 条 4B 教师正文 + 45 条助手正文，全部已过 `check_freetext`（114 点）。
- 受控注入：每点一种缺陷，共六类（未结算、归属、新增事实、结果矛盾、元数据、无依据复述）。
  保留条件：检查器恰好报出该缺陷且不报其它问题；原正文作为 accept 行。
- 真实输出：A2/A/B/S1/C/H/M 七臂在 harbor 16 点上共 112 条，检查器多标签标注。
- 导出：facts 按 `action-* / result-* / fact-*` 编号；结果类给出 `violated` id。
- 独立核验：`check.py` 重跑检查器，逐行比对标签。

## Results

**受控（714 行，114 点）**

| 类型 | 行数 | 核验问题 |
| --- | --- | --- |
| accept | 114 | 无 |
| result_missing | 55 | result_unbound |
| wrong_actor | 109 | result_unbound |
| invented_name | 112 | invented_name |
| invented_number | 113 | invented_number |
| contradiction | 48 | success_with_failure_cue |
| metadata | 49 | 无（括号规则单独核验） |
| low_grounding | 114 | low_grounding_sentence |

- 困难负例 164（result_missing + wrong_actor），全部只错一处归属/结算。
- `check.py`：714 行、114 点、0 不一致；原正文全部 0 问题。
- 注入句式各 4 种，按 pointId 稳定选择；数字/人名先从 facts 中排除，避免与源冲突。

**真实（112 行）**

60 accept / 52 reject。类型：长度 42、未结算 35、无依据复述 16、新增事实 2。真实错误
集中在“太短”和“结果没绑定”，与 T45 雪站的失败类型一致；真实输出没有 invented_name。
C 臂 16/16 通过，A2/A 0/16，M 4/16。

## Observation

- 受控集的负例分布是设计出来的（六类均衡），真实集的负例分布是模型实际犯的错（长度与
  绑定占 77/52 行次的多标签计数）。两者不能互相替代：只训受控集会低估长度问题，只训
  真实集会缺少否定/编造/元数据等稀有类。
- `metadata` 类（正文出现 `（达到目的）`）是运行时投影泄漏到正文，检查器不报，本套用
  确定性括号规则核验；真实 harbor 输出只有 1 条，受控集补到 49 条。
- 归属负例把结果句主语换成同场另一人，原主语仍可能出现在其他句；这类负例迫使模型看
  “谁完成了这个结果”，不能靠“人名是否出现”判断。

## Interpretation

- 规模与困难负例数达到 v3 请求；格式按请求给出 facts id 与问题类型，可直接并入叙事侧
  的 review 训练。
- 受控缺陷句式有限，模型可能学到注入痕迹；真实 112 条是对照，也是评价集的一部分。
  但不能把受控集准确率当作开放语义审查能力。
- 标签来自程序检查器，属于结构约束；因果、动机、语气等语义错误不在覆盖内，需另建
  人工/教师标注。

## Conditions

114 个开发点（harbor/mistport 体系），非新世界；单参考底稿；真实输出为单次生成。
雪站与 n3 输出未进入本套。

## Principle

审查数据要同时有“设计好的缺陷分布”和“模型真实犯的错”；只报受控集通过率会掩盖长度、
绑定这类高频真实失败。困难负例必须只错一处，才能测定位而非整体拒绝。

## Artifacts

`artifacts/goal/prose-defects/{rows.jsonl, real-rows.jsonl, review-pairs.jsonl,
review-pairs-real.jsonl, build.py, build_real.py, check.py, export_review.py, README.md,
summary.json, check.json, real-summary.json, review-summary.json}`。T46。
