# T39 人格持续/替换/恢复序列：24 条程序行，验证器 0 误判

**Question.** 人格变化目前只有单条守卫（T29）；跨回合的持续、替换、移除与恢复没有
可验证数据。能否先做状态机层面的序列集？

**Setup.** 6 个角色 × 4 场景（persist 新增后保持、replace 用 supersedes 替换、
remove 移除、recovery 先加负面再移除并保留正面）= 24 条。每行给出操作序列与最终
active 集合；`check.py` 重新执行操作，验证 supersedes 指向有效、最终集合一致、恢复
场景中负面记录已失效。

**Results.** 24 行，**0 problems**，recovery 行全部包含失效的负面记录。

**Interpretation.**
- 人格“持续影响与恢复”先有状态机回归夹具：跨回合保持、替换历史、移除与恢复都能判。
- 这仍是结构层，不判断“该不该变”；质量判断需要 S36 的设计与人工/运行证据。
- 下一步可把 S36 的恢复机制实现后的真实回合接进来，作为同格式的序列测试。

**Conditions.** 24 条程序序列、6 角色、4 场景；未训练模型。

**Principle.** 有历史与恢复语义的职责，先做状态机序列回归；单条变化守卫不足以覆盖
持续与恢复。

**Artifacts.** `artifacts/goal/personality-persistence/{build.py, rows.jsonl, check.py,
summary.json, README.md}`。T39。
