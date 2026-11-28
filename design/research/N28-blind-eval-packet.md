# N28 盲评包：20 个 point 的甲/乙/丙正文，身份由固定种子洗牌隐藏

**Question.** 程序臂（选择 + 投影 + 规则拼接）的正文“能不能读”？和 gold、1.7B
相比，人读起来差在哪？

**Setup.**
- 20 个 gold point；每点给出同一回合的正文，标签只有甲/乙/丙。
- 三个臂：程序臂（`render_program.py` 臂 A + v3 投影，每片段一句，即产品臂的近似）、
  人工 gold（`natural-reference.json`）、1.7B 参考正文（`pairs.jsonl` 的 `pointProse`，
  只有 8 个 point 有）。
- 洗牌：按 point id 的 sha256 前 8 位排序，固定且与臂无关；`key.json` 单独存放。
- 打分维度：事实一致（无编造）、连贯、自然（像正文而不是清单），以及同一 point 内
  排序。分数写进 `scores.json`（模板已给）。

**What it decides.**
- 若程序臂在“自然”上明显落后 gold、但在“事实一致”上不落后：继续投入句内编辑，
  方向是表面改写而不是事实选择。
- 若程序臂在“自然”上已接近 gold：隐藏身份评价通过，叙事侧可以暂停模型投入，
  转向移动端性能与真机。
- 若 1.7B 在“事实一致”上明显落后（N22 已量化：gold 覆盖 0.404）：任何“像 1.7B”
  的训练目标都被这份盲评否决。

**Caveats.** gold 与程序臂都由同一代理在当前会话写出/实现，盲评只能检验“可读性”
不能检验“无偏”；程序臂文本是研究管线的逐片段拼接，不是 3177 页面逐字输出（页面
另有多句同主语合并与开场去重）；1.7B 文本来自旧页面运行，输入回合与其它两臂相同。

**Artifacts.** `artifacts/goal/narration-standalone/blind-eval/{packet.md, packet.json,
key.json, scores-template.json}`、`blind-arm-texts.json`。N28（待人工分数）。
