# T77 第三世界（铜矿）复验：结构化输入再次消掉主角发言，接受 2/15→5/15

**Question.** T76 在渡口（发现问题的地方）用 JSON 结算记录把联合从 3/15 提到 6/15。
换一个对两种格式都不知情的作者写的第三个世界，结构化输入是否仍然更好？

## Setup

- 世界：`mine` 初冬山里铜矿；主角石川，NPC 老贺/白露/小丁。
- 作者：新助手 agent，只给产品 `src` 格式与世界观，不给两种输入格式、不给历史输出；
  15 条，五种结果各 3 条，5 条带第二个 NPC 子句；ASCII 句点统一为 `。`。
- 两臂同源：`build_line_prompts.py`（内联）与 `build_structured_prompts.py`
  （JSON 记录），同一模型 Qwen3-1.7B page-v3 Q4_K_M，chat 端点，temp 0.2，max 200，
  `assemble_lines.py` 拼装。
- 评价：30 条混合盲评（两臂各 15，打乱），两名独立评委，**30/30 判决一致**。

## Results

| 臂 | 接受 | 长度 85–100 | 联合 | 拒绝类型 |
| --- | --- | --- | --- | --- |
| 内联 | 2/15 | 10/15 | 2/15 | fact 9、result 7、permission 4 |
| 结构化 | **5/15** | 8/15 | **4/15** | fact 8、result 5、permission 0 |

- 结构化输入再次把 permission 清零（4→0）；文本扫描：内联 3 条「石川说…」，
  结构化 0 条。
- 与 T76 渡口合并：结构化 13/30 接受 vs 内联 8/30；联合 10/30 vs 5/30。
  格式收益在一个对格式不知情的世界上复现。
- 该世界整体偏难（内联仅 2/15）；剩余拒绝是事实/结果：子句丢失与细节失真，不是发言。

## Observation

- 冒号触发说话归属是可复现的表示层缺陷；JSON 记录在两种世界、两种题面上都把它
  消除，而不是靠加词表或正则。
- 长度略降（10/15→8/15），说明格式修复不是全赢；联合仍翻倍。
- 同一世界内两臂判决 30/30 一致，评委噪声不足以解释 2→5。

## Interpretation

- 输入表示（结算记录格式）应作为叙事管线的默认输入，而不是可选项；它同时消掉
  permission 失败并提升接受率，代价是个别行长度掉出区间。
- 下一个瓶颈是多角色覆盖：JSON 里已有第二条 NPC 子句，模型仍会整句丢掉。下一步是
  按角色拆记录、分别改写再合并的任务拆分实验，而不是继续换格式。
- 三个世界的联合率：雨林 9/15、渡口 3/15→6/15、铜矿 2/15→4/15；世界难度差异大，
  必须按世界报告。

## Conditions

本地 llama.cpp，temp 0.2，单 seed；30 条（两臂各 15）；助手盲评，未做人工盲评；
模型与产品候选同一 GGUF，非浏览器 wllama 路径。

## Principle

格式修复要在“发现问题之外”的世界上复验；同源两臂、混合盲评、两评委一致，
才能把收益归因到输入表示而不是题面难度。

## Artifacts

`artifacts/goal/holdout3-mine/{README.md, mine.jsonl, inline-assembled.jsonl,
structured-assembled.jsonl, judge-H3.jsonl, judge-H3-map.json,
judge-H3-out-a.jsonl, judge-H3-out-b.jsonl}`；构造脚本见
`artifacts/goal/model-eval-newscene/`。T77。
