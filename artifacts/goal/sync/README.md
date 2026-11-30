# 两设备分叉同步证据

- `two-device-20261121.json`：**通过**（2026-11-21，keep-local-fork，0 failures，含两端快照与选择记录）。
  另有 `two-device-20261121-graft-defect.json` 记录一次修复前的缺陷运行。
- `two-device-current-20261127.json`：2026-11-27 的当前构建检查记录。
- `two-device-20261201.json`：**中止，不是验收结果**（2026-12-01）。语义臂跑到 A1 上传根快照、
  B1 拉取成功并离线存本地（"当前离线"）；A2 启动后系统内存告急，harness 终止了页面、后端
  与脚本进程，B2 分叉面板未到。无 failures 记录，但流程不完整。
- 复跑条件：空闲内存 ~6.5 GB 以上（页面回合需 6–7 GB）。命令：

```bash
# 页面与新进度库
cd frontend && npx next start -p 3181
cd backend && LOCAL_PROGRESS_DB=data/local_progress-twodevice-<date>.sqlite3 \
  LOCAL_PROGRESS_CORS_ORIGINS=http://127.0.0.1:3181,http://localhost:3181 \
  python -X utf8 -m uvicorn app.main:app --port 8000
cd .. && node frontend/scripts/product-acceptance/two-device-fork.mjs \
  --base http://127.0.0.1:3181 --out artifacts/goal/sync/two-device-<date>.json
```
