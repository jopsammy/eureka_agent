# 共享桥 8770 CPU 自旋停止记录（W1-β R9 · 2026-10-28 20:22–20:25）

- 触发：L2-LIVE 在 V1 后观察到共享桥 **32028** 在 **0 客户端**情况下 CPU 自旋（~90–99%），healthz 200、CLOSE_WAIT≤2；`bridge.log` ≈ **699MB** 持续输出 checkpoint/U1 对账行。dev-14 已停。
- 目标：**停止桥与 guard** 以阻止资源/日志继续增长并保留现场；**不重启**。
- 结论：桥 32028 / guard 35144 均已单 PID 终止；8770 **CLOSED**；`bridge.log` **10s 零增长**；核 4096（8256）/生产版 23333（4776）/baseline 未动；guard **未 respawn**。环境已冻结供独立诊断。

---

## 一、停前现场（20:22–20:24）

### 1.1 进程（`Get-Process -Id 32028,35144` + psutil）

| PID | 进程 | CPU | 线程 | WorkingSet | StartTime | 备注 |
|---|---|---|---|---|---|---|
| **32028** | python.exe | **623.53s 累计 / 96.8–98.8% 瞬时** | **7** | **83,427,328 B（79.6MB）** | 2026-10-28 20:01:26 | `u0_http_bridge`；8770 owner |
| **35144** | python.exe | 25.63s 累计 / 0.0% | 4 | 13,680,640 B（13.0MB） | 2026-10-28 00:59:34 | `u0_bridge_standalone`；父进程 14492（已退出，PID 复用） |
| 10276 | conhost.exe | 0.0% | 2 | 8,044,544 B | 20:01:26 | 32028 的 console host（随桥退出） |

### 1.2 端口 / 健康 / counters

| 项 | 值 |
|---|---|
| 8770 LISTENING owner | **32028** python.exe |
| `/healthz` | **200**（正常响应；body 含 `pid=32028`、`uptimeMs≈1,277,190`、`kernelChannel=up`） |
| `bridgeCounters` | `accepted=544, rejected=0, queueDepth=0, queueDepthMax=1, workerBusy=1, workerCapacity=24, listenBacklog=128, sseWriteBatches=81, sseWriteFrames=706, sseWriteBytes=169532, sseWriteMaxBatchMs=62.04, sseWriteFailures=0, sseDrops=0, sseClientChecks=14, sseClientCheckSkipped=644, sseClientMaxMs=14.386, sseClientBusy=0, sseClientCapacity=8, sseHandoffs=1, sseRejected=0, readCoalesceLeaders=216, readCoalesceCacheHits=88, connectionsBusy=1, connectionsCapacity=128, keepaliveRequests=1809, keepaliveIdleClosed=3` |
| 4096 核 | **8256** opencode.exe，`/api/health=200` |
| 23333 生产版 | **4776** `Cherry Studio.exe`（未触碰） |
| 5173 / 9333 / 5187 / 9347 / 23347 | **全部 FREE**（dev-14 已停） |
| 系统 CPU / avail | 54.5% / 8,231MB |

### 1.3 `bridge.log` 与 guard 事件

| 项 | 值 |
|---|---|
| 路径 | `modules/模块0_核适配层/data/logs/bridge.log` |
| 大小 | **699,475,144 B**（≈667 MiB / 699.5 MB） |
| mtime | 2026-10-28 **20:23:56**（前一次采样 20:23:22 为 699,474,274 B，仍在增长） |
| tail 200 行 | **`test_reports/f27/r9/t3t5/bridge_spin_tail.txt`**（原样另存，未删/未截断） |
| tail 特征 | `checkpoint 'S3b:step4r6:步1' 在 U1 日志中无记录…`、`checkpoint 信号事件已落账 U1 日志…`、`锚点三方对账…`（约每 11s 一批） |
| guard events | `bridge_guardian_events.log` 最后事件 **20:01:27 `respawn_ok pid=32028` / `sidecar_ok`**；其后无新事件（guard 不记录 CPU 自旋） |

---

## 二、停止执行（严格单次、单 PID）

| # | 时刻 | 动作 | 结果 |
|---|---|---|---|
| 1 | 20:24:01 | `kill(32028)`（单 PID，不 `/T`、不按名） | 终止；2s 后确认 **dead** |
| 2 | 20:24:01 (+0.4s) | `kill(35144)`（单 PID，不 `/T`、不按名） | 终止；2s 后确认 **dead** |
| 3 | 20:24:05 | 有界一次 respawn 扫描 | **未发现新 bridge/guard**；`bridge_standalone_guard.json` 保留为历史 pidfile |
| 4 | 20:24:12 / 20:25:00 | 5s / 10s 后复核 | 8770 CLOSED；`bridge.log` **零增长**；conhost 10276 随桥退出 |

> **器械误杀披露（诚实登记）**：第 3 步的 respawn 扫描最初按 cmdline 子串匹配，误把**运行本停止脚本的 PowerShell 包装进程 15760**（其 cmdline 含脚本文本里的 `u0_http_bridge`/`u0_bridge_standalone` 字样）当成 bridge 进程杀掉。它是**我们自己的辅助 shell**，非 bridge/guard/产品/共享/基线进程；Python 停止脚本完整执行并写出证据。后续复核扫描已收紧为 `name=python.exe` 且 cmdline 含 `-m 模块0_核适配层.u0_http_bridge|u0_bridge_standalone`，复核结果为空。此为本 WP 器械缺陷，不影响停桥/停 guard/日志保留。

---

## 三、停后复核（20:25:00）

| 项 | 停前 | 停后 |
|---|---|---|
| 32028 | alive，~98% CPU / 7 线程 | **dead** |
| 35144 | alive，0% CPU / 4 线程 | **dead** |
| 8770 | LISTEN owner 32028 | **CLOSED / no owner** |
| bridge/guard 进程 | 32028 + 35144 | **无**（收紧匹配扫描为空） |
| guard respawn | — | **否**（无新 guard/bridge） |
| `bridge.log` | 699,475,144 B / mtime 20:23:56 | **699,475,144 B / mtime 20:23:56**；10s **growth=0** |
| 系统 CPU | 54.5% | **36.2%**（回落；剩余为其他宿主/MCP 进程） |
| conhost 10276 | alive | dead（随桥） |
| 4096 | 8256 | **8256**（健康，未动） |
| 23333 | 4776 | **4776**（生产版，未动） |
| 5173/9333/5187/9347/23347 | FREE | **FREE** |
| avail | 8,231MB | 8,512MB |

---

## 四、根因线索（只记录，不修复）

1. **0 客户端仍自旋**：8770 无外部客户端，`bridgeCounters.accepted` 仅 544，`workerBusy=1`、`queueDepth=0`；CPU 却 ~90–99% 持续 >20min → 指向**后台线程/循环**（checkpoint/U1 对账或日志轮询）而非请求负载。
2. **日志内容**：tail 只出现 `checkpoint`/`U1 对账`/锚点三方对账行，约每 11s 一批；`bridge.log` 已累积 699MB。与“0 客户端 + 低 counters”一致，疑似**对账循环未去重/未节流**或日志 handler 每轮重扫历史。
3. **guard 行为**：20:01:27 `respawn_ok` 后无事件；guard 不监控 CPU 自旋，也不触发新一轮 respawn。停 guard 后**未再 respawn**（已确认）。
4. **前置事故关联**：19:35–20:01 的 CLOSE_WAIT 风暴由 27100 承载（已恢复为 32028）；本次 32028 自旋发生在 **L2-LIVE V1 后、dev-14 停后**，与「0 客户端」不符，故更可能是**桥内部循环**而非客户端连接泄漏（连接数 CLOSE_WAIT≤2）。
5. **未证实**：是否与 V1 live 写入的 checkpoint/U1 账本有关；是否与 699MB 日志滚动/handler 有关。交由独立诊断。

---

## 五、状态与安全交接

| 项 | 状态 |
|---|---|
| 8770 桥 | **CLOSED**（已停，未重启） |
| guard 35144 | **dead**（未 respawn） |
| 4096 核 | **8256 健康**（未动） |
| 23333 生产版 | **4776**（未动） |
| baseline / dev-14 | 5173/9333 FREE；5187/9347/23347 FREE；dev-14 已停 |
| `bridge.log` | **原样保留**（699,475,144 B，tail 200 行已另存） |
| 是否可交诊断 | **可以**：桥/guard 已停、日志与现场冻结；核保留；无重启、无删除/截断、无基线/生产版触碰。 |

**限制**：桥已停 → 治理/历史/桥依赖链路离线；L2-LIVE **不可继续**，直到独立诊断与后续恢复。不要自行重启；主线程将派诊断。

---

## 六、证据

- `bridge8770_spin_pre_r9.json`（停前进程/owner/healthz/counters/相关进程/avail）
- `bridge8770_spin_stop_r9.json`（kill 步骤/extra-kill 披露/停后/5s 日志零增长）
- `bridge8770_spin_post_r9.json`（10s 复核：进程/端口/日志增长/CPU/avail）
- `bridge_spin_tail.txt`（`bridge.log` 最后 200 行原样）
- `modules/模块0_核适配层/data/logs/bridge.log`（699,475,144 B，未删/未截断）
- `test_reports/bridge_guardian_events.log`（最后事件 20:01:27 respawn_ok 32028）
- `test_reports/f27/r9/t3t5/bridge_guardian_events_spin_tail.txt`（该日志最后 50 行原样）
- `E_ENV2.md §十三`
