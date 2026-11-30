# S64 开放行动解析：结构化指针表示（2026-11-30）

**问题.** S61 的自由 JSON 生成（字符级 seq2seq）在 12 真实 + 23 自撰测试行上
validJson 0.0。换成"结构化指针"表示：不生成 JSON，直接预测每个行动的
字符区间（span）与标志位，程序再组装成 ActionStructure。

## 数据（`rows.jsonl`，90 行）

- 来源：T63 真实输入 50 行（train 38 / test 12）+ T81 条件/指代自撰 40 行（dev）。
- 每行：text、split、compound、actionCount（1–4）、actions[≤3]{span,start,end,
  negated,hypothetical,intent}。90/90 span 均为原文连续子串。
- 限制：K=3 槽位，1 行 4 行动只评前 3；count 头支持 1–4。

## 表示

- 输入：原始玩家文本（中文逐字 token）。
- 输出：count（1–4）+ 每个槽位 start/end 指针 + negated/hypothetical 两位。
- 程序组装：span → 行动文本；指针天然保证"不编造 span"；实体 id 由后续
  目标/物品解析器（或现有 target 端口）绑定，不在本实验范围。

## 实验

`train_span.py`：MiniRBT-H256 多任务头（count CE + 每槽 start/end CE + flags BCE），
58 训练行、30 epochs、lr 5e-5；评价 dev 20 / test 12。

成功标准（先定）：

1. count 准确率显著高于多数类基线（训练集众数 2，约 46%）。
2. test 12 真实行 spanExactRate > 0（S61 为 0），且 dev 不塌。
3. compound 二分类准确率高于多数类。
4. 若只在 train 拟合而 dev/test 为 0：表示可行但数据不足，进入扩标注，
   不再回到自由生成。

## 结果（2026-11-30，`span-report.json` / `span-tolerance.json`）

| split | count acc | compound acc | span exact | span ±1 字 |
| --- | --- | --- | --- | --- |
| train（58） | 1.0 | 1.0 | 0.525 | – |
| dev（20，T81 自撰） | 0.60 | 0.65 | 0.25 | 0.556 |
| test（12，T63 真实） | **0.917** | **0.917** | **0.667** | **0.800** |

对照：S61 自由 JSON 生成 validJson 0.0；count 多数类（众数 2）在 test 上约 0.5；
compound 多数类约 0.44。四条先定标准全部满足（count>多数、test span>0、dev 不塌到 0、
compound>多数）。

注意：test 只有 12 行 / 15 个 span，且与 T63 训练同分布；dev（T81 自撰）明显更弱，
说明跨来源仍有落差；train span exact 仅 0.525 而 test 0.667，提示边界误差与
样本难度分布不同。方向为正，但离真实页面接入还差：实体绑定（target/item id）
未做、未见会话未验。

## 未见分布检验（10 条 T111 输入，`unseen-test.jsonl`）

人工标注 10 条真实 T111 玩家输入（20 个行动，含条件、意图改变、三连击），
只在训练集之外，不参与训练：

- 第一版标注未对齐训练约定（首个行动是否含"我"、是否带逗号）：span exact **0.05**、
  ±1 字 0.30——**标注约定本身就是一半的误差来源**（T47 教训）。
- 按训练约定重标：count **0.70**、span exact **0.35**、±1 字 **0.45**。
- 分布内 T63 test 是 0.917 / 0.667 / 0.80，说明 58 行训练下跨会话泛化明显下降；
  失败集中在三连击与条件句（count 2/1），以及逗号/主语边界。

结论：表示可行、结构永远合法；瓶颈是**真实分布的标注量**，不是再调模型或回归
自由生成。下一轮先标注 40–60 条 T111 风格输入作为训练行（留出会话），再评。

## 训练集增补（T111 风格标注，2026-11-30）

`t111-train.jsonl`：17 条人工标注（12 训练 / 5 talk 会话 dev），文本与真实会话
输入逐字一致；span 采用训练约定（首行动含主语、后续从动词起、不带行尾标点）。
会话隔离说明：unseen-test 含 push/smoke 会话的输入，与训练增补的 push/smoke 行
**同会话**，所以 unseen 数字偏乐观；talk 会话完全不参与训练，作独立 dev。

`train_span2.py`：58 + 12 = 70 训练行，30 epochs，评价 T81 dev、talk dev、
T63 test、unseen 10 条。

## 表示对比：全局指针 vs 字符 BIO（2026-11-30）

`train_span2.py`（70 训练行；指针头）与 `train_bio.py`（同数据；每字 B/I/O）：

| 评价集 | 指针 count / span | BIO count / span(±1) |
| --- | --- | --- |
| T63 dev（20） | 0.65 / 0.25 exact | 0.75 / 0.583 |
| talk-dev（5） | 0.80 / 0.50 exact | 0.80 / 0.50 |
| T63 test（12） | 1.0 / 0.667 exact（±1 0.80） | 1.0 / **1.0** |
| unseen T111（10） | 0.70 / 0.35 exact（±1 0.45） | 0.60 / **0.60** |

- BIO 在边界上全面更好（train ±1 1.0，test ±1 1.0，unseen 0.45→0.60），
  符合"边界是局部决策"的判断；代价是动作数（run 合并）在 unseen 上更弱（0.6）。
- 下一版：BIO 主干 + 独立的 count/合并头（或最小跨度约束），并在扩到 40–60 条
  T111 风格训练行后复测；会话隔离保持（talk 不训练，plan 不训练）。

**count 头验证（`train_bio_count.py` / `bio-count-report.json`，负结果）**：
BIO 主干 + CLS count 头 + 最小间隔合并/最长跨度中点切分——unseen 0.60/0.50、
talk-dev 0.33、T63 test 0.867，全面不如纯 BIO（0.60/0.60、0.50、1.0）。
中点切分破坏边界、合并只在下调时有效；**动作数缺口不是加一个头能解决的**，
纯 BIO 保持当前最佳，下一步仍是真实分布标注量。

## 扩到 81 训练行后的复测（纯 BIO，`bio-report-v2.json`）

新增 11 条 T111 训练行（batch2 物品动作 + abn-02）+ 3 条 plan 留出行
（`t111-train2.jsonl`；plan 只留出不训练，plan-01/02 在 unseen 里，同会话仅作诊断）：

| 评价集 | count | span ±1 |
| --- | --- | --- |
| T63 test（12） | 1.0 | 1.0 |
| talk-dev（5） | 1.0 | 0.667 |
| plan-dev（3） | 0.333 | 0.667 |
| unseen（10） | 0.5 | **0.65**（v1 0.60） |

- 边界继续随真实标注上升（unseen 0.60→0.65，talk-dev 0.50→0.667，T63 保持 1.0）。
- **动作数是新瓶颈**：unseen 0.5、plan-dev 0.33（意图改变/多子句易并成一句）。
  此前的 count 头与中点切分已证明无效；下一步针对"决定/改主意/条件"句式补标注，
  或把动作数拆成独立分类器单独评价，不再用切分启发式。

## 动作数独立分类器与组合（`train_count.py` / `count-report.json` / `compose-report.json`）

- 独立 MiniRBT CLS count 头（同 81 训练行）：unseen **0.70**（BIO run 0.50）、
  plan-dev **1.0**（run 0.33）、test 0.917、talk-dev 0.40（弱）。
- 组合（BIO 片段按置信度保留 count 个）：dev 0.8/0.639、talk 1.0/0.667、
  plan 0.667/0.50、test 0.917/0.933、unseen **0.60/0.60**。
- 结论：count 独立分类器明显优于从 run 合并；但组合保留 top-k 会带进伪片段，
  unseen 只是打平（0.5/0.65 → 0.6/0.6）。三个头各有所长，**剩余差距仍是数据**：
  下一步扩"意图改变/条件/多子句"的真实标注，并把 talk/plan 的 count 错误逐条分析。

## 问句负例修复（`t111-train3.jsonl`，2026-11-30）

逐条诊断 talk-dev 的 count 错误：模型把问句内容当成第二个动作
（"我问诺诺，…是不是…" 预测 2，gold 1）。补 6 条单动作问句训练行后：

| split | count acc（前 → 后） |
| --- | --- |
| talk-dev | 0.40 → **0.80** |
| plan-dev | 0.667 → **1.0** |
| unseen | 0.70 → **0.80** |
| T63 test | 0.917 → **1.0** |
| T63 dev | 0.80（不变） |

数据驱动的修正（同一头部、只加真实句式负例），不是规则或调参；BIO 同步重训后
边界数字见 `bio-report-v2.json` 更新。

## 重训后的最新数字（29 条 T111 训练行；`bio-report-v2.json` / `compose-report.json`）

- BIO：talk-dev count 1.0 / span ±1 **1.0**（旧 0.667）；T63 test 1.0/1.0；
  plan-dev 0.667/0.5；unseen run-count 0.4、span ±1 **0.65**。
- 组合（BIO 片段 + count 分类器 top-k）：talk 1.0/1.0、test 1.0/1.0、
  plan 1.0/0.5、unseen **0.6/0.65**、dev 0.8/0.583。
- 口径结论：**动作数用独立分类器**（unseen 0.8），**边界用 BIO**（unseen 0.65）；
  组合保留 top-k 会被可用 run 数封顶（0.6），产品组合应让 count 决定"期望数量"、
  BIO 负责"给出候选"，数量不足时如实报错而不是切分。

## 批次 4（2026-11-30，`t111-train4.jsonl`，27 行 / 51 行动）

- 来源：11-30 验收 harness 真实提交的回合输入（stress/risky/extra/subtask/
  conflict/mistport 七个会话），逐字；跨世界 2 条（mistport）。
- 覆盖：踹/撞/砸/硬闯、冲进交火区、喊话示警、3 连行动 6 条、否定动作 2 条
  （不等支援、不进器材棚）、意图句 2 条（准备开火、想去看脚伤）。
- 约定：沿用 t111（连接词"然后/再/最后/但/顺便"不进 span；意图句标
  hypothetical），与 `rows.jsonl` 的连接词口径差异记入 BENCH 已知弱点。
- 训练：`train_bio.py` / `train_count.py` 已加载；提交 HPC 后报告另存
  `bio-report-v3.json` / `count-report-v2.json`，不覆盖旧报告。

## 批次 5（2026-11-30，`t111-train5.jsonl`，34 行 / 76 行动）

- 来源：20 回合验收（turns-10 / turns-20 chunk）、turns-20-extra、turns-item-2、
  turns-record-3 的逐字输入；与已有数据零重复。
- 覆盖：3 连行动 12 条、问句双内容 4 条（仍算 1 个行动）、目的句 2 条
  （想把他逼退 / 想赶在枪声前进去，hypothetical）、非玩家主语句（"脚步放轻"
  "箱子很沉"不单独计）、条件 + 动作合并跨度 1 条（"如果前面有人，我先停下举起手"）。
- 约定（本批起写入规则）：逗号分句各自有玩家（含省略）谓词才计为独立行动；
  世界状态条件与随后的玩家行动合并为一个跨度（沿用 T81）；问句内容与"表明/说"
  的内容仍算同一行动。
- 两批合计 61 行 / 127 行动，训练行总数 87 → 148；HPC 重训后报告另存
  `bio-report-v3.json` / `count-report-v2.json`。

## 工具（2026-11-30）

- `audit_annotations.py`：全量结构审计（count/compound/跨度/否定/意图/K=3/问句），
  198 行 0 问题；新批次入库前先跑。
- `eval_compose.py`：BIO 片段 + count 头 top-k 组合评测，已用旧 checkpoint 复现
  `compose-report.json` 全部数字（talk 1.0/1.0、plan 1.0/0.5、test 1.0/1.0、
  unseen 0.6/0.65），产物 `compose-report-repro.json`；HPC 重训后跑它出正式组合报告。

## 下一步

1. HPC 重训批次 4/5 后看 unseen/plan 与组合指标收益；再决定是否扩到新世界。
2. 目标/物品绑定：候选来自世界清单的实体指针头，先做留出外貌/实体族评估。
3. 通过后再讨论接 `actionParser` 端口；S61 的生成路线不再继续。

## 批次 4/5 重训结果（2026-11-30）

同分布增标（+61 行、训练行 87→148）**没有带来未见集收益**：BIO 的 unseen ±1 仍 0.65，
组合 count 0.7 / span ±1 0.55（旧 0.6/0.65），test 小幅回落，plan-dev 单点波动。
错误集中在逗号内动词串合并、条件句拆分约定冲突、子句选择。详见 `BENCH.md`
「批次 4/5 重训」与 `unseen-analysis.json`；下一步按该节执行，不再单纯加同分布行数。

## 批次 6（2026-11-30，`t111-train6.jsonl`，20 行 / 34 行动）

- 诊断：全训练集只有 6 个相邻零间隔行动对（122 个有分隔对），而 dev/unseen 的错误
  集中在相邻拆分；上轮「同分布加 61 行」因此无收益。
- 内容：自撰真实格式，14 条相邻拆分（如「我把弹匣取出来|递给诺诺」）+ 6 条动词连用
  不拆对照（「我伸手接过弹匣」）；`source=authored-adjacency`，零重复。
- 检验：重训后看 dev/unseen 的相邻行与整体 ±1；分离对/单行动对照变差即判负并回退该批次。

## 批次 6 检验（2026-11-30）：未通过，已回退训练加载

含 train6 的重训没有提升 unseen ±1（0.65），并出现单行动过度拆分（un-02）；
按预登记标准判负，两个训练脚本已移除 train6（文件与审计保留）。count 头 unseen
0.7→0.8 的可能收益留作隔离实验。详见 `BENCH.md`「批次 6 检验结果」。
