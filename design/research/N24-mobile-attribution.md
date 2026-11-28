# N24 移动端耗时归因：仿真走的是 CPU 路径，且 3 回合加载了 6 次模型

**Question.** 移动端仿真每回合 229–298 秒，慢在哪里？是推理本身，还是别的环节？

**Setup.** 查看 `mobile-rules.json` 的逐回合耗时、网络请求时间线与页面代码：
移动 UA 下 `forceCpu` 的判定（`page.tsx:349`），以及引擎的 `nGpuLayers`。

**Results.**
- 移动 UA 下 `forceCpu = cpuParam === '1' || (cpuParam !== '0' && isPhoneBrowser())`
  为真，引擎以 **`nGpuLayers: 0`（纯 CPU）** 创建；这是页面对手机的默认策略
  （注释：Mali WebGPU 输出不可靠）。
- 三个回合的耗时 229/273/298 秒，`readyMs` 只有 5.4 秒——慢在回合内推理，不是页面启动。
- **模型请求 6 次/3 回合**（15:53、15:55、15:57、16:00、16:01、16:06），每次都是
  400MB 的 `Qwen3-0.6B-Q4_K_M.gguf`；桌面二十输入是 1 次/20 回合。移动仿真里引擎
  每回合前后被重新加载，加载本身也计入回合耗时。
- 控制台给出了完整链条（每回合重复出现）：
  1. `ggml_webgpu: Failed to get an adapter: WebGPU not available on this browser
     (requestAdapter returned null)` —— **移动仿真上下文里 WebGPU 根本不可用**；
  2. 页面因此走 CPU（`nGpuLayers: 0`），单次生成触发
     `IncompleteGenerationError: generation deadline exceeded`（约 130 秒）；
  3. `semantic worker exited; reloading the same weights` —— worker 退出后重新加载
     400MB 权重；
  4. 回合在 295 秒的 turn deadline 处被中止，`updates` 等阶段以 `fallback=true` 收尾。
- `acceptedMs` 为 null，首段可读时钟没有建立；回合完成靠 `doneMs`。

**Interpretation.**
- 229–298 秒不是“移动 GPU 慢”，而是**移动仿真里没有 WebGPU**：适配器返回 null →
  CPU 推理 → 单次 130 秒超时 → worker 退出重载 → 回合撞 295 秒上限。这是一条
  可复现的失败链，不是仿真伪影。
- 产品在真机上是否也有 WebGPU 取决于浏览器与 GPU（代码注释已说 Mali 的 WebGPU 输出
  不可靠，所以手机默认 CPU）。如果真机也拿不到适配器，这条链会原样发生；如果拿得到，
  需要真机复测才能下结论。
- 立刻可做的两件事：一是查移动上下文为什么拿不到 WebGPU（`--mobile` 的 isMobile
  是否让 Chromium 关闭了 WebGPU，或 launch args 没生效）；二是避免“超时→重载→更慢”
  的放大回路（例如超时后不重载权重、或降低单次生成预算）。两者都不属于叙事模型本身，
  但直接决定移动端能否达标。
- 真机测试仍是完成条件里未满足的一项；`?cpu=0` 的 GPU 路径在仿真里也拿不到适配器，
  无法替代。

**Caveats.** 只有 3 个回合；`engineCounters` 为空，无法从证据里读出加载/推理分项；
重复加载的根因未定位；没有真机数据。

**Artifacts.** `artifacts/goal/narration-rules/mobile-rules.json`（原始证据）。N24。
