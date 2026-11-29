# T22 理智教师种子：33 个真实上下文全部解析，教师改变 20 个值，产品模型 0 个

**Question.** 真实运行没有任何理智变化（T21），训练数据缺正向样本。能否用更强的本地
教师，在同一套理智指令上生成可核验的正向值？

**Setup.** 从 T21 的 33 个唯一理智重算事件重建 prompt：产品 `buildSanityPrompt` 的
原始指令文本 + 角色的初始个性、有效个性变化、当前理智、本轮玩家输入（结算事实头用
输入近似）。教师为本地 Qwen3-4B-Instruct-2507 Q4（llama-server，temperature 0，
max 96 tokens）。程序核验：JSON 可解析、角色集合与事件一致、值为 0–100 整数。

**Results.**

| 指标 | 数值 |
| --- | --- |
| prompt / 解析成功 | 33 / 33 |
| 教师改变值 | **20/33**（train-run 16/27） |
| 产品模型改变值 | 0/33（全部恒等） |
| 变化幅度 | −6 .. +32 |
| 行 | `seed.jsonl` 33（含 6 test-scenario）；`train-seed.jsonl` 27 |

- 教师在同一指令下给出不同值，说明“恒等”不是提示约束导致的必然结果，而是产品
  0.6B 模型的行为；正向监督可以来自教师。
- 结构检查 0 problems：每条只含事件角色、整数 0–100、无 test 行混入 train。
- 教师值不是金标：prompt 是重建的（结算事实头被玩家输入近似），未做人工读评；
  它只是“更强模型在同一任务上的输出”，属于蒸馏目标。

**Interpretation.**
- 理智职责现在同时有：真实负向/形状数据（T21，33 条）、教师正向种子（T22，
  27 条训练 + 6 条评价），以及可复现的核验脚本。
- 训练收益尚未验证：需要用 `train-seed.jsonl` 训练理智阶段/探针，在 6 条
  test-scenario 上测结构一致性，再跑压力输入看真实引擎是否产生链内变化。
- 教师值是否“合理”需要值策略或人工读评；在策略确定前，只宣称“可蒸馏”，不宣称
  “正确”。

**Conditions.** 33 个唯一上下文、单教师、单样本、温度 0；prompt 重建近似；一个世界。

**Principle.** 当真实运行只给出恒等输出时，可用强模型在同一任务指令上生成正向种子，
但必须标注来源、做结构核验，并把“真实运行产生变化”作为最终验收。

**Artifacts.** `artifacts/goal/sanity-teacher/{run_teacher.py, build_seed.py,
check_seed.py, seed.jsonl, train-seed.jsonl, summary.json, README.md}`。T22。
