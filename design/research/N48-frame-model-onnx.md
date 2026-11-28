# N48 帧模型资产：99K 参数、ONNX 456 KB、与 PyTorch 80/80 一致、CPU 1.1 ms

**Question.** N43 的 99K 字符指针模型能否作为交付资产：导出 ONNX、与训练环境一致、
体积与推理耗时多少？

**Setup.** 模型 = N43 的 E52 小臂结构（d=48、2 层、ff=128、98,994 参数），训练数据 =
E51 的 160 帧 + 87 条教师适配真实帧。导出 `torch.onnx.export`（opset 17，动态长度），
ONNX Runtime CPU 执行；在 10 条留出真实子句上比较 PyTorch 与 ORT 的句式 argmax、
每个槽位的 start/end argmax（共 80 个判定）。

**Results.**

| 指标 | 值 |
| --- | --- |
| 参数量 | 98,994 |
| PyTorch checkpoint | 416 KB |
| ONNX 模型 | 456 KB |
| PyTorch/ORT 判定一致 | **80/80** |
| CPU 推理（384 字输入） | PyTorch 2.50 ms / ORT **1.13 ms** |
| 浏览器（onnxruntime-web, wasm）一致性 | **ok**：pattern 37/37，4 个槽位的 start/end 与 PyTorch 全等 |

- 质量（本次保存的模型实测）：oracle 句式 charF1 0.600、自由句式 0.602、句式准确率
  0.672（N43 早先一次运行是 0.618/0.614/0.656，单种子下有约 ±0.02 的波动）。
- 仍低于逐字基线 0.845（N44），所以只作为研究资产，不接产品。

**Interpretation.**
- 微模型路线的“资产形态”已经满足 Goal 的部署要求：体积 456 KB、CPU 1.1 ms、ONNX 与
  训练环境逐判定一致——放进浏览器或 worker 的成本可以忽略。
- 质量差距不在部署，而在标注（N40–N43）。这份资产是后续“覆盖约束下的句式选择”
  实验的起点，不是产品候选。

**Caveats.** 单种子、61 条留出测试；浏览器验证用 onnxruntime-web 的 wasm 后端、
单条输入；未接产品路径。

**Artifacts.** `artifacts/goal/narration-decomp/{frames-neural-small.pt,
frames-neural-small.onnx, export_frames_onnx.py, frames-onnx-summary.json}`；
浏览器探针源文件 `artifacts/goal/narration-decomp/onnx-probe/{frames-probe.html,
frames-probe-input.json}`；使用时把探针、输入与 `frames-neural-small.onnx` 复制到
`frontend/public/ort/`（该目录是构建生成物、被 gitignore），访问 `/ort/frames-probe.html`。N48。
