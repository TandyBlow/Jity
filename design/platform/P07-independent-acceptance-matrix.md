# P07 独立产品验收矩阵：历史 6/2/2/1/1；N27 60 s 未过，S12 语义去 LLM 20/20

**Question.** 不重跑重型实验的前提下，用仓库里的冻结证据独立复算，产品验收的每一项到底是
通过、失败、还是没测？

**Method.** 只读复算：`scenario_report.py` 重算八场景状态/任务断言；`summarize-timing.mjs`
重算 20 输入计时门；`verify_run.py` 重算模型/引擎/LLM 调用；直接解析离线、断 API、两设备、
移动代理、真机与刷新恢复证据。大型原始证据保留本地，仓库内只放哈希摘要。没有启动浏览器，
没有抢租约；平台自己的冻结构建尝试见 P06。

**Matrix.**

| 验收项 | 结果 | 证据 | 独立复算 |
|---|---|---|---|
| 20 输入计时（三门槛） | **部分通过** | `09-turns20-pi.json` | 首段 20/20（最差 13,732 ms）；单点正文 20/20（最差 191,232 ms）；**控制权交还 0/20**（66.7–200.0 s） |
| 20 输入刷新恢复 | **PASS** | 同上 `refreshRestore` | entries 20→20、historyStable、tasksStable、stateRestored |
| 八场景状态/任务（rules 臂） | **PASS（regression）** | `scenarios8-rules.json` | 状态 48/48、任务 14/14、达成 3/3、正文问题 0 |
| 八场景状态/任务（micro 臂） | **PASS（regression）** | `evidence-independent-scenarios-11.json` | 状态 48/48、任务 14/14、达成 3/3、正文问题 0 |
| 离线 | **PASS** | `10-offline-pi.json` | 2/2、offline=true、failures 0、刷新恢复 2/2 |
| 服务器关闭（断 API） | **PASS** | `g8-block-api-rerun-20261122-…json` | 2/2、saveServiceBlocked=true、failures 0、1.7B 权重 2/2 |
| 两设备分叉 | **PASS** | `artifacts/goal/sync/two-device-20261121.json` | status PASSED、choice keep-local-fork、failures 0 |
| 移动代理（4× CPU + gpu-lite） | **首段 PASS，整回合未达 60 s** | `evidence-mobile-proxy-1/2.json` | 2/2 完成；首段 22.1–33.1 s；整回合等待 218.6–278.1 s |
| 移动默认档刷新恢复（历史构建） | **FAIL** | `smoke-mobile-defaults{,-rerun}-20261127.json` | 4 回合后刷新：history 4→0、tasks 空、overallRestored=false；当前版本未复验 |
| 真机手机 | **FAIL** | `evidence-phone-1..6.json` | 全部 FAILED/无状态；click 30 s 超时、page_error、empty_text、no_entry_added |
| 1.7B 默认臂 20 输入/八场景 | **部分（N27）** | `n27-turns20-17b`、`n27-scenarios8-17b` | 20/20、8/8 完成；控制权 **15/20、7/8**；s06 1 problem |
| 平台冻结构建 4+2+10 | **阻塞** | P06/`acceptance-attempts.json` | 首回合挂起两次；后台 waiter 因低内存被停止 |

**N27 当前构建复核（2026-11-29）.** 叙事侧在 3177 的新构建留下 6 份运行：规则臂 20/8、
1.7B 20/8、离线 3、移动仿真 3。平台只读复算：`verify_run.py` 查模型/引擎/程序正文/语义
LLM 提示，`timing_gates.py` 把每回合 `timings.doneMs` 作为控制权交还、`product.firstReadableAtMs`
作为首段；单点正文用 `doneMs` 作 300 s 上界。原始文件 52/20/6 MB 不入库，sha256/bytes 在
`artifacts/goal/platform/n27-audit/manifest.json`。

| 运行 | 回合 | 完成/问题 | 叙事来源 | 语义 LLM 提示 | 首段 ≤60 s | 控制权 ≤60 s | `--forbid-program` |
|---|---|---|---|---|---|---|---|
| rules 20 输入 `n27-turns20-dedupe` | 20/20 | 0 problems | program 20/20（rules） | 252 | 20/20（最差 10,982 ms） | **19/20**（最差 82,631 ms，turn18） | **拒** |
| 1.7B 20 输入 `n27-turns20-17b` | 20/20 | **1 problem**（s06 `legal_failure_not_enforced`） | model 20/20（`qwen3-1.7b-narr-lora`） | 250 | 20/20（最差 29,342 ms） | **15/20**（最差 80,670 ms；turns 2/8/9/18/20） | 过 |
| rules 八场景 `n27-scenarios8-dedupe` | 8/8 | 0 problems | program 8/8 | 119 | 8/8（最差 10,741 ms） | **7/8**（最差 87,302 ms） | **拒** |
| 1.7B 八场景 `n27-scenarios8-17b` | 8/8 | 0 problems | model 8/8 | 104 | 8/8（最差 14,722 ms） | **7/8**（最差 63,449 ms） | 过 |
| 移动仿真 3 `n27-mobile3-dedupe` | 3/3 | 0 problems | program 3/3 | 33 | 3/3（最差 35,559 ms） | **0/3**（194.7–264.8 s） | **拒** |
| 离线 3 `n27-offline3-dedupe` | 3/3 | 0 problems | program 3/3 | 58 | 3/3（最差 10,903 ms） | **2/3**（最差 83,791 ms） | **拒** |

- **八场景状态/任务两臂都过。** 平台重算 `n27-scenarios8-{dedupe,17b}`：各 48/48 状态、
  14/14 任务、3/3 达成、0 正文问题；规则臂耗时 31.8–87.3 s、1.7B 48.8–63.4 s。这是
  regression，不证明泛化。
- **“20/20、0 problems”不是 60 秒门通过。** 规则臂仍有 turn18 82.6 s；八场景 87.3 s；
  离线 83.8 s。状态文档自己列的是 29.5–82.6 s，和 60 s 门槛不是同一件事。
- **规则臂不是模型叙事。** 六个程序臂全部 `programNarrationAccepted=true`，20/8/3 回合
  `source=program`、`narrationModel=rules`，`verify_run --forbid-program` 全部拒绝；只能
  记“叙事无 LLM 对照臂”，不能记模型能力。1.7B 臂是 model 20/20、0 程序回合。
- **1.7B 臂仍未过门。** 20 输入控制权 15/20（turns 2/8/9/18/20，60.4–80.7 s），八场景
  7/8；s06 合法失败没有执行（`legal_failure_not_enforced`）。平台用同一 rubric 从
  N27 原始证据重算 20 输入：结果绑定规则 **0.993** vs 1.7B **0.018**，事实覆盖 0.843 vs
  0.099，否定保留 0.948 vs 0.015；1.7B 另有 **14 个编造数字、3 句重复**，规则 0/0。
  八场景固定参考 0.966 vs 0.092，dedupe 参考 0.968 vs 0.119。rubric 仍是叙事 Agent 的
  `eval_scenarios8.py`；平台复算的是数字，不是独立定义。`problems` 只有 1 条，不能当
  质量已过。
- **移动仿真的失败点是整回合，不是首段。** 首段 3/3（最差 35.6 s），控制权 0/3
  （194.7–264.8 s）；iPhone UA 只是模拟，同一 NVIDIA adapter，不是真机。
- **N27 两个叙事臂仍依赖 0.6B。** 20 输入 250–252 条、八场景 104–119 条、移动 33 条、
  离线 58 条语义提示；semantic 引擎每个运行加载/生成数千次。注意语义分支的 S12
  micro-only 已去掉 0.6B（见下），所以“语义去 LLM”不能由 N27 这一组否定。
- **堆与长跑。** N27 二十回合 JS 堆：规则臂峰值 156.6 MB、漂移 +33.4 MB；1.7B 峰值
  161.5 MB、漂移 **+129.8 MB**；S12 micro-only 峰值 236.3 MB、漂移 +93.2 MB。三组都
  完成且无 OOM，但 1.7B 的漂移最大，不能当“无泄漏”通过；需要更长跑或强制 GC 复测。
- **Provenance 缺口。** N27 证据没有写 `gitHead`；原始文件未跟踪，只有 slim 文件入库；
  manifest 记了 raw/slim 的 sha256 与 bytes。设备是桌面 HeadlessChrome/Edge + NVIDIA
  lovelace；移动是 UA 仿真。

**S12 语义 micro-only 复核（2026-11-29，语义分支）.** 证据
`semantic-micro-only:results/product/evidence/smoke-micro-only-pj-turns20-20261129.json`
（commit `476e666c`，49,085,491 bytes，sha256 `e3681ce2…`）。平台只读复算：

| 臂 | 回合/失败 | 语义 LLM 提示 | 权重请求 | 语义阶段/回合 | 首段 max | accepted max | 控制权 max |
|---|---|---|---|---|---|---|---|
| micro-only | 20/20，0 | **0** | 1（仅 1.7B） | **2.78 s**（max 3.87） | 4.47 s | 11.69 s | **33.27 s** |
| mixed `09-turns20-pi` | 20/20，0 | 305 | 2（0.6B+1.7B） | 120.0 s（max 228.4） | 13.73 s | 60.18 s（1/20 >60） | 199.95 s（0/20 ≤60） |

- micro-only 20/20 叙事 `source=model`、`narrationModel=qwen3-1.7b-narr-lora`，engines 只有
  narration；没有 0.6B 请求、没有 semantic 引擎、没有语义 LLM 提示。语义阶段从 120 s
  降到 2.78 s/回合，控制权 20/20 ≤60 s。
- 这证明 **D-145 第一阶段“语义去 LLM”在二十输入上有证据**；但叙事仍是 1.7B，不是全系统
  无 LLM。S13 额外 6 条独立输入已冻结；另一 lane 已启动运行，平台未启动第二份，结果待落盘。
- Caveat：两臂相隔约 6 小时，模型加载顺序/驻留不同；证据在语义分支，不在 HEAD；平台
  复算的是同一 JSON 的时钟与调用记录，不是重新跑页面。

**Provenance（按证据分别记录）.**

| 证据 | 代码提交 | 模型/配置 | 设备/运行时 |
|---|---|---|---|
| 20 输入 | `c74dbcf6` | 单模型 `semantic`（0.6B） | 桌面 Edge，wllama |
| rules 八场景 | `c0052682` | 叙事 `rules`（0 权重）+ semantic | 桌面 Edge，wllama |
| micro 八场景 | `a7c82a7b` | micro 臂（seed 11，Ledger D-074） | 桌面 Edge，wllama |
| 离线 | `d4a3241c` | 单模型 `semantic` | 桌面 Edge，offline |
| 断 API | `f54bf3cb` | 叙事 `qwen3-1.7b` | 桌面 Edge，saveServiceBlocked |
| 两设备 | 未记录 gitHead | `semantic` + `/models/Qwen3-0.6B-Q4_K_M.gguf` | 两个浏览器配置 |
| 移动代理 | `cbdfb440` | 叙事 `qwen3-1.7b-narr-lora` | 4× CPU 节流 + gpu-lite |
| 移动刷新（历史） | `7bd98293` | `qwen3-1.7b-narr-lora` | 移动模拟/默认档 |
| 真机 | `96abd3e8` | `qwen3-1.7b-narr-lora` | Android UA |

这些提交不是同一个构建；矩阵的每一项只对该行提交/配置/设备成立，不能合并成“当前版本通过”。

**计时口径修正（2026-11-28/29）.** `summarize-timing.mjs` 只查首段 60 s 与单点 300 s，
不查控制权交还。新增 `timing_gates.py` 后三门槛独立计算：首段 20/20、单点 20/20、
控制权交还 **0/20**（66.7–200.0 s，最差 199,954 ms），整体不通过。工具同时检查预期
回合数与未完成回合：`--expect-turns 20` 下 `observedTurns=20`、`missingTurnNumbers=[]`、
`incompleteTurns=[]`、`turnCountPass=true`，所以失败点是控制权交还，不是样本缺失或半截
运行；FAIL 时工具退出码为 1。二十条的
`firstReadableAtMs` 与 `narrationStartedAtMs` 全部相等：按页面代码，前者记首次非空文本、
后者记首次叙事进度回调，二者相同不等于玩家已看到可读正文；需要把“首个进度回调 /
首段非空 / 首个完整可读句 / 控制权交还”拆成四个时钟，不能用一个相等值当首段证明。

**Findings.**

1. **单模型档只过了首段与单点，没过控制权交还。** 首段 20/20（最差 13.7 s）、单点正文
   20/20（最差 191.2 s），但控制权交还 0/20（66.7–200.0 s）。这一份证据是
   `narrationModel=semantic` 的单模型臂，不是 1.7B 默认臂；`summarize-timing` 的 PASS
   不能代表产品延迟要求满足。
2. **八场景 48/48 与 14/14 在两个臂上都成立**（rules 57.1 s 均值、micro 64.7 s 均值），
   但这是 regression：八场景自 D-061 起参与修复，不能当泛化通过。
3. **离线、断 API、两设备都有通过证据。** 断 API 用的是 1.7B 默认臂，2 回合完成、
   权重 2/2、无 failures；两设备是 2026-11-21 的协议级证据（当前 2026-11-27 文件只是
   a/b 快照对照，不是完整分叉流程）。
4. **移动代理过首段、不过整回合 60 s。** 两回合的首段 22.1–33.1 s（≤60 s），但整回合
   218.6–278.1 s；按 D-023 未裁定的移动门槛，只能记“首段通过、整回合未达标”。
5. **移动默认档刷新恢复是硬失败。** 两次 4 回合后刷新都出现 history 4→0、任务清空、
   `overallRestored=false`；与单模型档 20/20 恢复形成对照，说明问题在配置/路径，不是
   验收脚本偶发。
6. **真机没有通过证据。** 7 份 Android 证据全部失败：按钮 30 s 超时、page_error、
   空正文、没有新增条目。真机流程已写在 `design/platform/phone-acceptance.md`，
   仍需用户设备复跑。
7. **语义依赖仍在。** 20 输入单模型臂 305 条语义 LLM 提示（15.25/回合）；rules 臂 8 回合
   仍有 106 条（13.3/回合）、semantic 引擎 497 次生成。叙事侧 rules 臂是程序正文
   （`verify_run --forbid-program` 拒绝），不能记模型叙事通过。

**Verdict.** 产品验收**未通过**。历史矩阵仍是 6 项通过、2 项部分、2 项失败、1 项阻塞；
N27 当前构建新增：规则臂 20/20 完成但程序正文（`--forbid-program` 拒绝）且 1/20 控制权
82.6 s，1.7B 臂 15/20 控制权 ≤60 s、s06 合法失败未执行，移动 0/3 过 60 s，语义仍发
250–252 条 LLM 提示。要把状态改成“通过”，至少需要：模型/微模型叙事零硬错且 20/20
控制权 ≤60 s；移动档按裁定口径达标；真机 2 回合；语义去 LLM 的第一阶段完成；自建冻结
构建修掉首回合挂起后跑完 4+2+10。规则臂只能作“叙事无 LLM”对照臂，不能替代模型能力
（goal §2）。

**Artifacts.** `artifacts/goal/platform/eval/{turns20-pi-timing.json,turns20-gates-v2.json,
scenarios11-micro-report.json,rules8-scenario-report.json,mobile-proxy-summary.json,
mobile-defaults-refresh-summary.json,phone-failures-summary.json}`；
`artifacts/goal/platform/verify-rules8*.json`；N27 复核
`artifacts/goal/platform/n27-audit/{manifest.json,timing.json,verify-*.json}`；
原始大文件见各摘要/ manifest 里的 sha256/bytes 与本地路径。P07。
