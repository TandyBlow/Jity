# T52 语言表达：120 对，盲标删除 7 条不支持样本，保留 113

**Question.** 叙事不只缺完整正文，还缺“动作/环境/对话/反应/授权心理”分型的表达样本。
能否用结构化表示直接训练表达，而不依赖程序模板？

## Setup

- 120 对：动作、环境、对话、人物反应、授权心理各 24。
- `representation` 含 action/result/facts/dialogue/psych；`target` 68–114 字。
- 对话只允许引用给定原话；psych 只有 `authorized=true` 可写。
- 助手撰写，`validate.py` 检查字段/枚举/长度/重复；按 id 哈希 94 train / 26 test。

## Results

- 0 structure problems；原五类各 24；盲标 25 对后删除 7 条不支持样本，保留 113
  （dialogue 24、environment 23、psych 23、action 22、reaction 21）。
- 盲标 25 对：18 accept / 7 reject；问题 unsupported_action 4、new_fact 3、
  unauthorized_psych 1。被删样例：给“缝水囊”加了“含水试漏”，给“认出故人”加了
  “挑担姿势没变/一起熬过冬天”，给“包好镜片”加了“没敢抬头/后背的汗”。
- 样例（action）：潮汐簿泡水、只剩三张吸水纸、缺页夹在第七册封底 → 正文逐条落地，
  没有新增物件或对白。

## Observation

- 分型样本能直接测“给定表示是否被完整表达”：动作类看动作+结果，环境类看空间关系，
  对话类看原话，心理类看授权边界。
- 单参考；同一表示可以有多份合理正文，当前只能测“至少一种好写法”，不能测多样性。

## Interpretation

- 表达数据应与选择/规划分开：表示已经给定，模型只学措辞与组织。
- 对话与心理是权限边界的高风险区；下一批必须做“未授权心理/新增对白”的反例，否则模型
  会学会替所有角色补内心。

## Conditions

120 对、单参考、助手单轮标注；无盲标；未训练模型。

## Principle

表达训练的价值在于“表示→语言”的保真与分型，而不是段落长度。没有反例的表达集会让
模型把“写得好看”当成“可以新增”。

## Artifacts

`artifacts/goal/expression/{rows.jsonl,README.md}`；schema
`artifacts/goal/pipeline/schemas/expression.json`。T52。
