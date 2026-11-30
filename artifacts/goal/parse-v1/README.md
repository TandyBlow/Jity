# 开放解析自然改写数据请求

**目的.** 补齐 S43 `ActionStructure` 解析器缺失的四类自然输入：条件（隐含与未触发）、意图变化、带实体绑定的否定作用域、代词/指代。当前 v1（50 条真实）与 v2（24 条定向）都没有这些切片所需的自然分布；本文件给出**未标注**候选输入，交由数据 Agent 独立标注，程序不得预填金标。

**文件.**

- `data-request-natural.jsonl`：180 条候选，每行一条输入 + 场景上下文 + 必需标注字段，**不含任何标签**。
- `build_data_request.py`：生成脚本；只校验数量和字段，不产出标签。

## 规模

| slice | 条数 | requestKind 分布 |
|---|---:|---|
| `condition` | 45 | implicit 25 / not_triggered 15 / explicit 5 |
| `intent_change` | 45 | switch_implicit 20 / abandon_implicit 15 / no_change 5 / explicit 5 |
| `negation` | 45 | negated_object 20 / negated_action 15 / check_not_negation 10 |
| `reference` | 45 | same_clause 15 / cross_clause 20 / ambiguous 6 / selective_reference 4 |
| **合计** | **180** | |

`requestKind` 是**选题覆盖标记**，不是语义标签；标注时不要把它抄进结果。

## 每行 schema

```json
{
  "id": "cond-001",
  "slice": "condition",
  "requestKind": "implicit",
  "worldId": "dragon-raja-free-day",
  "text": "……",
  "context": {
    "locationId": "foyer",
    "presentCharacterIds": ["nono"],
    "visibleItemIds": ["foyer_table"],
    "adjacentLocationIds": ["yard"],
    "facts": ["正门从里面插着门闩"]
  },
  "requiredFields": ["subActions[].text", "…"]
}
```

`context` 是解析器输入的场景状态，不是标签。行内 `facts` 只写场景事实；`text` 是玩家原话。

## 必需标注字段

每行都要标完整的 S43 `ActionStructure`（schema 见 `artifacts/goal/open-semantics-adapt/action-structure.schema.json`）：`subActions[]`，每条含 `text`、`category`（`move/observe/communicate/assist/guard/hide/use/wait/other`）、`itemIds`、`targetIds`、`destination`、`dependsOn`；能确定的再填 `condition`、`negatedObjects`、`reference`、`intentChange`、`implicitGoal`。切片追加字段：

| slice | 追加字段 | 口径 |
|---|---|---|
| `condition` | `condition.placeId`、`condition.state`、`condition.triggered`、`executedSubActionIds` | `triggered` 取 `true/false/unknown`，按 `context.facts` 判定；未触发的条件动作不得出现在 `executedSubActionIds` |
| `intent_change` | `intentBefore`、`intentChange`（`none/abandon/switch`）、`cause`、`executedSubActionIds` | `intentBefore` 是改变前意图；`cause` 只写文本明说的原因 |
| `negation` | `subActions[].negatedObjects`、`positiveAlternativeIds` | 否定对象写实体 id；同一 id 不得同时出现在 `negatedObjects` 与 `itemIds/targetIds`；`check_not_negation` 行应标为无否定 |
| `reference` | `subActions[].reference.pronoun`、`subActions[].reference.antecedentId`、`referenceAmbiguous` | 先行词必须是 context 里存在的实体 id；无法唯一确定时 `reference:null`、`referenceAmbiguous:true`，不得猜 |

## 标注规则

1. **独立标注.** 禁止使用 `buildActionStructure`、正则/词表、v1/v2 的旧标签或任何程序输出当金标。数据 Agent 的标签是唯一金标。
2. **id 来自世界文件.** 实体/地点 id 以 `data/worlds/dragon-raja-free-day.world.json` 为准。context 已给当前场景；文本明确提到但 context 未列的实体，可补进可见列表并在 `notes` 记录，不得改 `text`。
3. **条件按场景判定.** `condition.triggered` 看 `facts` 是否满足，不看句子表面。场景无法判定时写 `unknown`。`not_triggered` 行应表现为：条件为假，条件动作不执行，`executedSubActionIds` 只含实际执行的动作。
4. **意图变化.** `intentBefore` 与改变后的 `subActions` 分开写；`no_change` 行标 `intentChange:none`。不要把“检查了一下”当成意图变化。
5. **否定作用域.** `有没有/能不能/是否/算不算/需不需要` 是检查句，不是否定约束；`check_not_negation` 行用于验证这一点。真正的否定要绑定被否定对象/动作的 id。
6. **指代.** 只有文本和 context 能唯一确定时才写 `antecedentId`。`selective_reference` 行应能由文本唯一确定（如“蓝色的那条”），必须填 id；`ambiguous` 行才允许 `reference:null` + `referenceAmbiguous:true`，这是有效标签，不是缺失。
7. **不补世界知识.** 文本没说的事不写；不确定的字段用空值/`unknown`，不要猜。文本里的武器/物品若在世界里没有对应 id（例如主角随身枪），`itemIds` 留空，不要借用别人的物品 id。
8. **替换规则.** 若某条候选不自然、与 v1/v2 重复或场景矛盾，可在同 slice 同 `requestKind` 内替换，保持条数并记录替换。
9. **单回合范围.** 本表全部是单回合输入；跨回合指代、上一回合遗留的计划不在本表内，另建数据。

## 场景预设

`data-request-natural.jsonl` 的每行已内联完整 context；下表用于人工核对。地点/物品 id 均来自世界文件。

| contextId | 地点 | 在场人物 | 关键可见物 | 场景事实 |
|---|---|---|---|---|
| `foyer_locked` | foyer 钟楼门厅 | nono, chu, su, caesar | foyer_table, hatch_door, goggles_lu, radio_nono, blue_radio, map | 正门从里面插着门闩；西门可推开；地下检修门锁着；长桌翻倒在楼梯口 |
| `foyer_open` | foyer | nono, chu, su, caesar | 与 `foyer_locked` 同一 visible 列表 | 正门半开没扣锁；长桌靠侧墙；西门可推开；地下检修门锁着 |
| `shed_locked` | shed 器材棚 | fingel | cage_lock, ammo_box, supply_counter, spare_goggles, spare_mag1/2, ladder, stretcher | 器材笼挂锁锁着；领用台没钥匙；后窗没锁；芬格尔在门口 |
| `shed_open` | shed | fingel | `shed_locked` 的可见物 + cage_key, rifle_chu | 器材笼开着，钥匙插在锁孔；领用台有一盒短枪弹匣 |
| `yard_busy` | yard 中央庭院 | caesar, su, tang | bench_cover, fountain, empty_magazine, red_band_caesar, blue_band_chu, caesar_map, su_magazine, tang_magazine | 红方两人在东侧；喷泉池没水；长椅倒放在南端 |
| `yard_clear` | yard | — | bench_cover, fountain, empty_magazine, water, map | 庭院暂时没人；喷泉池没水 |
| `west_busy` | west_arcade 西回廊 | — | — | 尽头有脚步声；廊柱后看不到人 |
| `west_clear` | west_arcade | — | — | 暂时没人；廊柱后没动静 |
| `east` | east_arcade 东回廊 | tang | canvas_blind, window_pad, bridge_rail, safety_rope, tang_magazine | 遮光帘拉下一半；小桥护栏松动；唐骁在尽头；桥头有一个人影 |
| `annex` | aid 医护处置室 | doctor, lin | medical_case, stretcher, bandage, cold_pack, triage_clipboard, water, empty_bed | 林亦舟脚踝扭伤；顾岚在缠绷带；白线空着 |
| `annex_occupied` | aid | doctor, lin | 同 `annex` | 林亦舟脚踝扭伤；顾岚在缠绷带；红方两人守在医护白线旁 |
| `annex_group` | aid | nono, doctor, lin | 同上 | 林亦舟脚踝扭伤；顾岚在缠绷带；诺诺刚进处置室 |
| `tunnel` | tunnel 地下检修通道 | — | flashlight, hatch_cover | 没有灯；通道尽头有脚步声 |
| `landing` | landing 二层平台 | nono | bench_work, maintenance_chart, safety_rope, broadcast | 听得到门厅声音；平台暂时安静 |
| `lane` | lane 服务巷 | fingel | hatch_cover, white_sign, map, rules | 检修盖半开；墙上有赛区图 |
| `top` | top 钟楼顶层 | nono | white_flag, flag_base, blue_flag, balcony_door, score_panel, broadcast | 风很大；白旗插在旗座上 |

## 切分与交付

- 标注完成后按 **场景/context 分组** 切分：至少留 20% 作为独立测试，不得参与训练或调参。
- 交付时保留 `id/slice/requestKind/text/context`，追加 `annotation`（完整结构）与 `notes`；不要改写 `text`。
- 评测报端到端结果：对象绑定、顺序/依赖、条件是否被遵守、否定的对象是否被执行、指代是否正确；不要只报字段准确率。
- 本轮不训练、不跑浏览器；内存上限约 0.7 GB。

## 为什么是这四类

394 条真实输入中：条件 0、意图变化 0（“就/本来/打算/改”等线索只出现 1 次，且是冻结样本）、否定正例 1、指代标签 0。v2 的 8 条条件全部带显式标记，8 条意图变化也以“本来/打算/于是”为主；v2 的 `sequence` 把所有条件句都算成复合（24/24），复合头没有负类。因此本请求刻意覆盖：隐含条件、条件未触发、自然改口、带 id 的否定、跨句指代和歧义指代；每种切片的 `explicit` 只作对照。

**Artifacts.** `data-request-natural.jsonl`；`build_data_request.py`；S43；`parse-transfer-status.json`。
