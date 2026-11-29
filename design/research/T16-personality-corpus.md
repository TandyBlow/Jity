# T16 人格变化语料：29 条唯一里 6 条是提示词回声、5 条是知识句，干净只剩 18；理智差分 0

**Question.** 真实运行里的人格变化能否抽成语料？变化是否可追溯（supersedes）？理智变化
在哪一层？

**Setup.** 186 个 `evidence-*.json` 的 `points[*].entityDeltas[*].personalityChanges`；
去掉 `<>` 包裹，按（角色、文本、supersedes）去重；标 `promptLike`（“一句性格/字以内/
输出/请/不要”）与 `knowledgeLike`（知道/记得/看见…）；冻结场景标 test-scenario；同时
数 `sanityDelta`。

**Results.**

| 指标 | 值 |
| --- | --- |
| 行 / 唯一 | 257 / **29**（88.7% 重复） |
| promptLike | **6**（如“一句性格倾向，12字以内”） |
| knowledgeLike | **5**（如“知道西回廊有蓝方伤员…”） |
| 干净唯一 | **18** |
| supersedes 非空 | 0 |
| split | 23 train-run / **6 test-scenario** |
| point 差分里的 sanityDelta | **0** |

- “一句性格倾向，12字以内”出现 30 行，是提示词回声被当成性格变化写进快照。
- “知道西回廊有蓝方伤员…”是知识状态，不是人格；同类 5 条。
- 18 条干净变化覆盖 12 个角色，是种子/评价集，不是训练集。
- `supersedes` 全空：这批快照里人格历史不可追踪。理智变化不在 point entityDeltas，
  需要找到实际通道（角色快照/updates 提示）再建语料。

**Interpretation.**
- 人格通道的首要问题是**输出污染**：指令回声与知识句混入，训练前必须过滤；提示/验收侧
  应拒绝“一句性格…字以内”这类输出。
- 人格历史追踪缺少 supersedes 链接；如果产品需要“变化保留历史”，这里是缺口。
- 理智变化在本层不可见；记录为数据缺陷，不凭空造语料。
- 交付 `personality-corpus.jsonl`（29，带 flags）；干净 18 条可用于评价/种子。
  `GUARD.md` 给出可直接接入的拒绝规则与夹具（提示回声/知识句/长度）。

**Correction（T21，2026-11-29）.** 本记录的“point 差分 sanityDelta 0”查错了字段：真实
字段是 `sanitySet`，257 个 point 差分全部带它，并与人格变化 100% 配对；只是输出值全部
等于当前值（0 次变化）。据此 T21 建了 33 条唯一的理智重算事件；理智不是“不可见”。

**Conditions.** 单一世界、多构建；29 条唯一；没有理智变化；没有 supersedes。

**Artifacts.** `artifacts/goal/personality-corpus/{extract.py, personality-corpus.jsonl,
personality-summary.json, README.md}`。T16。
