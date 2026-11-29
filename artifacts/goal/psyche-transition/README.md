# 人格/理智变化判断（T56 batch 1）

120 行，五类各 24：变化、无变化、错误更新、持续影响、恢复。12 个角色各 10 行，按角色
分组切分 60 train / 60 test。助手撰写；程序只校验范围/枚举/切分。

## 格式

`{"id","character","baseline":{personality,sanity,relationships},"event","judgment":{sanityDelta,personalityChange,relationshipChange,update,reason},"slice"}`

- `sanityDelta`：正常失败 0；预期危险 0~-2；突发严重威胁 -3~-8；目睹重大死亡 -10~-25；
   relief +3~+10；安全环境缓慢恢复 +1~+3。
- `update`：yes/no；no 用于“事件很响但不到阈值”“错误归因”“瞬间重置”。
- `slice`：change / no_change / error_update / persistence / recovery。

## 计数与核验

- update yes 48 / no 72；delta -20..+6；五类各 24。
- 盲标 30 行：update 30/30 一致；delta exact 22/30、±2 以内 29/30；人格是否变化
  30/30 一致。方向稳定，幅度边界有分歧。
- 字符探针（按角色留出）：update acc 0.767 / F1 0.708，多数类 0.600；delta 回归
  MAE 1.84，均值基线 1.74。**是否更新可学，精确幅度不可学**。
- 区间标签（zero / neg_small -1~-4 / neg_large ≤-5 / positive）：acc 0.800 vs
  多数类 0.600，但 macro-F1 只有 0.438；模型只预测 zero/positive，漏掉 18/120 的负向
  事件。分布 72/9/9/30 严重偏斜，幅度问题首先是数据平衡，不是模型。

## 用途

训练“是否更新/更新多少”的判断头；程序只执行数值更新与范围校验，不判断该不该变。
`error_update` 行可作“拒绝不合理更新”的负例。
