# E2 选择器运行时端口设计（2026-11-30，未实现）

**目标.** 把 E2 事实选择器接到受限叙事流水线（`?narrationCandidate=constrained` 的
beat 许可机制），让 forbidden 事实不进入 beat 许可清单、must 事实被标为必写，
optional 保留。默认关闭，盲评通过才谈默认。

## 落点

- 受限管线已有 `SceneFact` 规划与 `composeBeat`（只给该 beat 的许可材料）；
  选择器**不生成**事实，只对规划出的每个事实单元分类。
- 入口参数：`?factSelect=minirbt`（模型缺失/加载失败 → 保持现状，不算失败）。

## 数据流

1. planner 产出每个 beat 的 `SceneFact[]`（结构化，含 kind/text）。
2. 端口把每个 fact 归一成选择器输入：`玩家输入：<turn input>\n片段：<fact text>`
   ——与训练格式逐字一致（E2 标签即此形式）。
3. ONNX 推理得三分类；`forbidden` 从该 beat 的许可清单移除；`must` 加入必写提示；
   `optional` 原样。
4. `composeBeat` 的既有校验不变（缺事实重试一次后回退 `realizeBeat`，绝不回退事实表）。

## 已就绪 / 待验证

- 已就绪：全量训练脚本、path-free state、int8 ONNX 导出、导出报告（sha/bytes）。
- **表示缺口（先验证再实现）**：训练片段来自叙事 brief 的文本切分（`；`/`。`），
  运行时事实单元是结构化 `SceneFact`；同一事实在两边文字形式可能不同。第一步实验：
  取 T111 真实回合的 brief 片段与 constrained planner 的 SceneFact 对照，量化重叠；
  重叠不足则先修投影，不训练。
- 推理成本待测：每回合约 10–20 个片段 × MiniRBT-256 int8（WASM），目标 <100 ms/回合、
  内存 <100 MB；不达标则不接。

## 评价门槛（预登记）

与 E3 同方法：同一批真实回合，比较「选择器约束的 constrained 臂」与「现行 constrained
臂」，盲评 permission 错误、unsupported、mustOmission；标准在实验前写死并先提交。
未过则端口保留为实验臂，不进默认。

## 明确不做

- 不把选择器输出写成规则过滤（程序不按类别删事实以外的语义判断）。
- 不在表示缺口量化前训练或调阈值。
- 不在没有盲评证据时改默认产品路径。
