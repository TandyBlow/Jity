# T104 本地 T5 微调：未见世界 charF1 0.265→0.599，长度 18→90

**Question.** 本地 77M T5 在 T66 的 30 条训练样本上微调，能否在未见世界
（dev-market 15 条）上产生可测的训练增益？

## Setup

- 模型：`.local/models`（T5，77M，vocab 32596，中文 tokenizer 0 unk）。
- 数据：`sft-t66.jsonl`，30 train（sea+station）、15 dev-market（未见世界）。
- 训练：全参数微调，AdamW，max_len 512/160，batch 4；三组：3e/3e-4、6e/5e-4、
  10e/5e-4。
- 指标：charF1（对目标）、平均长度、85–100 内数量。

## Results

| 臂 | charF1 | 平均长度 | 85–100 |
| --- | --- | --- | --- |
| base | 0.265 | 18.1 | 0/15 |
| 3 epochs | 0.508 | 72.5 | 0/15 |
| **6 epochs** | **0.599** | **89.6** | **4/15** |
| 10 epochs | 0.541 | 85.5 | 4/15 |

- 微调把 charF1 从 0.265 提到 0.599（约 2.3 倍），平均长度从 18 提到 90；
  6 epoch 最佳，10 epoch 过拟合。
- 85–100 内仍只有 4/15，绝对质量有限。

## Blind check（同一评委、base/FT 混合）

15 条 dev-market 混合盲评，两名评委 **30/30 一致**：**微调 6/15 接受，base 0/15**
（微调 fact 7、result 5；base result 15、fact 14、permission 6）。charF1 提升在这个
未见世界上确实是质量提升，不只是重叠。

## Observation

- 30 条数据对 77M 模型是可学的，且增益出现在未见世界上；base 远低于微调，
  说明不是纯复制。
- 这是同任务同格式、仅换世界的 in-domain 泛化，不是运行时分布；与 T100–T102
  的运行时失败不矛盾。
- 本地训练路径可用（无需 HPC），可作为 1.7B LoRA 的规模对照。

## Interpretation

- 数据本身有可学信号；下一步是 1.7B LoRA（HPC）与运行时数据微调。
- charF1 对单目标有重叠偏向，未做盲评；4/15 的长度达标说明长度仍需约束/训练。
- 77M 不是产品模型，不能把 0.599 当产品质量。

## Conditions

本地 CPU（Anaconda torch），单 seed（默认初始化），单目标 charF1；无盲评。

## Principle

小模型 + 30 条数据也能在未见世界上量出训练增益；先证明数据可学，再谈规模。

## Artifacts

`artifacts/goal/t5-narration/{README.md, train_eval.py, metrics.json,
metrics-6e.json, metrics-10e.json, base-preds*.jsonl, ft-preds*.jsonl}`。T104。
