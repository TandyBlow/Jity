# 人格/理智变化判断（T56 batch 1+2）

170 行：首批 120 行五类各 24（12 角色 ×10），第二批 50 行专补负向（5 个新角色 ×10：
30 条 neg_small、20 条 neg_large）。按角色分组 110 train / 60 test。助手撰写；程序只
校验范围/枚举/切分。

## 格式

`{"id","character","baseline":{personality,sanity,relationships},"event","judgment":{sanityDelta,personalityChange,relationshipChange,update,reason},"slice"}`

- `sanityDelta`：正常失败 0；预期危险 0~-2；突发严重威胁 -3~-8；目睹重大死亡 -10~-25；
   relief +3~+10；安全环境缓慢恢复 +1~+3。
- `update`：yes/no；no 用于“事件很响但不到阈值”“错误归因”“瞬间重置”。
- `slice`：change / no_change / error_update / persistence / recovery。

## 计数与核验

- update yes 98 / no 72；delta -25..+6；区间分布 zero 72 / positive 30 / neg_small
  39 / neg_large 29。
- 盲标 30 行：update 30/30 一致；delta exact 22/30、±2 以内 29/30；人格是否变化
  30/30 一致。方向稳定，幅度边界有分歧。
- 字符探针（按角色留出）：update acc 0.767 / F1 0.708，多数类 0.600；delta 回归
  MAE 1.84，均值基线 1.74。**是否更新可学，精确幅度不可学**。
- 首批区间标签（zero / neg_small -1~-4 / neg_large ≤-5 / positive）：acc 0.800 vs
  多数类 0.600，macro-F1 0.438，只预测 zero/positive。补 50 条负向后再测：
  分布 72/30/39/29，逻辑回归 acc 0.567 / macro-F1 0.429，GBM 0.483 / 0.375；
  **平衡数据没有带来提升**，幅度仍难从文本学。
- 负向 20 条盲标：bin 16/20 一致；分歧集中在 -4/-5 边界与死亡事件幅度（作者 -20/-22，
  盲标 -8/-10）。幅度标签应按区间 + 不确定度使用，不能当精确值。
- 每行新增 `eventType`（11 类，助手标注 170 行）。区间探针：只用事件文本 acc 0.633 /
  macro-F1 0.447；文本 + eventType 为 **0.867 / 0.783**。幅度可学，前提是输入里有事件
  类型；S49 的 severity 头差是表示问题，不是标签不可学。

## 用途

训练“是否更新/更新多少”的判断头；程序只执行数值更新与范围校验，不判断该不该变。
`error_update` 行可作“拒绝不合理更新”的负例。
