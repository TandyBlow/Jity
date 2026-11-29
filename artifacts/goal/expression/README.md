# 语言表达（T52 batch 1）

113 对“结构化表示 → 自然中文正文”。原 120 对五类各 24；盲标复核 25 对时发现 7 条
target 含未被表示支持的动作/事实或未授权心理，已移入 `rejected-blind.jsonl`，不进入
训练。剩余：dialogue 24、environment 23、psych 23、action 22、reaction 21。

## 格式

`{"id","representation":{action,result,facts[],dialogue[{speaker,text}],psych[{text,authorized}]},"target","style","kind"}`

- `kind`：action / environment / dialogue / reaction / psych。
- `psych` 只有 `authorized=true` 时可写进正文；其他角色的内心不得擅自补写。
- `dialogue` 是允许引用的原话；target 不得新增对白。
- `target` 60–220 字（本批实际 68–114）。

## 计数与切分

113 对；按 id 哈希 88 train / 25 test。`validate.py` 0 problems。

## 核验与缺口

- 结构校验：字段、枚举、长度、重复。
- 盲标 25 对：18 accept / 7 reject，问题为 unsupported_action 4、new_fact 3、
  unauthorized_psych 1；已删除 7 条。说明“表示→正文”很容易多写一个动作或一句心理，
  下一批要把这条当主要负例来源。
- 表示与正文的对应关系是单参考；同一表示可有多份合理正文，下一批补第二参考。
