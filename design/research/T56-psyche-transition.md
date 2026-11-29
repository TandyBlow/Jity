# T56 人格/理智变化：170 行，盲标 update 30/30；补负向后幅度仍不可学

**Question.** 人格与理智变化长期由程序规则或成功率代理；能否用独立标注给出“是否更新、
更新多少、是否持续/恢复”的判断数据，并验证其可复核性？

## Setup

- 首批 120 行，五类各 24：change、no_change、error_update、persistence、recovery；
  第二批 50 行专补负向（30 neg_small、20 neg_large），5 个新角色。
- 共 170 行、17 个角色；按角色分组 110 train / 60 test。
- 每行给 baseline（人格/理智/关系）、事件、判断（sanityDelta、人格/关系变化、update、
  理由）。数值范围按用户 2026-11-29 的设计表：正常失败 0；预期危险 0~-2；突发严重
  威胁 -3~-8；目睹重大死亡 -10~-25； relief +3~+10；恢复 +1~+3。
- 助手撰写；`pipeline/validate.py` 0 problems；update yes 48 / no 72。

## Results

- 盲标 30 行（每类 6）：update 30/30 一致；sanityDelta exact 22/30、±2 以内 29/30；
  人格是否变化 30/30 一致。
- 分歧集中在幅度：-3 vs -1、-5 vs -4、-10 vs -15、+3 vs +2；方向和“是否更新”稳定。
- 字符探针（按角色留出）：update acc 0.767 / F1 0.708，多数类 0.600；sanityDelta
  回归 MAE 1.84，均值基线 1.74（没有学到）。**是否更新可学，精确幅度不可学。**
- 区间标签（zero / neg_small / neg_large / positive）：首批 acc 0.800 vs 0.600，
  macro-F1 0.438，只预测 zero/positive。补 50 条负向后（分布 72/30/39/29），逻辑
  回归 acc 0.567 / macro-F1 0.429，GBM 0.483 / 0.375；**平衡并没有带来提升**。
- 负向 20 条盲标：bin 16/20 一致；分歧在 -4/-5 边界与死亡事件幅度（作者 -20/-22，
  盲标 -8/-10）。幅度应按区间 + 不确定度使用；精确 delta 不是可靠目标。
- 补 `eventType`（death/severe_threat/injury/expected_danger/failure/loss/relief/
  recovery/isolation/neutral/other，助手标注 170 行）。区间探针：text-only acc 0.633 /
  macro-F1 0.447；text + eventType acc **0.867** / macro-F1 **0.783**。**幅度不是标签
  噪声，是输入表示缺了事件类型**；S49 的 severity 头接近机会水平，原因是没有事件类型
  输入，不是数据不可学。精确 delta 仍不可回归；区间 + 事件类型可用。

## Observation

- “是否更新”比“更新多少”更可复核；幅度需要区间标签或软标签，不宜当精确回归目标。
- error_update 切片让模型学习拒绝“戏剧性但不成比例”的更新；这类负例在旧数据里缺失。
- persistence/recovery 切片覆盖“事件后仍受人格支配”和“安全环境缓慢恢复”，不是一次性
  重置。

## Interpretation

- 人格/理智数据应分两层：离散判断（update yes/no、人格是否变）与幅度区间（0、-1~-3、
  -4~-8、-10~-25、+1~+3）。精确 delta 只作辅助。
- 训练时程序只执行数值更新与范围校验；语义判断由模型给出，不能用规则兜底。

## Conditions

120 行、助手单轮标注 + 30 行盲标；场景为合成；未训练模型；角色/事件仍偏短。

## Principle

理智/人格变化的关键不是“给一个数”，而是判断该不该变、变的是人格还是状态、是否持续
或恢复。把幅度当唯一标签，会把分歧误当模型错误。

## Artifacts

`artifacts/goal/psyche-transition/{rows.jsonl,README.md}`；schema
`artifacts/goal/pipeline/schemas/psyche-transition.json`。T56。
