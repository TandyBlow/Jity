# S19 W1 实验臂 `action=space`：真实页面验证

**Question.** 结构化候选 + 程序打分器接到页面后，NPC 行为是否真的更多样、且不引入非法动作或回合失败？

**运行.** `?semanticArm=micro-only&action=space`，额外六场景夹具（S13），证据 `smoke-space-extra6-20261129.json`。

**结果**

- 6/6 COMPLETED、0 failures；`arm.action='space'`、`semanticBlock={engine:'absent',requests:[]}`；gguf 只有 1.7B；回合完成 10.5–30.2 s（模板臂同夹具为 24.0–72.8 s）。
- 85 次 action 调用全部 `source=program`（NPC 走候选打分器，主角仍是冻结输入）；没有行动模型调用。
- NPC 六回合内不同动作数：caesar 4、chu 5、doctor 5、fingel 7、lin 4、manstein 4、nono 5、qin 4、shen 4、su 4、tang 4、tomiyama 4、zhou 4。模板臂二十回合里多数角色只有 1–2 条。
- 新增任务 0 条——S13 的复述型子任务修复在真实页面成立。
- NPC 会按自己的任务移动（诺诺最终到钟楼），不再全员原地。

**样例**

- 芬格尔：留在器材棚等待 / 向秦越询问下一步 / 提醒秦越注意器材棚 / …
- 唐骁：留在中央庭院等待 / 查看倒放长椅 / 检查倒放长椅的状态 / …
- 曼施坦因：走向西回廊 / 用安全广播话筒处理手上的事 / 留在演习观察席等待 / …

**已知问题**

1. 文本仍是模板句；`用X处理手上的事` 这类兜底短语语义模糊，需要更好的文本实现（受限生成或更细的模板参数）。
2. 移动只看任务地点名，没有路径/可达性检查；NPC 可能「走向」任意任务地点。
3. 打分器只有任务相关 + 新颖度，人格/场景紧张度/目的多样性还没进分数。
4. 选择窗口是最近 3 条；更长记忆可能进一步降低重复，也可能导致行为漂移。

**下一步**

- 用真实回合的 0.6B NPC 动作做人工价值评分，校准打分器；把人格/场景特征加进分数。
- 文本实现：按 verb/object/target 生成更自然的句子；先做模板参数化，再试受限生成。
- 把 `action=space` 设为 micro-only 的候选默认前，再跑二十输入与冻结八场景，检查任务/位置/非法动作。

**Artifacts.** `action-space.ts`、`action-policy.ts`、`actions/index.ts`（`actionSpace` 分支）、`page.tsx`（`?action=space`）、本文件。
