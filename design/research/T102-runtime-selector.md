# T102 作者数据选择器不提升运行时：best-of-3 只有 7/35，低于拆分区间

**Question.** 运行时生成弱。用作者世界的有标签输出训练一个接受/拒绝判别器，在 3 组
运行时候选里选优，能否提升？

## Setup

- 判别器：144 条作者世界输出（T66 I、盐场 S/PA、渡口/铜矿结构化），char TF-IDF +
  逻辑回归；留一数据集准确率 ferry 0.63、mine 0.53、salt 0.60、t66 0.67。
- 候选：T101 的 48 个子句 prompt 用 temp 0.2 / 0.7 / 1.0 各生成一组，拼装后每行
  3 个候选。
- 选择：逐行取 P(accept) 最大者；22 条来自 t02、9 条 t07、4 条 t10。
- 评价：评委 A 35/35；评委 B 分片只完成 17 条（3 接受），另一片未完成。

## Results

| 臂 | 接受 | 长度 | 联合 | 拒绝类型（A） |
| --- | --- | --- | --- | --- |
| T100 整段单 prompt | 9–10/35 | 31/35 | 8/35 | result 19、fact 13、permission 3 |
| T101 按子句拆分 | 8–11/35 | 31/35 | 10/35 | result 18、fact 11、permission 0 |
| T102 判别器选优 | **7/35** | 30/35 | 7/35 | result 20、fact 13 |

- 选优没有提升：7/35 低于拆分区间（8–11），也低于单 prompt 的 9–10。
- 留一数据集 0.53–0.67 的判别器太弱，学到的作者世界线索无法区分运行时候选。

## Observation

- 生成弱 + 弱判别器不会产生净收益；best-of-3 只是在同样差的候选里挑。
- 要让选优有效，判别器必须在运行时数据上训练，且需要比 TF-IDF 更强的表示——与
  生成端是同一个数据/表示瓶颈。
- 评委 B 未完成，但 A 的 7/35 已低于对照区间，结论不受影响。

## Interpretation

- 运行时路径的生成与选择都失败；提示级、拆分、选优三种手段用尽。
- 下一步只有：运行时数据训练（LoRA/更强模型）、或引入专门的事实编辑模型。
- 在拿到新模型前，不应把运行时管线当作可用交付。

## Conditions

scikit-learn TF-IDF + 逻辑回归；144 条作者标签；3 组候选各 48 prompt；评委 A 全量、
B 仅 17 条。

## Principle

选优的收益取决于判别器在目标分布上的区分力；作者数据判别器不能替代运行时评价。

## Artifacts

`artifacts/goal/selector-runtime/{README.md, select_candidates.py, select.json,
selected.jsonl, judge-Sel.jsonl, judge-Sel-map.json, judge-Sel-out-a.jsonl,
judge-Sel-out-b2.jsonl}`。T102。
