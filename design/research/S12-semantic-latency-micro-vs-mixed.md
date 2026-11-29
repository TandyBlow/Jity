# S12 语义阶段耗时：micro-only 与混合臂（桌面，冻结二十输入）

**数据.** `smoke-micro-only-pj-turns20-20261129.json`（micro-only + 程序裁决）与 `09-turns20-pi.json`（混合臂），同一台机器、同一 20 条输入；耗时取 `semanticCalls.ms`，回合耗时取 `timings.doneMs`。两轮相隔约 6 小时，混合臂同时驻留 0.6B 与 1.7B，条件未完全对齐。

**按任务（每次调用）**

| 任务 | micro-only | 混合臂 |
|---|---|---|
| action | n=286，均值 178 ms，p95 286，max 371 | n=428，均值 4161 ms，p95 22.7 s，max 30.6 s |
| targets | n=287，均值 1.5 ms | n=328，均值 302 ms，max 3.6 s |
| results | n=286，均值 10.5 ms，max 65 | n=292，均值 67 ms，max 6.3 s |
| updates.position | n=286，均值 0.7 ms | n=292，均值 51 ms，max 3.1 s |
| updates.appearance | 0 | n=292，均值 217 ms，max 28.4 s |
| updates.tasks | 0 | n=33，均值 5.1 s，p95 9.7 s |
| updates.subtasks | 0 | n=33，均值 6.4 s，p95 10.3 s |
| updates.personality | 0 | n=33，均值 1.0 s，max 22.4 s |
| updates.sanity | 0 | n=33，均值 236 ms，max 6.2 s |
| continuation | n=27，均值 33 ms | n=33，均值 59 ms |
| narration（1.7B） | n=47，均值 6.5 s，p95 10.7 s | n=53，均值 22.7 s，p95 50.8 s |

**按回合**

- micro-only：语义合计均值 2.8 s/回合（max 3.9 s）；回合完成线均值 22.0 s、max 33.3 s。
- 混合臂：语义合计均值 120.0 s/回合（max 228.4 s）；回合完成线均值 101.5 s、max 200.0 s。

**结论**

1. 去掉 0.6B 后语义阶段从约 120 s/回合降到 2.8 s（约 43 倍），主要节省来自 action（4.2 s→0.18 s）与 tasks/subtasks（各 5–6 s）。
2. 回合完成时间仍由叙事 1.7B 主导：micro-only 的叙事均值 6.5 s/次、语义 2.8 s/回合，合计 22 s 的回合线里包含模型加载/等待与多点数链。
3. 混合臂叙事均值 22.7 s/次明显高于 micro-only 的 6.5 s，疑似 0.6B 与 1.7B 同时驻留造成的显存/带宽竞争；需在相同输入、相同模型加载顺序下复测后才能把这项差异归因于去掉 0.6B。
4. 回合级问题：混合臂有 1 个回合 `accepted_over_60s`（g8-t2），micro-only 0 个；两臂失败数都为 0。

**权重与内存（桌面）**

- 0.6B 语义 GGUF：`Qwen3-0.6B-Q4_K_M.gguf` 378.3 MB；micro-only 不请求它。
- micro-only 实际加载的微型头（最终二十输入证据的 `network.microAssets`）：`task-heads`、`task-match`、`task-condition`、`movement-head`、`judge-heads`、`behavior-head`、`continuation-heads`、`pair-scorer`，每个约 10.03–10.07 MB，合计约 84 MB。
- 加载时间：最终复跑 ready 49.6 s（冷启动含 1.7B）；刷新恢复 42.2 s（1.7B 重载）。早先 pj 轮 ready 13.0 s / 恢复 36.3 s（磁盘缓存已热）。
- JS 堆：二十回合 124–236 MB，最高 236 MB（g8-t4），中途回落到 124–135 MB，未见单调增长；最终复跑 ready 时 171 MB。GPU/VRAM 未记录。

**下一步**

- 同条件复测两臂（同一时段、清空缓存、记录 VRAM）；移动端语义阶段与加载时间待测。
