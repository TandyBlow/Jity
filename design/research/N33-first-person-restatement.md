# N33 程序臂第一人称改写：行动句里的“我”改成主角名，页面不再回显玩家原话

**Question.** 20 输入验收里 s13 被标 `echoes_player_input`：正文第一句
“路明非等这一轮结束后，**我**再往前走一步，看看刚才同行的人有没有跟上来。”——
玩家输入原样出现在正文里，而且第三人称主语配第一人称代词。

**根因.** `instructNarrationInput` 只替换**句首**的“我”（`replace(/^我/u, name)`）；
`s13` 的输入“等这一轮结束后，我再往前走一步…”中“我”在句中，规则臂开场直接复用它，
于是“路明非……我……”混用，且整句与玩家输入逐字相同，验收检查器按“正文包含输入原文”
记为回显。

**修复.** `rules-narration.ts` 的 `openingOf` 在加主语前把**引号外**的“我”全部改成主角名
（`‘…’/“…”/「…」` 内的“我”保持原样，避免改掉引语）。
- 新增两条单测：句中“我”→“路明非”；引语里的“我”不动。
- 修后正文应为“路明非等这一轮结束后，路明非再往前走一步，看看刚才同行的人有没有
  跟上来”，不再包含输入原文，`echoes_player_input` 不再触发。

**Evidence.** 单测通过（`rules-narration.test.ts`）。重建后单回合 `s13-already-acted`
验收 COMPLETED、problems=[]：正文开头为“路明非等这一轮结束后，路明非再往前走一步，
看看刚才同行的人有没有跟上来……”，不再包含输入原文，`echoes_player_input` 未触发。
证据 `artifacts/goal/narration-rules/n27-s13-fixed-slim.json`。

**Caveats.** 只处理第一人称代词；引语里保留“我”是刻意的。句中出现“我”但实为他人
引述且没加引号的情况会被误改，属于输入本身缺少引号的边界。

**Artifacts.** `frontend/src/lib/world-engine/local/rules-narration.ts`；
`artifacts/goal/narration-rules/turns-s13.json`。N33。
