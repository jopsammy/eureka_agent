# 波普尔之剑 Q3 · 已知缺陷盘点（叶 C · 只读审计）

- 审计时间：2026-12-17（现场对齐：dev-default live 栈，核 23336 / 桥 8770 / Cherry main）
- 审计边界：只读文档/代码/运行日志；未修改产品文件、未重启/终止进程、未 POST。
- 覆盖来源：
  - `.trae/documents/`（重点 2026-12-10 ~ 2026-12-17 变更档；回溯 `20261120_*`、`20261212_*`、`20261215_*`、`20261216_*`、`20261008_*`、`20261001_*`）
  - `.trae/specs/`（关键词命中部分，含 `f34-subagent-hang-guard/ledger/*`、`f20-abort-and-subagent-tooling/evidence/*`）
  - `current-note.md`、`ANCHORSHISTORY.md`、`README.md`
  - `test_reports/incident_20261215_bridge/`、`test_reports/bridge_truth_audit_20261216/`、`test_reports/f34/f34e/REPORT.md`
  - 当前源码与运行态只读证据：`modules/模块i_EurekaProkaryon/session/http_api.py`、`router.py`、`execution.py`、`event_port.py`；`modules/模块0_核适配层/{u0_kernel_adapter.py,u0_http_bridge.py,f34_hang_guard.py,f34_eureka_guard.py}`；`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`；`modules/模块0_核适配层/data/logs/bridge.log`、`test_reports/f34/f34e/{heartbeat.json,guard_state.json,events.jsonl}`、`C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs\app.2026-12-17.log`（只读摘录见下文）

---

## 一、已知缺陷/记录总表

> 状态以**当前源码 + 本次现场**复核为准；括号内保留档案原始状态/残余说明。

| 缺陷 / 记录名 | 位置（文档或 file:line） | 状态（已修/未修/部分/仅登记） | 与本次现场关系 | 证据摘录 |
|---|---|---|---|---|
| 核 `/api/health` 实测 ≈2.03s × 桥探针默认 1.5s 必超时 → fail-closed 502 | `.trae/documents/20261120_模块0_核健康检查延迟与桥探针失配.md:30-54,101-106`；`u0_kernel_adapter.py:228-230` | **部分**：探针默认已改 5.0s（缓解已落）；健康端点仍同步调 `port.counters()`，根因未修 | 桥 `kernelChannel=down`、所有核调用 502、终止链 502；当前 live `/api/health` 仍有 10–20s 成功日志空窗 | 档案：`实测 2083/2037/2045/2045/2048/2027 ms（≈2.03s）`；`POST :8770/api/session` → `502 KernelConnectionError … backend_state=down，fail-closed`。代码：`# 2026-11-20：核 /api/health 实测 ≈2.03s，1.5s 必超时 → 5.0s`（`u0_kernel_adapter.py:229-230`） |
| 健康端点同步依赖写网关 `8823` / `counters()` 吞异常返回 `{}`（假绿+每次健康请求白等 ≈2.03s）；无 prokaryon 看护 / lease 无 TTL | `.trae/documents/20261120_模块0_dev链路全局恢复与启动面缺陷.md:47-53,83-95`；`router.py:4758-4761`；`execution.py:8163-8165`；`event_port.py:573-578,601-629` | **部分**：后续波次补了 `kernel_guardian`/桥守护，但 `router.healthz()` 仍调 `self.port.counters()`，`GatewayEventPort.counters()` 仍 `except Exception: return {}`；文档 P0-A~G 明确“未执行，需单独立项” | 周期性核 HTTP 慢/探针失败→桥 fail-closed→502；f34e 采样 abnormal | 档案：`每次健康请求白付一次 connect 失败延迟`、`counters 全 0 假绿`、`start_dev.py 无 prokaryon 看护`、`lease 无 TTL`。代码：`gateway = self.port.counters()`（`router.py:4759`）；`except Exception: return {}`（`event_port.py:576-577`） |
| 核 HTTP 无界并发 + 无写超时 + 单次巨写事故（2026-12-12） | `.trae/documents/20261212_模块i_核HTTP有界与写超时.md:15-24,45-58`；`http_api.py:883-900,1403-1442,2744-2796`；`test_http_bounded_write.py:117-175` | **已修（原事故）**；但 `_write_body_bounded` 引入新回归（见“本次新发现 N-1”） | 当前现场所有 >64KiB 响应在特定客户端下被截断的直接来源 | 档案：`_send_json 的 wfile.write 无写超时 + ThreadingHTTPServer 每连接无界 spawn 线程 ⇒ 线程满 → /session/status 8s 超时 → TURN_WATCHDOG fail-close`。代码：`_WIRE_CHUNK_BYTES = 64 * 1024`（`:900`）；`if self.close_connection: raise ConnectionResetError("connection closed mid-response")`（`:1415-1416`） |
| `/session/status` 1422 会话 ~74KB 响应触发 `IncompleteRead` + F34 inventory 500 超预算 | `.trae/documents/20261212_模块17_会话累积超载_状态分页与归档.md:27-45,70-96,108-114`；`f34_hang_guard.py:393,956-963,2296-2319` | **已修（设计：busy_only/分页/归档/4096）**；档案已列“核进程仍运行旧 http_api”残余 | 遗留 `inventory_over_budget` 语义来自此；当前 live 具体为 `inventory_unavailable`/`invalid prokaryon page`（见 N-2） | 档案：`GET /session/status 单响应 74590 bytes / 1422 会话；IncompleteRead`；修复后 `rm_session 1587→206，scoped 1422→180，ingested 500→180/4096，/session/status 74590→9683B`。代码：`status()` 改 `busy_only=1` 注释“避免 1422 会话 ~74KB 响应触发 IncompleteRead”（`f34_hang_guard.py:957-960`） |
| F34/F34e 遇 `IncompleteRead` / 大 `/message` 不崩溃 + 有界降级（2026-12-15 根治批） | `.trae/documents/20261215_模块i_核读面与死亡语义根治批.md:36,83,121-128`；`.trae/documents/20261215_模块i_红队剧本与破坏性实验批.md:36,113`；`f34_hang_guard.py:917-936,1011-1025` | **已修（不崩/有界降级）**；根因未完全闭合（见 N-1/N-2） | `f34e` 曾遇 `IncompleteRead(0 bytes read, 425150 more expected)`；当前 `undecidable` 大量增加 | 档案：`GET /session/<parent>/message 遇 http.client.IncompleteRead(0 bytes read, 425150 more expected) 崩溃`；`/message 0 重试 + 响应体 8MB 上限 + 降级不可判定`。代码：`except http.client.IncompleteRead` 有界重试后 `KernelUnavailable`（`:917-936`） |
| 内核 `/healthz` 池快照 ↔ Autoscaler ABBA 死锁（2026-12-15 18:13 事故） | `.trae/documents/20261215_模块i_内核healthz池快照ABBA死锁修复.md:17-50,139-156`；`aep/pool.py:1291,1427,1451,1472`；`aep/autoscaler.py:728,743,752` | **已修（锁序统一 + 健康面非阻塞快照）**；档案列黑盒残余（遥测滞后） | 核 `/healthz` 曾整体无响应/连接拒绝；属于本次“偶发不可健康”的已知历史机制之一 | 档案：`Thread-1573 RouterService.healthz → Pool.snapshot_nonblocking→Pool._lock→Autoscaler.status→autoscaler._lock` 与 `aep-autoscaler → autoscaler._lock → Pool.alive_shards→Pool._lock` 互锁；`64 槽耗尽→accept 阻塞→backlog 满→连接被拒` |
| 桥 `/healthz` 通道真值（`kernelChannel` 冻结 up / `checkedAtMs` 陈旧 / 超时写 down 与 backend up 矛盾 → V5 改 unknown） | `.trae/documents/20261215_模块0_桥healthz通道真值修复.md:19-60`；`.trae/documents/20261215_模块0_桥通道真值补全与healthz稳健.md:152-170`；`u0_kernel_adapter.py:925-965` | **已修（代码/单测；文档称未做新栈活测）**；残余：`_consume_event_stream` 帧读超时/SSE PoolTimeout/非2xx 不写 channel | 桥健康面自相矛盾、探针判不健康的观测根因之一；当前现场仍见 `kernelChannel/healthz` 周期空窗 | 档案：`mark_kernel_channel_up` 仅在非 up 刷新；`_ensure_strict_ready cached False/fresh probe 失败不置 down`；V5 语义表：超时出口 → `unknown`、不改 backend health（`:158-170`）。代码：`mark_strict_kernel_channel_unknown` 注释“单次请求超时 ≠ 核已死”（`:941-953`） |
| chatbox/lazy 形态无独立桥守护、`BridgeProcessManager` exit-only（2026-12-15 桥事故）及其后的“统一不杀”改写 | `test_reports/incident_20261215_bridge/guardian_REPORT.md:32,41,96-123`；`.trae/documents/20261215_模块0_桥守护覆盖活而失联.md:21-38,47-59`；`.trae/documents/20261215_模块0_守护统一与f34退役.md:33-39,61-69` | **已修（chatbox 覆盖 + G2 统一；health-miss 不杀为最终设计）**；未做真实活测 | 现场“桥没了”实为观测/读面卡顿而非桥进程死；桥 PID 存活无退出事件 | 档案：`BridgeProcessManager` 仅 `exit/error` 驱动、无健康探测；`bridge.log` 13:20–14:12 连续有请求、无退出；G2 后“health-miss 只观察/升级，仅 owned 进程退出/sidecar 已死才重启” |
| 内核读面 1712ms 全量扫描 + `catch_up` 锁串行 → 13s `/session/status` 空窗 / 8s 超时 / SSE 503（2026-12-15 桥事故） | `test_reports/incident_20261215_bridge/bridge_failure_REPORT.md:15,20-27,205-230`；`.trae/documents/20261215_模块i_核读面与死亡语义根治批.md:32-57`；`router.py:2672-2709` 等（档案定位） | **部分**：K 批/后续已修投影游标、列表分页、读面热路径；但当前 12-17 live 仍出现 `/session/status` 503/504 与 `/api/health` 空窗 | 与本次“内核 HTTP 偶发卡顿/超时、桥 10–20s 探针空窗”现象同族（具体当前触发链可能不同） | 档案：`iter_unprojected` 实测 `1712.1ms`、`EXPLAIN SCAN e USING INDEX event_aggregate_seq_uidx`；`13:22:55→13:23:08 内核 status 完成日志 13s 空窗`；`KernelTimeoutError 核 /session/status 读取有界超时（8.0s）` |
| watchdog“慢/不可观测≠死”：删除 busy-max/unreachable/tree-max 的 fail-close abort | `.trae/documents/20261212_模块0_看护守护slow非dead.md:22-45,50-53`；`EurekaAgentService.ts:2646-2667,2797-2827,2850-2868` | **已修（代码；活测仍列为残余）**；保留 `failed/reclaimed/stalled` 独立证据分支的失败关闭 | 现场 `busyWindows=0`、`tree-active`、`no events in idle window` 且不 kill；已不再是 abort 源 | 档案：旧逻辑 `busy-zero 20 窗→failCloseWithAbort→interruptKernelSession`；改后 `unknown→升级 + 继续等，不杀`。代码：`waitThroughUnknown` 注释 `兜底上限到点只升级 L3，不杀`（`:2646-2663`） |
| watchdog 等待人类回答语义（`suspend_kind=question`/pending question 不计 busy/unknown、不误报） | `.trae/documents/20261215_模块0_watchdog等待人类语义修复.md:17-34,42-54,108-127`；`EurekaAgentService.ts:2830-2848` | **已修（代码；档案明确未重启活测）** | 若 root 挂 question，不应再出现 `kernel slow/unobservable`；当前 live 是 active subtree 等待，不是该分支 | 档案：改前 `14:03–14:10` 每 90s `no events`、`busyWindows 20→22`、3 次 `root_pacing`；改后 `awaiting human answer (pending question), not counting`、`busyWindows=0` |
| F34e `transportHealth:{}` 永久抑制 + `transport_root_strict_connected_terminate` 退役（G2 统一不杀） | `.trae/documents/20261215_模块0_f34e守卫传输接线与到期终止.md:19-36,143-173`；`.trae/documents/20261215_模块0_守护统一与f34退役.md:33-39`；`f34_eureka_guard.py:1863-1906,1910-1977,211-217` | **已修（已接线 `f34_to_kernel` 采样/观察；旧 transport/rootStrict terminate 退役）**；`f34_to_kernel=abnormal` 成因仍是未闭合残余 | 当前 live：`transportWired=true`、`transportHealth.f34_to_kernel=abnormal`、`transportState=disconnected_suspected`；仅观察升级、0 terminate | 档案：GAP-05 永久 `terminate suppressed`；接线后 `wire_kernel_transport` 注册 `f34_to_kernel`、`_collect_transport_once` 每 tick 采样；代码：timeout 默认 `1.0s`（`:221`），只认 `disconnected_confirmed` 为独立死亡证据（`:1956-1977`） |
| F34 inventory 容量/超预算 fail-closed（`max_sessions=500→4096` + 归档；超预算抑制终止） | `.trae/documents/20261212_模块17_会话累积超载_状态分页与归档.md:43-53,70-96`；`f34_hang_guard.py:393,2296-2319,2381-2418,3598-3620` | **已修（容量/归档）；`inventory_over_budget` 本身是设计内 fail-closed，不是 bug** | 现场若出现 `inventory_over_budget`：属于已知降级/抑制终止语义；当前 heartbeat 最新为 `inventory_unavailable`（不是 over_budget） | 代码：`max_sessions: int = 4096`（`:393`）；`degraded = bool(truncated or scoped_count > limit)`；`reason="inventory_over_budget"`；`inventory_over_budget` 事件 `termination suppressed (fail-closed)`（`:3598-3620`）。档案：`max_sessions 500→4096`、`--max-sessions` 转发修复、`archive_rm_sessions.py` 归档 |
| watchdog 树级活动豁免 + `tree-wait-max` 60min 硬顶 / `root_pacing` 升级 toast | `.trae/documents/20261210_模块0_核鲁棒性根修_wave5_watchdog树豁免.md:17-25,42-53,96-105`；`.trae/documents/20261212_模块0_看护守护slow非dead.md:22-45`；`EurekaAgentService.ts:161-179,2680-2721` | **设计内已知（已修/已演进）**：原 wave5 达上限 fail-close，后被 12-12 P3 改为“升级+继续等”；当前代码符合后者 | 现场 `no events in idle window` + `tree-active` + `treeWaitMs` 增到上限时 `tree-wait-max` 升级 `root_pacing`，属于该设计路径 | 档案：`treeActive===true ⇒ 不递增 busyWindows、续等`；`TURN_WATCHDOG_TREE_MAX_WAIT_MS` 默认 60min（`EurekaAgentService.ts:161-162`）；live 19:32:39 日志 `reason=tree-wait-max, capHit:true ... waiting, NOT fail-close kill` |
| `§5.5 执行侧闸门跳过`（未登记 target / 无树上下文）及 root self 专用门 | `.trae/documents/20261001_模块0_越权闸门actor端到端接线.md:32`；`.trae/documents/20261011_模块8_R15BC_主进程渲染链与扫描环修复.md:36-38`；`.trae/documents/20261210_模块0_子代理登记竞态与停住修复.md:138`；`EurekaAgentService.ts:5932-5956,5970-5998` | **设计内已知**（显式审计跳过；非对已登记 target 的 fail-open）；`allowGuardRootSelf` 为 f34 根专用门，已随 f34e terminate 退役而不再产生终止 | 现场日志噪声/可观测性项；不解释终止链 502 | 文档：`target 未登记（无树上下文，如宿主内部以核 id 调用）→ 显式审计跳过（warn 留痕，不静默；非 fail-open）`；旧 882MB/日洪泛已由 60s 聚合修（`EurekaAgentService.ts:5912-5949`） |
| 停止链治理两停「仅传输级失败单发重试一次」；HTTP 已应答/超时不重试；unknown 不自动重入 | `.trae/documents/20261008_模块0_F20B6治理停重试与cause落盘.md:35,45,52,66-67`；`EurekaAgentService.ts:7864-7875,7919-7950,7963-7986,8210-8233,8960-9134`；`u0_http_bridge.py:11021-11060` | **仅登记/部分**：这是既有设计边界（非传输级不重试），非新引入；无“健康闸门 down 时 stop 丢失/恢复后重试”的专门记录 | 现场 19:23:34 `POST .../interrupt` 被桥 502 拒绝 → `P3 interruptGovernanceChildConfirmed` `status unknown / affectedCount 0`，attempt 1 后 `interrupt_retry_n:0`；恢复后无自动重试 | 档案：`仅当发送因传输级失败…单发重试一次；非传输级失败（HTTP 已应答/超时）不重试`、`失败即终（→ 协调器 unknown），无事后自动重入`。代码：`isTransportLevelSendFailure` 排除 TimeoutError/AbortError，仅 `fetch failed`/连接级 code（`:7864-7875`）；桥 catch 返回 `ok:false,status:"unknown",affectedSessionIds:[...]`（`u0_http_bridge.py:11052-11060`） |

---

## 二、五个特别问题（直接回答）

### (a) 内核 HTTP 周期/偶发 10–20s 停顿或被探针判不健康，是否已有已知记录？原因与数值？

**已有已知记录，但“10–20s 空窗”这个具体量级在旧档中未直接记载。**

- **已知主档**：`20261120_模块0_核健康检查延迟与桥探针失配.md`（`GET /api/health` 连续实测 **2083 / 2037 / 2045 / 2045 / 2048 / 2027 ms ≈2.03s**；桥探针默认 **1.5s** 必超时→`backend_state=down`→fail-closed 502）；默认探针已改 **5.0s**（`u0_kernel_adapter.py:228-230`）。
- **根因档（后续纠正前档）**：`20261120_模块0_dev链路全局恢复与启动面缺陷.md` — 写网关 `127.0.0.1:8823` accept 停摆 + 健康端点同步调 `port.counters()` 吞异常；本机对不可建立 loopback 连接统一 **≈2.03s** 才返回 10061；长期 P0-A~G 明确“**未执行，需单独立项**”。当前 `router.py:4759`、`execution.py:8165` 仍同步调 `counters()`；`event_port.py:573-578` 仍吞异常返回 `{}`。
- **同族已知事故/数值**（不是同一时刻，但同属核 HTTP 慢/卡死）：
  - `20261212_模块i_核HTTP有界与写超时.md`：`_send_json` 无写超时 + `ThreadingHTTPServer` 无界线程 + 大响应巨写 → `/session/status` 被拖到 **8s** 超时。
  - `20261212_模块17_会话累积超载_状态分页与归档.md`：1422 会话 `/session/status` **74590B** 触发 `IncompleteRead`；归档后 **9683B**。
  - `20261215_模块i_内核healthz池快照ABBA死锁修复.md`：池快照↔Autoscaler ABBA 死锁 → `/healthz` 整体无响应/连接拒绝。
  - `20261215_模块i_核读面与死亡语义根治批.md` 与 `incident_20261215_bridge/bridge_failure_REPORT.md`：读面投影全索引扫描 **1712.1ms** + 锁串行 → 13s status 空窗、8s 超时、SSE 503。
- **本次只读复核补充**：`bridge.log` 中 2026-12-17 19:00–19:54 的 `/api/health` 成功日志存在 **14s/16s/18s/10–12s** 空窗（如 `19:02:52→19:03:08`、`19:23:16→19:23:31`、`19:40:56→19:41:14`）；19:41 同期 `/api/session/status` 出现 503/504 与 `KernelTimeoutError 核 /session/status 读取有界超时（8.0s）`。这是**已有慢核/读面故障类别的现时复现**，但“10–20s”这一具体空窗数值未见于既有变更档。

### (b) `Connection: close` + >64KiB 截断是否已有记录/已知？

**症状（IncompleteRead）有记录；具体 `_write_body_bounded` + `Connection: close` 截断 bug 无既有记录，是本次新发现。**

- 档案只记录了“大响应体积/会话累积”的 `IncompleteRead`：`20261212_模块17_会话累积超载_状态分页与归档.md:27-45`（74.6KB / 1422 会话）、`20261215_模块i_核读面与死亡语义根治批.md:36`（`/message` `IncompleteRead(0 bytes read, 425150 more expected)`）、`20261215_模块i_红队剧本与破坏性实验批.md:113`（R-F05 每 tick IncompleteRead 不崩）。
- `f34_hang_guard.py:957-959` 注释只说“避免 1422 会话 ~74KB 响应触发 IncompleteRead（改 `busy_only=1`）”，**没有提到 `Connection: close`、`_write_body_bounded` 或 `close_connection` 误判**。
- **本次代码确证**：`http_api.py:1403-1418` 对 >64KiB 响应逐块检查 `if self.close_connection`；而 `http_api.py:1347` 为 HTTP/1.1 服务端，Python 标准库 `BaseHTTPRequestHandler` 对请求带 `Connection: close` 的合法请求会置 `self.close_connection=True`。`urllib.request` 的 `do_open` 默认发送 `headers["Connection"] = "close"`（本机 Python 3.x 源码实测确认）。因此 f34 guard 的 urllib 请求 >64KiB 时，第一块检查即抛出 `ConnectionResetError`，**在写入任何 body 前就收口**；`HTTPResponse.read(amt)`（amt 指定）返回 `b""` 而不抛 IncompleteRead，`f34_hang_guard.request()` 因 `not body` 返回 `None`，随后 `list_sessions()` 的 `is_prokaryon_inventory(page)` 判 False → `SourceUnavailable("/session: invalid prokaryon page")`（`f34_hang_guard.py:965-989`）。
- **测试缺口**：`test_http_bounded_write.py:69-78` 只发 `GET ... HTTP/1.1`（无 `Connection: close`），未覆盖该合法请求头；`20261212_模块i_核HTTP有界与写超时.md` 的方案与验证也未提该组合。

### (c) f34 guard 的 `undecidable / invalid prokaryon page / inventory_over_budget / transportHealth=f34_to_kernel abnormal` 是否已知且被接受？

**分层结论：`undecidable`/`inventory_over_budget` 是已知 fail-closed 设计；`invalid prokaryon page` 无既有记录（N-1 直接后果）；`f34_to_kernel abnormal` 的映射已知，但 live 成因明确“未查/未闭合”，不是已接受为正常。**

- **`inventory_over_budget`**：已知设计。`f34_hang_guard.py:2296-2319` 计算 `degraded = truncated or scoped_count > limit`，`reason=inventory_over_budget`；`:2381-2388` 降级时终止判据不可证；`:3598-3620` 事件 `inventory_over_budget: termination suppressed (fail-closed)`。容量/归档修复见 `20261212_模块17_会话累积超载_状态分页与归档.md`（500→4096 + `archive_rm_sessions.py`）。**注意**：最新 live `heartbeat.json` 的 inventory 是 `reason=inventory_unavailable, error=/session: invalid prokaryon page`，并非 `inventory_over_budget`；若日志曾出现 `inventory_over_budget`，属另一条已知降级分支。
- **`undecidable`**：`f34_hang_guard.py:3503-3573` 的 fail-closed 设计：数据源不可达/不完整 → `SourceUnavailable → Decision(kind="undecidable")`，只记录不动作。作为语义本身已知；**当前 live 大量 `undecidable` 的直接原因 `invalid prokaryon page` 不在既有记录中**（见 N-1/N-2）。
- **`invalid prokaryon page`**：无既有记录（`.trae/documents`、事故/审计报告、spec 未命中文档级记录；仅存在于源码 `f34_hang_guard.py:983` 与本次 live 日志）。它是 f34 在做 `/session` 分页（`limit=200`）时收到 `None`/非 `{sessions:list}` 的下游错误，**由 >64KiB `Connection: close` 截断触发**（N-1）。
- **`transportHealth=f34_to_kernel abnormal`**：
  - **映射语义已知/设计内**：`comm_health` 的 `unknown/慢 → abnormal`，`abnormal` 不判死，只有 `disconnected_confirmed` 才能作为独立死亡证据（`20261212_模块17_波动非死亡_连接韧性架构.md:71-101`；`f34_eureka_guard.py:1945-1977`）。当前 live `transportWired=true`、`transportState=disconnected_suspected`，仍 0 terminate。
  - **live 成因未被接受为已闭合**：`test_reports/bridge_truth_audit_20261216/03_transport_health_audit.md:15` 明确 `f34 guard 自己的 f34_to_kernel live 也是 abnormal … 成因未查 → 当前不可判定（另行跟踪）`；`fix_t1_report.md:71` 写明 `f34 guard 的 f34_to_kernel=abnormal 另案未查`。当前 `f34_eureka_guard.py:221` 采样超时 1.0s；结合 live `/healthz` 卡顿/`_consume_event_stream` 残余，属于**已登记但未闭合的残余**，不是被判定为健康。

### (d) watchdog `no events in idle window / tree-active / hourly root_pacing toast` 及 `§5.5 执行侧闸门跳过` 是否设计内已知？

**是（均为已记录的设计内行为/已演进语义），但 live 需区分“设计预期”与“当前实际触发原因”。**

- **watchdog 三现象**：
  - `no events in idle window` 是每窗日志（`EurekaAgentService.ts:2724-2731`），本身不代表 kill。
  - `tree-active`：`20261210_模块0_核鲁棒性根修_wave5_watchdog树豁免.md:42-48,96` 明确“父回合等待活跃子代理=树级活动豁免，不递增 busyWindows、续等”；当前 `EurekaAgentService.ts:2680-2721` 实现，live `busyWindows=0`、`activeDescendants=2` 与该设计一致；12-15 live 的 `tree-wait-max` 升级也符合后续 P3/当前代码（`:2691-2704`）。
  - `root_pacing`：12-12 P3 把 fail-close 改为升级人类信号（`20261212_模块0_看护守护slow非dead.md:40-45`）；当前代码 `waitThroughUnknown` 到兜底上限只 `emitUnknownEscalation` 并重置计时（`EurekaAgentService.ts:2650-2667`）。`TURN_WATCHDOG_TREE_MAX_WAIT_MS` 默认 **3,600,000ms（60min）**（`:161-162`），到点 `tree-wait-max` 升级一次后重置 `treeWaitStartedAt`（`:2691-2704`），因此“每 60 分钟一次 root_pacing”是设计内节拍；waiting-human 场景由 12-15 修复改为不计并中性化文案（`20261215_模块0_watchdog等待人类语义修复.md`）。
  - **例外/提示**：当前 live 19:32:39 的日志仍显示 `kernel slow/unobservable -> unknown … reason=tree-wait-max`，这是非 pending-question 路径的既有日志文案（12-15 档只保证 pending question 分流）；不应把该日志单独当成新的 kill 风险（`NOT fail-close kill`）。
- **`§5.5 执行侧闸门跳过`**：是设计内的“target 未登记（无树上下文）”显式审计跳过，不是对已登记目标 fail-open；依据 `EurekaAgentService.ts:5896-5956`（`target 未登记 → auditUnregisteredGateTarget，60s warn 聚合`）与 `20261001_模块0_越权闸门actor端到端接线.md:32`、`20261210_模块0_子代理登记竞态与停住修复.md:138`（cherry id vs 核 id、森林以 cherry id 为键）。根自指 `allowGuardRootSelf` 是另一条受控专用门（`:5970-5998`，driver=guard + actor=target + 已登记 + parent=null），且 f34e 旧终止路径已退役（`20261215_模块0_守护统一与f34退役.md`）。

### (e) 终止链 `stopGovernanceChild → 桥 interrupt → 核 abort` 在健康闸门失败时返回 `status unknown / affectedCount 0` 且无恢复后重试，是否已知/有意？

**“非传输级失败不重试”是已知设计；“health gate down 时 stop 丢失且恢复后不自动重试”没有专门既有记录，属于该设计边界在当前现场暴露出的新缺口。**

- **现有代码路径**：
  - `stopGovernanceChild` 走治理首停 `interruptGovernanceChildConfirmed`（`EurekaAgentService.ts:9098-9104`）；若首停 unknown，走会话流回退 `interruptKernelSessionByIdWithRetry`（`:9115-9131`）。
  - 桥 `_handle_child_interrupt`（`u0_http_bridge.py:11021-11060`）先 `await interrupt_session(session_id, terminal)`；健康闸门失败时 `interrupt_session` 抛异常被 `except Exception` 捕获，返回 `{"ok": false, "status": "unknown", "affectedSessionIds": affected}`；此时 `affected=[]`，故 Cherry 侧 `affectedCount=0`。live 19:23:34 日志正是 `P3 interruptGovernanceChildConfirmed … httpOk:true, bridgeOk:false, status:"unknown", affectedCount:0`，随后 `Kernel returned HTTP 502 ... backend_state=down, fail-closed`，`interrupt_retry_n:0`。
  - `isTransportLevelSendFailure`（`EurekaAgentService.ts:7864-7875`）排除 HTTP 已应答错误、超时/Abort；桥返回 HTTP 200 包裹 `ok:false`（或 502 响应）都不命中网络层 `fetch failed`/连接级 code，因此 `interruptGovernanceChildConfirmed` 与 `interruptKernelSessionByIdWithRetry` 都**直接返回、不重试**（`:7963-7986`, `:8210-8233`）。
- **既有记录**：`20261008_模块0_F20B6治理停重试与cause落盘.md` 明确规则：`仅当发送因传输级失败（fetch failed / 连接拒绝 / reset 等）时单发重试一次；非传输级失败（HTTP 已应答/超时）不重试`（`:45,52`）；并承认原缺陷为“失败即终（→协调器 unknown），无核内传播兜底、无事后自动重入”（`:35`），F1 修复**只补传输级重试**，未补非传输级/健康恢复后的自动重入。故“HTTP 502/桥 unknown 不重试”是已知设计边界；**没有**检索到任何文档专门记载“健康闸门 down → stop 丢失/affectedCount 0 → 恢复后不重试”。本次现场应新增登记为未闭合缺口（见 N-3）。

---

## 三、本次新发现（无既有记录）

### N-1（高，新回归）：核 `_write_body_bounded` 将合法 `Connection: close` 误当客户端断开，>64KiB 响应被截成空 body

- **位置**：`modules/模块i_EurekaProkaryon/session/http_api.py:1347,1403-1418,1420-1442`；对照 `modules/模块0_核适配层/f34_hang_guard.py:828,851-943,965-989`；测试缺口 `session/test_http_bounded_write.py:69-78,117-175`。
- **证据链**：
  1. `_Handler.protocol_version = "HTTP/1.1"`（`:1347`）；`_write_body_bounded` 在 `total > 64KiB` 时对每个 chunk（含 offset 0）先判 `if self.close_connection: raise ConnectionResetError(...)`（`:1415-1416`）。
  2. 标准库 `BaseHTTPRequestHandler` 对请求头 `Connection: close` 置 `self.close_connection=True`；`urllib.request.AbstractHTTPHandler.do_open` 默认发送 `Connection: close`（本机 Python 源码实测）。
  3. f34 guard 使用 urllib（`build_opener`，`f34_hang_guard.py:828,868-870`）。对 `/session?limit=200&cursor=...` 超过 64KiB 的页，服务端写完 headers 后第一块即抛异常、`_send_json` 吞掉并返回（`:1433-1436`）；客户端 `response.read(limit+1)` 因指定 amt 返回 `b""`（不抛 IncompleteRead）；`request()` 返回 `None`；`list_sessions()` 对翻页 `page` 调 `is_prokaryon_inventory(None)` 为 False → `SourceUnavailable("/session: invalid prokaryon page")`（`:983`）。
  4. 当前 live `test_reports/f34/f34e/heartbeat.json`（mtime 1797508753）显示 `stats.inventory_fetch_failures=89/496 tick`、`inventory.reason=inventory_unavailable`、`inventory.error="/session: invalid prokaryon page"`、`stats.undecidable=496`；`events.jsonl` 连续记录该 reason。此前 background 归因的 `inventory_over_budget` 与当前 heartbeat 的 `inventory_unavailable` 需分开：后者是新截断错误，不是容量超限。
- **为什么是新发现**：所有既有文档/注释只把 IncompleteRead 归因于“1422 会话 ~74KB 体积 / 大 message / 慢读取”，未见 `Connection: close`/`close_connection`/64KiB 组合记录；12-12 有界写测试未发 `Connection: close`。
- **影响面**：任何走 Python urllib（默认 `Connection: close`）且读 >64KiB 核响应的消费者；至少 `f34_hang_guard.list_sessions` 翻页（及可能的 `/session/:id/message` 大响应）会中招；bridge/httpx 默认 keep-alive 不一定触发，故现象只在 guard/urllib 路径明显。
- **最小修复方向（仅建议，未改）**：不要把协议层 `self.close_connection` 当作“客户端已断开”信号；应以写入异常 + 显式非阻塞探测（select/MSG_PEEK）判断断连，或仅在写异常后收口；补 `HTTP/1.1 + Connection: close + >64KiB` 红先证测试。另 `f34_hang_guard` 分页请求可显式 `Connection: keep-alive`/`HTTPConnection` 规避（但根修应在服务端）。

### N-2（中，新证据/未登记）：f34 guard `invalid prokaryon page` 当前在 live 替代/掩盖了 `inventory_over_budget`，且文档未登记

- 当前 `heartbeat.json` 的 `inventory_unavailable` / `invalid prokaryon page` 与 `stats.undecidable=496` 是 N-1 的直接可观测形态；既有 `20261212_模块17_会话累积超载...` 只登记 `inventory_over_budget` / `IncompleteRead`，没有登记该错误串及“翻页第二页 >64KiB 被截空”的路径。应作为 N-1 的现场证据/独立跟踪项登记（避免被误判为已知 `inventory_over_budget`）。
- 同一 heartbeat 同时显示 `transportWired=true`、`transportHealth.f34_to_kernel="abnormal"`、`transportState="disconnected_suspected"`；`03_transport_health_audit.md:15` 已把它列为“成因未查”，本次现场确认仍存在，但未定位（与 kernel `/healthz` 1s 采样超时/慢核重叠，当前不可判定）。

### N-3（中，新缺口/新记录缺口）：健康闸门失败导致终止链返回 `status unknown / affectedCount 0`，桥恢复后无自动重试

- 既有 `20261008` 只登记“非传输级失败不重试、无事后自动重入”的规则；`20260829`/`20261008` 等描述过停止链 unknown 毒化/用户重试，但**没有** `bridge kernel health gate down → interrupt session 502 → affectedCount 0 / 恢复后不重试` 的专门记录；本次 live 19:23:34 日志证明该形态在当前版本仍可发生（`interrupt_retry_n:0`）。建议视作“已知设计边界下的未闭合缺口”，不以“设计内”静默接受；至少应在 note/事故册登记并评估健康恢复后的幂等补发/暂停态重试策略。

### N-4（低，现象级新证据）：桥 `/api/health` 成功日志 10–20s 空窗的现时量化值未见既有记录

- 既有记录已覆盖内核 HTTP 慢/超时（2.03s、8s、1712ms、18:13 死锁），但本次 2026-12-17 live 的 `/api/health` 成功调用空窗（14–18s）与 19:41 `/session/status` 503/504 是新的现场采样值；应按“同族已知缺陷的复现”登记，不夸大为全新根因。

---

## 四、文档 / 代码不一致（及陈旧/口径差）

1. **“`/healthz` 纯内存”说法与当前代码不符**：`20261215_模块i_核读面与死亡语义根治批.md:53` 将 W3 写作 `/healthz 纯内存`（“`/healthz` 纯内存”）；但当前 `RouterService.healthz()` 仍在 `router.py:4758-4761` 同步调用 `self.port.counters()`，`ExecutionService.healthz()` 在 `execution.py:8163-8165` 同样调用；`GatewayEventPort.counters()`（`event_port.py:573-578`）走 `_get("/internal/counters")`（`:601-629`），异常吞成 `{}`。这正是 `20261120_模块0_dev链路全局恢复与启动面缺陷.md:88,91` 列的 P0-B/P0-E 未执行项。**以代码为准：健康端点不是纯内存，仍同步依赖网关。**
2. **有界写文档/测试未覆盖 `Connection: close` 截断**：`20261212_模块i_核HTTP有界与写超时.md:45-58,100-107` 称“分块写/写超时/慢读弃连受约束”，但 `http_api.py:1415-1416` 用 `self.close_connection` 判客户端断开，把合法 `Connection: close` 当断连；`test_http_bounded_write.py:69-78` 未带 `Connection: close`。文档/测试与当前实现存在未登记的契约缺口（N-1）。
3. **`f34_hang_guard.py:957-959` 的归因注释不完整**：注释把 `IncompleteRead` 归因于“1422 会话 ~74KB 响应体积”，并称改 `busy_only=1` 规避；当前 `list_sessions` 翻页 `limit=200` 仍以 urllib（`Connection: close`）请求，`_write_body_bounded` 的协议标志误判可导致空 body/`invalid prokaryon page`。该注释/文档不能解释当前 `invalid prokaryon page`。
4. **12-12 归档档“`IncompleteRead` 已消除”与当前 live 不同**：`20261212_模块17_会话累积超载_状态分页与归档.md:108-111` 指归档后 IncompleteRead 消除（但同处登记“核进程仍运行旧 http_api、重启需协调”）；当前 live f34 `heartbeat.json` 仍为 `inventory_unavailable`/`invalid prokaryon page`（不同错误串、同一页面/传输家族，见 N-1），不能据旧档宣称当前现场已消除。
5. **旧档 stale（已由后续档取代）**：`20261210_模块0_核鲁棒性根修_wave5_watchdog树豁免.md:42-53,96-105` 仍把 `tree-wait-max` 描述为“失败关闭 + abort 核”；`20261212_模块0_看护守护slow非dead.md:40-45` 已改为“升级人类信号 + 继续等”，当前 `EurekaAgentService.ts:2691-2704` 也是后者。读旧档时须以 12-12 及当前代码为准。
6. **跟踪覆盖缺口**：`current-note.md:6` 的 `status_open` 只列 `f24-golden-baseline` 与 `eureka 宣发`；12-15 桥事故/12-16 审计的核健康、桥探针、f34 传输残余仅在正文/历史档登记（`current-note.md:120-156`），12-17 现场的 `invalid prokaryon page`/10–20s 探针空窗/stop 502 无对应当前开放项或本次缺陷登记（本文件即补登记；按角色不写 current-note）。

---

## 五、结论摘录（给主线程/其他叶的最小可用清单）

- **已知大类（可引用旧档+当前代码状态）**：
  1. 20261120 核 `/api/health` ≈2.03s × 探针 1.5s → 5s 缓解但 healthz/counters 根因仍在（`router.py:4759`、`event_port.py:573-578`）。
  2. 20261212 有界写/并发原始事故已修，但产生 **N-1 新回归**（`http_api.py:1415` + urllib `Connection: close`）。
  3. 20261215 ABBA 池快照、读面 1712ms/13s status 空窗、SSE 503、桥守护缺口、f34e 永久抑制、watchdog awaiting-human 均有档；当前部分已修/部分残余。
  4. watchdog `no events` / `tree-active` / 60min `root_pacing` 与 `§5.5 执行侧闸门跳过` 为设计内已知；前者是父等待升级不是 kill，后者是未登记 target 审计跳过。
- **新发现优先级**：**N-1 高**（`Connection: close` + >64KiB 截断；直接解释 f34 `invalid prokaryon page`/`undecidable`，并可能影响其他 urllib 大响应消费者）→ **N-3 中**（健康闸门 502 终止链 unknown 无恢复重试，缺专门记录）→ **N-2/N-4**（f34 abnormal 仍未定位；10–20s 现场空窗值补证）。
- **关键路径证据**：`test_reports/f34/f34e/heartbeat.json`（只读快照）、`heartbeat`/`events.jsonl`、`bridge.log` 2026-12-17 19:xx、`app.2026-12-17.log` 19:23–19:53；代码行号见上表与 N-1 节。
