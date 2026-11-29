# 语言表达（T52 batch 1）

120 对“结构化表示 → 自然中文正文”。五类各 24：动作、环境、对话、人物反应、授权心理。
标签（表示与正文）由助手撰写；不是程序模板或词表生成。

## 格式

`{"id","representation":{action,result,facts[],dialogue[{speaker,text}],psych[{text,authorized}]},"target","style","kind"}`

- `kind`：action / environment / dialogue / reaction / psych。
- `psych` 只有 `authorized=true` 时可写进正文；其他角色的内心不得擅自补写。
- `dialogue` 是允许引用的原话；target 不得新增对白。
- `target` 60–220 字（本批实际 68–114）。

## 计数与切分

120 对，五类各 24；按 id 哈希 94 train / 26 test。`validate.py` 0 problems。

## 核验与缺口

- 结构校验：字段、枚举、长度、重复。
- 未做第二轮盲标；对话是否只用了给定原话、心理是否都授权，需要下一批独立复核。
- 表示与正文的对应关系是单参考；同一表示可有多份合理正文，下一批补第二参考。
