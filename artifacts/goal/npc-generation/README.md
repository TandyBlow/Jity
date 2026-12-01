# NPC 行动生成种子（S47 behaviorGenerator，2026-11-30）

**任务.** 输入 `BehaviorGenerator` 的运行时形状（角色 id/名、人格、理智、任务清单、
同室人物、场景物品、持有物、最近事件、行动历史），模型按顺序给出 2–4 个具体行动
（text/verb/category/targetId/objectId/locationId/planStage）；引擎丢弃未知 id、
`checkActionText` 不过的提案，第一条合法提案执行。这是生成，不是排序：程序模板
候选只在无合法提案时回退（S50 ranker 只作回退臂）。

## 种子（`rows.jsonl`，15 行 / 40 提案）

- dragon 世界 5 个 NPC：诺诺（巷）、芬格尔/秦越（器材棚）、林亦舟（西回廊）、
  唐骁（庭院），各 3 个事件变体：无事件、任务相关事件、突发。
- 输入由静态世界 JSON 组装：真实 id、房间、人格文本、理智、任务、持有物；
  `recentEvents` 是作者构造的变体，不是真实回放。`EXTRA_VISIBLE` 只处理
  "事件把某人带进房间"（芬格尔的检修门变体加路明非）。
- 每提案带一行 `rationale`（标签元数据，不进运行时形状）。

## 校验（`python artifacts/goal/npc-generation/build_seed.py [check]`）

- id 必须存在于世界；提案 2–4 条；非空、≤80 字、无第一人称"我"；
- 不得照抄任何任务目标（去标点后连续重合 ≥8 字即失败）；
- 不得对不在场者做定向互动（复用运行时 DIRECTED 动词窗口，≈5 字）；
- 不以主角名开头而句中没有本角色名（attribution swap）。
- 当前 15 行 / 40 提案 0 problems；`check` 只复验不写盘。

## 限制

- 标签由本 Agent 撰写，不是独立金标；单世界、单场景组；不可作泛化证据。
- 尚无真实运行投影捕获：本机可用内存 3.6 GB，页面回合需 6–7 GB；S47 端口已接线
  并有单测，页面未开臂。

## 评价协议（先定）

- 留出世界/场景（另一世界或改造场景），不与种子同场景。
- 指标：任务推进（提案是否服务某 pending 任务）、重复率（与 recent/history
  连续重合 ≥8 字）、目的性（有明确对象或地点）、合法性（运行时 `checkActionText`
  通过率）。人工盲评单列；不看动作多样性。

## 评分器（`eval_proposals.py`）

```bash
python artifacts/goal/npc-generation/eval_proposals.py                 # 自检（用种子提案，非模型）
python artifacts/goal/npc-generation/eval_proposals.py --preds p.jsonl # 模型预测
```

`p.jsonl`：`{"id","proposals":[...]}`，按模型顺序。报告 legalityRate、
engineAcceptRate（首条合法=引擎实际执行）、firstProposalLegalRate、taskLinkRate
（合法提案带 pending `taskId`）、purposefulRate（有对象/地点）、repetitionRate
（与 recent/history ≥8 字重合）；产物 `eval-report.json`。种子自检：40 提案
legality 1.0、taskLink 0.8、purposeful 0.775、repetition 0.0（上界自检，不是模型结果）。

## 下一步

1. 页面加 `?behaviorGen=record` 捕获臂（生成器返回 null，行为不变）→ 真实投影；
   需在可用内存充足的窗口跑，跑前看 `resources/local-inference.lock`。
2. 用真实投影扩标到 100–200 行，先验证输入表示与任务定义，再谈 500+。
3. HPC 小模型微调（S47 数据规格：场景/任务/知识/历史/人格 → 有序行动 + 理由）。
4. 通过后接页面 `?behaviorGen=model` 臂，与模板/ranker 对照。

## 页面捕获尝试（2026-12-01）

- 真实页面 2 回合 × 两次：`?narrationCandidate=rules&action=space&behaviorGen=record`（micro 默认）
  与再加 `micro=0`。armInfo 均记录 `behaviorGen=record`、`action=space`，但证据里
  `behaviorInputs` 为 null——**生成器从未被调用**：微行为端口（第一次）先接管了 NPC 行动；
  关闭微端口后（第二次）space 臂仍未走到生成器（early-handback 下这些回合可能没有 NPC 行动）。
- 第二次 `micro=0` 结算走 LLM 臂：单回合 195.2 s / 50.0 s，明显慢于微端口默认。
- 结论：捕获臂接线在位但调用路径需要调试（space 臂的 NPC 行动分支在什么条件下触发、
  与 early-handback/调度顺序的关系）；在查清前不重试第三次。
- 证据：`results/product/evidence/smoke-behaviorgen-record-20261201.json`（null）、
  `smoke-behaviorgen-record2-20261201.json`（null）。

## 真实捕获成功（2026-12-01，第三次尝试）

- 修复：捕获数组持久化到 `sessionStorage` 并在页面加载时回填（harness 在我 dump 前
  会 reload，之前 window 全局被清空）；harness dump 增加 sessionStorage 兜底。
- 结果：`?narrationCandidate=rules&action=space&behaviorGen=record` 两回合捕获
  **26 条真实 BehaviorGenerator 输入**（13 NPC × 2 回合），字段 = S47 端口形状
  （actor/personality/sanity/tasks/visible/items/held/recentEvents/history）；
  4 条带 recentEvents（其余为空）。
- 数据集：`runtime-inputs.jsonl`（带 source/sourceTurn）；证据
  `smoke-behaviorgen-record3-20261201.json`。
- 下一步：先给这 26 条真实输入按 S47 规范手写提案（2–3 条/行）+ 理由，形成
  真实格式的开发集；再考虑扩到 100+ 与 HPC 微调。生成器（`?behaviorGen=model`）
  仍不接。

## 真实输入提案（批次 1，2026-12-01）

- `author_real.py` + `runtime-proposals.jsonl`：前 6 条真实输入（caesar/chu/doctor/
  fingel/lin/manstein）共 15 条有序提案，全部通过现有校验（id、目标照抄、不在场互动、
  问句边界）。样板确立后按同样口径补其余 20 条。

## 真实输入提案（批次 2，2026-12-01）

- 补齐第一回合全部 13 个 NPC：`runtime-proposals.jsonl` 现含 13 行 / 29 提案，
  全部通过校验（含两条目标照抄的返修）。第二回合（npc-real-014..026）留待下一批。

## 真实输入提案完成（2026-12-01）

- 26 条真实捕获输入全部手写提案：`runtime-proposals.jsonl` 26 行 / 55 提案，
  全部通过结构校验（id、目标照抄、不在场互动、问句边界）。
- 这是 NPC 生成线的第一批真实格式开发集；下一步：再捕获 2–3 个会话扩到 ~80 行，
  再做「留一会话」的可学性验证（提案生成或排序），通过后才谈 HPC 微调与
  `?behaviorGen=model` 臂。

## 第二会话捕获与全量提案（2026-12-01）

- 第二会话（2 回合、不同输入）捕获 25 条，总输入 **51 条**（13 NPC × 4 回合左右；
  manstein 少 1 条）。19 条与已有状态完全一致（初始场景），直接复用提案；
  6 条新状态手写（030/033/034/041/045/046）。
- `runtime-proposals.jsonl` 现为 **51 行 / 107 提案**，全部通过结构校验。
- 距 ~80 行目标还差一个会话；随后做「留一会话」可学性验证。

## 第三会话与数据集完成（2026-12-01）

- 第三会话（2 回合）捕获 26 条，总输入 **77 条**；新增状态仅 2 条需手写（068/072），
  其余 24 条状态完全一致直接复用。`runtime-proposals.jsonl` 现为 **77 行 / 161 提案**，
  全部通过结构校验。
- 三个捕获会话（uk-unknown-2 / nb2 / nb3）成为天然的「留一会话」切分单位。
- 下一步（预登记待写）：留一会话的提案可学性验证——给定输入与候选提案集
  （正确提案 vs 跨 actor 置换的干扰项），训练/评估一个小模型对候选排序；
  判据：留出会话上正确提案 top-1 显著高于随机（1/候选数），且不依赖程序规则打分。
  通过后才谈生成式提案与 HPC 微调。

## 排序可学性结果（2026-12-01，HPC 285069）：负结果

三折留一会话 CV：

| 留出会话 | AUC | top-1 | 随机 top-1 | 首提案 top-1 |
| --- | --- | --- | --- | --- |
| nb2 | 0.498 | 1.000 | 0.229 | 0.480 |
| nb3 | 0.492 | 0.962 | 0.243 | 0.500 |
| uk | 0.566 | 1.000 | 0.257 | 0.615 |

- **AUC ≈ 0.5 → 判负**（判据 ≥0.7）。top-1 虚高是并列分数按候选列表顺序取最大值
  的伪象：正例先入列表，平分时 `max` 返回第一个元素。此指标在 AUC≈0.5 时不可解释。
- 结论：MiniRBT pair 打分在 77 行/52 训练行规模下学不到「提案是否属于该演员」；
  按协议不加轮数，先修输入表示/数据（结构化任务/事件、同演员困难负例、或更大编码器）。
- 首跑因 session 解析 bug 作废；本轮为修复后结果。

## 排序可学性 v2 结果（2026-12-01，HPC）：正结果（匹配），排序未验证

三折留一会话（任务 v2：硬负例=同一提案配错演员投影）：

| 留出会话 | AUC | **硬负例 AUC** | 易负例 AUC | top-1 | 随机 | 首提案 top-1 |
| --- | --- | --- | --- | --- | --- | --- |
| nb2 | 0.844 | **0.869** | 0.835 | 0.840 | 0.204 | 0.360 |
| nb3 | 0.991 | **1.000** | 0.988 | 0.962 | 0.204 | 0.385 |
| uk | 0.988 | **0.988** | 0.988 | 1.000 | 0.206 | 0.385 |

- **判据通过**：AUC ≥0.7 且 top-1 ≥随机+0.15；关键是硬负例也过（0.869–1.0），
  说明模型能判断「提案是否匹配该演员的持有/可见/任务」，不是只靠文本风格。
- 边界：`firstProposalTop1` 0.36–0.385 ≈ 组内随机——**排序/生成未验证**，当前能力是
  归属/匹配判别（可作候选过滤或验证器），不是“选出第一行动”。
- 下一步：把该判别器作为提案验证端口（生成器可在后续实验中由更大模型产出候选，
  判别器负责过滤）；或扩数据后测试排序目标（成对偏好）。

## 提案生成可行性试点（2026-12-01，HPC 285076）：负结果

三折留一会话（Qwen3-0.6B LoRA，epochs 5，贪心，max_new 320；协议
`generation-protocol.md`）：

| 留出会话 | JSON 解析 | 合法性 | 首条合法 | 重复率 |
| --- | --- | --- | --- | --- |
| nb2 | 1.0 | 0.941 | 1.0 | 0.0 |
| nb3 | 1.0 | **0.722** | 0.769 | 0.019 |
| uk | 1.0 | 0.83 | 0.923 | 0.0 |
| 均值 | 1.0 | **0.831** | 0.897 | 0.006 |

- **判负**：合法性均值 0.831 < 0.9，nb3 单折 0.722 < 0.8；解析/首条/重复判据通过。
- 失败类型：①id 语义误用（`targetId` 填物品、凭空发明 `blue_radio/empty_bed/radio_su/kai/gun`）；
  ②不在场互动（让角色对 visible 之外的人说话）；③照抄任务目标 ≥8 字。
- 训练会话上同样失败（nb3 train 合法性 0.686）→ 不是过拟合，是容量/数据限制。
- 按协议不加轮数、不改规则；0.6B 生成线到此为止，下一步要么更大模型要么更多/更好的
  数据（含 id 语义与在场约束的标注），在 `generation-protocol.md` 之外另立实验。
- 报告：`generation-report.json`；预测留档 `.local/npc-gen/preds-{eval,train}-<fold>.json`。

## 容量对照结果（2026-12-01，HPC 285084）：1.7B 仍负

同数据、同切分、同判据、同解码，仅换 Qwen3-1.7B：

| 留出会话 | JSON 解析 | 合法性 | 首条合法 | 重复率 |
| --- | --- | --- | --- | --- |
| nb2 | 1.0 | 0.865 | 0.92 | 0.0 |
| nb3 | 0.923 | 0.882 | 0.958 | 0.0 |
| uk | 0.962 | 0.868 | 0.96 | 0.019 |
| 均值 | 0.962 | **0.872** | 0.946 | 0.006 |

- **判负**：合法性均值 0.872 < 0.9（单折均 ≥0.8，方差比 0.6B 小）。按预登记判读：
  瓶颈是数据/表示，不是单纯容量——train 会话同样只有 0.83–0.874。
- 失败类型（eval 折，截断列表内计数）：targetId 7、locationId 5、objectId 1（id 语义/
  抄写）、照抄任务目标 7、JSON 解析失败 3、第一人称 1。
- 结论：精确 id 抄写是主要负担；下一步实验应改表示（预测实体名、内核确定性映射到 id），
  另立预登记，不在此协议内继续。
- 报告：`generation-report-1.7b.json`；预测留档 `.local/npc-gen-1.7b/`。

## 名称表示实验（2026-12-01，HPC 285089）：0.6B 判负

同数据、同切分，目标改为 `targetName/objectName`（取自输入清单），内核精确映射：

| 留出会话 | JSON 解析 | 合法性 | 首条合法 | 未解析名率 |
| --- | --- | --- | --- | --- |
| nb2 | 1.0 | 0.88 | 0.92 | 0.12 |
| nb3 | 1.0 | 0.827 | 0.885 | 0.173 |
| uk | 1.0 | **0.792** | 0.923 | **0.208** |
| 均值 | 1.0 | **0.833** | 0.909 | **0.167** |

- **判负**：合法性 0.833 < 0.9（uk 0.792 < 0.8）、未解析名率 0.167 > 0.1。
- 与 id 表示同一水平（0.6B：0.831 vs 0.833）→ **id 抄写不是主因**；失败集中在内容
  接地：25 条引用输入清单之外的实体（凯撒/空床/冷敷袋/折叠梯/“能听见的人”）、
  10 条不在场互动、2 条照抄目标。
- 按名称协议：合法性均值 <0.9 才跑 1.7B，已提交 1.7B 版本（只跑一次）。
- 报告：`generation-names-report.json`；预测留档 `.local/npc-gen-names-0.6b/`。
