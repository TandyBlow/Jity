# 环境变化判断（T57 batch 1）

120 行，30 个场景 × 4 种提议 = 120：不变化、部分变化、完整变化、错误提议各 30。
同一场景的 before 相同，提议不同；按场景分组 80 train / 40 test。助手撰写；程序只校验
结构。

## 格式

`{"id","scene","before","event","proposal":{entity,change},"judgment":{expected,update,reason},"slice"}`

- `expected=none`：事件完全没有触及提议的实体（不是“提议写反了”）。
- `expected=partial`：事件支持提议的一部分属性，不支持其余部分。
- `expected=full`：事件支持提议的完整变化。
- `expected=wrong`：事件触及该实体，但提议方向反了、对象错了或程度夸大。
- `update`：**是否应发生任何状态变化**；partial 时为 yes（应用被支持的部分，而不是
  原样写入整条提议）；none/wrong 为 no。

## 计数与核验

- 四类各 30；update yes 60 / no 60；80/40 按场景切分；0 结构问题。
- 盲标 32 行：partial/full/wrong 三类 24/24 与作者一致；none 的 8 行被盲标记为
  wrong（“实体完全没被触及”与“提议对象错”的边界），update 仍为 no。partial 的 8 行
  盲标按“原样写入提议”记 no，作者按“应用支持部分”记 yes；按本 README 的定义，
  update 实际 32/32 一致。

## 探针（按场景留出）

| 特征 | acc | macro-F1 |
| --- | --- | --- |
| before+event+proposal | 0.400 | 0.373 |
| 只用 before+event | 0.250 | 0.100 |
| 只用 proposal | **0.600** | **0.605** |

只用提议文本反而最准，说明本批提议措辞带有切片线索（none 提议多写无关实体，error
提议多写“全部/仍然”等绝对词）。这不是模型学会了“事件是否支持提议”，而是学到了
措辞捷径。下一批必须做**反事实对**：同一提议配支持/不支持的事件，打散措辞线索。

## 反事实批（`rows-counterfactual.jsonl`）

30 scene ×（2 事件 × 2 提议）= 120 行，60 full / 60 非 full；同一提议与事件各出现两次，
一次支持、一次不支持。探针（按 scene 留出，多数类 0.500）：

| 特征 | acc | macro-F1 |
| --- | --- | --- |
| before+event+proposal | 0.393 | 0.366 |
| proposal only | 0.429 | 0.421 |
| event only | 0.429 | 0.434 |

proposal-only 的 0.60 捷径消失（降到 0.393–0.429），说明反事实构造有效；但字符模型也
学不会事件-提议对照，需要更强的对照编码或更多 scene。下一批不应再加同构句，而应扩
scene 数量与事件/提议的细微差别。

盲标 32 行：expected 31/32、update 31/32。唯一分歧 ev2-008（“缸壁挂水珠”被提议写成
“缸壁渗水”）作者原记 full，盲标判 wrong；已改为 wrong/no。

配对特征探针（entity/change 与 event 的重合、长度比、绝对词）acc 0.929 / macro-F1
0.920；同批字符 bag 只有 0.393。说明标签可学，瓶颈是输入表示：需要显式的事件-提议
对照编码，而不是把两段文本拼成一个 bag。配对特征是诊断探针，不是产品规则。

## 用途

训练环境变化判断头；程序只应用结构化 delta 与范围校验。当前批次可作种子，不应把
0.60 的 proposal-only 准确率当作能力。
