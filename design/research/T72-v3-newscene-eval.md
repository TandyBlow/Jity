# T72 产品候选 1.7B v3 在新场景：18 条输出中位 146 字，仅 3 条落在 85–100

**Question.** N91 的当前产品候选（Qwen3-1.7B page-v3 LoRA，Q4_K_M）在钻族/开发场景的
dev-n2 约 85 字。把它放到 T66 的三个新世界（未参与训练）上，长度、事实与权限是否保持？

## Setup

- 模型：`.local/models-narration/qwen15b-page-v3/model-Q4_K_M.gguf`，本地 llama-server，
  ctx 2048，temp 0.2，max 200。
- 输入：T66 每世界按哈希取 6 条，共 18 条产品 `src`（事实串）。先跑 legacy
  `src + 【正文】`；再按 `sft-all` 的训练模板（“你是中文小说作者…事实：”+src）重跑，
  排除 prompt 格式错配。
- 评价：独立盲评（只看 src+output）判 fact/permission/result；另做长度与数字统计。

## Results

两种 prompt 格式都跑（先 legacy `【正文】`，再训练用的 instruct 模板）：

| prompt | 长度 min/med/max | 85–100 内 | 盲评 accept | 类型计数 |
| --- | --- | --- | --- | --- |
| legacy `src + 【正文】` | 44 / 146 / 267 | 3/18 | 1/18 | fact 16、result 11、permission 6 |
| instruct（训练模板） | 80 / 143 / 260 | 1/18 | 1/18 | fact 17、result 10、permission 9 |
| instruct + “85–100 字，分 2 段”（B） | 36 / 92 / 124 | **6/18** | 1/18 | fact 17、result 12 |
| instruct + 长度 + 事实核对清单（C） | 58 / 115 / 268 | 1/18 | 1/18 | fact 17、result 12 |
| 只给结算结果改写（D） | 9 / 50 / 91 | 2/18 | **5/18** | fact 13、result 9、permission 4 |
| 只给结算结果 + 长度（E） | 24 / 50 / 69 | 0/18 | **6/18** | fact 12、result 4、permission 3 |

- **只给结算结果是事实杠杆**：接受率从 1/18 提到 **5–6/18**，permission 失败也降；
  代价是长度——输出缩到中位约 50，再加长度指令也不展开（E 0/18 在区间）。
- 长度可以在全量输入上用 prompt 修（B 6/18），但在结果-only 输入上修不动；两个
  prompt 修复不叠加。需要两阶段流水线（先事实安全改写，再单独的篇幅/状态补全）或训练。
- 数字：输出中没有出现 src 之外的 2+ 位数字（两种格式都是 0 个）。
- 样例（legacy，ns-market-001）：1.7B v3 输出「沈禾没有等下去。她先绕过夜市街口…两盏
  红绿灯…把名字贴到门上…」——与 src 的摊位/巷口场景无关，且新增红绿灯、贴名字等事件；
  结算结果（问了一圈没人说清货箱去向）没有传达。

## Observation

- 长度可以被显式指令压回（B 臂中位 92、6/18 在区间），事实要靠输入分解（D/E 臂
  5–6/18，对比全量输入的 1/18）；两者不能靠同一句 prompt 同时拿到。
- C 臂的“事实核对清单”反而把长度拉回 115，事实没有改善；加更多提示词不是事实修复的
  路径。D/E 的收益来自去掉状态清单、只给结算结果，而不是加约束句。
- 输出出现整段新事件，而不只是措辞改写；这与 N91 在 dev-n2 上“事实干净”的结论不矛盾，
  因为 dev-n2 是训练/开发场景，T66 是全新世界。
- 这一结果说明“新场景数据”本身是必要的，但仅有数据不够：模型仍需要事实/权限约束或
  更强的输入表示；T66 的 45 条目标可作为训练或对照，但不能证明模型已具备新世界能力。

## Training-gain attempt

- 已按训练模板生成 `artifacts/goal/new-scene-narration/sft-t66.jsonl`：30 条 train
  （sea+station）、15 条 dev-market（留出整世界），字段 prompt/target/split。
- 计划在同一 Qwen3-1.7B 上做 LoRA 增量（8 epochs，r16/alpha32），先跑 base 再跑 LoRA，
  在 dev-market 上对比盲评/长度/charF1。
- 提交时集群从当前网络不可达（DNS 回退后连接超时），任务未提交、未排队；本地提交脚本
  保持不跟踪。等网络可达时重试；在此之前不能声称有训练增益。

## Interpretation

- 产品候选的新世界能力尚未建立：长度失控 + 新增事件。S50/N91 若要在新世界上线，
  需要把新场景纳入训练分布，或用结构化事实/长度约束。
- 评价新场景必须同时报长度分布与事实/权限，否则 dev 场景的高分会掩盖漂移。
- 本次为本地 GGUF 单模型、18 条样本，不是完整产品验收；但它是产品候选在未见数据上的
  独立证据。

## Conditions

本地 llama.cpp，temp 0.2，单 seed；18/45 条 T66 输入；盲评为助手；未做人工盲评；
模型不是浏览器 wllama 路径，但同一 GGUF。

## Principle

产品模型的泛化要在未见世界上测，并同时看长度、事实、权限；训练分布内的“事实干净”
不能外推到新世界。数据交付要带这种模型侧证据，而不是只报数据通过率。

## Artifacts

`.local/model-eval/{prompts.jsonl,v3-outputs.jsonl,judge-input.jsonl,judge-out.jsonl}`
（本地工作区）；数据来源 `artifacts/goal/new-scene-narration/`。T72。
