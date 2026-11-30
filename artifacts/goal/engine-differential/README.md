# 引擎差分对账（2026-12-01）

**目的.** 用 Python 差分预言机重放真实会话的 committed points，与页面 TS 内核记录的
`stateDigest` 对账。验证「单一 schema + 重算摘要」在真实数据上成立，两套实现无分歧。

**数据.** 7 个真实会话证据（`results/product/evidence/scenarios-20261201.json` 与
`.local/real-runs/raw/session-*.json`），共 39 回合 / **264 个 committed 点**。

**方法.** 每个回合快照：`build_initial_state` → 按 `sequence` 依次 `apply_point` →
`state_digest`，与该点记录的摘要逐一比较；另比对快照头部状态的重算摘要。

**结果（2026-12-01）.**

| 会话 | 回合 | 点 | 摘要不符 |
| --- | --- | --- | --- |
| abnormal | 6 | 42 | 0 |
| ops | 5 | 30 | 0 |
| plan | 5 | 30 | 0 |
| push | 5 | 30 | 0 |
| talk | 5 | 30 | 0 |
| smoke | 5 | 30 | 0 |
| scenarios-20261201（最新验收构建） | 8 | 72 | 0 |
| 合计 | 39 | **264** | **0** |

**边界.** 本检查验证重放与摘要一致，不验证页面交互、计时、保存/恢复或同步；那些属于
验收运行（页面）。报告：`engine-differential-report.json`。

**复现.**

```bash
PYTHONUTF8=1 python -X utf8 artifacts/goal/engine-differential/replay_evidence.py
```
