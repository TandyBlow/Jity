# 开放行动解析（T49 batch 1）

120 条自然中文 TRPG 输入与完整结构化行动标注。标签由助手撰写，不是程序规则抽取；
覆盖复合行动、条件、否定、指代、隐含目标与意图变化。

## 格式

`{"id","text","actions":[{actor,verb,target,item,location,conditions[],negated,hypothetical,reference,implicitGoal,intent,span}],"compound":bool}`

- `actions`：一句话里的每个可执行行动一项；`compound=true` 表示多行动。
- `conditions`：条件短语；`reference`：代词/省略指向的先行词。
- `implicitGoal`：说话人未直说但可推断的目的；`intent`：new/continue/change/cancel。
- `span`：该行动在原文中的精确子串。

## 计数与切分

120 行 / 194 个行动；compound 40；条件 25、否定 25、指代 25、意图变化 20。
按 id 哈希 97 train / 23 test。

## 核验

- `pipeline/validate.py`：0 problems；span 均为原文子串，compound 与 action 数一致，
  否定/假设标记有对应语言线索。
- 未做第二轮独立标注；本批先作训练种子，分歧核验在下一批补。

## 缺口

`intent` 分布 new 171 / change 20 / continue 3 / cancel 0；cancel/continue 明显不足，
下一批专补 40 条“改口/取消/继续”与 40 条多行动嵌套。
