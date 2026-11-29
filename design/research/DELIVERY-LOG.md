# 数据需求与交付记录

维护规则：每次交付或发现使用证据就更新；价值按“对方实际获得的能力改善 / 发现的缺陷 /
独立验证结果”记，不按数据集数量。格式：需求方与研究任务 / 能力问题 / 格式与标签 /
来源与核验 / 已交付 / 训练实验 / 收益 / 后续。

## 叙事方向

| 需求 / 任务 | 能力问题 | 格式与标签 | 来源与核验 | 已交付 | 使用实验 | 收益 / 结论 | 后续 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 叙事数据扩量（N83–N87） | 微模型（0.1M–30M）在 118 条上打不过复制 | `scale-pairs` 格式：`src`/`tgt`/`point`/`session`/`source` | 4B 教师 + 程序构造 + 自由文本检查 | `narration-teacher/scale-pairs-harbor.jsonl`（69 行，T23） | N87 合并 194 行；`--holdout harbor` 零样本、`--holdout E` 训练含 69 行 | harbor 测试 tagger 10M 0.535 < 复制 0.681；E 留出 0.201–0.428 < 0.452；教师行进入训练未帮助；MAX_SRC/TGT 改动混淆归因 | 教师=事实保真臂、运行时=表达臂分开训练；主评价改六维盲评 |
| 独立测试集（cfa2c8be 请求 sealed） | 旧 161/51 集被反复使用，不能当泛化评价 | 8 点、8 新动作、单参考；产品 prompt + target | 双写手互不可见 + 合并查重（maxSpan 10）+ 自由文本检查 | `independent-test/`（T45） | A2/B/S1/C/M 零样本 8 点 | 0.446 / 0.861 / 0.849 / 0.891 / 0.738；失败类型：A2 长度+绑定，M 长度+改写偏离，4B 个别绑定 | 由数据线运行评价、只回聚合与失败类型；不把逐条样本交给实现方调参 |
| 事实选择 / 排序 / 篇章规划 | 选择召回被运行时目标措辞卡住（bb559533） | 待定：建议 `facts[]` + `selected[]` + `order[]` + `voice` | 现有 N16 子句标注 + 教师/助手正文 | 计划：`planning-corpus` | — | — | 与叙事 Agent 确认格式后建 |
| 错误正文审查（v3 第 7 项） | 缺 (facts, prose) 审查对；200+ 对、50+ 困难负例 | `{facts[], prose, label, types[], violated[]}` | 受控行由结构检查器标；真实行检查器多标签 | `prose-defects/`（T46）：714 受控 + 112 真实 | N89：0.1M 受控 0.691/0.784，真实 OOD 0.643/rejectR 0.288；N91：加到 T50 后 0.717/0.633，attribution 0.17 | 受控模板负例把模型带向表面线索，自然错误召回下降 | 只作结构基线，不再进审查训练 |
| 复杂错误审查（T50） | 自然因果/归属/否定/知识越权/未结算错误 | `{facts[],prose,label,types[],violated[]}` | 助手撰写错误正文，不用程序注入 | `prose-complex/`：120 对 | N91：LoRA T50-only acc 0.817、rejectF1 0.834、acceptR 0.733（五类 rejectR 0.67–1.0）；8B 零样本 rejectR 0.35 | T50 内成绩高，但运行时匹配对 balanced acc 0.505；T46 加入降到 0.717/0.633；确认为文风捷径 | 切分已改按 `pairId`：旧 id 哈希把 21/60 对拆到 train/test；现 47/13 对（94/26 行），0 泄漏；N91 的事实组 5 折不受影响 |
| 事实/事件选择（v3 第 1 项） | 选择 P 0.63/R 0.47；运行时目标 15% 词不在 facts，上限 0.84 | 每单位 `keep/drop` + `new`，8+ 回/会话 | 217 回合：56 助手撰写 + 161 独立标注；程序银标只作对照 | `narration-selection/`（T48/T49）：217 回合/35 会话 | N91 1M 单位 F1 **0.645** vs keep-all 0.487；authored 0.765/0.812，runtime-silver 0.315/0.548，agent 0.722/0.565 | 独立标注 keep 921；单位是分句，93% 无法映射运行时 facts；sc01–08 排除 | 可用但需运行时单位对齐；按会话切分 |
| 篇章规划（v3 第 3 项） | 事件顺序/段落/职责/焦点/详略未标 | `order/paragraphs/functions/focus/detail` | 助手撰写 30 会话 × 8 回 | `narration-planning/`（T49）：240 行，184/56 | N91 旧 80 行：tau 0.398、exact 0.031，低于展示顺序 0.673 | 已扩到 240 行，待重跑排序头；若仍低于基线则任务暂缓 | 重跑后按数据是否足够决定 |
| 语言表达（v3 第 4/5 项） | 表达未分型；对话/心理授权边界缺样本 | 结构化表示 → 正文 | 助手撰写五类各 24 | `expression/`（T52）：113 对 | N91 风格 LoRA：85.8 字（目标 89.4），风格切换可见 | 但事实臆造严重（壶嘴擦蜡、频率 2100→1080、字段名“对白：”写进正文）；事实约束是瓶颈 | 表达数据需与事实约束/审查联合，不单独扩 |
| 连续叙事（v3 第 6 项） | 缺已介绍/变化/回扣标注 | `{introduced,changed,links[]}` + 正文 | 助手撰写 8 会话 × 8 回 | `continuity/`（T54）：64 行 | — | 0 结构问题；73 条 links 全部指向更早回合；40/24 按会话 | 加第二参考与 12 回会话 |
| 教师正文扩量/来源消融（T49） | 小模型仅 69 条教师行；不知来源价值 | 产品 prompt + 教师正文 | 4B clean run 283264（229 非空）+ 助手复核；严格检查器仅 8/229（3.5%）；等量 45 行对照 + 混合 | `narration-teacher/`：53/98/103/138/207 行五臂 | HPC 283333/4/5 + 283377/80/81 + 283386/9/91/2 + 283411/8/9 | harbor 检查 13/16（53）、16/16（+助手45）、9/16（+4B45）、15/16（混合）、4/16（207）；雪站 7/8、8/8、7/8、7/8、5/8 | 助手源事实保真最好；4B 单独堆量破坏绑定；283263 文件损坏未用 |
| 焦点/排序/对话/文学/衔接（v3 第 2–6 项） | 任务拆分是否值得尚未定 | 按 v3 请求逐项 | 待与叙事侧确认标注格式 | 计划：分批 | — | — | 先做 selection + continuity，再看实验 |
| 运行时跨回合叙事（N91：更多运行时回合/跨回合上下文/正文带名字） | 训练目标只在首句出现人名；缺跨回合上下文 | `{prev,action,facts,prose,namesAfterFirst}`，按会话切分 | 40 个真实运行时回合（n1/n2/n4/n5/n6/n7 的 t02–t08），助手只读 prev/action/facts 撰写，不看参考正文；程序检查 + 两轮独立盲评 | `narration-runtime-ctx/`（T61）：40 条，20/20 | 待 N91 训练 | 盲评 40/40（初稿 32/42 接受；10 行修复后 8 接受；2 行输入矛盾/不可核验删除）；与参考相似度 max 0.458 / mean 0.215；名字在首句后 40/40 | N91 做带/不带 `prev` 消融；语义侧查移动结算 |
| 运行时审查对（N91：T50 运行时匹配仅 0.505） | 审查臂在 T50 内 0.817，运行时匹配掉到 0.505，确认文风捷径 | 同底文 `{accept,reject,defectType}`，单点最小改写 | 真实运行时接受正文 30 回合；六类缺陷各 6 对；相似度 mean 0.944 / min 0.862 | `prose-runtime-matched/`（T62）：30 对，17/13 | 待 N91 使用 | 盲判缺陷侧 **30/30**、类型 28/30；加数据消融 T50-only→T62 test 0.769、+T62 train 0.692，17 对无增益 | 与 `rejected-runtime` 自然错误分开报告；先定 negation/unsettled 约定 |
| 新场景 85–100 字（N91 4B 饱和后下一步） | 规模到 4B 事实/权限饱和；需要同长度新场景 | 产品 `src` + `tgt`，可进 `scale-pairs` | 三个新世界各 15 点，助手撰写；消费者检查器 + 15 行盲评 | `new-scene-narration/`（T66）：45 条，train-only | 待 N91 训练 | 盲评 15/15（初评 11/15，4 条修复后接受）；长度 86–94；`check_freetext` 24/45 result_unbound 是自然失败表达不在词表 | 训练用，不当评测；若要过严格检查器只用检查通过子集 |
| 产品候选新场景评测（T72） | 1.7B v3 在 dev 场景约 85 字、事实干净；新世界是否保持 | 产品 `src`；多种输入/流水线；盲评 fact/permission/result | T66 全量 45 条 | `model-eval-newscene/`（T72） | 本地 llama-server 1.7B v3，ctx2048/temp0.2 | 默认全量 1/18 事实、1/18 长度；结果-only 拼装 G45 14/45 事实、10/45 联合；**单句改写 I45 26/45 事实（2026-11-30 混合重判 23/45、同 prompt 重跑 22/45）、32/45 长度、20/45 联合（重判 17/45、重跑 16/45）**、permission 0（重判/重跑 3/6）；最终润色 J 长度仅 6/45，补齐阶段不能模型化 | 收益来自把改写与长度补齐拆成两阶段并收紧 prompt，不是拆多条结果（T66 每行只有一条结果）；状态句仍为原句，需模型化补齐或 LoRA |
| 雨林留出世界（T73：管线定型后第四个新世界） | T72 管线是否只在 T66 成立；跨世界是否塌 | 产品 `src`；同一单句改写模板（每行整段一次）+ 状态句拼装 | 管线定型后新写 15 条雨林输入；1.7B v3 生成；助手盲评 | `rainforest-holdout/`（T73）：15 条 test-only | 本地 llama-server 1.7B v3，ctx2048/temp0.2 | 长度 14/15；事实 **9/15（60%）**；联合 **9/15（60%）**；对照 T66 I45 重判 23/45 事实、17/45 联合同一区间；permission 失败 2（代主角发言、错安 NPC 台词） | 留出证据而非产品验收；第二个世界渡口联合仅 3/15（T75），60% 不是稳定水平 |
| 渡口第二留出世界（T75：独立作者） | 雨林 60% 是否复现；失败类型是否一致 | 产品 `src`；同一单句改写模板 + 拼装 | 作者 agent 不看管线，只按格式与世界观写 15 条；两名助手盲评 15/15 一致 | `holdout2-ferry/`（T75）：15 条 test-only | 本地 llama-server 1.7B v3，ctx2048/temp0.2 | 长度 9/15；事实 **6/15**；联合 **3/15（20%）**；拒绝 permission 5（全是「许渡说，他…」主角发言）、result 4（第二 NPC 子句整句丢失）、fact 2 | 世界方差 20%–60%；下一实验改输入表示（去掉「角色：」冒号），不用词表补丁 |
| 结构化结算输入（T76） | 内联「角色：结果」触发主角发言（T75 permission 5/15） | JSON 记录 `{角色,结果,状态}`，指令前缀不变 | T66 39 行 + 渡口 15 行；54 条混合盲评，两评委 54/54 一致 | `structured-input/`（T76） | 本地 llama-server 1.7B v3，chat 端点 | 渡口接受 6→8、联合 3→6、permission 5→2、「许渡说」0/15；T66 子集接受 21→21、联合 15→16 | dev 结果；第三世界铜矿复验 permission 4→0、接受 2→5（T77）；多角色子句仍会丢 |
| 铜矿第三世界格式复验（T77） | 结构化输入的收益是否在不知情的新世界复现 | 同 `src` 双臂：内联 vs JSON 记录；混合盲评 | 作者不看两种格式；30 条（两臂各 15）混合盲评，两评委 30/30 一致 | `holdout3-mine/`（T77）：15 条 test-only | 本地 llama-server 1.7B v3，chat 端点 | 内联 2/15 接受、联合 2/15；结构化 **5/15**、联合 **4/15**、permission 4→0；与渡口合并 13/30 vs 8/30 | 格式收益复现；下一瓶颈是多角色子句丢失，按角色拆分改写再合并 |
| 按角色拆分改写（T78） | JSON 单记录仍有第二 NPC 子句丢失 | 每条记录一个 prompt，改写后拼接 | 渡口 + 铜矿 30 行；两名评委 26/30 一致 | `per-clause-split/`（T78） | 本地 llama-server 1.7B v3，chat 端点 | 渡口共识 7 vs 单记录 8；铜矿 5 vs 5；无增益；拆句丢主语，NPC 动作错归主角；分歧集中在 NPC 状态句 | 不采用；下一变体要求子句以角色为主语，并在未参与设计的新世界复验 |
| 主语锚定按角色改写（T79） | T78 拆分丢主语，多角色行的 NPC 子句被并入主角 | 每记录一个 prompt + 必须以角色名为主语、不用代词；合并 | 渡口 + 铜矿 10 条多角色行；S/PA 混合盲评，两评委 18/20 一致 | `anchored-per-clause/`（T79） | 本地 llama-server 1.7B v3，chat 端点 | 接受 2/10→**5/10**；result 拒绝 8→2、fact 4→5；长度 6/10 两臂相同、联合 2/10 | 第四世界盐场确认：接受 10→13、联合 5→9（T80） |
| 盐场第四世界确认（T80） | 锚定拆分是否在作者不知情的多角色世界胜出 | 同源两臂：S 单记录 vs PA 锚定拆分；混合盲评 | 作者不看两臂；15 行中 10 行多角色；30 条混合盲评，两评委 28/30 一致 | `holdout4-salt/`（T80）：15 条 test-only | 本地 llama-server 1.7B v3，chat 端点 | S 10/15 接受、9/15 长度、5/15 联合（result 4、fact 4、permission 2）；PA **13/15**、11/15、**9/15** 联合，仅 fact 2 | 推荐：单角色用单记录，多角色用锚定拆分；待真实页面与更多世界 |
| 叙事管线配方（T76–T80 汇总） | 研究结果未变成可落地格式 | 可直接复制的 prompt、拼接与参数 | 汇总四个世界、同源对照与盲评数字 | `design/research/pipeline-recipe-2026-11-30.md` | 供叙事 Agent 实现 | 单角色 JSON 记录；多角色锚定拆分；盐场 13/15 接受、9/15 联合；已知边界与后续 | 真实页面（wllama）与人工盲评；子句事实校验/训练 |
| 场景状态进子句 prompt（T82） | NPC 子句地点/细节写错，是否缺上下文 | 子句 prompt 追加源状态块；同源 PA/PAS 混合盲评 | 盐场 10 条多角色行；两名评委 18/20 一致 | `state-context-clause/`（T82） | 本地 llama-server 1.7B v3 | PA 8–10/10（共识 8）；PAS **0/10**，fact 9、result 5、permission 2；长度变好但内容无来源 | 负结果：子句 prompt 只放记录与主语锚定，状态块只用于长度补齐 |
| 子句自检（T83） | PA 剩余 NPC 子句事实错误；同模型自检能否当闸门 | 记录+状态+改写→OK/问题；问题则重写 | 盐场 25 条子句，生成与验证同一 1.7B；对照 T80 独立判决 | `clause-verify/`（T83） | 本地 llama-server 1.7B v3 | **25/25 判 OK、0 重写**；T80 评委拒绝的 hd4-004（遮挡矛盾）与 hd4-013（地点错书房）均被放过 | 负结果：同模型自检不作闸门；换独立验证器/更强模型/训练 |
| 独立审计+重写（T84） | 自检漏错；独立反馈能否修复 | 助手审计 25 条子句；问题反馈一次重写 | 盐场 25 条，两助手审计；5 条变化行 PA/PAV 盲评，两评委 10/10 一致 | `assist-verify-regen/`（T84） | 本地 llama-server 1.7B v3 | 审计标出 5 条（含 T80 的两条）；重写后行级 **2/5→2/5**；hd4-013 仍写书房、hd4-004 仍矛盾 | 负结果：审计有用，单次反馈重写不修；copy-then-edit 仍 **0/5**（T99）；需约束编辑/训练/人工 |
| 抄写后最小修改（T99） | copy-then-edit 能否修好已知错误 | 先抄记录结果，再按问题最小修改 | T84 的 5 条问题子句；独立审计 | `copy-edit-clause/`（T99） | 本地 llama-server 1.7B v3 | **0/5 修好**：书房未删、最外排矛盾、冰碴错归、无来源状态判断、写成没去看 | 提示级修复用尽；下一步约束编辑/训练/人工 |

## 语义方向

| 需求 / 任务 | 能力问题 | 格式与标签 | 来源与核验 | 已交付 | 使用实验 | 收益 / 结论 | 后续 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 人物自主决策（S31/S31c/S40） | 复杂意图被风格替换（S33）；结构化条件下判断 | 意图保持对：动词+对象是否仍在 | 程序构造 80 行，验证器 0 误判 | `intent-preservation/`（T35） | 未见采用证据 | — | 把 S33 真实输入接入做同格式测试 |
| 伤情与危险理解（S40） | 76 行种子太小；正则 0.513、字符分类器 0.658，否定/归属/恢复切片失败 | `{text, labels{self,other,certainty,temporal,negated,hypothetical,severity}, evidence, slice, split}` | 助手撰写 360 条自然句 + 盲标复核（self 一致 0.986） | `injury-v1/`（T47）：360 条，300 train/60 test | 字符分类器 0.80（同分布）、切片留出 0.669；规则 0.55/0.60 | 主标签可复核；role 0.433、temporal/pretense 0.583 仍是能力缺口 | 下一批专做归属/长上下文 |
| 危险理解（S40 danger） | dangerKnown 只读结构化条件，文本臂无标签 | `{text,danger,target,basis,slice}` | 助手撰写 120 条 + 补 40 条高危险 | `danger/`（T51）：160 条，131/29 | — | 0 结构问题；imminent 28；盲标相邻档 29/30 | 补长上下文与 imminent 真实场景 |
| 伤情跨世界（S40） | 同分布 0.828，需测新世界 | 同 `injury-v1` 格式 | 作者只读 rubric，三套新世界 | `injury-crossworld/`（T55）：60 条 test-only | 字符探针训练 300 | 跨世界 0.759 vs 同分布 0.828；规则 0.463；盲标 self 0.983 | 补 negation/synonym 跨世界表达 |
| 人格/理智变化（S36/S35） | 旧机制=成功率；缺“是否更新/幅度/恢复”标签 | `{baseline,event,eventType,judgment{sanityDelta,personalityChange,update,reason}}` | 助手撰写 170 行 + 11 类事件类型 | `psyche-transition/`（T56）：170 条，110/60 | S49 MiniRBT update **0.761**（多数类 0.600）；severity 头 chance；数据侧 text-only 区间 0.633/0.447，text+eventType **0.867/0.783** | 门控 yes/no 已接浏览器臂；幅度不是标签噪声，是 S49 缺 eventType 输入 | 把 eventType/区间接给 S49 severity；精确 delta 仍不用 |
| 理智运行时投影（S49 请求：真实事实串/人格/当前理智） | 运行时投影里 sanity 几乎不动；缺独立标注判断该不该动 | 同 T56 `label{update,delta,eventType,reason}` + 源 `split`，不读 `sanitySet` | 186 证据文件的 33 条真实 recalc 事件（人格变化链触发），助手两轮独立标注 | `sanity-runtime/`（T60）：33 条，27 train-run / 6 test-scenario | 待 S49 使用 | 独立判断 **1/33** 应更新（-2 expected_danger，test-scenario）；程序 33/33 恒等；训练视图 0 正例，只作运行时基线/负向标定 | 正例仍需 T56/压力回合；eventType 与区间接 S49 severity；T56 门在 T60 上 **33/33 全触发、准确率 0.03**（T86），运行时门必须用运行时负例训练 |
| 理智门运行时迁移（T86） | T60 训练视图 0 正例；T56 门能否直接上运行时 | T56 event+personality 的 char TF-IDF 逻辑回归；T60 测试 | T56 110 训练/60 留出；T60 33 条真实上下文 | `sanity-runtime-transfer/`（T86） | 探针（scikit-learn） | T56 留出 0.633；T60 预测 **33/33 是**、准确率 **0.03** vs 多数类 0.97 | 运行时门必须用运行时负例训练，或只在离散 eventType 上触发；S49 暂不接 T56 门 |
| 运行时负例混合门（T88） | 加运行时负例能否让门在运行时安静且不丢事件检测 | T56 正例 + T60 train-run 27 负例；测试 T56/T60/T64 | T60 27 训练负例、6 条 test-scenario 留出（1 正）；T64 60 行 | `sanity-runtime-transfer/`（T88） | 探针（scikit-learn） | 运行时留出预测 **6/6→0/6 是**、准确率 0.167→0.833；T56 0.633→0.650；T64 0.867 不变，但仍 60/60 全判更新；唯一运行时正例未检出 | 运行时门应含运行时负例、默认不更新；正例仍缺，不能把 0.833 当检测能力；已打包 `gate.joblib` + `predict.py`（T93） |
| 理智门打包（T93） | T88 能否变成 S49 可直接试用的组件 | `gate.joblib`（TF-IDF+LR）、`predict.py`、metrics、fixtures | 137 行重训；T56/T60/T64 指标与 T88 一致；冒烟 pUpdate 0.381 | `sanity-gate-runtime/`（T93） | 离线/旁路可直接加载 | 提供单条上下文 → P(update)/label；定位为阻尼器，不是事件检测器 | S49 决定是否接入；T94 补 20 条正例后 T60 1/6 命中、准确率 1.0，包已重训 |
| 运行时正例（T94） | T88 门漏掉唯一运行时正例；正例稀缺是否可直接补 | 20 条运行时格式强冲击正例，助手审计 20/20；加入混合门 | 157 行训练；T60 6 行留出（1 正）；T56/T64 对照 | `sanity-runtime-transfer/`（T94） | 探针 + 打包模型 | T60 预测 **0/6→1/6 是**、准确率 0.833→**1.0**，命中的正是 sanity-003；T56 0.650→0.633；T64 0.867 不变 | 方向成立但仅 6 行/1 正例；下一步更多真实运行时正例与阈值校准 |
| 留出运行时正例（T95） | T94 正例同组训练/测试；换未参与撰写的正例是否仍检出 | rp2 独立 20 条，审计 19/20（剔 1 条非冲击）；只用 rp1 训练 | 176 行打包模型；rp2 19 行留出；T60 6 行 | `sanity-runtime-transfer/`（T95） | 探针 + 打包模型 | rp2 留出 **19/19 检出**；T60 仍 1/6 精确命中、准确率 1.0；T56 0.633；包重训 176 行/39 正例 | 合成正例检测跨作者成立；T61 40 条真实行动上 **33/40 触发**（T97），门不能上运行时；真实正例仍缺 |
| 门在第二真实样本过触发（T97） | T95 的 T60 6 行结果是否外推 | 打包门直接跑 T61 40 条真实行动（无标签） | T61 40 条；与 T60 6 行对照 | `sanity-runtime-transfer/`（T97） | 探针 | **33/40 预测更新**，P 0.5–0.64；查弹匣/走路/问路都触发；T60 只 1/6 | 负结果：合成正例教出“行动句→更新”；门不能上运行时；T98 用真实负例压到 1/20 但丢掉 T60 正例 |
| 真实负例的取舍（T98） | 真实负例能否修过触发且保留检测 | T61 40 条助手标签（40/40 全否）；前 20 训练、后 20 留出 | T61a 20 负例；T61b 20 留出；T60 6 行 | `sanity-runtime-transfer/`（T98） | 探针 | T61b 误触发 **15/20→1/20**（0.95）；T60 正例 **1/6→0/6**（0.833）；T56 0.633→0.650 | 无可分点；门保持研究件；先补真实正例，再换表示 |
| NPC 连续计划（T96） | 此前只有单步候选评分，缺连续计划/协作/知识限制/失败反馈 | `npc{...}, state, recent[3], goal, plan[2-4], collaboration, knowledgeLimits, failureFeedback` | 两个新世界各 20 条；结构闸 + 14 条独立审计（12/14，修正后 14/14） | `npc-plans/`（T96）：40 条，20 train/20 dev | 待语义侧使用 | 120 步、52 协作、80 知识限制；错误类型是计划与 recent 重复、条件自相矛盾 | 下一批接计划延续/知识越权评测 |
| 跨世界理智（T64） | T56 的 eventType 收益是否只在一个世界成立；跨世界泛化 | 同 T56 判断格式 + `role=test-only` | 三个新世界各 20 行，助手按设计表撰写；盲标 20 行核验 | `psyche-crossworld/`（T64）：60 条 test-only | T56 train 110 → 跨世界 60：text-only 0.467/0.412；text+eventType **0.733/0.767** | eventType 收益跨世界复现；绝对水平比同分布低约 13 点；盲标 update 20/20、eventType 19/20、delta ±2 17/20；但 eventType 文本推断失败：T56 分类器域内 0.30–0.35、T60 0/33（T87） | S49 severity 头应吃 eventType；必须先解决 eventType 来源（模型/显式标签），不能假设可词面推断 |
| eventType 文本推断（T87） | T64 的收益以 eventType 已知为前提；它能否从输入推断 | T56 11 类 eventType 的 char TF-IDF 分类器 | T56 110 训练/60 留出；T60 33 条运行时标签 | `sanity-runtime-transfer/`（T87） | 探针（scikit-learn） | T56 留出 0.30–0.35（多数类 0.09）；T60 准确率 0.00、几乎全判 severe_threat/death、唯一 expected_danger 未命中 | 不要接线词面 eventType 分类器；eventType 来自模型或显式事件标签 |
| 跨世界决策（T68） | T49 决策头 IID 0.80，换世界剩多少 | 同 T49 条件矩阵 + `role=test-only` | 三个新世界各 8 场景×5 条件，助手撰写；盲标 12 行 | `decision-grid-crossworld/`（T68）：120 条 test-only | T49 train 95 → 跨世界 120：input-only 0.200/0.067，text+condition **0.458/0.465**；per world 0.50/0.45/0.425 | 自由文本条件跨世界迁移弱；留一世界加两个新世界训练均值 0.45 vs 0.458，无增益；字段分块/理智数值无增益（0.458）；粗槽位 tagsOnly 均值 0.475，仅围城 +0.10（T69） | 测试用；调参后重建新世界 |
| 环境部分变化（语义） | 程序词表判环境变化；缺“哪一部分被支持” | `{before,event,proposal,expected(none/partial/full/wrong),update}` | 助手撰写 30 场景 ×4 + 反事实 30 场景 ×4 | `env-change/`（T57）：120 + 120 条 | 首批 full 0.40、proposal-only 0.60；反事实 proposal-only 0.39；配对特征 0.929 | 首批盲标 24/24；反事实 31/32；确认瓶颈是输入表示 | 下一批扩 scene；模型用交叉编码而非 bag |
| 人格变化（S36） | 持续影响、恢复、提示词污染 | 变化文本/操作序列/契约 | T29 守卫 84 行；T39 24 序列 | `personality-contract/`、`personality-persistence/` | 未见采用证据 | — | S36 实现后接真实回合 |
| 理智变化（S35） | 旧机制=成功率；需事件严重程度 | 事件类别 + 幅度区间 + 数值 | T31 设计种子 48 行；T30 v2 契约 264 行 | `sanity-policy/`、`sanity-contract-v2/` | 未见采用证据 | — | 与 S35/S36 对照；值策略未验证 |
| 任务合理性 / 子任务 | 动作句冒充目标；父任务/归属错误 | 目标/契约行 | T27 459 行，验证器 0 误判 | `subtask-contract/` | 未见采用证据 | — | 接 T15 真实生成输出 |
| 开放行动解析（语义） | 行动理解易退化为关键词/正则 | 自然输入 + 完整 actions[]（复合/条件/否定/指代/隐含目标/意图） | 助手撰写，span 子串与 flag 机器校验 | `open-action/`（T49）：120 行/194 行动 | — | 0 结构问题；cancel=0、continue=3 是缺口 | 下一批补改口/取消与嵌套 |
| 真实输入开放行动（语义优先项） | 程序解析在真实短句上丢复合/目标/目的地；缺真实输入回归集 | `open-action` 同格式 + `sourceTurn/sourceFile` | 290 条真实 train-run 输入按哈希取 50（31 文件）；两名助手只读文本独立解析；程序解析只作对照 | `open-action-real/`（T63）：50 条 / 81 动作 | 待 S48/S50 使用 | 程序 47 动作 vs 独立 81；3 行无主角解析；11 行 other-only；**22/22 复合行程序 ≤1 动作**；9 行 destination 空；28 行 targetIds 空；盲评 20/20 | 用独立解析做回归/错误分析；下一批扩条件/指代并单列复合拆分指标 |
| 开放行动条件/指代批（T81） | 条件、指代、否定、假设、复合意图覆盖稀疏 | `open-action` 同格式；conditions/reference/negated/hypothetical/intent | 两个新世界 40 条/70 动作，两名数据 agent 撰写；全量独立审计：初审 29/40，返修后 40/40 | `open-action-condref/`（T81）：40 条 | 待语义侧训练/评测 | 覆盖条件 25、指代 19、否定 11、假设 16、复合 29；指代标签是主要错误（7/11 拒绝），条件继承次之；抽样 16 条不足以发现系统性问题 | 下一批用真实输入；先跑模型/程序基线量化条件与指代失败率 |
| NPC 行动价值（语义） | 缺同状态下多候选评分 | 3–4 候选 × 合理性/可执行/收益/风险 + 选择依据 | 助手按 rubric 撰写 | `npc-value/`（T49）：100 组/400 候选 | S50 排序器 15/21 留出组胜过模板顺序；浏览器臂 `behaviorRank=lr` | 实时投影是短模板、训练是长自述，0.714 不外推；排序质量未证 | 补真实回合候选 + reasonable=1 负例 |
| 真实 NPC 候选（S50：运行时短模板 OOD） | 排序器训练长自述、运行期短模板；真实动作未必最优 | 同 `npc-value` 四维评分 + 真实动作锚点 | 真实引擎 NPC 动作 40 组（30 文件/10 角色）+ 每组 2 条短模板备选；盲评 20 组 | `npc-value-real/`（T65）：40 组/120 候选 | 待 S50 使用 | 真实动作仅 **18/40** 被判最优；盲评 best 16/20、worst 20/20；加数据：base-only 真实测试 0.333 → +T65 **0.889**，base 0.762→0.667（此消彼长） | 真实动作只作分布锚点，不作 choice 金标；混合比例需显式控制 |
| 真实 NPC 候选扩量（T70） | T65 的 0.889 是否在更大留出上保持；真实动作最优率 | 同 T65，80 组新数据 | 排除 T65 已用键后再取 80 组（34 文件/11 角色）；盲评 12 组 | `npc-value-scale/`（T70）：80 组/240 候选，63/17 | scale-only 同分布留出 **0.882**（17 组）；base+scale 0.765；base-only 0.412 | 真实动作仅 **10/80（12.5%）** 最优；盲评 best 11/12、worst 12/12；同分布增益稳定，混 base 有代价 | 不混 base；下一批跨世界 NPC 候选 |
| 跨世界 NPC 候选（T71） | T70 同分布 0.882 是否外推；排序器是否学到合理性 | 同 T65 格式 + `role=test-only` | 三个新世界各 20 组；盲评 12 组；词面基线对照 | `npc-value-crossworld/`（T71）：60 组/180 候选 | 待 S50 使用 | 真实模板 scale-only 跨世界 **0.467**，低于词面基线 **0.567**；base 0.533；加两个新世界训练均值 0.50（inn 0.45>0.40，polar/ship 仍低于 baseline）；盲评 best 9/12、worst 11/12；pairwise 0.483、困难负例 0.483（T85），仍低于词面 | 同分布 0.882 不是泛化证据；换损失无效，需结构化状态/动作表示或更强编码器 |
| NPC 匹配对目标（T85） | 换 pairwise/困难负例能否补上跨世界差距 | `state+candidate` TF-IDF；pointwise vs pairwise vs hard pair | T70 63 组训练、T71 60 组测试；词面基线 | `npc-pairwise/`（T85） | 探针（scikit-learn） | pointwise 0.467、pairwise **0.483**、hard 0.483、词面 **0.567**；inn 0.55 vs 词面 0.40，但 polar/ship 词面更强 | 目标函数不是瓶颈；下一步换表示，不继续调损失 |
| 角色自主决策（语义） | 同输入不同人格/理智/任务/知识/经历缺条件矩阵 | 24 场景 × 5 条件 = 120，accept/adjust/hesitate/refuse/delay | 助手撰写；同场景同 input | `decision-grid/`（T49）：120 行 | S48 43k char LR：25 留出 20/25（0.800）、macro 0.793；浏览器臂 `protagonistModel=lr` | 替换 regex 试验臂；实时投影 OOD（无经历、理智只有数字），运行臂不证质量；条件敏感性 5/5 可变、去条件降到 0.20（T89） | 补真实回合条件标注 + ≥40 场景独立集；跨世界方向错误比例待测 |
| 决策条件敏感性（T89） | 域内 0.80 是用了条件还是场景捷径 | input+condition vs input-only；同场景预测是否随条件变 | T49 120 行，场景留出 95/25 | `decision-flip/`（T89） | 探针（scikit-learn） | 全特征 0.84、5/5 可变场景预测可变；仅 input 0.20、0/5 可变 | 域内条件确实被使用；跨世界 24/24 预测随条件变化但仅 0.542 正确（T90），失败是映射 |
| 跨世界决策映射（T90） | T68 的 0.458 是条件盲还是映射错 | T49 训练，T68 测试；flip 行为 | T49 95 训练、T68 120 测试 | `decision-flip/`（T90） | 探针（scikit-learn） | 全特征 0.542、24/24 场景预测可变；input-only 0.200、0/24 | 条件被读入但近半映射错误；字段消融：人格 0.417、理智 0.342、知识 0.325、经验 0.267、任务 0.242、全字段 0.542（T91）；下一步做条件-决策对照 |
| 决策字段消融（T91） | 哪个条件字段携带跨世界映射信号 | input+单字段 vs 全字段；T68 测试 | T49 95 训练、T68 120 测试 | `decision-flip/`（T91） | 探针（scikit-learn） | 全字段 0.542；personality 0.417、sanity 0.342、knowledge 0.325、experience 0.267、tasks 0.242、input 0.200；单字段预测可变 17–24/24 | 人格/理智为主、任务最弱、字段互补；表示应保留完整文本；字段丢弃增强反而 0.542→0.483（T92） |
| 字段丢弃增强（T92） | 用丢字段增强能否提升跨世界映射 | 每行再生成 5 份丢一个字段的副本；T68 测试 | T49 95 训练（增强 570）、T68 120 测试 | `decision-flip/`（T92） | 探针（scikit-learn） | baseline **0.542**、增强 **0.483**；预测可变均 24/24 | 负结果：破坏最强字段（人格）的增强降低泛化；扩增要按字段重要性设计 |
| 任务演化（语义） | 跨回合达成/子任务/多条件/协作/失败改计划缺数据 | `{conditions[],result,newSubtasks[],planChange,collaboration}` | 助手撰写 8 会话 × 8 回；2026-11-30 再加 8 会话 | `task-evolution/`（T53）：126 行 / 16 会话 | — | 0 结构问题；achieved 53/partial 39/failed 21/blocked 13；94/32 按会话切分；盲评 16 行 14 接受，2 行 result 标签两次盲评不一致已删除 | 扩到 30 会话；补多角色并行子任务 |
| 子任务有效性（语义） | 旧数据为程序结构验证，不能作开放语义金标 | `{parentGoal,state,event,proposal,label(valid/restatement/wrong_owner/parent_conflict),update}` | 助手撰写 30 场景 ×4 | `subtask-validity/`（T59）：120 条 | — | 盲标 label/update 32/32；四类各 30 | 明确 wrong_owner/parent_conflict 优先级；接 T27 对照 |
| Support 对比训练（T07–T10） | info 模型低于规则，env 高于规则 | 匹配 claim/facts 对 | 真实结算 + 检查 | `support-hardneg/` | 未见采用证据 | T07 env 0.532→0.705；info 0.663→0.782 < 规则 0.871 | 语义 Agent 若采用需先过规则基线 |

## 标签来源与规则边界（2026-11-29 架构约束后）

| 数据 | 标签来源 | 允许角色 |
| --- | --- | --- |
| `prose-defects` 受控行 | `check_freetext` 程序检查器 | 结构基线/对照，不是开放语义金标 |
| `prose-defects` 真实行 | 同一检查器多标签 | 真实负例参照；N89 显示 1M 不可迁移 |
| `narration-selection` | 56 authored + 161 assistant-independent | 训练/开发；`rows-silver` 只作对照 |
| `injury-v1` | 助手撰写 + 盲标复核 | 训练/开发；规则只作基线 |
| `open-action` / `npc-value` / `decision-grid` / `narration-planning` | 助手撰写 | 训练/开发 |
| `narration-teacher` 4B 行 | 4B 生成 + 助手逐条复核 | 训练；通过 188/229 |
| `subtask-contract` / `personality-contract` / `sanity-contract-v2` | 程序结构验证 | 结构约束/对照；不作开放语义金标 |
| `npc-actions` | 程序解析 + 记录错误 | 硬负例/行为记录；不是金标 |
| `support-hardneg` | 结算事实 + 程序匹配 | 对照/训练视图；需注明 |
| `check_freetext` / `check_natural` / `sanity` 规则 | 程序规则 | 只作基线、回归夹具、对照臂 |

新增数据必须在 README 写明 `labelSource`；程序标签不得冒充开放语义答案。

**盲标核验（2026-11-29 本轮）**

| 数据 | 抽样 | 结果 |
| --- | --- | --- |
| 决策矩阵 | 30（6 场景×5） | decision 30/30 一致；字符探针 0.80 vs 多数类 0.20、条件打乱 0.24 |
| NPC 价值 | 30 组 | choice 24/30；四维 exact 42–55%、±1 82–89% |
| 规划 | 20 回合 | selected Jaccard 0.769；order exact 5/20；paragraphs exact 4/20 |
| 连续叙事 | 24 行 | introduced/changed/links 24/24 accept |
| 危险 | 30 条 | danger exact 17/30、相邻档 29/30；target 20/30 |
| 表达 | 25 对 | 18 accept / 7 reject（unsupported_action 4、new_fact 3、unauthorized_psych 1）；已删 7 条 |
| 任务演化 | 24 行 | result/subtasks/plan/collab 24/24 accept |
| 选择 | 58 回合 | exact 27、Jaccard authored 0.880 / 非作者 0.757；GBM 5 折 CV unit 0.823 / 回合 0.805 > keep-all 0.617 |
| 人格/理智 | 30 + 20 行 | update 30/30；delta exact 22/30、±2 内 29/30；负向 bin 16/20；update 探针 0.767 vs 0.600；区间 macro-F1 0.429–0.438，平衡负向未提升 |
| 伤情跨世界 | 60 条 | self 59/60（0.983）；other_injured 0.233 是约定差异，不用于评价 |
| 环境变化 | 32 行 | partial/full/wrong 24/24；none/wrong 8 行是约定边界；update 按定义 32/32 |
| 子任务有效性 | 32 行 | label 32/32、update 32/32 |
| 权限隔离/离线 | 2026-11-29 | 2 purity tests（对抗文本 + 投影/渲染异常代理）通过；world-engine 离线 1396 passed / 17 skipped；failure/session recovery 21 passed（正文引擎连续抛错后恢复）；progress-sync/lineage 40 passed / 4 skipped；IndexedDB 后端（fake-indexeddb）写/读/中止/租约 1 passed；Edge 158 headless 离线页面壳 HTTP 200、DOM 8.9 s/load 10.3 s、0 page errors；真实 1.7B 回合 143.1 s、首句 12.7 s、4 点，IDB revision 102/摘要 reload 后不变并恢复存档；语义 0.6B 路径 220.9 s、850–931 字、事实清单复读/段落重复/“他没有成功”泄漏，仍能恢复同摘要；流中关闭标签页（14.2 s）后重开恢复 1 个已提交点、摘要 61ef…、“没有结算成功；已结算部分保留”；双浏览器部分：B 离线恢复 A 快照后摘要分叉（c664… vs 978…），但两次提交均超 240 s；干净分叉尝试被内存守卫终止（dev server 被杀），未自行重启 |

全局违规清单与替换计划：`design/research/rule-boundary-audit.md`（2026-11-29）。数据侧
整改：选择 217 回合全部改为独立标注（`rows.jsonl` 0 coverage-silver）；T46 标注为结构
基线；T50 已进入 N91 审查实验。

## N91 采纳记录（2026-11-29）

- 选择：1M 单位 F1 **0.645** vs keep-all 0.487；authored 0.765/0.812，runtime-silver
  0.315/0.548，agent 0.722/0.565。可用，但单位是分句、93% 无法映射运行时 facts，
  sc01–08 排除。
- 规划：0.1M 排序 tau 0.398、exact 0.031，低于展示顺序 0.673；48 条训练不足，暂缓。
- 表达：风格 LoRA 85.8 字、风格可见，但事实臆造严重；瓶颈是事实约束，不是措辞。
- T50：T50-only LoRA acc 0.817、rejectF1 0.834；8B 零样本 rejectR 0.35；但运行时
  匹配对 balanced acc 0.505，T46 加入后降到 0.717/0.633。确认 T50 内成绩是文风捷径，
  审查组件本轮关闭。
- N91 明确要的数据：更多运行时回合、跨回合上下文、正文中带名字（当前 285 行名字只在
  首句出现）。
- N91 新结果（2026-11-29/30，`N91-selection-planning-lora.md` 实验 18）：Qwen3-4B
  同数据 578 行，dev-n2 85.1 字；1.7B vs 4B 盲评 46 组 4B 胜 24、1.7B 胜 19、平 3，
  但事实 3.17→2.89、权限 4.04→3.93（1.7B 更好）；4B 不解决事实/权限，不进产品候选。
  规模曲线 0.6B→1.7B→4B 在事实与权限上饱和；下一步是同长度（85–100 字）的新场景与
  结构化约束，不是继续加参数或同场景短改写。
- 对应交付：T66 `new-scene-narration/`（三个新世界、45 条 85–100 字目标，train-only），
  以产品 `src` 格式直接可进 `scale-pairs`。

## S48–S50 语义采纳（2026-11-29）

- S48 决策：`decision-grid` 120 行，43k char LR 场景留出 20/25（0.800/0.793），
  `?protagonistModel=lr` 浏览器臂替换 regex 试验臂；实时投影 OOD，运行结果不证质量。
- S49 理智：T56 170 行，MiniRBT update **0.761**（多数类 0.600），severity 头 chance；
  浏览器 `?sanityUpdate=minirbt` 只证端口/投影/证据，不证行为改进。数据侧 eventType
  区间探针 0.867/0.783，说明 severity 可学，缺的是事件类型输入。
- S50 NPC：`npc-value` 100 组，19.6k 参数 LR top-1 15/21（0.714 vs 随机 0.25），
  `?behaviorRank=lr` 只排程序合法候选；实时投影 OOD，质量未证。

## 运行时移动结算缺陷（T61 发现，2026-11-29）

真实回合里动作文本描述移动、结算没有记录位置变化，叙事 facts 因此仍显示旧位置：

- `n2-t03-lane-rest`：输入「我离开器材棚，回到服务巷…」被解析为 `move`，但
  `destination = shed`（起点），`positionSet` 仍是 shed。
- `n1-t04-yard-cross`：解析为 `move`、`destination = west_arcade`，但该回合所有 point
  都没有 `lu` 的 `positionSet`。
- `n1-t05/t07/t08`：移动子句落在 `communicate`/`assist`/`observe` 动作里，未建模为
  移动，位置停在服务巷。

三处都可从 `narration-data/session-n1c.json` / `session-n2c.json` 的 turn 记录复现。
属于语义/结算侧能力问题，数据侧不修；T61 正文只写结算支持的内容。

## 未采用与原因（2026-11-29 核查）

- 叙事侧 N91 已采用选择/规划/表达/T50；T50 的 0.817 不外推，规划低于基线。
- 语义侧 S48/S49/S50 已采用 decision-grid / psyche-transition / npc-value；其余
  `support-hardneg`、`intent-preservation`、`npc-actions` 尚未见引用。
- 下一步优先级：叙事=运行时回合/跨回合/带名字正文；语义=T56 eventType 接 S49 severity
  （运行时投影 33 条已交付，训练视图无正例）、真实输入开放行动 50 条（T63）、真实 NPC
  候选 40 组（T65）、真实回合条件标注。
