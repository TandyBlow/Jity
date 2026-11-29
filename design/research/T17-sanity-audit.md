# T17 理智通道审计：186 个运行、14 个角色、0 次理智变化——职责未被触发

**Question.** 语义范围包含“人格与理智变化”。真实运行里理智是否变化？能否建理智语料？

**Setup.** 186 个 `evidence-*.json`；从每个 turn 的
`snapshotAfterTurn.transport.state.characters[*].sanity` 收集每角色序列；另比较 turn
`before.sanity` 与快照里主角的 sanity。统计不同取值与变化事件。

**Results.**

| 指标 | 值 |
| --- | --- |
| evidence 文件 | 186 |
| 有 sanity 的角色 | 14 |
| 每角色不同取值 | **1** |
| 理智变化事件 | **0** |
| 主角 before/after 回合 | 643 |
| `—`→数值的占位跳变 | 1（初始化，不是变化） |

初值：lu 43、nono 58、fingel 51、chu 72、caesar 76、su 67、lin 29、tang 38、
zhou 46、qin 61、doctor 81、shen 41、tomiyama 79、manstein 84。

**Correction（T21，2026-11-29）.** “职责没有被触发”不准确：point 差分里有 257 次
`sanitySet`，每次人格变化后理智阶段都运行，只是 257 次全部输出当前值。结论“值完全
静态、没有正向样本”不变，但缺口是值策略、不是通道未接线；详见 T21。

**Interpretation.**
- 理智在现有 186 个运行里完全静态：每角色只有一个取值，0 次变化。这个职责**没有被
  数据触发**，不能建语料，也不能宣称任何理智能力。
- 需要真正的压力场景（真实引擎运行，能让理智下降/恢复）之后再做理智数据；不得用初值
  冒充变化样本。`stress-turns.jsonl` 已备 10 条（9 条压力、1 条恢复），带预期方向；
  跑完仍不变则说明理智通道没有接线，而不只是没被触发。
- 与 T16 合并看：人格通道有提示回声/知识句污染，理智通道无变化——“人格与理智变化”
  两项都缺可用数据，这是当前语义数据的主要缺口之一。
- 登记表把本审计记为数据缺陷，不是数据集。

**Conditions.** 单一世界、186 个文件跨构建；before/after 只对主角；快照字段可能存在
但从未更新。

**Artifacts.** `artifacts/goal/sanity-audit/{audit.py, sanity-audit.json, README.md}`。T17。
