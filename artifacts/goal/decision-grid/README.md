# 角色自主决策条件矩阵（T49 batch 1）

24 个场景 × 5 种条件变体 = 120 行。同一场景与同一玩家意图下，改变人格、理智、任务、
知识、经历，标注接受/调整/犹豫/拒绝/延迟及理由。标签由助手撰写，不是程序判定。

## 格式

`{"id","scenario","input","condition":{personality,sanity,tasks,knowledge,experience},"decision","reason","affectedGoal"}`

`decision`：accept / adjust / hesitate / refuse / delay。

## 计数与切分

24 场景 × 5 = 120；每个场景的 5 行共用同一 `input`，且五种 decision 各出现一次。
按 scenario 分组哈希 95 train / 25 test（同场景不跨切分）。

## 核验

- `pipeline/validate.py`：0 problems。
- 独立检查：24 个场景的 input 各自唯一；每个场景恰含五种 decision。
- 未做第二轮条件-决策一致性标注；下一批抽 30 行盲标比对。

## 用途

直接测“同输入、不同条件”的条件敏感性；训练时按 scenario 分组切分，避免同场景泄漏。
