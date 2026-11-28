# S10 程序位置更新：「往/朝/向 + 地点 + 走」

**Question.** micro-only 的 position 阶段返回 `micro_only_no_change`，冻结二十输入里第 18–19 回合丢掉一条合法移动（S08）。「往…走」句式能否由程序解析并驱动位置更新，不加载任何模型？

**背景事实**

- 输入：`我贴着服务巷的低墙往器材棚走，进门后先看领用台后面有没有人，再找林亦舟。`
- 混合臂：动作结构 `category=observe`、`destination=null`；位置由 0.6B position 模型改为 `shed`；
- micro-only：动作结构同样 `destination=null`，position 阶段保守无变化，事实写「没有做出能改变局面的行动」，叙述还说「没有迈步入区」——与玩家输入矛盾。

**实现（2026-11-29）**

- `fact-destinations.ts` 新增 `TOWARD_MOVE`：`往|朝|向 + 1–10 个非标点字符 + 走|跑|移动|挪动`；地点名仍由 `matchLocation` 校验。带「方向」的短语（`往庭院方向走`）是朝向不是到达，排除。
- `micro/results.ts`：移动专用阻挡词与环境/外貌分开。裸「没有」只用于环境判断；移动只拦否定移动（`没有走进/没进去/进不去`）和 `不进|没进|未进`；`停在|停住` 只在没有到达动词时阻塞：`往庭院走，停在门外` 不移动，`走到庭院，贴着廊柱停住` 仍算到达。
- 真实世界预检 `micro/movement-real-world.test.ts`：用 `public/worlds/dragon-raja-free-day.world.json` 验证四条夹具原文——g8-t2 的「有没有人」不再被当成阻挡（原文 → `shed` 且程序确认移动）、`往…方向走` 不移动、`停在门外` 不移动、`走到西回廊…停住` 移动。
- `actions/structure.ts`：`categoryOf` 先识别该句式返回 `move`；`fieldsFor` 的 `moves` 判断也接受它，destination 仍要求命中注册地点。
- `micro/results.ts` `destinationHint`：同一句式 → `matchLocation` → `${memberId}:${location}`，供结算事实写 `去向=`。
- 程序链：动作结构 destination → `programMoveAllowed` 确认（主角、注册地点、当前不在该地、无阻挡词）→ 事实 `（达到目的）；去向=lu:shed` → `programScenePositions` 直接更新位置；全程无模型。

**单测**

- `structure.test.ts`：`我贴着服务巷的低墙往庭院走，进门后先看有没有人。` → `category=move`、destination `yard`（观察词在后不影响）；`我往庭院方向走` → 不是 move、destination null。
- `chain.test.ts`：`路明非贴着矮墙往庭院走` → `lu:yard`；`路明非往远处走` → null。
- 全量前端：vitest 1498 通过（17 skipped）、tsc 通过。

**浏览器验证（部分，运行被系统终止）**

- 首轮（未加方向排除）在 `http://127.0.0.1:3178?semanticArm=micro-only` 跑到第 7 回合，0 problems；第 1 回合 `lu` 由 `west_arcade` 变为 `shed`，结算事实为「路明非：沿着服务巷的墙根往器材棚方向走，脚步放轻，注意前面的门口。（达到目的）；去向=lu:shed」，叙述据此写「路明非从西侧服务巷走到了器材棚」——程序链（结构 → 程序移动确认 → `去向=` → `programScenePositions`）在浏览器内确实生效。
- 该输入只是「往…方向走」，判为到达偏强，因此补「方向」排除；此后浏览器驱动进程被系统按低内存回收终止（第 7/8 回合，证据文件 `smoke-micro-only-movefix-turns20-20261129.json` 为 IN_PROGRESS）。按系统要求未自动重跑，最终二十输入证据待重跑后补。
- 预期（待验证）：第 18–19 回合 `lu` 在 `shed`、第 20 回合回 `west_arcade`，与混合臂逐回合一致；第 1 回合保持 `west_arcade`。

**风险**

- `往X走` 可能只是靠近而非进入；世界地点是离散容器，没有「接近」状态。当前规则把「往X走」判为到达、把「往X方向走」判为未到达，是保守与可验证之间的折中。
- 仅主角可程序确认移动；NPC 移动仍走微模型/弃权。
