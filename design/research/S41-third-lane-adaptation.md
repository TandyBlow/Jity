# S41 第三方数据适配审查：T07/T35/T38/T29/T30/T31/T39

**方法.** 读 `agent` 分支 `design/research/HANDOFF.md` 与 T 系列报告，逐项对照语义工作树（`semantic-micro-only`）的组件、输入格式与运行时消费者；记录采用、未采用原因、实验与数据需求。程序原型只作机制验证或对照。

## 逐项结论

| 数据/方法 | 对应组件 | 决定 | 原因与证据 |
| --- | --- | --- | --- |
| T07 匹配对对比训练（support env/info） | `artifacts/goal/micro-workflow/train_support_head.py`（研究头，未接产品） | 已实现 pair 项，未采用上线 | 本机复现（GPU，语义工作树 `semantic-support.jsonl`，holdout `sm10-`/`sm6-`）：info baseline 9/10、pair 9/10；env baseline 13/16（seed2 15/16）、pair weight 1.0 8/16 与 9/16（坍缩为全负）、weight 0.5 14/16。T07 的 0.53→0.90 未复现，因为此切分 baseline 已强；产品 goal-verifier 使用 `goal ␟ fact` 输入，与此头格式不同，浏览器无 support head 消费者，无法直接看页面效果。 |
| T35 意图保持（80 行） | `micro/protagonist.ts` 自主决策 | 已采用为校验 | 新增 `preservesIntent`：风格调整必须保留玩家声明的动作（锁门 → “先检查门锁，再按你说的做：踹开锁着的木门”）；条件驱动的救援/绕行显式标 false（意图被转向，不是风格替换）。单测覆盖真/假两例。 |
| T38 开放语义（60 行，5 现象） | 解析模型（尚无专用头） | 已跑跨集，未采用 | 用 60 条模板训练四个 flag（否定/条件/指代/复合），在 24 条 v2-conditional 与 50 条真实标注上测试：v2 模型否定 0.875、条件 0.75（只判出 2/8）、复合 0.042（1/24）；程序基线条件 1.0（显式如果/要是）、否定 0.875、复合 0.0。v1 真实集：模型复合 0.38（3/34），程序 0.44（6/34）；否定模型 1.0（仅 1 正例），程序 0.72（15 个误报）。模板训练不迁移到自然复合/条件，复合标签本身依赖标注切分。需自然改写层与复合定义后再训练。 |
| T29 人格契约（84 行，11 有效） | S36 人格账本 | 暂不训练 | 有效行只有 11，不能训练；可作为契约回归。S36 已有自己的阈值/衰减/配对测试。 |
| T39 人格持续/替换/移除/恢复（24 序列） | S36 人格账本 | 已接入 | `personality-persistence.test.ts` 把 24 条序列逐步作为 point delta 跑 `applyPoint`：24/24 通过（persist/replace/remove/recovery）；唯一适配是移除步骤的合成 change id 不计入最终集合。 |
| T30 理智契约 v2（66/198） | `transport.ts` 提交校验 | 采用为契约回归 | 66 条合法含 sanity-alone，与 S35/S37 一致；198 条违规覆盖越界/缺项/重复/多属主。 |
| T31 理智策略种子（48 行） | S37 事件严重度 | 不训练 | 报告自述未验证，数值是设计区间；先拿真实结果验证或由数据 Agent 重标。 |
| 跨回合任务支撑（114） | goal-verifier 跨回合 | 已评测，未采用为自动门 | 78 条有标签的 train-run 行（68 yes/10 no+partial，其余缺 goal/basis）；产品 ONNX 在 `goal ␟ 依据` 上 acc 0.769、P 0.981、R 0.75（阈值 0.5），yes 均分 0.562、no 0.337——校准偏低，漏 17 条正例；程序「条件全满足」预测全 yes，0.872 正是多数类基线。标签是旧 verifier 输出，不是金标。建议条件规则先行，模型只做低阈值否决/弃权带。 |
| targets（94）/NPC 行动（496）/子任务契约（459） | targets/action-space/task-proposer | 机制回归 | 496 条 NPC 行动含 286 条主角行需排除；459 条契约（65 有效）可测 owner/parent/copy/echo 守卫。这些是程序/模型标签，不当金标。 |

## 未采用的具体原因（摘要）

- support head 无运行时消费者，且与 goal-verifier 输入格式不同；先不接线。
- T38/T31 是模板或未验证数据，训练会学模板/设计值。
- T29 有效行太少；T39 是序列，不是逐行标签。
- 跨回合/targets/NPC/子任务数据含 test-scenario 行或程序标签，只能做机制对照，不能当独立泛化评价。

## 给数据 Agent 的需求

1. T38 的自然改写层：同一 parse 的 3–5 种口语/省略表达，≥200 行，否定/条件/指代/复合各切片；独立测试集另建。
2. 伤情独立测试集 300–500 行（S40 的六切片），与训练集分开。
3. 若要在浏览器验证 T07：提供 goal-verifier 格式（`goal ␟ fact`）的匹配对，或确认 support head 的产品消费者。
4. T31 的 48 行请用真实结果验证后再作为训练/评测数据。

## 下一步实验

1. T38 模板训练 → 在 24 条 v2-conditional 与 50 条真实标注上做跨集测试，报告否定/条件/指代切片。
2. ~~T39 24 序列跑 S36 账本状态机~~（已完成，24/24）。
3. 跨回合任务支撑 114 条跑 goal-verifier 的跨回合路径。

**Artifacts.** `train_support_head.py`（pair 项）、`micro/protagonist.ts`（preservesIntent）、`micro/personality-persistence.test.ts`、`artifacts/goal/open-semantics-adapt/{train_cross.py,report.json}`、`artifacts/goal/task-cross-turn-adapt/{eval_cross_turn.py,report.json}`、本文件；T07/T13/T35/T38/T29/T30/T31/T39。
