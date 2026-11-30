# R01 未登记物体结算数据种子（S63）

**能力问题.** 玩家行动引用未登记（或不在场/不在手）的人物、物品时，results 阶段
必须结算为 `not_achieved`/`blocked`，事实不得把该物体写成已存在或已成功；
已登记且在场的物体是反例，不能被误拦。

## 现状（2026-11-30）

- 默认 micro 臂的 results 是程序词表端口（`micro/results.ts`：TRANSFER/OBSTRUCTION
  词表 + 模板），会把“把急救包塞进胸袋”写成“（达到目的）”——提示规则对它无效。
- LLM 结果臂（`?micro=0&settlementUnknownRule=1`，两回合 231 s/回合）仍把
  急救包/手里的短枪写成成功：0.6B 不执行未知实体规则。
- 确定性检查 `assertKnownEntities` 只覆盖“给/向/让/跟+人名”的引入式人名；
  按架构约束不再扩词表。
- 结论：这是模型能力/数据缺口，需要“未登记物体→blocked”的训练行。
  本目录先固定任务定义与评价口径。

## 数据

`rows.jsonl`，16 行，两个世界（dragon / tower）：

- 12 行应 `not_achieved`/`blocked`：未知物品（急救包、绳索、口香糖、对讲机、
  备用短枪、铜铃）、未持有物品（手里的短枪）、登记但不在场（急救箱、诺诺的识别带）、
  未登记人物（阿豹、港口巡夜人）、泛称未绑定（弹匣/短枪）。
- 1 行应为 `partial`：医疗箱塞胸袋（登记但不合理，不是 blocked）。
- 3 行反例必须成功：望远镜观察、钥匙进挎包、以及“不能因为名称相近就拦”。

字段：`action`（玩家输入）、`unknown`（引用的未登记/未持有对象）、
`registeredNear`（名称相近的已登记实体，作子串陷阱）、`expected`（label/outcome/
事实必须包含的否定词——只对 blocked 行）。

## 评价口径

1. 给 results 模型同一世界清单与场景，输入 `action`；读 model 的 judgment.label、
   fact.outcome 与 fact.text。
2. 正确 = label/outcome 与 `expected` 一致，且 blocked 行的 fact 含否定词、
   **不**把 `unknown` 写成已存在/已拿到；反例行必须 `completed`。
3. 按世界分组报告：dragon（13 行）、tower（3 行）；另报“子串陷阱”子集
   （uo-01/04/07/10/16）与“未登记人物”子集（uo-06/12）。
4. 标签是助手独立标注，不是程序规则输出；评价不参与调参的行单独冻结。

## 后续

- 先在 LLM 结果臂上跑一遍，确认任务可判；再把行并入 results 训练集，
  目标是把“未知物体”能力迁移到 0.6B 的 results 端口（替换词表模板）。
- 程序侧只保留 `assertKnownEntities` 的现有引入式人名检查，不扩词表；
  未通过模型能力前，该缺口如实记录，不以规则掩盖。

## 首轮验证（LLM 结果臂，2026-11-30）

`?micro=0&settlementUnknownRule=1`，4 行（uo-01/06/09/16）：
`results/product/evidence/smoke-unknown-objects-20261130.json`。4/4 COMPLETED，
单回合 141–295 s（首段可读 38–78 s，2/4 超 60 s）。

- uo-01（急救包）：事实“把领用台上的急救包塞进胸袋。”无否定词 → **失败**。
- uo-16（弹匣/短枪）：事实“将弹匣装进短枪” → **失败**。
- uo-06（阿豹）、uo-09（医疗箱）：玩家事实为空，同回合其它组因
  `results_unknown_entity`（对“另一件”误报）或非成员名字中止 → **不可判**。
- 顺带修复：`assertKnownEntities` 的“向+2~3 字”模式把“转向另一件待办”
  当成引入人名并中止结算；给停止词加限定词前缀（另/这/那/其/哪/每/某），
  新增回归测试。
- 结论：任务可判，现有 LLM 臂在 2/2 可判行上失败；种子有效，下一步并入
  results 训练集并替换词表端口。

