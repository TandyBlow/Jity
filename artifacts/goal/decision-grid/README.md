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
- 盲标抽样 30 行（6 场景 × 5）：decision 30/30 完全一致；条件矩阵可复现，不是随机标签。
- 字符 n-gram 探针（按场景留出）：全条件 acc 0.80 / macro-F1 0.79；只用 input 0.20，
  多数类 0.20，条件打乱训练 0.24。决策确实由条件向量驱动，且可用小模型解码。

## 用途

直接测“同输入、不同条件”的条件敏感性；训练时按 scenario 分组切分，避免同场景泄漏。
