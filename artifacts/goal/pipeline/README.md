# 数据生产流水线

固定流程，避免每个任务重写工具：

1. **场景/输入构造**：程序只生成确定性的 world state 与事实单位；开放语义与叙事内容由
   模型/助手生成。
2. **样本生成**：强模型教师、真实运行、助手撰写或程序构造；记录来源。
3. **独立标注**：语义/叙事标签由不看生成方标签的第二轮标注给出；程序检查器只作结构
   约束与对照，不作开放语义金标。
4. **分歧核验**：逐字段一致率；主标签不一致的样本人工/第三轮裁定，并写入
   `verify/agreement.json`。
5. **重复检测**：id、文本、单位文本去重；跨数据集检查共享片段。
6. **切分**：按组（session/scenario/point）哈希切分，避免同组泄漏；测试集标 test-only。
7. **格式转换**：各任务 schema 在 `schemas/`；交付前跑 `validate.py`。

## 校验

```bash
cd /d/others/Jity
PYTHONUTF8=1 python -X utf8 artifacts/goal/pipeline/validate.py \
  --path artifacts/goal/<task>/rows.jsonl \
  --schema artifacts/goal/pipeline/schemas/<task>.json
```

`validate.py` 检查行数、id 前缀/唯一、字段类型、枚举、数值范围、重复文本，并按
schema 的 `split` 配置按组哈希写入 train/test。任务特有的结构（排列、分区、span 子串）
由各目录的小 `check.py` 补充。

## 标签来源标记

每行应能回答“标签是谁给的”：

- `labelSource: authored` — 助手按规范直接撰写（开放语义/决策/规划）。
- `labelSource: assistant-independent` — 助手看输入独立标注，不看生成方标签。
- `labelSource: coverage-silver` — 程序按文本重合反推，只作基线/对照，不作金标。
- `labelSource: program-checker` — 程序结构检查器，只作结构约束/对照。

新增数据集必须在 README 与 `DELIVERY-LOG.md` 写明标签来源；程序标签不得冒充开放
语义金标。
