# T50 自然复杂错误审查数据

120 对 (facts, prose)：60 accept + 60 reject。reject 含五类自然错误各 12 条：因果、
归属、否定、知识越权、未结算事件。与 T46 的模板注入不同，这里的错误由助手写成“读起来
像正文、但有一处语义错”的段落，不是替换词或括号标签。

## 格式

`{"id","facts":[{id,text}],"prose","label":"accept|reject","types":[causal|attribution|negation|knowledge_overreach|unsettled_event],"violated":[fact ids],"explanation"}`

## 核验

- `pipeline/validate.py`：0 problems；60/60，五类各 12。
- 未做第二轮盲标；下一批对 60 条 reject 做独立复核，报分类型 rejectR/acceptR。
- 事实 4–8 条、正文 60–220 字；无真实作品人物。

## 用途

语义审查模型/奖励模型的训练与分类型评价；不再用 `check_freetext` 生成标签。T46 的
受控行只保留为结构基线。
