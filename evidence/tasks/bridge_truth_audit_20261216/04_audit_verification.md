# 04 · 三份审计报告独立复核（2026-12-16）

- 角色：独立复核叶（只读；未改业务代码 / 锚点 / 契约；未启停或触碰 live 栈；仅写本报告）
- 复核时刻：2026-12-16 21:22–21:30（本地 +08:00）；live 快照 21:22:35–21:25
- 方法：独立只读 HTTP GET、日志/事件原始行重算、blackbox ring 240 帧重算、agents.db 只读 URI、源码逐行核对、IDLE 因果反查；临时脚本位于 `C:\Users\jopsa\AppData\Local\Temp\opencode\verify_*.py`
- 口径：`PASS`＝命题被独立证据支撑；`FAIL`＝命题或报告叙述被反例推翻/误述；`UNDECIDABLE`＝证据不足。**不采信三份报告自述，所有数字均重新取得**。

## 〇、总判定

| 命题 | 判定 | 一句话 |
|---|---|---|
| A 桥进程健壮性 | **PASS（带限定）** | 启动计数/分类、0 崩溃栈/0 OOM/0 端口冲突、live 健康、2 次 `code:1` 落在重启窗且无崩溃证据均复核成立；但 2 次退出的**精确触发者 UNDECIDABLE**（01 报告已自标「推断」，未误述）；02 处统计口径/措辞需修正（见 §A-5） |
| B 桥设计缺陷清单 | **PASS** | 抽查 8 项（远超 3 项）代码位置/行为与 01 基本逐字一致；「桥不常崩但设计放大故障/假报」有代码与 live 结构依据；极限压测未做属推断（01 已披露） |
| C blackbox 真相 | **PASS** | 同源 orchestrator、BRG 活动源唯一、`T_idle=10000` 契约冻结、压缩/原名双面投影、ring 统计与 live 对齐均复核成立；仅窗口滚动带来预期内微差；像素裁切本身 UNDECIDABLE（02 已正确标注） |
| D 传输「连接异常」假警 | **PASS** | 双上游根因、hook 覆盖、初始/失败保留、f34 guard 进程隔离、测试缺口全部独立复现；**已证实的是「未观测被误标」**，实际 RTT 健康度因无采样**当前 UNDECIDABLE** |
| E 修复法边界 | **PASS（带缺口）** | A/C 无需公开 schema、B 不应采用、改冻结映射/枚举或 N1 需 s0601 均成立；但 **C 的必要修改面比 03 表述更宽**（不止 hook：module12 视图/Strip/类型/传参链），见 §E-3 |

---

## 一、A. 桥进程健壮性复核

### A-1 启动次数与分类（独立重算，PASS）

- 三份桥日志的启动标记 `U0 跨进程桥接已启动` 独立计数：`bridge.log.2` 5 次（12-15 12:53:22、15:24:30、15:25:19、17:55:24、17:58:37）、`bridge.log.1` 6 次（20:40:11、20:56:02、00:54:07、00:59:44、01:01:40、11:17:10）、`bridge.log` 4 次（19:30:56、20:06:05、20:24:39、20:25:44）= **15 次**，与 01 §B-1 表逐行吻合，**无漏统计段**。
- `test_reports/bridge_standalone_events.log` 12-15/16 原始 JSON 行重算：`sidecar_stale_cleared=12, respawn=12, respawn_ok=12, sidecar_ok=12, probe_miss=3`；respawn 中 `bootstrap=11`、`watch=1`（12-15 20:40:11）；`respawn_fail` / `dead` 出现 0 次。3 次 `probe_miss`（12-15 19:45:38、20:39:56、12-16 04:11:59）均 `consec_miss=1 < threshold=2`，且其后无对应 respawn（20:40:11 watch 为 20:39:56 miss 后 15s 的另因条目，events 显示 20:40:09 `sidecar_stale_cleared`）。与 01 结论一致。
- `bridge.log` live 段（自 20:25:44 启动行 `:60266` 起，21:22 重扫）：11,280 行；`INFO 10964 / WARNING 223 / ERROR 93`；访问日志码 `200=4445, 202=1, 404=3, 502=90, 503=2, 500=3`；`Traceback=0`、`MemoryError/OutOfMemory=0`、`10048/address already in use=0`、慢 healthz 告警 0、`Request timed out=2`（20:33:42、20:42:42）。与 01 21:17 读数（10,318 行 / WARN 223 / ERROR 93 / 502=90 / 503=2 / 500=3 / 404=3）**静态项完全一致**，增量均为后续 INFO/200。

### A-2 当前 live 正常、无耗尽（PASS）

21:22:35–21:22:57 只读快照：

- 进程/端口（`Get-CimInstance` + `Get-NetTCPConnection`）：`start_dev 28968`(20:25:31) → `u0_bridge_standalone 39788`(20:25:33) → `u0_http_bridge 40472`(20:25:44)；`kernel_guardian 26452`(20:25:51) → 核 `12816`(20:25:52)；`f34e guard 36016`(20:25:56)；Electron `33472`。监听 `8770→40472 / 23336→12816 / 23333→33472 / 11857→33472`，各单一 owner。
- 桥 `/healthz` 200：`pid=40472, uptimeMs=3,417,863, startedAt=1797423944687, kernelChannel=up, kernelChannelAgeMs=1627, kernelChannelSource=kernel_channel, kernel_backend{state:up,health:true,strict:true}`；`bridgeCounters accepted=1117, rejected=0, workerBusy=0/24, queueDepth=0, queueDepthMax=1, sseClientBusy=2/48, sseRejected=0, sseWriteFailures=0, sseWriteDrops=0, sseDeltaDrops=0, connectionsBusy=6/128, keepaliveRequests=11489`；`b7.state=running, queueDepth=0, integrity=ok, persistentInconsistencies=10`；`f34_guard alive/fresh=true, pid=36016, heartbeatAgeMs=3893/15000`；`governance.status=ok`。
- 核 `/healthz` 200：`pid=12816, ready=true, uptime_ms=3407678`，`pool 1/1, capacity=16, queue_depth=0, rejected_total=9, recover_failed_total=0`。
- 结论：live 桥/核健康、无 worker/连接/SSE 耗尽证据，与 01 一致。

### A-3 12-15 三次用户可见故障期间桥存活（PASS，措辞需修正）

- 由启动标记区间独立推断进程连续性：PID 28484（12-15 12:53:22→15:24:30 杀出）覆盖 13:22–14:12；PID 24692（17:58:37→20:40:11）覆盖 18:13–18:26；两次无任何重启/崩溃记录。
- **第三窗 20:55–21:05 需修正 01 的「桥进程均存活」表述**：app 12-15 日志 `:31870` 在 20:55:22 记录 `EurekaExitOrchestrator plan: scope=multi ...`（受控整栈停止），桥 `bridge.log.1:13721` 新桥 44772 于 20:56:02 启动。即该窗口**开始时存在一次受控桥替换**，之后新桥存活至 21:05；并非同一进程全程存活。01 把第三窗也归入「桥进程均存活」不精确，但**不构成非计划崩溃反例**（根因仍为重启后全局 SSE 全量回放）。

### A-4 2 次 `桥进程退出 code:1` 归因（触发者 UNDECIDABLE；无崩溃证据 PASS）

- app 12-15 日志独立复核：
  - `:21536`（15:24:28）`{"code":1,"message":"桥进程退出"}`；`:21537` 有界重启告警（`delayMs=1000, windowRestarts=1`）；`:21538` 新桥 pid 11256 于 15:24:29 启动；`:21560+`（15:25:15）新主进程服务初始化（kernel mirror registration started 等）；`:21604` sidecar stale → spawn pid 34016（15:25:19）。
  - `:26969`（17:55:04）`{"code":1,"message":"桥进程退出"}`；`:26970` 同样有界重启告警；`events.log` 17:55:23 `respawn bootstrap pid=21672`；app `:26971+`（17:55:49）新主进程服务初始化（kernel mirror registration started）。
- 两次均**无崩溃堆栈/OOM/端口冲突**，前后均紧邻新栈服务初始化；01 归因为「受控栈重启窗口导致、非桥自身崩溃」标为**推断**、触发者**不可判定**——此诚实边界经复核成立。
- 但需注意独立发现：`bridge_stderr.log` 末尾（12-15 17:53:57–17:55:03）连续 `[ERROR] ... GET /api/session/status: KernelConnectionError ... backend_state=down`；`bridge.log.2:65344-65353` 同期大量 502/503，**最后一条 stderr 为 17:55:03（退出前 1 秒）**。即退出前桥正处于「核不可达」错误洪泛中。该证据仍非崩溃栈，但说明「退出是否纯属受控重启」无法仅凭现有日志排除（例如内核故障期间受控/异常退出均无记录），故 **触发者与精确因果 = UNDECIDABLE**，不应升格为已证实。

### A-5 审计误读/缺口（直接指出）

1. **01 §A-4 统计口径误述**：报告写「`bridge_stderr.log` 42,078,349B，最后写入 12-15 17:55:03；**12-15 段 7,037 行中** WinError 10053 283 条、[ERROR] 6446」。独立复核：整个文件 **471,911 行**（12-07～12-15 跨 9 天），`[ERROR]` 共 **15,590** 条、`WinError 10053` 共 **8,875** 条、`Traceback` 6,225 处；7,037 / 283 / 6,446 只是**行首带 `2026-12-15` 日期前缀**的行统计，遗漏全部续行/多行 traceback（无日期行 179,935 行）。「非崩溃证据」结论仍成立，但数字口径会低估错误规模。
2. **01 §B-3 第三窗「桥进程均存活」** 精确性如上（20:55:22 受控整栈停止 + 20:56:02 新桥）。
3. **01 §B-1 对 00:54–01:01 / 11:17 / 19:30 / 20:06 / 20:24 / 20:25 的「受控构建/重载/新栈」归因**：独立只核了 `bridge_standalone_events.log` 均记 `bootstrap`，未找到每条对应的显式构建/操作者记录 → 该组「受控」表述属推断（与 01 的 D-2 表述大体一致，不推翻 0 崩溃计数）。
4. **Windows Event Log 未查**：OOM/异常关机外部证据未覆盖，01 已列为边界。

**A 小结**：① 计数/分类 **PASS**（15 启动、12 respawn=11 bootstrap+1 watch、3 probe_miss 未触发 respawn、无崩溃栈/OOM/端口冲突）；② **PASS**（第三窗含受控重启，措辞修正）；③ **PASS**（live 正常）；④ 无崩溃证据 **PASS**、精确归因 **UNDECIDABLE**（01 标注诚实，未夸大）。

---

## 二、B. 桥设计缺陷复核（抽查 8 项，全部 PDF→PASS）

| 项 | 01 声称 | 独立核对（file:line） | 判定 |
|---|---|---|---|
| healthz 恒 200 兜底 | 异常也 200 最小载荷 | `u0_http_bridge.py:10667-10704` `_handle_healthz` 外层 `except` 仍 `_send_success` 200 含 `healthz_error`；`10710-10753` 正常路径仅拼进程内状态/缓存块，不验 loop 活性 | **核实** |
| 无 loop 卡死检测 | healthz 不检全局 loop | `10731-10753` 无 loop 卡死判定；loop-lag 采样器（`:408-450`）只写入 metrics 计数器，不作为 healthz/readiness 状态 | **核实** |
| 单全局 event loop + `future.result()` 无总超时 | 共享串行瓶颈 | `:386-402` 单 `_global_loop` 后台线程；`:453-460` `run_coroutine_threadsafe(...).result()` 无 timeout；`:869` 另处同 loop | **核实** |
| 每下游独立上游 SSE | N 下游≈N 上游流 | `:11601/:11608/:11610` 与重连 `:11743/:11745` 每请求 `await connect_event_stream(...)`；`:3866-3867` 每流 `sse-coal-pump` 线程；无共享扇出总线 | **核实** |
| SSE 队列有界性缺口 | `put_terminal` 无容量检查 | `:3277-3304` `put_delta` 满即丢并计数，`put_terminal` 直接 append 允许突破容量；`:3889-3893` 写缓冲超 `_max_buf` 丢弃 | **核实** |
| process_request 连接槽 | 健康探针也需 conn 槽 | `:12945-12977` `process_request` 先 `_acquire_conn_slot()`（per-request 模式）再起线程，准入槽满时阻塞 accept 循环；healthz 与其他连接共用 128 槽 | **核实** |
| prewarm 陈旧快照 | 启动失败结果不刷新 | `:10883-10892` 仅即时读 `_kernel_cfg.prewarm_healthz_block()`；`u0_kernel_adapter.py:1501-1521` 读 `prewarm_state()`；live 21:22 `prewarm.status=incomplete, errors=strict_not_ready.../api/health`，而同刻 `kernel_backend.state=up, health=true`、核 `/healthz` 200 → 陈旧快照成立 | **核实** |
| comm unknown→abnormal | 未接线被映射为 abnormal | `comm_health.py:623-692` 纯缓存读 + `transport_health_axis`；`u0_http_bridge.py:4455-4517` `_fill` 合成 `bridge_to_kernel=unknown/reason=kernel_channel:up;unwired/sampled_at_ms=null` 且 `transport_health.channels.bridge_to_kernel="abnormal"`；live 响应一致 | **核实** |
| guardian 健康判定 | 2xx–4xx 均视为健康 / health miss 不杀活桥 | `bridge_guardian.py:405-424` `200 <= r.status < 500` → 返回 body；`:1214-1280` miss 仅 `probe_miss`/`owned_unhealthy_observed`/`bridge_unobservable_no_death_evidence`，不 terminate | **核实** |

- 结论：01 的「桥不常崩，但设计会放大故障/制造假报」在**代码结构 + live 事实**层面成立。
- 边界（与 01 D-3 一致）：本轮未做压测/故障注入，「单 loop 挂起会拖死全桥」「SSE 45+ 下游放大」属代码结构推断，不是当前版本实测；「healthz 探针自身可能被 conn 槽排队」为结构风险，live 当前 `connectionsBusy=6/128` 无争用。
- 另：01 给的行号 `bridge_guardian.py:405-424` 对应的是**仓库根 `D:\eureka_agent\bridge_guardian.py`**（不在 `modules/模块0_核适配层/` 下），路径未写清但不影响本项核对。

**B 小结：PASS**。

---

## 三、C. blackbox 真相复核（独立重算）

### C-1 live/ring 事实（21:20–21:25 独立取得）

- ring 最新 4 帧（21:20:52 / 21:21:22 / 21:21:52 / 21:22:22，`ring_1797427*.json`）：`processBus` 中 `BRG.state=IDLE`、`latencyMs=2–3`、`asOfMs` 与帧一致；`detail.data.kernelChannel=up`、`kernel_backend={state:up,health:true}`、`kernelCheckedAtMs` 与 `asOfMs` 差约 0.6s；`KRL=ACTIVE`；`chainLine.state=continuous, pulseAgeMs≈510`；`selfState.blackboxOnline=true`；`meta.distMd5.blackbox=7b28bc8b99428585cc5a140b68b9ddf6`；`comm` 块为 `bridge_to_kernel unknown/kernel_channel:up;unwired`、`transport_health abnormal/no_transport_sample`。
- 240 帧重算（19:17:54–21:24:52，比 02 采样窗滚动约 10 分钟）：`BRG IDLE=208 / ACTIVE=32`（与 02 同值）；新栈（20:25:46 后）118 帧：`BRG IDLE=96 / ACTIVE=22`（02 为 85 帧时 64/21）；`KRL` 当前 **240/240 ACTIVE**（02 的「ACTIVE 239/FAILED 1」中 1 帧 FAILED 已滚出窗口，属窗口滚动非矛盾）；`WCH ACTIVE=117 / ABSENT=123`；`selfState.blackboxOnline=true 240/240`；`eventTail.channelAlive=true 240/240`；`chainLine continuous=225 / broken=15`（全窗，含旧栈/重启帧）；`kernelChannel up=235 / unknown=5`（新栈 118/118 全 up）；`kernel_backend up/true=216, unknown/null=24`（新栈 110/118 = 6.8%，02 为 78/85 = 8.2%）；`checkedAge` 新栈 n=122，min 0.0s / max 2.09s，>60s 计 **0**；`sessionRing.totalCount` 最新 1742（全窗 1737–1742 随会话增长），`activeCount` 最新 0；`governance.pendingCount` 最新 6（全窗 6/7/None）。
- live 对齐：`GET 8770/api/blackbox/pending` 200，**172 条 / 48h 新鲜 6 条**；`agents.db` 只读 `sessions` 总 1765、非空 `agent_session_id=1742`；`/api/blackbox/units` live 返回 U0/U1/U2 且与 ring moduleMatrix 同源；`/api/session/status`(桥) = `{"data":[]}`。

### C-2 命题逐条

| 命题 | 独立证据 | 判定 |
|---|---|---|
| ① BRG=IDLE 由 N1 200 + `T_idle=10000` + 无核 SSE 活动决定 | `verdict.ts:57-79`（ok + T_idle 非空 + lastActivity null 或超窗 → IDLE）；`orchestrator.ts:989-992` 唯一 `noteActivity('BRG')` 在 `appendKernelEvent`；全仓 grep `noteActivity` 仅 784(WCH)/991(BRG)/992(KRL)；N1 实测 200、latency 2–3ms；ring 新栈 BRG IDLE 占多数且与 seqCursor 静默期对应 | **PASS** |
| ② 外头链与面板同源；面① IDLE→present，面③原样 IDLE | `orchestrator.ts:1254/1274/1385/1548` 同 `this.results` → `runChainTier` 与 `buildProcessBus`；`compress.ts:25-37`（present 含 IDLE→「在位」），`compress.ts:45-51`（FACE3 原名），`panelModel.ts:50-69`（IDLE 空心方点） | **PASS** |
| ③ 近窗 ring BRG IDLE 占比 / kernelChannel up / checkedAge | 上述独立重算（全窗 86.7% IDLE，新栈 81.4% IDLE；新栈 up 118/118；checkedAge max 2.09s、stale 0） | **PASS** |
| ④ 已对齐（totalCount/pending/units/eventTail）/ 未对齐（blackboxOnline 恒 true、kernel lifecycle running 7、kernel_backend unknown 短抖、extras 272px 裁切静态推断） | 已对齐项独立复核全部吻合；`orchestrator.ts:1432` 硬编码 `blackboxOnline: true`，ring 240/240 true；核 `/session/status` 362 条 `type 全 idle`，`lifecycle {completed:164, starting:137, interrupted:40, failed:14, running:7}`；桥 `/api/session/status` 为空；`kernel_backend` live 与 ring 出现 unknown/null；`panelModel.ts:231-271` extras 构造、`panelLayout.ts:28,34` 右栏 272/300px、`BlackboxPanel.tsx:293` `whiteSpace:nowrap; overflow:hidden` + `:414,416-433` 单行 `overflow:hidden`（裁切为静态几何推断，像素 UNDECIDABLE，02 已标注） | **PASS** |
| ⑤ `T_idle_ms=10000` 冻结契约 | `public/schema/blackbox/probes.schema.json:71` `T_idle_ms const 10000`、`timeoutMs const 300`；`probes.registry.json:24` 同值；`probesRegistry.ts:76` 同值；`presentation.compressRange.present` 冻结含 ACTIVE/IDLE（schema:110、registry:47） | **PASS** |

- 结论：02 的「blackbox 是观测/读模型而非 canonical 真相源；数据基本对齐；面板 IDLE 是活动窗语义；EXTRAS 已有但可能被裁」独立成立。
- 未独立重验项：用户当刻面板像素/具体看到的行（无截图/DOM）→ UNDECIDABLE（02 已列为未闭合）。
- 注：02 中 `checkedAge 0.18–2.6s` 与其时点一致；当前新栈重算 max 2.09s（n=122），方向一致。

**C 小结：PASS**。

---

## 四、D. 传输「连接异常」假警复核

### D-1 live 证据（独立取得）

- 桥 `/healthz`（21:22:35）HTTP 200：
  - `kernelChannel="up"`, `kernelChannelAgeMs=1627`, `kernelChannelSource="kernel_channel"`, `kernel_backend={state:"up",health:true,strict:true}`；
  - `comm.channels.bridge_to_kernel = {state:"unknown", reason:"kernel_channel:up;unwired", sampled_at_ms:null, kernel_channel:"up"}`；
  - `comm.transport_health = {channel_id:"bridge_to_kernel", state:"abnormal", reason:"no_transport_sample", channels:{"bridge_to_kernel":"abnormal"}}`。
- 核 `/healthz` 200 `ready=true`；核 `/api/session/status` 362 条；核 `/session/{id}/state` 抽查 2 个不同生命周期会话：
  - `ses_o2fv6ujgtxafnuz3rsnnvewr`（lifecycle=completed）: `axes.transport="abnormal"`, `axes.transport_health={channel_id:"unknown", state:"abnormal", reason:"no_transport_sample", channels:{}}`, `observer.source="module17.build_envelope"`；
  - `ses_j5gujw7ezgwggy5ftdogsesz`（lifecycle=starting）: `axes.transport="abnormal"`, 同 `transport_health`。
- 功能路径可达：桥/核 `/healthz` 200；桥 counters `accepted=1117, rejected=0, sseWriteFailures=0`；live `bridge.log` 段内 `POST /api/session/.../prompt` 200=9、`GET /api/agent` 200=14、`POST /api/session` 200=1；核 `/session/status`、`/state` 200。

### D-2 命题核对

| 命题 | 独立证据 | 判定 |
|---|---|---|
| ① 根因链：bridge comm 合成 unknown + transport_health abnormal → useSessionStatusView 取 comm → 模块12 unknown→abnormal→「连接异常」 | `comm_health.py:623-692` 纯缓存读、`818` 进程内 `_DEFAULT_REGISTRY`；`u0_http_bridge.py:4455-4517` `_fill` 合成 unknown 并补 channels abnormal；`:10815` 调 `comm_healthz_block({**channel,"status":effective["status"]})`；`transportHealthz.ts:47-103` 取 `comm.channels`；`sessionStreamIpc.ts:727-738` 透传 `{ok:true,data}`/失败；`useSessionStatusView.ts:313-318,381-387`；`sessionStatusView.ts:119-131` unknown/缺省→abnormal、`:140-153` 空/缺省→abnormal、`:183-195` abnormal→「连接异常」；`SessionStatusStrip.tsx:96-98` 无条件渲染 | **PASS** |
| ② 第二根因：kernel `/state.axes.transport` 恒 abnormal/no_transport_sample，hook:415-416 覆盖 comm | `execution.py:61-70` provider 固定 `transport_health_view=None`、`:73-87` `build_canonical_axes(frame)` 直接 `build_envelope(frame)`、`:1345` frame / `:1459` list row 附加 axes；`state_envelope.py:507-543` 无来源→`map_transport_health(None)`；`:450-460` 空→abnormal/no_transport_sample；live 2 会话实证；`useSessionStatusView.ts:415-416` `if (derived.transport) next.transport = derived.transport` | **PASS** |
| ③ 初始 `transport='abnormal'` + 读失败保留上一帧 | `useSessionStatusView.ts:340-349` 初值 `transport:'abnormal'`；`:381-391` `res.ok` 才更新、catch 留空；`:393-426` lifecycle 读失败同样留帧；sessionStreamIpc 失败返回 `{ok:false}` 不更新 | **PASS** |
| ④ 功能正常证据 | 上述 live 200/计数器/日志 200；但无任何真实 RTT 样本（`sampled_at_ms:null`） | **PASS（对「不是功能断连」）；实际 RTT 健康度 UNDECIDABLE** |
| ⑤ f34e guard 的 `wire_kernel_transport` 注册 `f34_to_kernel` 且不跨进程到桥 registry | `f34_eureka_guard.py:1863-1905` `wire_samplers({channel: fn})`（channel 默认 `f34_to_kernel`）+ 每 tick `collect_once`；全仓 grep `wire_samplers/collect_once/report_rtt` 在 `u0_http_bridge.py`/`u0_kernel_adapter.py` **零生产调用**（仅 comm_health 定义、f34 guard、kernel_guardian 的 `guardian_to_kernel` 自身 registry）；live `test_reports/f34/f34e/heartbeat.json`：`pid=36016, state=undecidable, transportWired=true, transportHealth={"f34_to_kernel":"abnormal"}, transportState=disconnected_suspected`（与 03 所述一致，成因未查） | **PASS** |
| ⑥ 关键测试遗漏 | 全仓 grep `transportHealthz|getTransportHealthView|getTransportHealth` 仅命中 4 个源文件（transportHealthz.ts / sessionStreamIpc.ts / preload/index.ts / useSessionStatusView.ts），**无任何 test 文件命中**；`useSessionStatusView` 两个测试文件仅测纯函数（`lifecycleFromKernelState`/`deriveSessionStatusAxes`/`extractCommChannels`），无 `renderHook`、无 `getTransportHealth` mock、无初值/失败/tick 覆盖；模块12 `sessionStatusView.anyaforger.test.tsx` 按 03 所述编码冻结映射（未逐行重读，抽查其存在与 `aggregateTransportHealth` 行为） | **PASS** |

- **判定口径提醒（03 已正确区分）**：可证实的是「未观测（registry 空 + unwired）被合成 unknown 并按冻结映射翻成 abnormal → UI「连接异常」」；因 `sampled_at_ms=null`、无 bridge_to_kernel 真实样本，**不能反过来声称传输实测健康**，实际 RTT/成功率健康度为 **UNDECIDABLE**。
- 03 的「所有非只读会话均受影响」：初始值 abnormal + kernel axes 对所有会话 abnormal → 逻辑上成立（本次未做 DOM 实测，与 03 一样未像素取证）。

**D 小结：PASS**。

---

## 五、E. 修复法边界复核

### E-1 逐项核对

| 判断 | 独立证据 | 判定 |
|---|---|---|
| A（桥真实采样）可无 public schema 变更 | `public/schema/**` grep：`transport_health`/`comm-health` 只出现在 module17/terminal 的 transport_health 字段与 CHANGELOG；`/healthz.comm` 无独立 schema（README/CHANGELOG 亦无 comm 契约） | **成立** |
| B（把 kernelChannel up 直接投影 healthy/normal）不应采用 | 设计口径 healthz 纯缓存不伪造（comm_health A2 断言 `healthz_block` 不得触发采样器 `comm_health.py:636-649`）；直接投影会伪造 RTT/成功率维度；01/03 均列为禁止，独立同意 | **成立** |
| C（未观测不覆盖 / 初始不误报）可无 public schema | 可成立**但修改面需扩**（见 E-3）：`SessionStatusSnapshot.transport` 与 module12 `TransportHealth` 是四值类型；不改 public 枚举时需在 UI 侧增加 observed/pending 旁路并改 module12/hook/Strip | **部分成立（需补落点）** |
| 改枚举/映射或 N1 `T_idle` 需 s0601/人类 | N1 `T_idle_ms=10000` 由 `probes.schema.json:71` const 钉死；unknown→abnormal 由 `sessionStatusView.ts:119-131` 冻结映射承载；`session_state_view.schema.json` 1.4.0 transport 四值枚举；改这些触及 public 契约 → 须 Geass/s0601 + 人类 | **成立** |

### E-2 已确认的必需修改处（与 03 一致）

- 桥侧真实采样必须在**桥进程内**接入（`u0_kernel_adapter.py`/`u0_http_bridge.py` 的核请求包装 `report_rtt("bridge_to_kernel", ...)`/`report_unobservable`），并需**自有节奏线程调 `collect_once()`**；否则空载 > 未知窗口（5s）仍会退化为 unknown→abnormal（03 已指出）。
- 不能只在 `_fill` 改：`aggregateTransportHealth({})` 与 `resolveStatusAxes` 对缺席/非法 transport 都返回 `'abnormal'`（`sessionStatusView.ts:144,152,293-294`），03 已指出「只改 _fill 无效」。
- kernel `/state.axes.transport` 是第二独立根因，必须同步处理（不让 `no_transport_sample` 的 axes 覆盖真实 observer；或对 kernel 侧 no-sample 语义作设计/契约裁决）。

### E-3 审计遗漏/偏轻处（必须指出）

1. **C 的真正必要修改面比 03 的「可选」更硬**：03 §3.2 方案 C 把 module12 列为「可选」，但独立核对：
   - `useSessionStatusView.ts:57-62` `SessionStatusSnapshot.transport` 类型就是四值 `TransportHealth`；初值 `abnormal`。要「初始不误报」必须改类型或增加独立 `observed/pending` 状态；
   - `sessionStatusView.ts:293-294` `resolveStatusAxes` 对 `rawAxes.transport` 非法/缺失一律返回 `'abnormal'`；`:368` `transportLabel(abnormal)='连接异常'`；`:370` `degraded = transport !== 'normal' ...`；`SessionStatusStrip.tsx:96-98` 无条件渲染 `传输：{view.transportLabel}`——**即使 hook 不再用 kernel axes 覆盖、comm 聚合仍 abnormal，或在 hook 内部引入中性态，只要没把该状态传过 Strip / module12 view，UI 仍会显示「连接异常」或需在 Strip 层拦截**；
   - `useSessionStatusView` 的消费方 `AgentSessionMessages` 需要把新状态/flag 透传给 `SessionStatusStrip`（本次未逐行读 AgentSessionMessages:1488-1512，但 03 已引该处；修改链必含它）。
   - 因此 C 的「无 public 契约变更」成立的前提是**同时改 hook + module12 视图/Strip（及 props 链）+ 测试**，而不是只改 hook 或仅改模块12 文案。03 表中「可选」措辞偏轻，应在裁决/实施计划中列为必改。
2. **kernel `/state` 其他消费者**：03 说「可能其他消费者」；独立全仓 grep（modules/cherry 生产 TS/Python）显示除 `useSessionStatusView` 外，**模块12 `resolveStatusAxes/computeSessionStatusView` 是唯一会直接消费 `axes.transport` 的生产代码路径**（经 `SessionStatusStrip` 输入，当前输入来自 hook 快照而非原始 axes）。仍属「若外部/其他客户端直接读 `/state`」的一致性债（03 已列为风险，程度属推断）。
3. **bridge healthz 的 comm 默认聚合**：`comm_health.transport_health_axis` 在 registry 空时由模块17 `map_transport_health({})` 产出 `abnormal/no_transport_sample`（`comm_health.py:643-692` + `state_envelope.py:450-460`）；`_fill` 只补 `channels` 不重算 `transport_health.state/reason`。若 A 只在请求路径 `report_rtt` 而 healthz 读在无流量窗口先到，`channels.bridge_to_kernel` 会因过期变 unknown/或仍为空，top-level `transport_health` 仍可能 abnormal——与 03「需周期 collect_once + 自带超时」一致，但需明确 **`transport_health` 顶层聚合也应随真实样本更新**（不是只补 `channels`）。
4. **测试缺口补全**：03 §2.4 列出的缺口我复核了最关键一条（全仓无 `transportHealthz/useSessionStatusView` hook 集成测试），其余测试文件行号未逐一重读；实施修复时至少需新增：真 bridge registry 接线/纯缓存反事实、kernel no-sample 不覆盖、初始未观测不显示「连接异常」、IPC 失败保留帧。

**E 小结：PASS（带缺口）**——A+C 方向与「无 public schema 变更 / B 不可用 / 改契约须 s0601」边界成立；补充 C 必改点（module12 resolve/compute/Strip/类型/props 链）及 comm `transport_health` 顶层聚合需随采样刷新，避免把 C 低估为 hook 单点修改。

---

## 六、复核使用的独立证据索引

- 只读 HTTP：`GET :8770/healthz`（21:22:35，200）；`GET :23336/healthz`（200）；`GET :23336/session/status`（200，362 条）；`GET :23336/session/{id}/state` ×2（200，completed/starting 均 axes.transport=abnormal）；`GET :8770/api/session/status`（200 `[]`）；`GET :8770/api/blackbox/pending`（200，172/6）；`GET :8770/api/blackbox/units`（200，U0/U1/U2）。
- 日志重算：`modules/模块0_核适配层/data/logs/bridge.log`（live 段 `:60266+`）、`bridge.log.1`、`bridge.log.2`、`bridge_stderr.log`；`test_reports/bridge_standalone_events.log`（`:3785-3833` 及全量 JSON 统计）；`app.2026-12-15.log`（`:21536-21541,21560+,21604-21606,26969-26971,31870+`）。
- ring：`C:\Users\jopsa\AppData\Roaming\EurekaAgent\blackbox_ring\ring_*.json`（240 帧，最新 4 帧单独核对）。
- DB：`C:\Users\jopsa\AppData\Roaming\EurekaAgent\Data\agents.db`（只读 URI；sessions 1765 / 非空 agent_session_id 1742）。
- 进程/端口：`Get-CimInstance Win32_Process`、`Get-NetTCPConnection -State Listen`。
- 源码：`modules/模块0_核适配层/{u0_http_bridge.py,comm_health.py,u0_kernel_adapter.py,f34_eureka_guard.py,kernel_guardian.py}`、根 `bridge_guardian.py`、`modules/模块i_EurekaProkaryon/session/execution.py`、`modules/模块17_anyaforger-system/state_envelope.py`、`modules/模块10_黑盒真相感知/src/**`、`modules/模块12_集群树可视化/src/{domain/sessionStatusView.ts,view/SessionStatusStrip.tsx}`、`cherry-studio-v1.9/src/main/services/agents/services/{transportHealthz.ts,channels/sessionStreamIpc.ts}`、`cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useSessionStatusView.ts`、`public/schema/blackbox/{probes.schema.json,probes.registry.json}`、`public/schema/{module17,terminal}/*`。
- 未闭合边界：未做 UI 像素/DOM 实测（无 CDP）；未做压力/故障注入；Windows Event Log 未查；2 次 `code:1` 触发源与 12-16 04:11:59 28s 慢 healthz 根因不可判定（与三份报告一致）。

## 七、给主线程的复核结论（简短）

- 三份审计报告在核心事实上经独立复核**均站得住**：桥两天无确证进程崩溃（0 崩溃栈/OOM/端口冲突、15 次启动分类吻合、live 健康），设计缺陷清单代码级成立；blackbox BRG IDLE 因果与冻结契约成立、数据与 live 对齐；「传输：连接异常」是未观测被冻结映射标成 abnormal 的假警（双根因 + 初始/失败保留），实际 RTT 健康度不可判定。
- 需修正/补强的审计点：
  1. 01 `bridge_stderr.log` 的「7,037 行 / 283 / 6,446」只是行首日期行统计，完整文件 471,911 行 / ERROR 15,590 / 10053 8,875；
  2. 01 第三故障窗（20:55–21:05）起首有受控整栈停止+桥替换（20:56:02 新桥），不宜笼统写「三次桥进程均存活」；
  3. 2 次 `code:1` 退出前 1 秒 stderr 仍是核不可达错误，触发者维持 UNDECIDABLE（01 已标推断）；
  4. 03 的修复 C 不是仅 hook 可选修饰：hook 类型/初值 + module12 `resolveStatusAxes/computeSessionStatusView` + `SessionStatusStrip` 无条件渲染 + props 链必须纳入必改，且 comm 顶层 `transport_health` 聚合需随真实采样刷新。
