# T111 真实运行采集第一批：31 回合 + 10 回合独立标注

**Question.** 能否主动运行 Jity、完整采集真实回合过程，并对行为、结算与叙事
做独立于程序/模型的标注？

## Capture

- 驱动：`accept-world-local.mjs`（Playwright + Edge headless），只操作页面；
  当前工作树 dev 服务 3178（3177 是旧构建，缺证据全局）。
- 6 个会话：smoke 5、push 5、talk 5、ops 5、plan 5、abnormal 6 = **31 回合**。
- 全部 COMPLETED，0 failures；接受耗时 4.4–28.5 s，整回合 47–87 s；每回合
  正文 54–128 字。
- 证据：原始 JSON 约 11 MB/5 回合，存 `.local/real-runs/raw/`（不入库）；
  规范化逐回合 JSONL 存 `artifacts/goal/real-runs/sessions/`。
- 字段：输入、前后快照、人格/理智/任务、NPC 决策（20–21 行/回合）、结算
  调用（43–46 条/回合，含 raw）、叙事 prompt、正文、问题标记、耗时。

## Annotation batch 1（smoke + push，10 回合）

10 个独立标注 agent，每任务两人，盲标注在无程序输出 bundle 上：

| 任务 | 一致度 |
| --- | --- |
| 行动解析 | 动作数一致 0.6；动词 Jaccard 0.702 |
| 对象绑定 | 实体 Jaccard 见 agreement.json |
| NPC 生成 | 在场 NPC 集合一致 1.0 |
| 结算预期 | 结果标签一致 0.7；变化集合 Jaccard 0.933 |
| 叙事事实 | 两人均 **0/10 接受**，一致 10/10 |
| 结算合理性 | 接受 4/10 与 5/10，一致 7/10 |

## Findings

- 位置更新任务 4 次输出占位符 `containerId: "地点id"`（smoke、push、ops），
  位置未变；正文随后写“走到诺诺身边”，与结算事实不符。
- 叙事事实 0/10 接受：未结算的移动、问话回答、递物被写成已发生。两名评委
  独立给出同样结论，原因集中在“结算事实块只有状态与 NPC 事件”。
- 结算合理性只接受 4–5/10：移动/提问未落账、NPC 在远处仍参与全局结算。
- 采集缺口：settlement 调用只给出 promptChars，没有 prompt 原文；叙事
  prompt 已完整。需要产品侧暴露结算任务输入或加调用钩子。

## Boundaries

单世界（龙族自由一日）、默认 1.7B LoRA 臂、每会话 5–6 回合；标注是助手
判断，非人工金标；10/31 回合完成标注。跨世界需新增静态世界与多世界加载，
属产品改动，下一批协调。

## Artifacts

`artifacts/goal/real-runs/{README.md, ANNOTATION.md, extract_session.py,
build_annotation_bundle.py, render_session.py, annotation_agreement.py,
manifest.py, turns-*.json, sessions/*.jsonl, annotations/batch1/}`。T111。
