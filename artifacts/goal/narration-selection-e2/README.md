# E2 事实选择器（2026-11-30）

**任务.** 叙事输入 brief 的每个事实片段三分类：`must`（本回合事件，必须可写）、
`optional`（场景/人物描述，可略）、`forbidden`（意图行/结算元数据，不得作为正文断言来源）。
实现器只许写 must+optional 中被选中的子集；forbidden 被断言即权限错误。

## 数据

`labels-abn.jsonl` / `labels-abn2.jsonl` / `labels-abn3.jsonl`：T111 batch1
全部 28 个带结算段的玩家回合，按 `protocol.md` 标注；每条 = 玩家输入 + 片段文本
+ 角色 + 三值轴（result 片段）。标注由本 Agent 完成，尚未做第二人复核。

## 评价（`train_selector.py` → `selector-report.json`）

- 6 个会话（abn/ops/plan/push/talk/smoke）**留一交叉验证**；每次重训。
- 指标：must 召回/精确率、forbidden 被预测为 must 的比例、全标签准确率，
  并对照"全部 optional"的多数类基线。
- 片段文本保留运行时标记（"玩家这回合让…"/"这一回合的结算结果"），运行时
  brief 同样带这些标记，属于合法输入；但需在结果解读时注明。

## 注意

- 28 回合样本小，push-01/02 两回合的结算缺玩家行动结果、smoke-05 含
  被阻止动作（action_exists=no），已按 note 字段记录。
- 选择器通过后，下一步才接实现器受限生成（E3）。

## 首轮 CV 结果（旧标签，已作废；`selector-report.json` 仅留档）

431 片段（**旧标签** must 68 / forbidden 39 / optional 324；标注单元修正后 must 41 / forbidden 66 / optional 324，见 protocol.md），6 折会话留一：

- 总体：must 召回 **0.882**、must 精确率 0.811、**forbidden 被预测为 must 的比例 0.000**。
- 各折：abn 1.0/1.0；ops 0.923/0.923；plan 召回 1.0 / 精确率 **0.409**（过度把 optional 选成 must）；
  push 1.0/1.0；smoke 召回 **0.5**（漏一半）；talk 0.929/1.0。
- 对照"全 optional"基线 0.67–0.84：选择器在 must 上明显超过基线，且从不把意图/元数据
  当 must（安全方向）；弱点在 plan 的过度选择与 smoke 的漏选。

下一步：同名训练改由 HPC GPU 运行（用户指令：训练任务提交 HPC），结果写
`selector-report-hpc.json`；再针对 plan/smoke 错误扩标注或加候选约束。

## 修正标签会话留一 CV（HPC，2026-11-30，`selector-report-hpc.json`）

431 片段（must 41 / forbidden 66 / optional 324），6 折会话留一：

| 折 | must 召回 | must 精确率 | forbidden 被断言 | 全标签准确率 | 多数类 |
| --- | --- | --- | --- | --- | --- |
| abn | 1.0 | 1.0 | 0.0 | 0.986 | 0.750 |
| ops | 0.875 | 0.875 | 0.0 | 0.959 | 0.757 |
| plan | 1.0 | 1.0 | 0.0 | 1.000 | 0.835 |
| push | 1.0 | 1.0 | 0.0 | 1.000 | 0.764 |
| smoke | 0.714 | 0.833 | 0.0 | 0.918 | 0.673 |
| talk | 0.857 | 1.000 | 0.0 | 0.962 | 0.696 |
| 总体 | **0.902** | **0.949** | **0.0** | — | — |

解读：修正标签后选择器仍显著优于"全 optional"基线；全部折的 forbidden 断言率为 0
（安全方向）。弱点：smoke 召回 0.714（漏选），ops/talk 少量漏选；首轮的 plan
过度选择（精确率 0.409）消失（1.0）。下一步按 smoke/ops 的漏选做错误分析，
再决定扩标注或加输入表示；不改规则、不按单折调参。

## 逐片段错误分析（预测已落盘，2026-11-30）

431 条留一预测（`selector-report-hpc.json` 的 `folds[].predictions`）：must 漏选 4、
optional 误选为 must 2、forbidden 误选 0。

漏选：
- ops「合上」：孤立的动词结果片段，脱离"打开急救包"后只剩一个动作词。
- smoke「原地转两圈（被阻止）」：带结果标记的被阻止行动，模型倾向判 forbidden。
- smoke「蹲下来数地上的红痕」：多动作命令的子动作，optional/must 边界。
- talk「路明非问对方，演习里能不能用真枪」：长问句结果被降级为 optional。

误选：
- ops「否则继续翻找」：条件分支被当成 must（标注为 scene/optional）。
- smoke「时间到了15:21，过去1分钟」：时间元数据被当成 must。

解读：残差集中在短动词片段、内容内嵌结果标记（"（被阻止）"未拆成 marker）、
时间/元数据行、条件分支。全部是单元边界问题而非选择能力问题；n 太小，不改标注规则，
留给 E3 前的输入表示实验（例如把标记拆分为独立片段、给 role 提示）。

## 最终模型与 ONNX 导出（2026-11-30）

- `train_selector_final.py` 全量 431 片段训练：train acc **0.998**（拟合，不是泛化；
  泛化证据是 6 折 CV 的 0.902/0.949/0.0）。
- 导出：fp32 ONNX 41.2 MB → int8 动态量化 **10.55 MB**，sha256 `57356686…adc2b`
  （`selector-export-report.json`）；ONNX 文件在 `.local/selector-final/`（不入库）。
- 运行时端口设计见 `port-design.md`：约束的是 constrained 管线的 per-beat 许可清单，
  表示缺口（brief 片段 vs SceneFact）先量化再实现。
