# Results-SFT 种子（S63，2026-11-30）

**任务.** 给 results 阶段（共同结算器）造"真实 prompt → 修正目标"训练对，
目标是让模型把未登记物体结算为 blocked，且判定与事实一致；已登记行动保持正例。

## 来源

`?micro=0&record=1&settlementUnknownRule=1` 三回合真实页面运行
（`results/product/evidence/smoke-record-results-20261130.json`），
`product.semanticLog` 里按 players 组筛出 results prompt/raw 对。

## 记录（`records.jsonl`，3 条）

| id | 情形 | 修正 |
| --- | --- | --- |
| rsft-01-unknown-kit | 急救包未登记 | 原答案：judgment=not_achieved 但 reason 是通用占位词，fact 写"行动成功"（自相矛盾）。目标：judgment 与 fact 都写"领用台上没有急救包，路明非没能把它塞进胸袋"，outcome=blocked；同组诺诺的占位理由改为具体一句，事实不变。 |
| rsft-02-hand-goggles | 已登记递交 | 原答案即正例（取出备用护目镜递给芬格尔，completed），保留。 |
| rsft-03-place-map | 已登记放置 | 原答案即正例（把路线图摊在领用台台面，completed），保留。 |

## 修正原则

- 判定与事实必须一致；不许"判定说没有、事实写成功"。
- blocked 事实必须具体（写出缺什么/为什么没成），不许用
  "没有这个人/没有这件东西/不在场"这类占位词。
- 未登记物体一律 blocked；已登记且在场的动作不误拦。
- 修正由本 Agent 完成，源 raw 同时保留，便于复核。

## 下一步

1. 用 `artifacts/goal/unknown-objects/rows.jsonl` 的 16 行扩成同格式
   prompt/target（需要各自的场景上下文；可从本次 3 条 prompt 派生同世界的成员/场景块）。
2. 先在 LLM 臂上做小学习率适配（HPC，LoRA 或全参小模型），留出世界/场景评价；
   成功标准：unknown-objects 集 blocked 判定与事实一致率 ≥ 14/16，反例 3/3 不被误拦。
3. 通过后再讨论替换 `micro/results.ts` 的词表模板（架构约束要求模型承担行动结果）。
4. 不扩程序词表/正则；prompt 规则只在模型训练前的对照臂保留。
