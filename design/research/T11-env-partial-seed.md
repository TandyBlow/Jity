# T11 env_partial 种子：16 条程序构造的部分状态（结果待跑）

**Question.** 真实管线里可训练的 env_partial 正例很少（最近计数 1 条）。能否用程序构造
的部分状态样本补齐这个形态？现有 W1 env 头能否识别 mistport 的部分状态？加 8 条种子
能否改善留出的 8 条？

**Setup.** `partial-state/seed.jsonl`：16 条，存在性格式（`text`/`label`/`class`），
6 条 env_partial 正例、4 条 env_success 正例、6 条 env_absent 负例；文本不含 `环境=`
标记。标签规则：事实叙述了完成/部分的环境变化为真；失败、只看、读物品为假。
`partial_eval.py`：W1 env 220 行训练；臂 `w1` 测全部 16 条；臂 `w1+seed` 加前 8 条、
测后 8 条；2 seed、20 epoch。

**Offline check（`seed_check.py`）.**
16 行：10 正/6 负；6 partial、4 success、6 absent；`环境=` 泄漏 0。词面规则（失败词→否；
“只完成一部分”→是；“达到目的”+变化动词→是）acc **0.938**、F1 0.952；唯一错误是 ps14
（查看海图 + 他人事实里的“只完成一部分”被判正，实际 env 未变）——这是种子里的困难负例，
说明规则不能只看短语。

**Model eval（pending）.** `partial_eval.py`（W1 env 头测 16 条；加前 8 条、测后 8 条）
的后台运行被内存守护停止；按系统要求未自行重启。模型数字不填、不宣称。

**Interpretation.** 种子已可作为程序构造的部分状态数据交付；词面规则接近可分，但 ps14
这类“他人部分完成”是模型必须区分的。模型迁移与加数据收益要等评估恢复后再写；在拿到
数字前不把种子当成已验证的能力提升。

**Conditions.** 16 条手写、单世界、单标注者；非引擎运行；文本短；只测 env 头；模型评估
因内存守护停止，尚未运行。

**Artifacts.** `artifacts/goal/partial-state/{seed.jsonl, partial_eval.py,
partial-summary.json, README.md}`。T11。
