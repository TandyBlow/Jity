# E3 显式选择 + 受限实现（预登记，2026-11-30）

**问题.** 显式事实选择（E2 选择器）能否让 v3 的权限/事实错误低于隐式选择？

**臂.**
- A0：原始 prompt（完整事实块，含意图行、独立标记行、meta 行）。
- A1：同一 prompt，删除 E2 标为 forbidden 的片段（意图行、独立结果标记、meta 行），
  保留 must 与 optional；标点清理；不删嵌在 must 结果文本内的标记。
- 同一模型（v3 adapter `~/v3_run/l17v3`）、贪心解码、`max_new_tokens=160`、
  `max_len=1024`；A0/A1 用同一份 `prompts.jsonl`，逐条配对。

**输入.** E2 已标注的 28 个 T111 玩家回合（31 条真实 prompt 的子集）；
`prompts.jsonl` 56 行（a0-*/a1-*），由 `build_prompts.py` 生成并逐条校验
（keep 片段全在、独立 forbidden 片段已删）。

**评判.** 逐句对照**完整原始事实块 + E2 标签**（不是 A1 的删减块）：
1. `unsupported`：句子断言了事实块中不存在的动作/物体/人物/结果（E1 口径）。
2. `permission`：句子把三值轴写反——action_exists=no 写成已发生、
   achieved 写成"没做/没发生"、partial 写成达成或完全失败、blocked/failed 写成成功。
3. `mustOmission`：must 片段没有任何句子反映（E1 mechanical 覆盖率口径）。
盲评：隐藏臂标签、打乱顺序，两遍独立判定；分歧率 >20% 的回合判据作废。

**先定标准.** A1 的 permission 错误回合数比 A0 少 ≥5（共 28 回合）；
unsupported 句率 A1 ≤ A0 + 0.02；mustOmission A1 ≤ A0。任一不满足即判负。

**限制.** 评判由本 Agent 完成（非独立评委），真人评价单列；单世界、28 回合；
A1 只是 prompt 级约束，不代表训练后的实现器。

**产物.** `prompts.jsonl`、`preds.json`（HPC 贪心输出）、`judgments.jsonl`、
`e3-report.json`。
