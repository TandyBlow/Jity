# T69 决策条件槽位：粗标签只在围城世界 +0.10，整体 0.475 vs 0.450

**Question.** T64 的离散 `eventType` 把跨世界理智判断从 0.47 拉到 0.73。把决策的五条件
（人格/理智/任务/知识/经历）也压成粗槽位，能否同样缩小 T68 的跨世界差距？

## Setup

- 标签：175 条训练条件（T49 train 95 + T68 space/siege 80）与 40 条 rig 测试条件；
  标注者只看条件文本，不看 decision。
- 槽位：personality（7 选 1–3）、sanity（stable/strained/impaired）、task（life_safety/
  deadline/resource/role_duty/none）、knowledge（certain/uncertain/conflicting/missing）、
  experience（success/failure/none）。
- 探针：字符 input + one-hot 槽位，留一世界；三臂：拼接条件文本、只用槽位、
  input+槽位。

## Results

| 留出世界 | text | tagsOnly | tags + input |
| --- | --- | --- | --- |
| space | 0.525 / 0.507 | 0.500 / 0.497 | 0.475 / 0.473 |
| siege | 0.475 / 0.464 | **0.575 / 0.561** | 0.525 / 0.511 |
| rig | 0.350 / 0.324 | 0.350 / 0.326 | 0.350 / 0.326 |
| 均值 | 0.450 | **0.475** | 0.450 |

- 槽位只在围城世界有 +0.10；空间 −0.025、rig 0。整体 +0.025，不足以称为表示修复。
- 槽位分布偏斜：knowledge certain 143/175、conflicting 0；experience none 67/175；
  personality caution/pragmatism/duty 占多数，ambition 仅 7。多数槽位没有区分度。
- 标注判断点：sanity 40 分边界（昏沉/未眠按 impaired 或 strained）、时限类任务归
  role_duty 还是 deadline、见证而非亲历的经历归 none；标注者复查 20 行并修正两处数值
  分带错误。

## Observation

- “离散化”本身不是万灵药：eventType 成功是因为它正好是理智判断的关键轴；决策的关键
  轴可能不在五条件的粗分类里，或在人格/知识的更细结构里。
- rig 世界对三臂都不动（0.35），说明该世界的决定由未建模的因素驱动（角色职责细节、
  压力阈值），粗槽位抓不到。
- 标签噪声存在但不足以解释空间/rig 的零增益；siege 的增益也可能来自槽位与训练世界
  的巧合匹配。

## Interpretation

- 决策头若要走结构化路线，需要更细的轴（任务子类型、人格强度、知识来源与可信度），
  或直接学习条件编码器；五字段粗槽位不够。
- 留一世界结果应按世界报告；均值会掩盖 space/rig 的零增益。
- 本实验消费 T68 与 T49 训练行；tag 文件只作输入表示，不是 decision 标签。

## Conditions

助手标注、无人工金标；槽位粗、分布偏斜；每世界 40 行测试；只测线性头，不测 transformer；
T49/T68 共用决策词表。

## Principle

“把条件变成离散标签”必须证明标签轴就是决策轴；否则只是把自由文本换成信息更少的
离散文本。跨世界表示实验要按世界报告，并用槽位分布检查是否有区分度。

## Artifacts

`artifacts/goal/decision-tags/{tags.jsonl,tags-rig.jsonl,README.md}`；
`artifacts/goal/decision-grid-crossworld/{probe_tags.py,probe-tags.json}`。T69。
