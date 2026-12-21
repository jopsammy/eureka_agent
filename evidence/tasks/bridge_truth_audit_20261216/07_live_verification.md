# 07 · Live 集成只读复核（重载后 T1/T2/T3/T4）

- 角色：独立复核叶（只读代码/只读 live；未改业务/锚点/契约；未重启/未杀进程；未触发 UI 状态变更）
- 日期：2026-12-16 23:0x（本地；采样/几何检查窗口约 23:02–23:07）
- 判定口径：`PASS` / `FAIL` / `UNDECIDABLE`；本报告只给复核结论
- 只读方式：HTTP 只读端点、`Win32_Process` / `Get-NetTCPConnection`、CDP 9333 `Runtime.evaluate`（直接 WebSocket，`websockets.connect(..., proxy=None)`，未用 `connect_over_cdp`）、ring 文件只读、日志只读扫描。临时脚本/结果均在系统临时目录（`%TEMP%\opencode\`），未落工程内（本报告除外）。

## 0. 结论总表

| 项 | 结论 | 摘要 |
|---|---|---|
| 1. 进程/端口/健康 | **PASS** | 桥/Electron/API/CDP owner 均为 22:54–22:55 新进程；新桥 pid **18996**；`/healthz` 200：comm `healthy/normal`、success_rate 1.0、`sampled_at_ms` 非空、`readiness=ready/true/reasons=[]`、`prewarm=complete/stale=false`+时间字段、`build.stale=false`；kernel 23336 `/healthz` 200；3 个会话 `/state.axes.transport=abnormal/no_transport_sample` 仍成立 |
| 2. 稳定性（12s/6 采样） | **PASS** | 6 次采样全部 `comm=healthy/reason=ok/th=normal/readiness=ready/ready=true/reasons=[]/prewarm=complete/stale=false`；`sampled_at_ms` 持续前进；无 unknown/abnormal/reconnecting 脉冲 |
| 3. Ring / Blackbox | **PASS** | 最新 ring（`ring_1797433386465.json` 等）`meta.distMd5.blackbox=a21409004de1a5ed7c42b413d16463f5` 与当前模块10 `dist/index.js` MD5 `A21409004DE1A5ED7C42B413D16463F5` **一致**；`selfState.blackboxOnline=true`；`BRG=IDLE`；CDP snapshot 同值且为新 dist |
| 4a. UI 文本/状态 | **PASS** | page `#/agents`、Eureka 壳层、面板已开；`[data-session-status]` 文本「生命周期：完成 / 传输：连接正常」，`data-transport=normal`/`observed=true`，body 含「传输：连接正常」、不含「连接异常/检测中」；面板含「IDLE · 在位·空闲」「channel up · checked 0s · 3ms」 |
| 4b. UI 布局无裁切 | **FAIL（实测 DOM 几何裁切）** | **A 区禁止溢出失败**：A 容器 175.8px 高、scrollHeight 191px，链线行（19px）底部超出 9.4px、文字「脉距 PULSE AGE」底部 6.4px 被裁（约半行）；**D 区**容器 101px、scrollHeight 112px，第 3 行（U5p/M9/M8/HSG/CUI）底部 494 > 容器 489，被裁 5px；**B 区**容器 115.2px，标题占 39.2px 后仅容约 3 完整行+第 4 行 7px（报告称 4 行完整不成立）。根因：`AreaTitle` 实际为两行高 35.2px（预算假设 19px），且 flex/padding 下 A 实际外高 175.8px 低于静态预算 180.32px |
| 5. 日志 | **PASS（无 bridge/stream drop、无 traceback、无非探针 5xx）** | app 近期无非 i18n 崩溃/断流；bridge 近期非探针 ERROR=0、非探针 5xx=0、traceback=0；残余 warn：172 条启动期 `awaiting_human` stale 清理、4 条 madoka 切换 `POST /config/reload` 404、1 条启动期 b7 stale(pid_dead)、app 3 条 memory config warn/1 条 EurekaEngage legacy rollback warn；黑盒探针 `e35-errsem-invalid` 的 502 属预期探针日志噪声；`bb-probe` 4 条为 22:55/22:57 历史探针路径 `#/` 未找到面板（非当前故障） |
| 6. 残余/未闭环 | 见 §6 | T3 布局裁切须返修（不阻塞 T1/T2/T4 运行验证，但阻塞 T3/live 视觉闭合）；SSE 共享扇出仍未做；T1 hold 残余风险/HTTP 5xx 语义边界；prewarm 30s 软上限 |

---

## 1. 进程 / 端口 / 健康

### 1.1 当前进程与端口 owner（只读）

| 角色 | PID | 启动时间 | 备注 |
|---|---|---|---|
| `start_dev.py --target chatbox --renderer prebuilt --foreground` | 42032（PPID 33764） | 22:54:48 | 新启动 |
| `u0_bridge_standalone --port 8770 ...` | 28280（PPID 42032） | 22:54:50 | 桥守护 |
| `python -m 模块0_核适配层.u0_http_bridge` | **18996**（PPID 28280） | **22:55:00** | 新桥（符合「新于 22:54」）；listen 127.0.0.1:8770 |
| `electron-vite.js preview --skipBuild` | 14436（PPID 42032） | 22:55:02 | node 预览 |
| Electron main | 27680（PPID 14436） | 22:55:02 | listen 127.0.0.1:9333（CDP）、127.0.0.1:23333（API）、127.0.0.1:3681 |
| Electron renderer | 16460（PPID 27680） | 22:55:06 | `--user-data-dir=C:\Users\jopsa\AppData\Roaming\EurekaAgent`、`--remote-debugging-port=9333` |
| Prokaryon kernel `session/server.py --port 23336` | 12816（PPID 26452 kernel_guardian） | 20:25:52 | 既有进程未重启；listen 127.0.0.1:23336（+10570/10576）；`/healthz` 200 `{"ok":true,"role":"executor","pid":12816,...}` |

- `test_reports/runtime_ports.json`（22:55:06）：`api=23333, vite=5173, cdp=9333, kernel=23336, bridge=8770, offset=0, pid=27680`。
- cherry `out/`：main/preload/proxy 22:54:23、renderer 22:54:37（已重建），Electron 22:55:02 起加载。

### 1.2 桥 `/healthz`（`GET http://127.0.0.1:8770/healthz` → 200，5672B，只读）

- `pid=18996`，`startedAt=1797432901568`（22:55:01.568），`version=EurekaU0Bridge/1.0`
- `build`: `stale=false`，`started_at_ms=1797432901568`，`loaded_fingerprint=ea37dc63b9c14853`，`loaded_mtime_max_ms=current_mtime_max_ms=1797432632444`
- `kernelChannel=up`，`kernelChannelSource=kernel_channel`，`kernelChannelAgeMs=374`
- `comm.threshold_version=comm-health/1`；`comm.channels.bridge_to_kernel`：
  `state=healthy`, `reason=ok`, `rtt_ms=2.159`, `success_rate=1.0`, `last_ok_ms=1797433225696`, `sampled_at_ms=1797433225696`, `window_ms=10000`, `sample_count=73`
- `comm.transport_health`: `state=normal`, `channel_id=bridge_to_kernel`, `channels.bridge_to_kernel=normal`
- `readiness`: `ready=true`, `state=ready`, `reasons=[]`, `thresholdVersion=bridge-readiness/1`, `signals.commBridgeToKernelHealthySample=true`, `loopLagP95Ms=15.16`, `queueDepth=0`, `workerBusy=0/24`, `sseClientBusy=2/48`, `buildStale=false`
- `prewarm`: `status=complete`, `complete=true`, `incomplete=false`, `prewarm_incomplete=false`, `elapsed_ms=6009.557`, `profiles={default:2026.729, terminal_replay:2183.535}`, `captured_at_ms=1797433226065`, `started_at_ms=1797432901868`, `finished_at_ms=1797432907878`, `age_ms=318187`, `stale_after_ms=30000`, `stale=false`
- 顶层键：含 `readiness` 新字段，原字段（`b7/anchorD2/bridgeCounters/build/comm/contract_version/contracts/f34_guard/governance/hsg/kernelBaseUrl/kernelChannel*/kernel_backend/kernel_handshake/kernel_timing/pid/prewarm/startedAt/uptimeMs/version`）均在。

### 1.3 核 `/healthz` 与 `/state.axes.transport`（T2 忽略合成源前提）

- `GET http://127.0.0.1:23336/healthz` → **200** JSON 对象（`{"ok":true,"role":"executor","instance_id":"inst-12816","pid":12816,...}`）。
- `GET http://127.0.0.1:23336/session` → 200，50 个会话；抽 3 个会话 `GET /session/{id}/state` 均 200：
  - `ses_o2fv6ujgtxafnuz3rsnnvewr`（completed）：`axes.transport="abnormal"`，`axes.transport_health={channel_id:"unknown",state:"abnormal",reason:"no_transport_sample",channels:{}}`
  - `ses_j5gujw7ezgwggy5ftdogsesz`（starting）：同上
  - `ses_xwnvfio3arx2inn5crrlakc2`（starting）：同上
- → 核 `/state.axes` 仍为合成 `abnormal/no_transport_sample`，前提成立；UI 仍显示「传输：连接正常」（§4）证明 T2 忽略合成 axes + T1 comm healthy 联动生效。

---

## 2. 稳定性（12s / 6 次独立采样，间隔 2s）

`GET /healthz` 连续 6 次（时间 23:01:02–23:01:14 区间，本地秒计数 mod 1000: 262.5→272.5）：

| # | HTTP | pid | kernelChannel | comm.state/reason | success_rate | sampled_at_ms | transport_health | readiness | ready | reasons | prewarm/stale |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 200 | 18996 | up | healthy/ok | 1.0 | 1797433262033 | normal | ready | true | [] | complete/false |
| 2 | 200 | 18996 | up | healthy/ok | 1.0 | 1797433264404 | normal | ready | true | [] | complete/false |
| 3 | 200 | 18996 | up | healthy/ok | 1.0 | 1797433266209 | normal | ready | true | [] | complete/false |
| 4 | 200 | 18996 | up | healthy/ok | 1.0 | 1797433268289 | normal | ready | true | [] | complete/false |
| 5 | 200 | 18996 | up | healthy/ok | 1.0 | 1797433270373 | normal | ready | true | [] | complete/false |
| 6 | 200 | 18996 | up | healthy/ok | 1.0 | 1797433272470 | normal | ready | true | [] | complete/false |

- 采样值 `sampled_at_ms` 单调前进；`comm` 全 healthy、`transport_health` 全 normal、`readiness` 全 ready、`reasons=[]`、prewarm 全 complete/非 stale；**无 unknown/abnormal/reconnecting 脉冲**。结论：**PASS**。

---

## 3. Ring / Blackbox 与源码指纹

- 最新 ring 文件（只读）：`C:\Users\jopsa\AppData\Roaming\EurekaAgent\blackbox_ring\ring_1797433386465.json`（约 23:03:06，另有 23:02:36 等，每 30s 一枚）：
  - `meta = {capturedAtMs:1797433386432, uptimeMs:483494, schemaVersion:"1.10.0", distMd5:{blackbox:"a21409004de1a5ed7c42b413d16463f5", idePanel:"be3bd9be30a2aa8a0d1ec09c83f20e3e"}}`
  - `selfState = {blackboxOnline:true}`
  - `processBus` 中 `BRG`: `{member:"BRG", state:"IDLE", latencyMs:9, asOfMs:1797433386061}`
  - 含 `processBus/moduleMatrix/sessionRing/selfState/tree/...` 等节。
- 当前模块10 `dist/index.js`：`MD5=A21409004DE1A5ED7C42B413D16463F5`（260873B，22:23:02）→ 与小写 `a21409004de1a5ed7c42b413d16463f5` **完全一致**；说明生产 ring 来自新 dist（不是旧包）。
- 只读 CDP `window.api.blackbox.getSnapshot()`（写入临时结果 JSON）复核：
  - `meta.distMd5.blackbox=a21409004de1a5ed7c42b413d16463f5`、`schemaVersion=1.10.0`、`capturedAtMs=1797433336883`
  - `processBus`: 6 行；BRG `state="IDLE"`, `latencyMs=3`；`detail.data` 为 `/healthz` 新字段（`pid=18996`, `comm healthy/normal`, `readiness ready`, `prewarm complete/stale=false`）
  - `selfState={blackboxOnline:true}`、`chainLine={pulseAgeMs:512,state:"continuous",T_path_ok_ms:1500}`、`governance.pendingCount=6`。
- 结论：**PASS**（ring 指纹与当前生产 dist 一致；BRG=IDLE / selfState 正常；面板数据源为新 dist）。注意面板实际渲染 `moduleMatrix` 为 **13 格**（U0/U1/U2/U3/U6/U4/U5/U7/U5p/M9/M8/HSG/CUI），不是 11 格。

---

## 4. UI（CDP 只读 + DOM 实测）

- CDP `http://127.0.0.1:9333/json`：page `file:///D:/eureka_agent/cherry-studio-v1.9/out/renderer/index.html#/agents`，title `Eureka Agent`；另一 page 为空白 about target；worker 1。未用 playwright；websockets 直连成功。
- 当前 page：`#/agents`、Eureka 壳层（左侧 `Eureka / 星轨 / 集群树`），黑盒面板**已开**（`[data-blackbox="panel"]` 存在；首行 `BLACK BOX`、`dev-default`），未派发任何 click（无需；未修改状态）。
- 文本断言（`document.body.innerText` 与面板 `innerText`）：
  - `[data-session-status]` 存在 1 个：文本 **「生命周期：完成\n传输：连接正常」**；属性 `data-transport="normal"`、`data-transport-observed="true"`、`data-lifecycle="completed"`、`data-degraded="false"`；位于页面已滚动区域上方（rect y=-6903，DOM 已渲染）。
  - body 含「传输：连接正常」= **true**；不含「传输：连接异常」= **false（无）**；不含「传输：检测中」= **false（无）**。
  - 面板含 `桥 BRG`、`IDLE`、`· 在位·空闲`、`channel up · checked 0s · 3ms`（文本级）→ **PASS**。
- **布局/裁切实测（CDP `getBoundingClientRect` + scrollHeight/clientHeight）→ FAIL**：

| 区 | 容器 rect (x,y,w,h,bottom) | scrollHeight / clientHeight | 实测内容 | 裁切结论 |
|---|---|---|---|---|
| Panel | 234,64,720,480,544 | — | 480×720 浮动面板 | — |
| A（PROCESS BUS） | 684,95,272,175.8,270.8 | **191 / 176** | A 区标题实际高 **35.2px**（两行，`line-height:17.6px`；第一行文本 `A · 链位 / PROCESS BUS　4/6 有应答 · 最慢 3MS（桥）` 换行）；BRG 行 26px（首行 13 + 次行 12；`y=178..204`，scrollH=clientH=26，**BRG 行本身不裁切**）；末行链线 row `y=261.2..280.2`，文字 `脉距 PULSE AGE` 叶 rect `y=264.2..277.2` | A 容器 bottom=270.8：链线 row 底部超出 **9.4px**；文字底部超出 **6.4px / 13px**（约半行被 `overflow:hidden` 裁掉；`脉距 PULSE AGE` 与 `0.4s → 通路连续 CONT.` 均落在被裁区域） |
| B（SESSION RING） | 684,271.8,272,115.2,387 | **621 / 115** | B 标题实际高 35.2px（两行）；padding 12；标题占 39.2px 后剩余约 64px；会话行高 19px → 约 3 完整行（57px）+ 第 4 行仅约 7px | 报告「4 会话行完整」不成立；第 4 行被裁（且本区 30 行本就 overflow hidden，滚动/显示策略既有） |
| D（MODULE MATRIX） | 684,388,272,101,489 | **112 / 101** | D 标题实际高 35.2px；grid `x=692,y=433.2,w=256,h=60.8,bottom=494`；13 个单元分 3 行：行1 y433.2-450.8（U0,U1,U2,U3,U6）、行2 y454.8-472.4（U4,U5,U7）、行3 y476.4-494（U5p,M9,M8,HSG,CUI） | 第 3 行 bottom=494 > 容器 bottom=489 → 行3 底部被裁 **5px**（`overflow:hidden`；scrollHeight 112 > clientHeight 101）；`dClipped=true` |

- 结论：**4a 文本/状态 PASS；4b 无裁切 FAIL**。T3 报告 §6「A/B/D 预算余量 9.32/6.68/13.00px、链线末行不被裁、B 4 行完整、D 3 行完整」在当前 live 实机上**不成立**。
- 根因（独立定位）：
  1. `AreaTitle` 在 272px 宽度下为两行：实际 `getBoundingClientRect().height=35.2px`（`lineHeight=17.6px`，标题文本 + 右侧「采于 HH:mm:ss」同处 flex 行，左边长标题换行），而静态预算 `RIGHT_COL_BUDGET.areaTitlePx=19` 只按单行 11px 估算（D/A/B 均如此，D title 实测也是 35.2）。
  2. 静态 `rightColAreaHeightsPx()` 用 `392×share` 算 A=180.32/B=113.68/D=98.00，但实机容器 box-sizing/padding 下 A/B/D 外高实测为 **175.8 / 115.2 / 101.0**（A 比预算少 4.5px；B/D 反而多 1.5/3px）；预算未计 `AreaTitle` 两行多出的约 16px，也未计 D 网格行间 `row-gap:4px`（2×4=8px）与每格实际行高 17.6px（预算 18px 碰巧接近但漏 gap），故 A 实际需要约 191px、D 约 112px。
  3. A 区链线是最后一行，`overflow:hidden` 先裁它 → 链线后半文字不可见；D 区第 3 行 5 个单元被裁底部 5px。
- 备注：BRG 两行 `IDLE · 在位·空闲` + `channel up · checked 0s · 3ms` 在 26px 行内在文本与几何上均成立（`scrollH=clientH=26`、note bottom 192 / chan bottom 204 均在行内），首轮「两行文案/尺寸」修复本身有效；失败点在 A/B/D 区标题换行与整体高度预算。

---

## 5. 日志（只读扫描）

### 5.1 app 日志（`C:\Users\jopsa\AppData\Roaming\EurekaAgent\logs\app.2026-12-16.log`，14266 行内近期 22:54 后 158 条）

非 I18N 的 error/warn 归类：

| level | 条数 | 时间 | 内容摘要 |
|---|---|---|---|
| warn | 3 | 22:55:07 | `Failed to update memory config: Cannot use 'in' operator to search for 'provider' in undefined` |
| warn | 1 | 22:58:19 | `EurekaRuntimeManager disabled (lazy_runtime_disabled); legacy rollback engage`（module=EurekaEngage） |
| error | 4 | 22:55:08 / 22:57:34 / 22:57:35 / 22:57:39 | `[bb-probe]` 历史验证探针（22:55/22:57），路径 `#/`，`bbNodes:0`/`nav:false`（当时未在 `#/agents`；**非当前 23:0x 状态、非 bridge/stream**） |
| error | 31 | 22:55–23:00 | I18N `Missing key: eureka.contextUsage.attributedModel`（按约定排除，不记故障） |

- 关键词检索（bridge/stream/SSE/drop/disconnect/ECONN/traceback/unhandled）：仅 info 级 `global event stream connected subscriberCount=0`（22:55:20）、`delegation presentation backfill started/done`；**无断流/崩溃/未捕获异常**。
- 其他 info：`kernel mirror gap heal done`/`reconcile done` 均 `failed:1`（22:55:20/27、22:58:19；非 error/warn，但可记录为残余数据侧提示）。
- `app-error.2026-12-16.log` mtime 21:33（本次重载后无新增错误文件）。

### 5.2 bridge 日志（`modules/模块0_核适配层/data/logs/bridge.log`，22:55–23:03 共 7373 行；只读）

| 类别 | 数量 | 说明 |
|---|---|---|
| Traceback | **0** | 无 Python traceback |
| 非探针 `[ERROR]` | **0** | 排除黑盒探针 `e35-errsem-invalid` 后无 ERROR |
| 非探针 5xx | **0** | 非探针请求无 5xx |
| `[WARNING]` | 177 | 172 条启动期 `submission awaiting_human 超时（86400.0s）未自动拒绝，标记 stale`（22:55:01 旧账 stale 标记，一次性）；1 条 `healthz.b7 判陈旧 pid_dead pid=32728`（22:55:01 启动瞬间旧 b7 进程）；**4 条** `madoka 切换后段同步/重载失败: KernelConnectionError: POST /config/reload → HTTP 404 未知路径`（22:55:09、22:57:49、22:58:19×2） |
| 黑盒探针预期噪声 | 1170 条含 `e35-errsem-invalid` 的 502 / 404 / 400 / WARNING | 属黑盒探针自身哨兵请求（GET `/session/e35-errsem-invalid/message`、POST `/interrupt` 等），预期 fail-closed；非产品故障；记录为日志噪声（可降级探针日志级别） |

- `bridge_standalone_stdout.log`：仅看护就绪行（最后 22:55:01），无 error/traceback/fail/warn 命中。
- 结论：**无 bridge/stream drop、无崩溃、无非探针 5xx**；有上述 residual warn（config/reload 404 与启动期 stale/b7 提示）可交由主线程决定是否另案处理。

### 5.3 残余/未闭合（延续 `06_final_code_verification.md`）

- **T3 布局裁切（本轮 live 实测新发现，阻塞视觉闭合）**：A 区链线末行约半行被裁、D 区第 3 行 5 单元底部被裁 5px、B 区第 4 行仅 7px 可见；需主线程修（方向：`AreaTitle` 强制单行/缩窄或预算按实际两行 35.2px 重算；`rightColAreaHeightsPx`/`RIGHT_COL_BUDGET` 按 box-sizing 实际外高与 row-gap 修正；或提高 A、D 份额/减少 B；修后需重跑静态断言并 live 几何复验）。
- **SSE 全局共享扇出**：仍未实现（本轮 `bridgeCounters` 有 `sseClientBusy=2/48`、`terminalPumpSubscribers=2`，无共享扇出计数）；结构性 N 下游×N 上游风险保留（残余，不计 PASS）。
- **T1 残余风险**：交替 `ok/fail` 被 hold 永久吸收为 healthy；HTTP 5xx 按传输成功（readiness 可能仍 ready）；本轮 live 为全 healthy 未见脉冲/抖动。
- **T2 live 行为已确认**：合成 axes（`abnormal/no_transport_sample`）被忽略，comm healthy 时 UI「连接正常」；未观测/占位语义本轮无负向输入可触发（未注入故障），按代码/单测结论保留。
- **T4 prewarm**：本轮 `complete/stale=false`、时间字段齐全；重试总时长 30s 为软上限（残余）。
- **app/bridge 残余日志**：3 条 memory config warn、1 条 EurekaEngage lazy rollback warn、4 条 madoka config/reload 404 warn、启动期 b7 stale/awaiting_human stale 提示、bb-probe 旧探针 error；均非 bridge/stream drop、非崩溃。
- **未做**：未做截图级像素人工观感裁决（DOM 几何已客观证明裁切）；未改 live 状态/未重启/未触发额外 probe；未测故障注入（核不可达/超时）本轮为正常路径只读。

---

## 6. 逐项判定与主线程后续

| 项 | 判定 | 理由 |
|---|---|---|
| 1 进程/端口/健康 | **PASS** | 新桥 18996、新 Electron/API/CDP；桥/核 healthz 200；comm healthy/normal、readiness ready、prewarm complete/stale=false；核 3 会话 axes 仍合成 abnormal/no_transport_sample |
| 2 稳定性 12s/6 采样 | **PASS** | 6/6 healthy/normal/ready/complete，sampled_at_ms 前进，无脉冲 |
| 3 Ring/Blackbox md5 一致 | **PASS** | 最新 ring `a21409004de1a5ed7c42b413d16463f5` == 当前模块10 dist MD5；BRG IDLE；selfState blackboxOnline=true；面板数据源为新 dist |
| 4a UI 文本断言 | **PASS** | `#/agents`、Eureka 壳层、面板开、body 含「传输：连接正常」且无「连接异常/检测中」；面板含 BRG 两行文案 |
| 4b UI 视觉无裁切 | **FAIL** | 实测 A 容器 175.8px / scrollH 191px，链线行底超 9.4px（文字裁约 6.4/13px）；D 容器 101px / scrollH 112px，第 3 行裁 5px；B 第 4 行仅 7px；根因 AreaTitle 实际两行 35.2px（预算 19px）+ 实际盒高分配差异 + 漏 row-gap |
| 5 日志 | **PASS** | 无 bridge/stream drop、无 traceback、无非探针 5xx；列出残余 warn |

- **仍需先修（blocker for T3 visual closure）**：T3 右侧栏 A/B/D 纵向布局裁切（不是像素主观观感，而是 `scrollHeight > clientHeight` 与文字 rect 越界实测）。主线程应在合流/交接前让 T3 返修（改 `AreaTitle` 单行/预算/布局份额），重跑模块10测试+重建 dist+cherry renderer 重建重载后再由独立方复验。
