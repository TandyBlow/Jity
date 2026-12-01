# Jity 数据与模型登记（2026-12-01）

只登记在库资产与已验证状态；权重文件不入库（`frontend/public/models/` gitignore），
哈希与字节见对应报告。实验结论以 `design/goal/ledger.md` 为准，本表只作索引。

## 数据集

| 路径 | 行/条 | 用途 | 状态 |
| --- | --- | --- | --- |
| `artifacts/goal/protagonist-model/adjust-seed.jsonl` | 27 | 主角 adjust 生成器种子 | 已用 |
| `artifacts/goal/protagonist-model/adjust-extra.jsonl` | 174 | 扩标注（7 批） | 已用 |
| `artifacts/goal/protagonist-model/adjust-train.jsonl` | 201（train 158 / eval 43） | SFT 切分（按输入分组，种子 20261201） | 首跑 partial |
| `artifacts/goal/protagonist-model/request-{40,80,100}.jsonl` | 40 / 80 / 100 | 主角运行时 LR 开发集 | 80 行采用；100 未采用 |
| `artifacts/goal/npc-generation/runtime-inputs.jsonl` | 77 | 真实 BehaviorGenerator 输入 | 已用 |
| `artifacts/goal/npc-generation/runtime-proposals.jsonl` | 77 行 / 161 提案 | 手写提案（匹配+生成开发集） | 生成线双负 |
| `artifacts/goal/npc-generation/gen-fold-*.jsonl` | 77×3 | id 表示切分（会话留一） | 已用 |
| `artifacts/goal/npc-generation/gen-names-*.jsonl` | 77×3 | 名称表示切分 | 285089/285258 均判负 |
| `artifacts/goal/narration-selection-e2/labels-abn{,-2,-3}.jsonl` | 28 回合 / 431 片段 | E2 三分类选择器 | 正结果 |
| `artifacts/goal/prose-review-bench/rows.jsonl` | 135 | E5 审查器 | 负结果 |
| `artifacts/goal/prose-review-bench/extra-real-v3.jsonl` | 77 | E5 第二轮 | 负结果 |
| `artifacts/goal/results-sft/records-dragon.jsonl` | 11 | results-SFT 派生 | 负结果 |
| `artifacts/goal/action-parse-structure/t111-train{4,5,6}.jsonl` | 27 / 34 / 20 | 解析扩标注 | 批次 6 已回退加载 |
| `artifacts/goal/item-positions/rows.jsonl` | 82 行 / 1140 对 | 物品位置 pair | 负结果，等成本决定 |

## 微模型（`frontend/public/micro/`，已入库）

| 文件 | 大小 | 用途 | 状态 |
| --- | --- | --- | --- |
| `runtime-decision-lr.json` | 55.9 KB，sha `332dfde0…` | 主角运行时 LR（修正 80 行） | 实验臂 `?protagonistModel=runtime-lr`，页面已验证 |
| `decision-grid-lr.json` | 1.2 MB | S48 场景网格 LR | 历史，默认不接 |
| `npc-ranker-lr.json` | 1.0 MB | S50 提案 ranker | 回退臂 |
| `behavior/continuation/task/*-int8.onnx` 等 | 各 ~10.5 MB | micro heads | 默认开启（见各任务端口） |
| `item-pair-int8.onnx` + manifest | 10.6 MB | 物品位置 pair | `?itemEffect=pair`，默认关 |
| `v3-candidate/encoder/decoder-kv-int8.onnx` | 52 KB / 10.5 / 4.6 MB | 叙事候选（实验） | 默认关 |

## 大模型（`frontend/public/models/`，gitignore，不入库）

- `Qwen3-0.6B-Q4_K_M.gguf` 396.7 MB；`Qwen3-1.7B-Q4_K_M.gguf` 1.11 GB。
- `qwen15b-page-v3-Q4_K_M.gguf` 986 MB —— 叙事 v3，页面默认。
- `qwen25-1.5b-narr-Q4_K_M.gguf` 986 MB —— 旧叙事臂。
- `qwen25-0.5b-onnx/` —— 0.5B ONNX 目录。

## 未入库工件（`.local/`）

- `selector-final/`：E2 选择器 int8 ONNX 10.55 MB，sha `57356686…`。
- `adjust-gen/`、`npc-gen/`、`npc-gen-1.7b/`：各实验预测与日志。
- `hpc_*` 远程训练产物在 HPC `~/` 工作目录。

## 阻塞与待办（截至 2026-12-01）

- 待内存窗口：t7 刷新缺陷修复后的 10 回合默认旁白臂复跑（`?events=1` 门槛）、两设备分叉复跑、
  离线/服务器关闭、默认叙事 + runtime-lr 冒烟、adjust 生成器盲评所需的回退臂动作捕获。
- 待用户决定：物品位置数据规模成本（大规模数据生成前报价）。
- 研究排队：adjust T5-77M 结构泄漏（3 条第一人称）后续需先预登记（困难负例或运行时结构拒收）；
  叙事消费事件的前置是结算源直接输出结构化字段（S5 源侧）。
- HPC：本轮未提交新作业；下次训练前先探活。
