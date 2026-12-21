# 协同通告 · 8770 共享桥受控重启（f42 · 7L-1）

- **时间（通告发起）**：2026-11-27 23:08 +08:00
- **发起**：f42 支线 7L-1 叶（桥换装 + 烟测）
- **协调面**：f42 主线程（人类已批准「先通告 → 按自有机制精确停 → 起新 → 验三端点 + TUI 烟测」流程）
- **目的**：加载 **7G-2 账本鲁棒性补丁**（当前 8770 是 18:00 启动的版本，不含该补丁）

## 一、现状指纹（重启前实测，2026-11-27 23:06）

| 项 | 值 |
|---|---|
| 桥地址 | `http://127.0.0.1:8770` |
| bridge pid | **36344**（startedAt 2026-11-27 18:00:10，旧代码） |
| guard pid | **15120**（`stop_flow` 权威来源：`test_reports/bridge_standalone_guard.json`） |
| sidecar | `modules/模块0_核适配层/data/logs/bridge_instance.json`（pid 36344 / port 8770 / ready=true） |
| 核 | `http://127.0.0.1:23336`（`kernelChannel=up`，**不动**） |
| `/healthz` | 200；**无 `data.governance` 键**（= 旧代码特征；新代码在账本初始化后必有该键） |
| `/api/session` | 200，`data.sessions` 6 条（与核 `/session` 6 条一致） |
| `/api/session/active` | 200 |

## 二、影响面

- **共享桥 `127.0.0.1:8770`**：所有 attach 实例在第 3 步窗口内短暂断连（SSE 流中断、HTTP 连接重置），客户端自动重连：TUI 面、IDE 面板、模块13 `serve.py`、其他治理探针等。
- **共享核 `23336` 不动**；只重启桥与其 guard（15120 → 36344）。
- 起新后 bridge pid 会变成新值；sidecar / guard 记录同步更新。

## 三、预计不可用窗口

- **3 – 8 s**（按 PID 精确停旧桥 → 起新桥 → `/healthz` 200 + 端点就绪）。
- 锁定纪律：整轮硬上限 **300s**（脚本为 120s 代码级时间墙，单案 inner Deadline 100s），超时即停手报 `BLOCKED`/`FAIL`，不重试同法。

## 四、回退方案

- 过程只读/只写：不改任何产品代码、不改账本、不改 `public/`、不打印密钥。
- 若新代码起不来或断言失败：**立即**记录 `FAIL` + 原因，用同一自有机制再发一次 `launch_detached` 重起（**同法重试一次为限**，仍失败则报 `BLOCKED` 并请协调面裁决）；旧代码无 git 提交，**不具备"回退旧代码"路径**——回退等价于"恢复服务可用"，并以 `healthz.governance` 可见的降级态（`degraded=true` + reason）作为诚实反馈，不伪装绿。
- 全程「本实例自身 PID / guard pidfile 精确停」，**禁止按进程名批量杀**；不触碰共享核、他路 dev 栈、人类 Cherry。

## 五、联系人

- f42 7L-1 叶 ⇄ f42 主线程（本 session 协调方）。异常请在协同锚点留言。

## 六、结果更新（收口后追加，2026-11-27 23:12）

- **受控重启 PASS**：23:10:03 停（guard 15120 / bridge 36344 均已退）→ 23:10:05 端口释放 → 23:10:17 新 bridge **31656**（guard **40164**）→ 23:10:19 `/healthz` 200。
- **实测窗口 ≈16s**（较本通告 3–8s 估计偏长；原因 = 冷启动重模块 + 2.64MB 账本加载 + prewarm 闸门，已登记）。
- `/healthz.governance = {status:"ok", degraded:false, repairs:0}`（**新代码已生效**；`repairs=0` 因真账本已手工修复，折叠=1 的证据在"修复前副本"探针）。
- 三端点 200（`/api/session` 6 条 == 核 6 条）；TUI `/sessions`（1–6 行，`桥+本地索引`）与 `/models`（`deepseek-flash 试用期静态`）PASS。
- 详情与偏差登记 → `test_reports/f42/wiring/RESULT_7L1.md`。
