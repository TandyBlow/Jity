# S61 生成式结构化行动：text → ActionStructure

**背景.** 用户 2026-11-30 评审指出：语义侧近几轮偏向分类/判定，生成职责仍留给程序和模板（S52 只判定提议、S48 只选类别、S50 只排序）。方向改为生成式语义模型；第一个任务是开放行动解析本身——把玩家文本直接生成 `ActionStructure`（复合、条件、否定、指代、意图），替换现在 T63 上 compound 0/22 的程序解析。

## 数据

- `open-action` 120 条（authored，97 train / 23 test，194 个动作）。
- `open-action-real` 50 条（real，38/12，81 个动作；T63）。
- 统一目标：紧凑 JSON `{"compound":bool,"actions":[{actor,verb,target,item,location,conditions,negated,hypothetical,reference,implicitGoal,intent,span}]}`；输入仅为玩家文本。
- 135 train；12 real test（主评价）；23 authored test（次评价）；程序解析只作基线，不进目标。

## 模型与实验

- char-level seq2seq：双向 GRU 编码器（emb 96 / hidden 160）＋ Bahdanau attention GRU 解码器；teacher forcing 40 epoch，batch 16；`train_seq2seq.py`。
- 评价：有效 JSON 率、compound 一致、动作字段 exact、字符级 F1；real test 与 authored test 分开，程序基线（47/81 动作、compound 0/22）并列。
- 目标 JSON 平均 338 字符、最长 797；输出上限 800；生成是自由序列，不用模板/槽位。
- 权重存 `.local/action-gen/seq2seq.pt`（不入库）；`report.json` 记录训练与两测试集结果。

## 预期与界限

- 135 行训练很小；首个模型可能只学到 JSON 形状或过拟合 authored 集。real test 12 是唯一真实分布评价；若有效 JSON 低或 compound 仍差，下一步是数据（更多真实标注）与指针/复制机制，而不是回到规则。
- 生成结果是名字/span，不是世界 id；接 S43 端口前需一个名称→id 解析层（结构校验仍归内核）。
- 该模型只做解析生成；行动选择/结算生成（状态变化、NPC 行动、多步计划）按 S61 计划依次做，判定器保留为对照。

**Artifacts.** `artifacts/goal/action-gen/{build_data.py,train_seq2seq.py,train.jsonl,test-real.jsonl,test-authored.jsonl,report.json}`。

## 运行状态（2026-11-30）

- 训练到 epoch 17/40，loss 44.28→4.12，被系统低内存保护终止；**没有保存 checkpoint、没有 report.json**，不得引用任何指标。
- 按内存 guard 要求未自行重启；数据/脚本已提交（`badf488b`）。内存当前约 5.9 GB，用户明确要求时可重跑（可缩短输出上限或分批）。
- 2026-11-30：按用户要求训练移交 HPC（作业 `284540`，CPU 分区，2h 上限）；提交/轮询/取回为主工作树本地忽略脚本 `frontend/scripts/_hpc_actiongen_submit.py`、`_hpc_actiongen_fetch.py`；结果尚未取回。report 的 `model` 字段改为相对路径，避免远端 home 路径进入脱敏检查。
- 首个可引用的评价应在 real test 12 上给出 valid JSON、compound、字段 exact 与 charF1，并与程序基线并列。
