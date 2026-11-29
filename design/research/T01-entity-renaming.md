# T01 实体改名探针：env 头本就名字稳健，info 头翻转随样本波动；改名增广不优于直接复制

**Question.** 语义存在性头（env/info）是否依赖演习世界的实体名？把全部人物、物品、地点
一致换成同长度的未见名字，预测是否稳定？改名增广能否买到不变性，还是只是多训练了几步？

**Setup.** 数据 `semantic-existence.jsonl` 383 行（env 220 = 55 正/165 负；info 163 = 57/106）。
按场景组切分：`md5(rowId 前缀) % 4 == 0` 为测试（101 行：env 52 = 15 正；info 49 = 23 正），
其余 282 行训练，组不跨切分。
- 改名：14 个人物、68 个物品名词、26 个地点全部替换为**同字符长度**的伪名，两张独立映射 A/B；
  标签不变。512 token 窗口下改名前后的平均长度完全相同（env 306.1，info 310.2），截断 0 行。
- 头：MiniRBT-H256（6 层、hidden 256、max 512），每字段一个线性头，15 epoch、batch 8、
  lr 2e-5，3 个种子（20261129/30、20261201）。
- 臂：`baseline` 原始行；`duplicate` 每行复制两份（与 augment 同步数、同数据量）；
  `augment` 原始 + 映射 A 改名副本。测试 original / renamedA / renamedB。

**Results（HPC 作业 283128，3 seed 均值）.**

| 字段/臂 | original acc | renamedB acc | flipB | pos recall | neg recall |
| --- | --- | --- | --- | --- | --- |
| env baseline | 0.955 | **0.962** | 0.019 | 0.955 | 0.964 |
| env duplicate | 0.968 | 0.955 | 0.039 | 0.955 | 0.955 |
| env augment | 0.949 | 0.942 | 0.019 | 0.889 | 0.964 |
| info baseline | **0.919** | 0.912 | 0.034 | 0.899 | 0.923 |
| info duplicate | 0.891 | 0.891 | 0.027 | 0.855 | 0.923 |
| info augment | 0.891 | 0.891 | **0.013** | 0.826 | 0.949 |

- env 头在所有臂上都接近饱和（0.94–0.97），改名翻转 1.9–3.9%：没有名字记忆的证据。
- info 头在 HPC 上翻转 3.4%（0–10.2%）；准确率没有因改名下降（0.919→0.912）。
- 本地 3 seed 复跑：info baseline original 0.884、renamedB 0.918、flip **0.115**（2–26.5%），
  同一代码、同一数据；HPC 与本地差异来自小样本与硬件非确定性，不能当作稳定指标。
- **duplicate 控制推翻了增广收益**：本地首轮 augment 把 info original 从 0.796 抬到 0.857，
  看起来像 +0.06；加上同步数 duplicate 后，duplicate 到 0.939，augment 没有超过它。
  HPC 上 duplicate/augment 都略低于 baseline（0.891 vs 0.919），差别在 1–2 行内。
- augment 唯一的优势是 info 翻转最低（1.3% vs duplicate 2.7%），但这是 49 行里 1 行的差别，
  不构成结论。

**Interpretation.**
- 语义存在性头对实体名的依赖远小于预期：env 头本来就名字稳健；info 头的翻转率在
  2–26% 之间随运行摆动，49–52 行测试集不足以支持「改名增广改善泛化」的正面结论。
- 数据增广实验必须带**同步数复制控制**；没有它，多训练几步会被误读成增广收益。
- 交付建议：不把合成改名加入现有训练配方；跨世界部署时用改名测试做**校准检查**，
  不按世界重训头；若坚持要名字稳健性，优先扩真实场景数据而不是名字替换。

**Conditions.** 探针重训架构，不是已部署 ONNX 检查点；单一分组切分（非嵌套）；info 训练正例
34 条，低于生产 50/50 门槛；伪名保持长度但不保持语义分布；标签按改名保持不变；只测
MiniRBT-H256、15 epoch；HPC 与本地存在硬件非确定性。

**Artifacts.** `artifacts/goal/entity-rename/{rename_probe.py, summary.json, summary-hpc.json,
README.md}`；HPC 作业 283128。T01。
