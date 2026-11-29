# NPC 行动价值（T49 batch 1）

100 个世界状态，每个状态下同一 NPC 有 3–4 个候选行动，分别标合理性、可执行性、
任务收益、风险（1–5）与选择依据。标签由助手按 rubric 独立撰写，不是程序评分。

## 格式

`{"id","world","state","actor","goal","candidates":[{action,reasonable,executable,taskGain,risk,reason}],"choice","choiceReason"}`

- `reasonable`：符合 NPC 的知识/人格/处境。
- `executable`：现有资源下能否做到。
- `taskGain`：对 `goal` 的推进。
- `risk`：对自身/同伴的危险与代价。
- `choice`：实际选择的候选行动（必须是候选之一）。

## 计数与切分

100 组 / 400 个候选；按 id 哈希 79 train / 21 test。评分分布：reasonable 5=102、
4=162、3=107、2=29（无 1）。

## 核验

- `pipeline/validate.py`：0 problems；choice 均在候选中；每组候选评分不全相同。
- 盲标抽样 30 组：choice 24/30 一致；四维 exact 42–55%、±1 以内 82–89%，MAE 0.56–0.78。
  评分可用，但 taskGain/risk 的边界仍有分歧。

## 缺口

缺少 reasonable=1 的明显不合理候选；风险与收益的权衡多为 3–5 档。下一批补 40 组
“看似合理但违背人格/知识”的负例，并做 2 人盲评一致性。
