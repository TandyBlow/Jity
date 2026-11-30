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

## 审查器基线（`train_reviewer.py`，待 HPC）

MiniRBT-H256 二分类，只用 T62 train（34 行）训练，T62 test 与 E1v3 全为测试。
两个输入臂：`joint`（句+完整事实，256 token 截断，句在首段）与
`clause-max`（按 `；` 切事实子句，逐子句打分取最大 margin，MIL）。
报告 defectRecall / supportedAccept / balancedAcc，按 source/split 分栏；
baseline：accept-all（召回 0、接受 1.0）与随机（0.5）。
提交通道 `frontend/scripts/_hpc_e5_review.py`，产物 `review-report-hpc.json`。
