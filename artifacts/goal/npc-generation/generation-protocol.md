# NPC 提案生成可行性试点（预登记，2026-12-01）

**问题.** `?behaviorGen=model` 需要模型按 S47 输入形状生成 2–4 条有序提案；
匹配判别（v2，AUC 0.844–0.991）已验证归属可学，但生成未验证。0.6B 能否在
77 行/161 提案上学会生成结构合法、与原演员匹配的提案？

**数据.** `runtime-proposals.jsonl`（77 行，三会话 uk/nb2/nb3，作者标注）。
按会话留一：训练 51–52 行，留出 25–26 行；不按行随机切分、不跨会话泄漏。

**形式.**
- 输入：S47 形状 JSON（actorId/actorName/personality/sanity/tasks/visible/
  items/held/recentEvents/history），与运行时端口一致。
- 输出：JSON 数组，2–3 条提案，键 `text/verb/category` + 可选
  `objectId/targetId/locationId/planStage`；按优先级排序。
- 模型：Qwen3-0.6B LoRA r16，lr 2e-5，max_len 4096，epochs 5，thinking 关闭，
  贪心解码，max_new 320。

**判据（留出会话，逐折报告；未达即负）.**
1. JSON 可解析率（输出为 2–3 元素数组）均值 ≥0.9，单折 ≥0.8；
2. 合法性（`proposal_issues` 全过）均值 ≥0.9，单折 ≥0.8；
3. 首条合法率 ≥0.8（引擎执行首条合法提案）；
4. 重复率（与 recentEvents/history ≥8 字重合）≤0.1；
5. 报告 purposefulnessRate（有对象/地点），不作门槛；
   排序质量不在本试点判定（匹配研究已示排序未学到）。

**执行.** HPC 一次作业跑三折（`_hpc_npc_gen.py`），产物
`generation-report.json`；通过后才谈更大模型与页面端口；未通过则记录失败类型
（结构/合法性/重复），不加轮数、不改数据规则。

**明确不做.** 不用程序模板拼提案；不以匹配判别器冒充生成器；不改默认路径。
