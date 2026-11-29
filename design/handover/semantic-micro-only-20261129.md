# 语义 micro-only 交付说明（2026-11-29）

分支：`semantic-micro-only`（已推送 origin）。工作树：`D:\others\Jity-semantic`。

## 怎么跑

```
# 页面：不加载 0.6B 的语义配置；叙事仍用 1.7B
http://<host>/world-local?semanticArm=micro-only
```

组合臂（等价，显式写各端口）：

```
?semanticArm=micro-only
# 等价于：taskStage=goal & subtasks=program & action=template & targets=rule
```

验收驱动示例：

```
node scripts/product-acceptance/accept-world-local.mjs \
  --base http://127.0.0.1:3178 --query "semanticArm=micro-only" \
  --turns ../artifacts/goal/semantic-micro/turns-frozen-8.json \
  --header-shim --allow-page-sha-mismatch --allow-unknown-page \
  --out ../results/product/evidence/<name>.json
```

## 已验证

| 夹具 | 结果 | 证据 |
|---|---|---|
| 冻结八场景 | 8/8 COMPLETED、0 failures、16.5–37.8 s；仅 1.7B 请求，0.6B 0 次；位置与混合臂 0 差异；任务仅少严格标准下误判的 `lu_kit` | `smoke-micro-only-frozen8-20261129.json` |
| 冻结二十输入（模型裁决） | 20/20、0 failures、18.6–43.3 s；刷新恢复 20→20、pageSaysRestored=true；仅 1.7B 请求；终态位置相同（第 18–19 回合跳过 1 条合法移动）；混合臂多出的 3 条 NPC 任务经复核为误判 | `smoke-micro-only-turns20-20261129.json` |
| 冻结二十输入（程序裁决，默认） | 20/20、0 failures、17.9–33.2 s；刷新恢复 20→20；任务终态与模型臂 0 差异；goal-verifier ONNX 0 次 | `smoke-micro-only-pj-turns20-20261129.json` |
| 最终二十输入（S10/S11 修复后） | 20/20、0 failures；位置与混合臂**全 20 回合 0 差异**；targets 非空 45（前 25）；`semanticBlock.requests=[]`；8 个微型头 | `smoke-micro-only-final-turns20-20261129.json` |
| 额外六场景（S13） | 6/6、0 failures；x03 保留目标 nono；x04 不移动、x05 进 shed；产生 2 条复述型子任务（信息模板已移除） | `smoke-micro-only-final-extra6-20261129.json` |
| `action=space` 实验臂（S19） | 6/6、0 failures、10.5–30.2 s；85 次 action 全 program；每 NPC 6 回合 4–7 条不同动作；0 新增任务；只有 1.7B | `smoke-space-extra6-20261129.json` |
| `action=space` 目的性复跑（S22） | 78 条动作 59 条任务挂接（75.6%）；11/11 失败后换做法；6 条任务达成；1 条错误子任务（路线模板，已修） | `smoke-space2-extra6-20261129.json` |
| 计划阶段 + 委派（S27/S29） | 6/6；92.5% 挂任务；楚子航/曼施坦因委派；顾岚收到曼施坦因委派并走到西回廊（`delegated`）；接受率 1/2 | `smoke-space14-extra6-20261129.json` |
| 委派结算门控（S30） | 委派只在结算 achieved/partial 后登记并可被消费；6/6、0 failures | `smoke-space16-extra6-20261129.json` |
| 主角自主（S31，实验臂） | `?protagonist=autonomy`；6/6、0 failures；6 条普通输入全部 accept；调整/犹豫路径有单测 | `smoke-autonomy-extra6-20261129.json` |
| 离线两回合 | 运行中，见 `smoke-micro-only-offline-20261129.json` | — |

## 端口与代码

- `local/micro/goal-verifier.ts`：条件台账 + 累计证据（`strictConditionHits`），最终可选模型/程序裁决；`exportLedger/importLedger` 随 `LocalGameSnapshot.goalTaskLedger` 持久化。
- `local/micro/subtasks.ts`：程序子任务（结构化事实标记；删除了父任务复述模板）。
- `local/semantics/actions/index.ts`：`templateOnly`、`targetsNoLlm`、`microOnly` 反应模板。
- `local/semantics/settlement/{results,updates,continuation}.ts`：`microOnly` 保守答案（results no-change、position/appearance/personality 无变化、sanity 保持、continuation handback）。
- `page.tsx`：`semanticArm=micro-only` 不创建 0.6B 引擎，narration 固定 1.7B；`__worldArm.semanticEngine='absent'`。
- `local/structured-events.ts`：只读事件适配器（S07，尚未接入叙事）。

## 已知缺口

1. 任务裁决：micro-only 默认程序条件裁决（S08），冻结八场景任务集合与 10M 行为克隆臂完全一致；10M 模型只保留为 `taskStage=goal` 对照。严格多事实金标模型未训练。
2. NPC 行动全部来自模板闭集；targets 弃权空目标；position 已有程序移动解析（S10），但「接近/方向」只能按离散地点粗判；appearance/personality/sanity 仍保守无变化。space 臂不移动物品；点级「接力」冲突（同点 A→B 再 B→C）仍待内核层去重修复（S26）。
3. 台账随 head 保存；历史只读不回滚；若将来从历史分叉需要重建台账。
4. 移动端未测；叙事仍 1.7B（S06 范围）。
5. 结构化事件适配器未接入任务/叙事，只读测试通过。
6. 子任务：信息模板因复述读取动作已移除（S04 §8）；现有程序模板只在环境部分完成/部分移动时触发；有游戏价值的子任务生成待 S14 能力研究。
7. 研究方向已转：micro-only 工程验证完成，后续以 NPC 行动生成、开放语义解析、世界状态与长期角色发展为主（S14）。
8. 主角自主决策（S31）默认关闭；决定/犹豫原因尚未接入叙事，叙事侧「禁止生成主角心理」的约束需要与叙事 Agent 约定授权字段后再改。
9. 学习行动价值 v0 不可用（准确率 0.709 vs 多数类 0.605，失败召回 0.12）；需要更可靠的标签与特征（S30）。

## 关键文档

`design/research/S01`–`S12`；历史审计 `E54`–`E57`。金标 `artifacts/goal/semantic-micro/bench-v1.jsonl`（平台 P05：支持轴 69/78，完成轴需多事实/跨回合）。
