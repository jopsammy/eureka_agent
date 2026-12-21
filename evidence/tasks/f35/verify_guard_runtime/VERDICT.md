# F34-E guard 运行时独立观察（V1 · 只读）

- 观察时间：2026-11-09 12:37:54 ~ 12:40:50 (+08:00)
- 观察者：独立验证叶 V1（只读；未 kill/重启 guard/桥/核；未结束任何会话）
- 结论：**guard 稳定运行，未对任何会话采取终止/起搏动作；配置保守。** 存在两处需上报的观察项（见「异常」）。
- **不宣称 F35 全局闭合。**

## 逐项结论

| 项 | 结论 | 原始读数 |
|---|---|---|
| A 进程存活 | **PASS** | PID 2380，python，StartTime `2026-11-09T12:37:54`，RSS 47.8MB；cmdline 含 `f34_eureka_guard` |
| B pidfile/heartbeat | **PASS** | pidfile pid=2380 / kind=`f34e_eureka_guard_pidfile` / guard=f34e；state=running；seq `7→13→17→27→29→31→33→35` 单调递增；asOfMs 推进（10.2s 内 +10243ms） |
| C 无越权动作 | **PASS（带保留）** | 无 arbitration/terminated/parent_notification/root_repacing_attempt；decision=`none` / `no eligible candidate`。见保留：并非字面「只有 started」 |
| D 会话未减少 | **PASS** | `GET /session` = **100**（= 期望 100） |
| E 资源 | **PASS** | guard RSS 47.8MB；avail 12280/13939/13712MB（≥6144 门）；核 4096 `/api/health` = 200 `{"healthy":true}` |
| F 配置保守性 | **PASS** | windowMs=900000；root_strict_windows=3；scope_directory=`D:\eureka_agent`；repacing_enabled=true；max_root_attempts=42 |
| G 桥可达 | **PASS** | sidecar pid=8400（bridgePort 8770，kernelBaseUrl 4096）；PID 8400 alive（RSS 62.9MB）；`/healthz` = 200 |

## 异常（如实上报）

1. **ANOM-1（SSE 流 flapping → fail-closed undecidable）**：自启动以来 `events.jsonl` 除 `started` 外，还出现 **3 条 `undecidable`** 事件（`12:38:09`、`12:39:11`、`12:39:26`），内容均为 `action=none`，`reason="blind: stream not connected (lastError=timed out)"`。heartbeat 的 `stream.lastError` 长期为 `timed out`（`sse_read_timeout_s=15`），`connectedAtMs` 约每 15s 重置重连。**未见任何动作**（fail-closed，安全侧），但流稳定性是真实观察项。
   - 因此 C 项的「只有 started」字面条件**不成立**；但「无越权动作/无终止/无起搏」**成立**。二者须分开判定，不得混同。
2. **ANOM-2（主日志缺失）**：`test_reports/f34/f34e/eureka_guard.log` **不存在**，尽管 `started.config.log_path` 指向该路径。当前 guard 仅产出 `heartbeat.json` / `events.jsonl`，无主日志文件（历史 per-run 子目录内有旧 log）。
3. **ANOM-3（良性）**：验证期间 `heartbeat.json` / `events.jsonl` 并发重写，观察到若干次 torn read（解析瞬时报错，重读即正常）。属读取侧现象，非产品缺陷。

## 明确答复

- guard 是否稳定运行：**是**（state=running、seq 单调、pidfile 一致、RSS 低）。
- 是否对任何会话采取终止/起搏动作：**否**（decision 恒为 none；无 terminated / root_repacing_attempt / parent_notification / arbitration 事件）。
- 配置是否保守：**是**（900000ms 窗口、strict 模式 3 窗确认、scope 限定工程根、repacing 启用、max_root_attempts=42）。

## 证据文件（本目录）

- `result.json`（机读结论）
- `pidfile.snapshot.json`、`heartbeat_snapshot_1.json`（seq 33）、`heartbeat_snapshot_2.json`（seq 35）
- `events.snapshot.jsonl`（started + 3×undecidable）
- `guard_start_summary.json`、`bridge_instance.snapshot.json`、`health_resources_snapshot.txt`
