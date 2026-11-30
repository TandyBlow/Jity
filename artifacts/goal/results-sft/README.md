# Results-SFT 种子（S63，2026-11-30）

**任务.** 给 results 阶段（共同结算器）造"真实 prompt → 修正目标"训练对，
目标是让模型把未登记物体结算为 blocked，且判定与事实一致；已登记行动保持正例。

## 来源

`?micro=0&record=1&settlementUnknownRule=1` 三回合真实页面运行
（`results/product/evidence/smoke-record-results-20261130.json`），
`product.semanticLog` 里按 players 组筛出 results prompt/raw 对。

## 记录（`records.jsonl`，3 条）

| id | 情形 | 修正 |
| --- | --- | --- |
| rsft-01-unknown-kit | 急救包未登记 | 原答案：judgment=not_achieved 但 reason 是通用占位词，fact 写"行动成功"（自相矛盾）。目标：judgment 与 fact 都写"领用台上没有急救包，路明非没能把它塞进胸袋"，outcome=blocked；同组诺诺的占位理由改为具体一句，事实不变。 |
| rsft-02-hand-goggles | 已登记递交 | 原答案即正例（取出备用护目镜递给芬格尔，completed），保留。 |
| rsft-03-place-map | 已登记放置 | 原答案即正例（把路线图摊在领用台台面，completed），保留。 |

## 修正原则

- 判定与事实必须一致；不许"判定说没有、事实写成功"。
- blocked 事实必须具体（写出缺什么/为什么没成），不许用
  "没有这个人/没有这件东西/不在场"这类占位词。
- 未登记物体一律 blocked；已登记且在场的动作不误拦。
- 修正由本 Agent 完成，源 raw 同时保留，便于复核。

## 派生训练对（`records-dragon.jsonl`，11 条，`build_records.py`）

- 从 rsft-01 的真实 prompt 派生：只替换 `路明非（id=lu）行动：` 一行，
  target 换成该行对应的 blocked 判定与具体否定事实（如"路明非手里没有短枪"）；
  诺诺的判定/事实保持原样。
- 覆盖 unknown-objects 的 11 个 dragon blocked 行（uo-01/02/03/04/05/06/07/08/10/15/16）。
  uo-09（医疗箱 partial）排除：该期望需要医疗箱在场的场景，本捕获（服务巷）没有它，
  等医护场景的真实 prompt 再补。tower 4 行（uo-11–14）等塔楼/灯塔世界的捕获。
- 限制：同一条 group/场景（诺诺+路明非、服务巷），换的只有玩家行动；
  这 11 条不是独立评价集，评价仍用 unknown-objects 全 16 行。

## 下一步

1. ~~用 unknown-objects 16 行扩 prompt/target~~：dragon 11 行已完成；
   剩余 uo-09 与 tower 4 行需要各自场景的真实捕获，不合成。
2. 先在 LLM 臂上做小学习率适配（HPC，LoRA 或全参小模型），留出世界/场景评价；
   成功标准：unknown-objects 集 blocked 判定与事实一致率 ≥ 14/16，反例 3/3 不被误拦。
3. 通过后再讨论替换 `micro/results.ts` 的词表模板（架构约束要求模型承担行动结果）。
4. 不扩程序词表/正则；prompt 规则只在模型训练前的对照臂保留。

## 试点尝试 1（2026-11-30，无效运行）

HPC 284818（0.6B，lr 1e-4，max_len 1024）：**训练 loss 在 step 20 NaN**，生成退化为
提示词复读（meanChars 475，5/5 与 8/8 全部非 JSON）。两处实现缺陷：
① lr 对 0.6B LoRA 过高；② 结果 prompt 2790 字 > max_len 1024，训练/推理都被截断。
不是模型能力结论。已按 lr 2e-5、max_len 4096 重跑（作业重提交）；本轮输出不作证据。

## 试点尝试 2（2026-11-30，有效运行，判负）

HPC 重跑（0.6B，lr 2e-5，max_len 4096）：eval 5 行 JSON 解析率 1.0（截断修复生效），
但按 `pilot-protocol.md` 判据全部未过：

- 留出 3 行（uo-04/07/16）：judgment 全对 not_achieved，但 lu fact outcome 全写
  `completed`（应 `blocked`）→ blocked 一致性 **0/3**（判据 3/3）。
- 正例 2 行（rsft-02/03）：都被写成 `blocked`（应 completed）→ **0/2**。
- 拟合检查：train 切分用 `--adapter` 二次加载评测时输出退化为提示词复读
  （解析率 0/8）→ 拟合检查未通过，同时暴露 adapter 保存/加载路径的异常。

现象：模型记住了 `judgments.label=not_achieved` 与占位理由串（"没有这个人/没有这件东西/
不在场"），但没有把 outcome 绑定到事实；8 条训练对远不足以学出"blocked 事实"的对应。
结论：按预登记判负；不调参硬追。再投入前先查清 adapter 二次加载退化（实现问题，
不是能力结论），并把训练对扩到至少数十条不同动作。

## Adapter 二次加载调试（2026-11-30，HPC 285041）

- `results-sft-out` 文件齐全（adapter_config/adapter_model.safetensors/tokenizer），
  `PeftModel.from_pretrained` 加载正常。
- 二次加载后用普通 chat template 生成：0.6B 先输出大段 `（thinking）` 分析，
  320 token 预算被分析耗尽，看不到 JSON——**此前的"提示词复读"是生成模板/预算问题，
  不是 adapter 保存/加载失败**。
- 含义：SFT 主判负（outcome 不绑定）不变；但 train 切分拟合检查不可作为能力信号。
  未来任何 Qwen3-0.6B SFT 必须显式关闭 thinking 并提高 max-new；运行时 GGUF 端口
  的模板另行核对。调试脚本 `frontend/scripts/debug_adapter.py`。
