# 任务演化（T53 batch 1）

8 个会话 × 8 回合 = 64 行。标注跨回合任务达成、子任务生成、多条件目标、协作与失败后
计划调整。助手撰写，程序只校验结构与切分。

## 格式

`{"id","session","turn","taskId","goal","conditions":[{label,state}],"event","result","newSubtasks":[{goal,owner,reason}],"planChange","collaboration"}`

`result`：achieved / partial / failed / blocked；`conditions.state`：satisfied / open /
failed。

## 计数与切分

64 行、8 会话、每会话 ≥4 个任务；result：achieved 28 / partial 18 / failed 11 /
blocked 7。按 session 哈希 56 train / 8 test。

## 核验

- `pipeline/validate.py`：0 problems；turns 1–8 唯一。
- 人工抽查条件-结果一致：achieved 行条件全满足；failed/blocked 行至少一项失败或阻塞。
- 盲标 24 行：result 与 newSubtasks/planChange/collaboration 24/24 accept。

## 缺口

仅 8 会话、测试 8 行；没有盲标；协作多为单一帮助者。下一批扩 30 会话并补“多角色
同时推进不同子任务”的案例。
