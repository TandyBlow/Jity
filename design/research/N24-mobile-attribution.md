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
- `acceptedMs` 为 null，首段可读时钟没有建立；回合完成靠 `doneMs`。

**Interpretation.**
- 229–298 秒不是“移动 GPU 慢”，而是**手机的默认 CPU 路径**慢，再叠加**重复加载**。
  换句话说，这是产品在真实手机上大概率会走的路径——移动端性能红项是真实的，不是
  仿真伪影。
- 重复加载的原因需要单独查（`retainModelBlob: false` 的硬停止重取、引擎 dispose、
  或移动上下文的 WebGPU/内存事件）。不论原因，先修“每回合重载”就能省掉相当一部分时间。
- 若要用 GPU 路径测移动端，可加 `?cpu=0`；但仿真跑在桌面 NVIDIA 上，结果只能近似
  桌面 GPU，不能替代真机。真机测试仍是完成条件里未满足的一项。

**Caveats.** 只有 3 个回合；`engineCounters` 为空，无法从证据里读出加载/推理分项；
重复加载的根因未定位；没有真机数据。

**Artifacts.** `artifacts/goal/narration-rules/mobile-rules.json`（原始证据）。N24。
