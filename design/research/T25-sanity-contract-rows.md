# T25 理智更新契约集：33 条真实有效 + 231 条程序构造违规，验证器 0 误判

**Question.** 理智更新有明确的契约（值集合必须等于刚发生人格变化的角色集合、整数
0–100、不得重复）。能否把“错误更新”做成程序可验证的训练/守卫数据，而不是靠教师？

**Setup.** 从 T21 的 33 个真实重算事件取有效行；每条按单规则变异生成 7 条违规：
`no_personality`、`missing_owner`、`out_of_range`（−1 与 101）、`non_integer`、
`duplicate_owner`、`extra_owner`。`check.py` 独立实现产品 `readSanityValues` 的
校验规则并重推每条标签。

**Results.**

| 指标 | 数值 |
| --- | --- |
| 行 | **264**（33 有效 / 231 违规） |
| 违规分布 | no_personality 33、missing_owner 33、out_of_range 66、non_integer 33、duplicate_owner 33、extra_owner 33 |
| 验证器与标签不一致 | **0** |

- 标签完全由程序构造 + 独立校验，不依赖教师，也不依赖旧系统判断。
- 有效行的值是真实运行里的恒等重算；违规行只破坏结构规则，不涉及“该不该变”的语义。

**Interpretation.**
- 这是“错误更新”方向的第一份可训练守卫数据：可训练分类器在写状态前拒绝越界/缺项/
  重复/无上游人格变化的理智更新，也可直接作为回归夹具。
- 它不能教“何时变、变多少”；值与策略仍需 T22 教师种子或真实压力运行。
- 与 T21/T22 组合后，理智职责已有：真实分布、教师正向种子、契约违规负例三类数据。

**Conditions.** 单世界、33 个源上下文、纯程序变异；未训练模型，未做人工读评。

**Principle.** 凡是有明文契约的职责，先做程序构造的正/负例集与独立验证器；这类数据
可复现、可审计，不需要教师，也不应等真实运行积累。

**Artifacts.** `artifacts/goal/sanity-contract/{build.py, rows.jsonl, check.py,
summary.json, README.md}`。T25。

**Correction（S35/T30，2026-11-29）.** S35 已允许理智独立变化；本集的
`no_personality` 违规行降级为历史夹具。当前契约见 T30（只保留数值/归属/重复约束）。
