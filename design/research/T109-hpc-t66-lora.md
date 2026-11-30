# T109 HPC 1.7B LoRA：未见世界 charF1 0.724→0.795，盲评待齐

**Question.** 77M T5 在 T66 上有真实训练增益（T104）；换 1.7B + LoRA 后，
未见世界 dev-market 上的增益是否仍在？这是本轮第一次实际跑成的 HPC 训练
（job 284378；此前网络 10060 超时 6 次）。

## Setup

- 模型：远端 Qwen3-1.7B 副本；LoRA r16、alpha 32、dropout 0.05、8 epoch、
  lr 2e-4、batch 2、grad-accum 4、max-len 1024；base 臂为同一模型 0 epoch。
- 数据：`sft-t66.jsonl`，train 30（sea+station），dev-market 15（market，
  未见世界）。
- 训练：120 步 loss 0.752→0.0425（30 行，过拟合预期）。
- 指标：charF1（对目标）、平均长度、85–100 内数量；预测文件已取回并脱敏。

## Results

| 臂 | charF1 | 平均长度 | 85–100 |
| --- | --- | --- | --- |
| base 1.7B | 0.724 | 107.4 | 4/15 |
| LoRA 8e | **0.795** | 97.9 | 4/15 |

盲评（base/LoRA 交错 30 条，两名评委，一致 25/30）：评委 A base 7/15、
LoRA 14/15；评委 B base 4/15、LoRA 12/15。**LoRA 12–14/15 vs base 4–7/15**。

## Observation

- 1.7B base 已能按格式产出（0.724），远高于 77M base（0.265）；LoRA 再
  加 0.071，长度从 107.4 收向区间（97.9）。
- 对照 T104（77M 全参：0.599，盲评 6/15 vs base 0/15）：1.7B base 的
  charF1 就已高于 77M 微调，LoRA 盲评数是关键量。
- 单评测世界、单目标、30 条训练；train loss 0.04 说明记住训练集，charF1
  只作参考，盲评为准。

## Conditions

单 seed；LoRA 超参未调（r16/8e 为计划值）；评测目标为助手撰写，非人工金标；
HPC 队列共享 GPU，耗时未计。

## Artifacts

`artifacts/goal/t5-hpc/{README.md, base-market.json, lora-market.json}`。
提交脚本为本地未跟踪 `frontend/scripts/_hpc_t66.py` 与 `hpc_narr_lora.py`。
T109。
