# T74 I45 复现：22/45 事实、16/45 联合；T66 没有多行拆分，修正“逐条”表述

**Question.** T72 的 I45 管线（单句改写结算结果 + 确定性状态句补齐）报 26/45 事实、
20/45 联合。这个数字能否复现？以及 T66 是否真的包含“多条结算结果逐条拆分”？

## Setup

- 输入：T66 全量 45 条（`artifacts/goal/new-scene-narration/rows.jsonl`），
  `prompts-I.jsonl` 46 个 prompt（44/45 行只有一条结算结果，1 行两条）。
- 生成：Qwen3-1.7B page-v3 LoRA Q4_K_M，本地 llama-server，
  `/v1/chat/completions`，temp 0.2，max 200，与 T72 各臂同一模型。
- 拼装：`assemble_lines.py`；评价：3 个 15 条分片的独立助手盲评（新评委，同一
  fact/result/permission rubric），与 T72 原评委无重叠。

## Results

| 臂 | 事实接受 | 长度 85–100 | 联合 | permission 拒绝 |
| --- | --- | --- | --- | --- |
| I45（T72 原判） | 26/45 | 32/45 | 20/45 | 0 |
| I45（2026-11-30 混合重判） | 23/45 | 32/45 | 17/45 | 3 |
| R（同 prompt 重跑 + 新盲评） | 22/45 | 33/45 | 16/45 | 6 |

- R 与 I 的拼装文本 19/45 完全相同；逐行判决一致 38/45（84%），双方都接受 19 条。
- R 的拒绝类型：fact 15、result 13、permission 6；I 混合重判 fact 13、result 14、
  permission 3；原判 permission 0。
- 结论：事实接受率在 22–26/45（49–58%）、联合在 16–20/45（36–44%）区间内可复现；
  长度稳定在 32–33/45；permission 拒绝数在 0–6 间波动，应按区间报告。

## T66 的数据形状

- 45 行中 44 行的结算段只有一条结果（没有 `；`），1 行两条（ns-station-005）。
  D45 与 I45 读取同一条结果文本，区别只在 prompt：D 要求模型一次写 2–3 句
  85–100 字；I 只写一句、长度交给拼装。
- 因此 T72 里“更细的任务分解 / 逐条改写”的说法不准确：I45 相对 G45 的增益来自
  把“句子改写”与“长度补齐”拆成两阶段并收紧改写 prompt，不是把多条结果拆开。
  T72/T73 记录与 README 已按此修正。

## 基础设施错误（已排除的数据）

- 复现尝试先用 raw `/completion` 发送同一批 prompt：模型回显 prompt、循环复读，
  5/45 输出含 prompt 原文，长度 21/45 达标，盲评仅 4/45 接受。该臂无效，不是
  数据结论，已丢弃。
- 同一 prompt 改走 `/v1/chat/completions` 后输出恢复为干净单句，并与 T72 I45
  输出 19/45 完全一致。`gen_local.py` 已固定使用 chat 端点并注明原因。

## Interpretation

- I45 的聚合数字是可复现的：同 prompt 重跑的事实接受率差 1 条（23 vs 22），联合
  差 1 条（17 vs 16）；原判 26/20 偏乐观但在评委噪声内。
- 评委噪声主要落在 permission 与个别事实边界；同一条输出换评委可能由接受变拒绝。
  报告管线成绩时应同时给一次重跑和一个独立盲评，而不是单次单评委的点估计。
- T73 雨林 9/15（60%）与 I/R 的 15/45 区间同一水平；雨林不是“粗粒度变体”，
  它就是同一管线在第四个世界上的留出结果。

## Conditions

本地 llama.cpp，temp 0.2，单 seed；45 条 T66 输入；助手盲评，未做人工盲评；
模型与产品候选同一 GGUF，非浏览器 wllama 路径。

## Principle

管线结论要能同 prompt 重跑复现，并区分“输入分解”与“prompt 改写”两种机制；
声称拆分带来增益前，先检查数据里到底有几条可拆的行。

## Artifacts

`artifacts/goal/model-eval-newscene/{gen_local.py, score_mixed.py, assemble_lines.py,
build_line_prompts.py}`（已跟踪）；`.local/model-eval/{prompts-I.jsonl,
v3-R-outputs.jsonl, v3-R-assembled.jsonl, judge-R.jsonl, judge-R-out-all.jsonl,
judge-K.jsonl, judge-K-out-all.jsonl, map-K.json, map-R.json}`（本地工作区；K 臂为
无效实验，仅留作错误记录）。T74。
