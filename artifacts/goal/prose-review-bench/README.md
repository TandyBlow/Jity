# 叙事审查基准（E5，2026-11-30）

合并两个真实来源，按句级二分类评价审查器（supported / defect）：

| 来源 | 行数 | 说明 |
| --- | --- | --- |
| T62 `prose-runtime-matched` | 60（30 对 × accept/reject） | 真实接受正文 + 同风格最小编辑缺陷（否定/归属等五类） |
| E1 v3 真实错误 | 75 句 | v3 输出的 supported / invention / contradiction，来自 E1 两批人工标注 |

`rows.jsonl` 字段：id、source、split、facts（回合事实块）、sentence、label
（supported/defect）、type（defect 时的 E1 类型或 T62 defectType）。

## 指标

- defect 召回（拒绝真缺陷）与 supported 接受率；balanced accuracy（两类均值）。
- 按 source 分栏报告；E1v3 行一律 test-only，禁止训练；T62 的 split 沿用其原划分。
- T62 的 30 对与 T50 有重叠警告（见该目录 README），不重复计入独立证据。

## 用途

- 审查器研究（独立模型/规则基线）统一在此报告；审查只做标注，不改写（T84/T99 教训）。
- 训练按用户指令提交 HPC；本地只做数据与评估。

## 审查器基线（`train_reviewer.py`，HPC 已跑）

MiniRBT-H256 二分类，只用 T62 train（34 行）训练，T62 test 与 E1v3 全为测试。
两个输入臂：`joint`（句+完整事实，256 token 截断，句在首段）与
`clause-max`（按 `；` 切事实子句，逐子句打分取最大 margin，MIL）。
报告 defectRecall / supportedAccept / balancedAcc，按 source/split 分栏；
baseline：accept-all（召回 0、接受 1.0）与随机（0.5）。
提交通道 `frontend/scripts/_hpc_e5_review.py`，产物 `review-report-hpc.json`。

## 首轮训练结果（HPC，2026-11-30，`review-report-hpc.json`）：负结果

| 臂 | T62 缺陷召回 | T62 接受行通过 | E1v3 缺陷召回 | E1v3 接受行通过 | balancedAcc |
| --- | --- | --- | --- | --- | --- |
| joint | 0.0 | 1.0 | 0.0 | 1.0 | 0.50 |
| clause-max | 1.0 | 0.0 | 0.95 | 0.073 | 0.50 / 0.511 |

两臂都塌到类先验捷径：joint 全接受，clause-max 全拒绝；34 条训练行（T62 train）
在这个规模下学不到"事实是否支持句子"。按先定标准（reject 召回显著高于随机且
不误伤接受行）未达成，判负。不继续调损失/阈值硬追。下一步选项（按代价排序）：

1. 扩大审查训练对（T62 之外的真实接受/缺陷句，独立标注）；
2. 改为子句级对照（缺陷句 vs 其改动前原句）而不是独立句二分类；
3. 换更大编码器或教师蒸馏。

在拿到新数据前，审查职责不接产品路径。

## 第二轮训练（预登记，2026-11-30）

- 训练：T62 train 34 + `extra-real-v3` 77（回合与基准不相交）；测试：T62 test 26 +
  E1v3 基准 75（只评不训）；另报 `E1v3_extra_train` 作拟合检查。
- 判据（与首轮相同）：缺陷召回显著高于随机，且不误伤接受行——首轮两臂塌到类先验
  （balancedAcc 0.50）；本轮要求 T62 test 与 E1v3 基准上 balancedAcc > 0.5 且
  supportedAccept ≥ 0.8。未达即判负并停止该路线或换任务形式（子句级对照）。
- 注意：E1v3 基准与 extra 同生成分布、按回合隔离，独立性弱于 T62；报告需分栏注明。

## 追加真实训练对（`extra-real-v3.jsonl`，2026-11-30）

E5 首轮负结果的主因是训练对太少（T62 34 行）。这里把 E1 v3 重跑中**未参与 E5 基准**
的回合扩标成句级训练对：

- 来源：T111 v3 重跑 31 回合中未被 E1 标注的 19 个回合；smoke-02/04 因结算事实为空
  无法评判，跳过；实际 17 回合、77 句（supported 61 / defect 16）。
- 隔离：E5 基准的 E1v3 行来自 E1 已标注的 12 个回合，本文件按**回合**与其不相交；
  T62 的 split 不变。训练时用本文件 + T62 train，测试仍用 T62 test 与 E5 基准。
- 标注：本 Agent 按 E1 口径逐句判 supported / defect（invention / contradiction），
  单评审；note 记录依据。不是独立面板，不作泛化证据。
- 已知限制：同一 v3 生成分布、同一世界；句级标签的边界（细节新增算不算 invention）
  与我此前标注保持同一口径，但仍是主观判断。

## 第二轮训练结果（2026-11-30，HPC，`review-report-hpc-v2.json`）：负结果

训练 111 行（T62 train 34 + extra-real-v3 77）：

| 臂 | T62 test balancedAcc | E1v3 基准 balancedAcc | 判据（>0.5 且接受 ≥0.8） |
| --- | --- | --- | --- |
| joint | 0.385（召回 .308 / 接受 .462） | 0.541（召回 .10 / 接受 .982） | 未过 |
| clause-max | 0.462（召回 .538 / 接受 .385） | 0.482（召回 0 / 接受 .964） | 未过 |

训练集拟合好（joint 0.719 / clause-max 1.0 on extra）但迁移差：clause-max 基准缺陷
召回 0——仍是记忆而非判断。加数据没有修复；按预登记判负，**停止句级二分类路线**，
下一步只能是任务形式更换（子句级对照：缺陷句 vs 其改动前原句）或更大编码器，且需
新的证据/数据再投入。审查职责不接产品。
