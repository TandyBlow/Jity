# N49 视角过滤与记分板行移除：sc01 正文 594→317 字，场外角色不再入文

**Question.** 用户对盲评文本的判定是“全部 1 分”。最直接的结构问题：规则臂把 14 个
角色的结算逐条写进主角视角的正文（凯撒在红方集结点、楚子航在顶层…），再缀上
“时间到了 15:21，过去 1 分钟”。这些是结算日志，不是场景。

**修复（叙事侧，规则臂）.**
1. `visibleNames`：只写主角所在地能看见的角色的结算；场外角色的结果行不写。
2. 时间行不再进正文；整页只由叙事段落组成。
3. 只含时间行/空镜头的 point 不再渲染成段落（`joinPointTexts` 与文章渲染同时过滤，
   记录与 DOM 保持一致，避免 `prose_not_identical_to_record`）。
4. 本 point 无可见新内容时用时间行兜底，避免空正文被判 `narration_failed`。

**Evidence.** sc01 单回合：修改前 594 字，含凯撒/楚子航/顾岚/芬格尔等场外结果与时间行；
修改后 **317 字**，只剩路明非与诺诺的场景，无“时间到了”，problems=[]。完整前端套件
1478 passed / 17 skipped。证据 `n27-sc01-pov-slim.json`。

**Interpretation.**
- 这一步只修“不该写什么”，不解决“该怎么写”。正文仍是事实句的并列：地点一句、物品
  一句、人物外观一句。用户要求的内容取舍、篇章组织、句式变化与语气节奏，需要按新方向
  另立实验。
- 视角过滤也解释了盲评里规则臂的“日志感”：一半篇幅在写主角看不见的事。

**Caveats.** 单回合证据；场外角色完全省略而不是概括；可见性按同地点判断，不考虑遮挡。

**Artifacts.** `frontend/src/lib/world-engine/local/{rules-narration.ts, game-model.ts}`、
`frontend/src/app/world-local/page.tsx`；`artifacts/goal/narration-rules/n27-sc01-pov-slim.json`。N49。
