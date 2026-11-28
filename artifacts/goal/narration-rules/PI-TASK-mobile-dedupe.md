# 任务：验证跨 point 结果去重后的移动仿真三回合

工作目录 `D:\others\Jity`。前端已构建（当前代码含结果去重）。**不要重新构建**，不要改代码，
不要 git commit。

## 0. 服务器

```powershell
curl -s -o NUL -w "%{http_code}" http://127.0.0.1:3177/world-local
```
不是 200 就在 `D:\others\Jity\frontend` 后台启动 `node node_modules/next/dist/bin/next start -p 3177`，
日志写 `D:\others\Jity\artifacts\goal\lab\server-3177-pi-dedupe.log`，等到 200。

租约：`cd D:\others\Jity; python -X utf8 resource_lease.py status`；`held` 且 `stale` 用 token 释放。

## 1. 八场景

```
cd D:\others\Jity\frontend
node scripts/product-acceptance/accept-world-local.mjs --base http://127.0.0.1:3177 --turns D:/others/Jity/artifacts/goal/narration-rules/turns-3.json --query "narrationCandidate=rules" --out D:/others/Jity/artifacts/goal/narration-rules/n27-mobile3-dedupe.json --intent smoke --fresh --allow-program --mobile --regenerate-last
```
每回合可能 200–300 秒，超时至少 3600000 ms。

## 2. 汇报

打印 status、回合数、failures、每回合 problems/waitMs，以及每回合 text 里“完全相同的句子”出现次数。
不要修改 evidence。
