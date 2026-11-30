# T103 伤情归因增补：跨世界 self +3 点、other −3、severity −3，无实质增益

**Question.** T47/T55 的 role、temporal 切片弱。补 40 条针对 role/temporal/negation/
pretense 的新世界数据，能否提升 T55 跨世界指标？

## Setup

- 数据：60 条（高原牧场/海岛渔村各 30）：role 16、temporal 16、negation 14、
  pretense 14；40 train / 20 dev；标签同 injury-v1；evidence 为原文子串。
- 审计：12 条独立盲审，初判 10–11/12（两名审计员对一行有分歧）。被指出的
  inj103a-011 是真实错误：愈合伤被标 `self_injured=yes, severity=mild`，而 T47
  的 27 条 healed 行全部是 `no/none`；已修正为 `no/none`，修正后 **12/12** 符合
  约定。另一条是分类约定（反事实切片不在 schema，保留为 pretense）。
- 探针：char TF-IDF + 每标签逻辑回归；训练 T47 train（+ 新 40 条），测试 T47 留出
  60 与 T55 跨世界 60（test-only）。

## Results（T55 跨世界准确率）

| 标签 | base | +新数据 | 差 |
| --- | --- | --- | --- |
| self_injured | 0.717 | 0.750 | +0.033 |
| other_injured | 0.217 | 0.183 | −0.033 |
| certainty | 0.883 | 0.883 | 0 |
| temporal | 0.950 | 0.950 | 0 |
| negated | 0.933 | 0.950 | +0.017 |
| hypothetical | 0.900 | 0.917 | +0.017 |
| severity | 0.650 | 0.617 | −0.033 |

- T47 留出略升（self 0.783→0.817、temporal 0.90→0.933），说明数据在分布内可学。
- T55 跨世界只有 self +3 点（n=60，噪声内）；other 仍在约定混淆的 0.2 附近；
  severity 反降。没有实质跨世界增益。

## Observation

- 瓶颈不是行数：other_injured 是标签约定问题（T55 已注明），severity 需要不同
  表示（严重度不是词面可分）。
- 新增数据对分布内有用，对跨世界迁移几乎无效；这与此前 NPC/决策的结论一致。

## Interpretation

- 该批作为分布内训练/dev 数据（40/20）可用；不要预期跨世界提升。
- 下一步优先对齐标签约定（other_injured）或换表示（结构化角色/部位特征），
  而不是继续加同类行。
- 审计中的分类约定分歧应在 schema 中显式定义（是否允许 counterfactual 切片）。

## Conditions

助手撰写、结构校验、12 条助手审计；探针为 scikit-learn；T55 为 test-only。

## Principle

数据量不是跨世界瓶颈的证据要用“加数据前后同测试集”来量；本次前后差异在噪声内，
结论应写成“无实质增益”而不是“有提升”。

## Artifacts

`artifacts/goal/injury-extra/{README.md, rows.jsonl, check_t103.py, probe_add.py,
probe-add.json, audit-sample.jsonl, audit-out-1.jsonl, audit-out-2.jsonl}`。T103。
