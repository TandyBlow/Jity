# S17 W2 标注集 v0：50 条选择 + 8 条种子标注

**目的.** 为开放语义解析准备人工标注：从 394 条第一人称真实输入里分层抽 50 条，建立 schema v0 的标注格式与首批种子。

**选择.** `artifacts/goal/semantic-micro/select_parse_annotations.py` 按启发式分层（negation / condition / intent-change / request / sequence / long / plain）各取约 8 条，排除 `frozen:true`。分层只用于抽样，不是金标；例如 condition 层会混入「等一会儿」「胸前」这类噪声，标注时以实际语义为准。

**文件.** `parse-annotations.v0.jsonl`，每行：

```json
{"id":"i0029","text":"...","stratum":"negation",
 "intent":"","intentChange":"","cause":"","action":"","object":"","interactor":"",
 "request":"","negation":"","condition":"","sequence":[],"locationChange":""}
```

**标注规则**

1. `intent` 只写玩家表达的意图，不当成已发生事实；`action` 写文本里实际提出的动作。
2. `intentChange`：`none` / `abandon` / `switch`；`cause` 只写文本明说的原因（看到门锁、受伤等），没有就留空。
3. `negation` 写被否定的对象或约束（如「不帮任何一方」），不是简单 true/false；`condition` 写条件从句原文。
4. `sequence` 按动作顺序列出；`locationChange` 写 `none` 或目标地点 id（仅当文本提出移动）。
5. 不补全世界知识：文本没说「进没进去」就不写地点变化。

**种子（8 条已标注）**

| id | 输入要点 | intentChange | interactor | locationChange |
|---|---|---|---|---|
| i0029 | 戴护目镜并确认镜片无裂纹 | none | — | none |
| i0061 | 把护目镜递给诺诺后进庭院 | none | 诺诺 | yard |
| i0079 | 问诺诺局势与能否中立 | none | 诺诺 | none |
| i0383 | 蹲下问林亦舟伤势/是否需要帮忙 | none | 林亦舟 | none |
| i0054 | 问诺诺控制区与中立是否违规 | none | 诺诺 | none |
| i0095 | 拖开长椅让出通道 | none | — | none |
| i0068 | 查看诺诺短讯机上的联络请求 | none | 诺诺（持有者） | none |
| i0057 | 问顾岚伤员情况与剩余时间 | none | 顾岚 | none |

种子只覆盖 `none` 的意图变化；`abandon`/`switch`、明示 `cause`、条件从句的样本在剩余 42 条里补齐，避免模型只见到一种分布。

**下一步**

- 标完剩余 42 条（优先 intent-change/condition/request 层），做一次一致性自查。
- 训练/评测：共享 MiniRBT 编码器 + 字段头/跨度指针；基线 = 程序解析（S16）与 0.6B replay；按来源/场景分组切分，冻结夹具不进训练。
- 标注只用于研究数据，不引入运行期外部模型。

**Artifacts.** `select_parse_annotations.py`；`parse-annotations.v0.jsonl`；S16。
