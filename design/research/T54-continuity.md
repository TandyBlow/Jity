# T54 连续叙事：8 会话 × 8 回合，64 行，73 条跨回合衔接

**Question.** 连续叙事需要的不只是每回合正文，还要知道哪些信息已介绍、哪些发生了变化、
本回合如何回扣前文。能否用会话级标注把这三层显式化？

## Setup

- 8 个会话 × 8 回合 = 64 行；每行 3–6 条 facts、80–200 字正文。
- 标注 `introduced`（首次出现的地点/人物/物品）、`changed`（本回合变化）、`links`
  （callback/contrast/consequence，指向更早回合并写具体回扣）。
- 助手撰写；按 session 哈希 40 train / 24 test。

## Results

- `validate.py` 0 problems；turns 1–8 各 8 条；73 条 links，56 行至少一条。
- 独立检查：所有 link 的 fromTurn/toTurn 都在 1..当前回合，且 fromTurn 更早，0 违规。
- 样例（cn-s01-t01）：暴雨、漏水、冷藏药箱三条事实 → 正文按空间顺序落地；introduced
  记录驿站/两人/药箱，changed 记录驿站进水与药箱被点名。

## Observation

- 把 introduced/changed 与正文分开后，可以直接测“模型是否重复介绍已见信息”和“是否
  漏掉本回合变化”，而不是只看正文相似度。
- links 让“回扣”成为可数的标签：73 条里多数是物件与伤势的回扣，contrast 较少。

## Interpretation

- 连续叙事数据应至少包含三层：会话状态（introduced/changed）、回合事实、正文。只给
  多回合正文，模型学不到“什么算新信息”。
- 单参考仍是限制；同一回合的“少介绍/多介绍”两种写法都合理，下一批要加第二参考。

## Conditions

64 行、助手单轮标注、无盲标；会话为合成场景；未训练模型。

## Principle

连续性的评价单位是会话，不是单回合。没有 introduced/changed 标注，模型无法区分
“回扣”与“重复”，也无法判断哪些变化必须写。

## Artifacts

`artifacts/goal/continuity/{rows.jsonl,README.md}`；schema
`artifacts/goal/pipeline/schemas/continuity.json`。T54。
