# S64 开放行动解析：结构化指针表示（2026-11-30）

**问题.** S61 的自由 JSON 生成（字符级 seq2seq）在 12 真实 + 23 自撰测试行上
validJson 0.0。换成"结构化指针"表示：不生成 JSON，直接预测每个行动的
字符区间（span）与标志位，程序再组装成 ActionStructure。

## 数据（`rows.jsonl`，90 行）

- 来源：T63 真实输入 50 行（train 38 / test 12）+ T81 条件/指代自撰 40 行（dev）。
- 每行：text、split、compound、actionCount（1–4）、actions[≤3]{span,start,end,
  negated,hypothetical,intent}。90/90 span 均为原文连续子串。
- 限制：K=3 槽位，1 行 4 行动只评前 3；count 头支持 1–4。

## 表示

- 输入：原始玩家文本（中文逐字 token）。
- 输出：count（1–4）+ 每个槽位 start/end 指针 + negated/hypothetical 两位。
- 程序组装：span → 行动文本；指针天然保证"不编造 span"；实体 id 由后续
  目标/物品解析器（或现有 target 端口）绑定，不在本实验范围。

## 实验

`train_span.py`：MiniRBT-H256 多任务头（count CE + 每槽 start/end CE + flags BCE），
58 训练行、30 epochs、lr 5e-5；评价 dev 20 / test 12。

成功标准（先定）：

1. count 准确率显著高于多数类基线（训练集众数 2，约 46%）。
2. test 12 真实行 spanExactRate > 0（S61 为 0），且 dev 不塌。
3. compound 二分类准确率高于多数类。
4. 若只在 train 拟合而 dev/test 为 0：表示可行但数据不足，进入扩标注，
   不再回到自由生成。

## 结果（2026-11-30，`span-report.json` / `span-tolerance.json`）

| split | count acc | compound acc | span exact | span ±1 字 |
| --- | --- | --- | --- | --- |
| train（58） | 1.0 | 1.0 | 0.525 | – |
| dev（20，T81 自撰） | 0.60 | 0.65 | 0.25 | 0.556 |
| test（12，T63 真实） | **0.917** | **0.917** | **0.667** | **0.800** |

对照：S61 自由 JSON 生成 validJson 0.0；count 多数类（众数 2）在 test 上约 0.5；
compound 多数类约 0.44。四条先定标准全部满足（count>多数、test span>0、dev 不塌到 0、
compound>多数）。

注意：test 只有 12 行 / 15 个 span，且与 T63 训练同分布；dev（T81 自撰）明显更弱，
说明跨来源仍有落差；train span exact 仅 0.525 而 test 0.667，提示边界误差与
样本难度分布不同。方向为正，但离真实页面接入还差：实体绑定（target/item id）
未做、未见会话未验。

## 下一步

1. 目标/物品绑定：在 span 上增加实体指针头（候选来自世界清单），沿用候选指针
   的失败教训，先做留出外貌/实体族的评估。
2. 扩真实行（不同会话/世界），把 dev 也换成真实分布。
3. 通过后再讨论接 `actionParser` 端口；S61 的生成路线不再继续。
