# 叙事训练数据需求 v1（与数据 Agent 协作）

**目标.** 数百至数千条经过核验的高质量中文叙事样本，用于 0.1M–30M 参数规模的生成实验；
不以现有 32 回合为上限。

**样本格式（JSONL，一行一条）.**

```json
{"id":"w1-s01-t03-v2","world":"dragon-raja-free-day","session":"s01","turn":3,
 "action":"玩家本回合的行动原文",
 "known":["玩家已知/前文已交代的事实"],
 "new":["本回合结算出的新事实"],
 "literary_allowed":["已授权的感官/神态细节"],
 "prose":"候选正文",
 "variant_of":"w1-s01-t03",
 "source":"human|model-candidate|agent",
 "verification":{"fact":"pass","attribution":"pass","metadata":"pass","restatement":"pass","checker":"..."}}
```

**覆盖要求.**
- 至少两个世界（dragon-raja-free-day、mistport），世界 3 及以后优先新增。
- 连续会话 ≥8 回合；每个会话含对话、行动反馈、失败、部分成功、人物反应与场景转换。
- 同一组事实允许 2–4 种合理正文（风格/组织不同），不要只留一种。
- 主角已知内容（行动原文、前文）不得作为正文开头复述。

**核验（接受条件）.**
- 事实：只出现 known/new 中的实体、动作、数字、方向；结算结果必写；否定与失败保留。
- 归属：人物、伤势、物品不得错配；NPC 言行不超出结算。
- 形式：无 `（没有成功）` 等元数据；无字段标签（`诺诺：…`）；无输入复述开头；中文成句。
- 拒绝样本保留在 `rejected` 文件，供训练负例。

**存放.**
- 接受：`artifacts/goal/narration-data/accepted.jsonl`
- 拒绝：`artifacts/goal/narration-data/rejected.jsonl`
- 数据卡：`artifacts/goal/narration-data/README.md`（来源、数量、哈希、核验方式）。

**生成方式.** 允许开发期用强模型产生候选，但候选必须经过核验；未核验输出不进 accepted。

**接口.** 叙事侧提供核验器与格式校验；数据侧提供事实集与候选正文。两边按 id 对齐，
不覆盖彼此的提交。N82。
