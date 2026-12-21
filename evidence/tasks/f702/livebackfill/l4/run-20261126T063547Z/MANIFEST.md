# F702 livebackfill L4 — live 回填叶 装置 Manifest（B9 `_sessions` 有界淘汰 + C4b SSE 入口护栏 live 腿）

> run = `test_reports/f702/livebackfill/l4/run-20261126T063547Z/`
> **零产品代码改动**（`modules/**` 未改；仅新增本 run 下测试/观测/证据资产；见 §五 mtime）。
> 判定 owner = 本 live 回填叶（与实现者不同叶）→ 结论 **待独立复核**；叶不宣称 B9/C4b 点闭合。
> **未发现新的真实缺陷**（B9/C4b live 行为与设计一致；A5 冷启动自死锁修复在本 run live 中被独立佐证：refresh_round 201/201 全配对、24/24 terminal 投递）。

## 一、隔离栈（专用核；**无桥**——见 §二 披露）

| 项 | 值 |
|---|---|
| offset 登记 | **49**（`test_reports/instances/OFFSET_REGISTRY.md`；领用/释放各一行） |
| 专用 prokaryon 核 | port **23458**（`kernel_instrumented.py` 启动真实 `session/server.py`；独立 truth DB） |
| 分片 | **单分片 fixed**（`EUREKA_AEP_MODE=fixed` / `MIN=MAX=1`）——B9 `_sessions` 在分片执行面，单分片确定性放大淘汰（24 会话同片 > 上限 8） |
| 桥 | **无**（披露见 §二） |
| 独立 truth DB | `live/kernel-data/truth_eureka.db`（24 session.created / 24 terminal / 24 message.user / 144 events） |
| 模型 | `deepseek-flash`（`EUREKA_KERNEL_DEFAULT_MODEL=deepseek:deepseek-flash`；api_key 只读注入，未打印/未落盘） |
| 关键 env | `EUREKA_MAX_SESSIONS=8`、`EUREKA_SSE_ENTRY_MAX=2`、`EUREKA_AEP_*=fixed/1/1`、`EUREKA_HSG_DISABLE=1` |
| 无 Electron/vite/cdp/api/dev | 是（主进程 harness：纯核 + 事件/HTTP 观测） |
| 共享面 | 共享核 23336 / 桥 8770 / HSG 8779 / 4096、人类 Cherry 23333 **全程未启、未触、未重启** |

## 二、与任务书的偏差（**如实披露，非降级**）

1. **省略专用桥（直连核驱动）**：C4b 入口预算必须精确 = 2；桥自身经 `u0_kernel_adapter.connect_event_stream()/connect_native_event_stream()` 订阅核 `/api/event`，会占用核 SSE 入口槽位，污染「预算=2 → 第 3 条 503」判据。B9 属核分片 `ExecutionService`、C4b 属核 `router/http_api`，两点语义均在核内，不经桥；故直连核 create/prompt/state/message 驱动真实会话（真 provider）为有效 live 腿。
2. **装置在主进程 harness（非 Electron）**：无 Electron/vite/cdp/api/dev；纯核 HTTP/SSE 观测。此为一点级 live 腿装置，非全栈 UI 活测。
3. **单分片**：`config.max_sessions` 语义为**每分片**上限；单分片使 24 会话同片确定性触发淘汰。多分片生产下总 resident = 分片数 × 8，属预期配置语义。

## 三、观测装置（零产品改动）

- `kernel_instrumented.py`：import 真实 `server.py` 运行；在本进程运行时**只读补丁**：
  - `RouterService._refresh_global_round` → `refresh_round_start/end`（全配对 201/201，证 A5 修复在 live 成立）；
  - `HttpKeepAlivePool._take` → `new_upstream_conn`（router→shard 新建 TCP；A1 复用率；本 run idle 窗 2s = **0**）；
  - `ExecutionApp.try_sse_active_enter` → `sse_enter`（占槽/预算/active；本 run 7 次，含 4 初始 + 探测 + 释放重连）。
- 补丁只「记录 + 调用原实现」，不改行为/返回值；产品文件 mtime+内容不变。
- **B9 `_sessions` 观测**：分片 worker 的 `/healthz`（`ExecutionService.healthz`）暴露 `sessions_resident/max/evicted_total/evict_rejected_total/rebuilt_total`；本 harness 从 router `/healthz.pool.shards[].port` 发现单分片端口后直读（见 `live/b9.json` `healthz_series`）。

## 四、时间墙 / 资源门 / 清场（代码级）

- 代码级时间墙 `WALL_S=285s`（`threading.Timer` → cleanup + `os._exit(97)`）；单案 `CASE_S=120s`。实际整轮 wall ≈ **13.7s**。
- 资源门：`avail` 起 12976MB / 终 12994MB（≥6144MB）；本进程 RSS 未超 1GB。
- 清场：`taskkill /PID 15740 /T /F`（本 run 自起核 tree，含其 spawn 的单分片 worker）；端口 **23458 FREE**，桥端口 8794 从未占用。**不按名清场**；共享核 23336/桥 8770/HSG 8779/4096 及他路 shard_worker（父 PID 非本 run）未触。

## 五、未触碰证据（产品）

本 run **未写任何产品文件**：`execution.py` mtime `2026-11-26 12:34:04`、`http_api.py` `12:42:22`、`config.py` `03:02:28`、`router.py` `14:11:05`，均早于本 run（15:01:54 本地）。仅新增 `test_reports/f702/livebackfill/l4/**`。

## 六、证据文件

| 文件 | 内容 |
|---|---|
| `live/b9.json` | B9 resident 曲线（22 samples）、busy 采样、delivery、A1 idle 速率 |
| `live/b9_rebuild.json` | 淘汰前驻留快照 → 淘汰后重建对比（state/messages）、计数 |
| `live/c4b_entry.json` | 4 条并发 SSE 的原始 status + `Retry-After` 头；饱和探测；槽位释放重连 |
| `live/kernel_obs.jsonl` | 核内观测（refresh 201/201、new_upstream_conn 9、sse_enter 7） |
| `live/kernel.log` / `live/kernel-data/**` | 核日志 + 本 run 独立 truth DB |
| `live/cleanup.json` | 清场证据（PID + 端口 FREE + avail） |
| `live/verdict.json` / `summary.json` / `manifest.json` | 判定与装置 manifest |
| `verdict.md` | 四值判定（待独立复核） |

## 七、provider / 凭据

`start_dev.read_provider_config()` 读到 `Cherry-deepseek.options.apiKey`（存在）→ `build_prokaryon_kernel_env()` 注入分片 env；key 未打印、未落盘、未写入任何证据文件。模型固定 `deepseek-flash`。
