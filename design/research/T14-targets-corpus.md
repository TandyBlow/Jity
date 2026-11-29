# T14 目标识别语料：1,360 对压缩到 113 条唯一，model 与规则在 5 条共同动作上 5/5 一致

**Question.** 真实运行里的“动作→目标”标签能否抽成语料？模型标签与程序规则标签是否一致？
有多少来自冻结场景？

**Setup.** 186 个 `evidence-*.json`；同一 turn 内把 `task=action` 的文本与 `task=targets`
的 `targetIds` 按角色配对；按（文本、角色、targets、来源）去重；来源保留
model/program/micro。冻结场景（sc01-08）标 `split=test-scenario`。

**Results.**

| 指标 | 值 |
| --- | --- |
| 行 / 唯一 | 1,360 / **113**（91.7% 重复） |
| 来源（唯一） | model 64、program 46、micro 3 |
| split | 94 train-run / **19 test-scenario** |
| 目标分布 | nono 46、lu 18、fingel 13、shen 12、… |
| model+program 共同动作 | **5** |
| 共同动作完全一致 | **5/5（1.0）** |

- 模型与规则在 5 条共同动作上完全一致；但样本只有 5 条，不能据此宣称广义标签一致，
  只能记为“未发现分歧”。
- 64 条 model-only 没有独立核验；46 条 program-only 是规则标签。两边都只能作证据，
  不是金标。
- 91.7% 重复、113 条唯一：与 T12 一样，增加运行只增加重复；要扩多样性得改候选/标注。
- 19 条来自冻结场景，训练必须排除。

**Interpretation.**
- 目标识别有真实标签，但多样性很小；程序规则可以作为基线，模型标签补覆盖，二者在
  共同动作上没有分歧。需要更多**独立人工核验**的 model-only 动作，才能判断模型增值。
- 交付 `targets-corpus.jsonl`（113）：过滤 test-scenario，按来源分层；语义 lane 可用于
  targets 头训练/评价，或做规则 vs 模型的对照。
- 继续生成应针对 model-only 的动作（64 条）做人工/反例核验，而不是复制共同动作。

**Conditions.** 单一世界、多构建；目标可多值；主角也在语料中；共同动作只有 5 条。

**Artifacts.** `artifacts/goal/targets-corpus/{extract.py, targets-corpus.jsonl,
targets-summary.json, README.md}`。T14。
