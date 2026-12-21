# 08 · 最终 Live 只读复核（T3 布局返修后重载）

- 角色：独立复核叶（只读 live / 只读测试；未改业务/锚点/契约；未重启/未杀进程；未点击/变更 UI 状态）
- 日期：2026-12-16 23:1x（本地；复核窗口约 23:16–23:19）
- 前提：主线程已重建 cherry `out/`（main/preload/proxy 23:14:49、renderer 23:15:03）并重载活栈（start_dev 23:15:15；桥 23:15:27）
- 方式：HTTP 只读端点、只读进程/端口、直接 CDP WebSocket（`http://127.0.0.1:9333/json` → `websockets.connect(..., proxy=None)`；未用 `connect_over_cdp`）、ring 文件/日志只读、独立 pytest/vitest。临时脚本与中间结果均在 `%TEMP%\opencode\`，未落工程内（本报告除外）。

## 0. 结论总表

| 项 | 结论 | 摘要 |
|---|---|---|
| 1. 进程/健康 | **PASS** | 新桥 PID **41624**（23:15:27 启动，listen 8770）；Electron main PID **33404**（23:15:29，listen CDP 9333 / API 23333）；kernel 12816（23336）；`/healthz` 200：comm `healthy`、transport `normal`、readiness `ready/true/reasons=[]`、prewarm `complete/stale=false`+时间字段、build `stale=false` |
| 2. 8s+ 稳定性采样 | **PASS** | 23:17:43–23:17:51 共 5 次（间隔 2s）：全 200 / comm healthy / success_rate 1.0 / transport normal / readiness ready / prewarm complete/stale=false；`sampled_at_ms` 单调前进；无 unknown/abnormal/reconnecting 脉冲 |
| 3. UI 文本/状态 | **PASS** | `#/agents`、Eureka 壳层（`eurekaGetTier()` 返回 `mode=常规档, tier=sage, active=true, madoka_enabled=true`）、黑盒面板已开；`[data-session-status]` 显示「生命周期：完成 / 传输：连接正常」、`data-transport=normal/observed=true`；body 含「传输：连接正常」，无「连接异常/检测中」；面板含 `IDLE · 在位·空闲`、`channel up · checked 0s · 5ms` |
| 4. DOM 几何（重点） | **PASS** | A/B/D 标题均 **18px 单行**（lineHeight 18px / nowrap；不再 35.2px）；A `scrollHeight=177 ≤ clientHeight=177`，链线文字 bottom=259 ≤ A bottom=271.5（无裁）；D 13 格 max bottom=477.5 ≤ D bottom=489，`scrollHeight=101=clientHeight=101`；B 4 个完整会话行（第 4 行 bottom=375.5 ≤ B bottom=387.5）；TIMELINE 底带未被任何 overflow hidden 裁切（仅 9px 刻度字 line-height 14.4 使 4 个刻度 span 下缘到 547.4，越过 band bottom 545/面板底 544 约 2.4–3.4px，但 overflow visible 实际可见；既有刻度行样式残余） |
| 5. Ring / 测试 / T1 hold | **PASS** | 最新 ring `meta.distMd5.blackbox=344f871ae44c60ec4908029135a818b5` == 当前模块10 dist MD5（`344f871a…`；dist SHA256 前缀 `2EE8D9B2` 一致）；`BRG=IDLE`、`blackboxOnline=true`；独立跑 `test_bridge_kernel_transport_sampling.py` **11 passed**；模块10 全量 **39 files / 465 passed**；T1 hold 冷却窗已由代码+测试验证 |
| 6. 日志 | **PASS（带残余告知）** | 无 traceback、无 SSE/stream drop、无崩溃；存在 4 条非探针 `ConnectionAbortedError [WinError 10053]` ERROR（providers/catalog ×1 + blackbox/ledger-tail ×3，客户端中止连接）与 1 条 `/api/providers/catalog` 500；warn 为 172 条启动期 awaiting_human stale + 1 条启动期 b7 stale + 3 条 madoka `POST /config/reload` 404；app 无断流；`bb-probe` 旧/新探针 error 属验证探针日志噪声 |
| 7. 残余/未闭合 | 见 §7 | **无硬 blocker**；SSE 全局共享扇出仍未做；T1 hold 残余（冷却窗内防交替掩平，窗外每 ≥15s 仍可吸收 1 次孤立失败）；HTTP 5xx 传输语义边界；prewarm 30s 软上限；日志噪声（10053/config reload 404/bb-probe/awaiting_human stale）；TIMELINE 刻度字 2.4–3.4px 越界可见 |

---

## 1. 进程 / 端口 / 健康

### 1.1 进程与端口 owner（只读）

| 角色 | PID | 启动时间 | 端口/说明 |
|---|---|---|---|
| `start_dev.py --target chatbox --renderer prebuilt --foreground` | 5008（PPID 22784） | 23:15:15 | — |
| `u0_bridge_standalone --port 8770 ...` | 4488（PPID 5008） | 23:15:17 | 桥守护 |
| `python -m 模块0_核适配层.u0_http_bridge` | **41624**（PPID 4488） | **23:15:27** | **listen 127.0.0.1:8770**（新于 23:15，符合预期） |
| `electron-vite.js preview --skipBuild` | 5460（PPID 5008） | 23:15:28 | node 预览 |
| Electron main | **33404**（PPID 5460） | 23:15:29 | **listen 127.0.0.1:9333（CDP）/ 23333（API）** |
| `session/server.py --port 23336`（Prokaryon kernel） | 12816（PPID 26452） | 20:25:52 | 既有进程未重启；listen 127.0.0.1:23336 |
| Cherry out | — | main/preload/proxy 23:14:49；renderer **23:15:03** | 新构建已加载 |

- `test_reports/runtime_ports.json`：`api=23333, cdp=9333, kernel=23336, bridge=8770, vite=5173, pid=33404, asOf=2026-12-16T15:15:32.514Z`（与监听 owner 对账一致：8770→41624、9333/23333→33404、23336→12816）。
- 只读监听核对：`127.0.0.1:8770 OwningProcess=41624`、`9333=33404`、`23333=33404`、`23336=12816`。

### 1.2 `/healthz`（`GET http://127.0.0.1:8770/healthz` → 200）

- `pid=41624`，`startedAt=1797434127998`（23:15:27.998），`build.stale=false`（`started_at_ms=1797434127998`、`loaded_fingerprint` 在场）
- `comm.channels.bridge_to_kernel.state=healthy`、`reason=ok`、`success_rate=1.0`、`sampled_at_ms` 为数值且持续前进、`transport_health.state=normal`、`channels.bridge_to_kernel=normal`
- `readiness`: `ready=true`, `state=ready`, `reasons=[]`, `thresholdVersion=bridge-readiness/1`
- `prewarm`: `status=complete`, `complete=true`, `incomplete=false`, `prewarm_incomplete=false`, `stale=false`, 含 `captured_at_ms/started_at_ms/finished_at_ms/age_ms/stale_after_ms`（`pwHasTime=true`）
- 核 `/healthz`（23336）：此前已确认为 200 JSON；本轮保持同 kernel pid 12816未变。

---

## 2. 稳定性采样（≥8s）

`GET /healthz` 连续 **5 次、间隔 2s（约 8s+）**：

| # | HTTP | pid | build.stale | kernelChannel | comm | success_rate | sampled_at_ms | transport_health | readiness/ready/reasons | prewarm/stale | 时间字段 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 200 | 41624 | false | up | healthy/ok | 1.0 | 1797434263314 | normal | ready/true/[] | complete/false | 有 |
| 2 | 200 | 41624 | false | up | healthy/ok | 1.0 | 1797434265213 | normal | ready/true/[] | complete/false | 有 |
| 3 | 200 | 41624 | false | up | healthy/ok | 1.0 | 1797434267309 | normal | ready/true/[] | complete/false | 有 |
| 4 | 200 | 41624 | false | up | healthy/ok | 1.0 | 1797434269387 | normal | ready/true/[] | complete/false | 有 |
| 5 | 200 | 41624 | false | up | healthy/ok | 1.0 | 1797434271246 | normal | ready/true/[] | complete/false | 有 |

- `all_ok=True`、`sampled_advances=True`、`pid_unique=True`；**无任何 abnormal/reconnecting/unknown 脉冲**，`readiness` 未降级。→ **PASS**。

---

## 3. UI 文本 / 状态（CDP 直连）

- `GET http://127.0.0.1:9333/json` → page `file:///D:/eureka_agent/cherry-studio-v1.9/out/renderer/index.html#/agents`，title `Eureka Agent`；`[data-blackbox="panel"]` 已开（未派发 click，未修改状态）。
- `window.api.eurekaGetTier()` 只读调用返回：`{mode:"常规档", tier:"sage", active:true, effective_tier:"sage", madoka_enabled:true, review_court_active:true, decision_source:"human_approved", ...}` → Eureka/Madoka 开启、贤者档。
- 会话状态条 `[data-session-status]`（1 个）：innerText **「生命周期：完成\n传输：连接正常」**；属性 `data-transport="normal"`、`data-transport-observed="true"`、`data-lifecycle="completed"`、`data-degraded="false"`。
- body 文本断言：
  - `bodyHasNormal`（含「传输：连接正常」）= **true**
  - `bodyHasAbnormal`（含「传输：连接异常」）= **false**
  - `bodyHasChecking`（含「传输：检测中」）= **false**
- 黑盒面板文本断言：`panelHasIdleNote`（含「在位·空闲」）= true；`panelHasChannel`（`channel up` 且 `checked`）= true；实际片段：`◆ 桥 BRG  IDLE · 在位·空闲  channel up · checked 0s · 5ms`（首行 `IDLE · 在位·空闲`，次行 `channel up · checked 0s · 5ms`）。
- 其余面板文本可见 `A · 链位 4/6 有应答 · 最慢 5MS（桥）`、`B · 语环 0 条会话在跑 RUNNING · 显示 30/共 1742`、`D · 模块 13 格中 3 格近期有活动`、`─ 脉距 PULSE AGE 0.3s → 通路连续 CONT.`、待裁决 PENDING 6 件。→ **PASS**。

---

## 4. DOM 几何复验（重点）

以下均为 `getBoundingClientRect` / `scrollHeight` / `clientHeight` 实测（视口坐标；页面已滚动不影响相对容器判定）。

### 4.1 A / B / D 标题与容器

| 区 | 标题 rect（x,y,w,h,bottom） | lineHeight / whiteSpace / height style | 容器 rect（y,h,bottom） | scrollHeight / clientHeight | 结论 |
|---|---|---|---|---|---|
| A · 链位 | (692,100,256,**18**,118) | **18px** / nowrap / 18px | y95, h176.5, bottom271.5 | **177 / 177** | 单行 18px；无溢出 |
| B · 语环 | (692,277.5,256,**18**,295.5) | 18px / nowrap / 18px | y272.5, h115, bottom387.5 | 602 / 115 | 单行 18px；30 行会话列表按既有 overflow hidden 截断（只验前 4 行完整，见 4.3） |
| D · 模块 | (692,393.5,256,**18**,411.5) | 18px / nowrap / 18px | y388.5, h100.5, bottom489 | **101 / 101** | 单行 18px；无溢出（`maxBottomLEArea=true`） |

- 标题不再两行 35.2px：三者 rect 高度恰为 18px、lineHeight 18px、`height:18px`、`whiteSpace:nowrap`；A/B/D 实得外高 176.5 / 115 / 100.5，与返修静态预算 176.52/114.98/100.50 一致。

### 4.2 A 区链线末行

- 链线行 row rect: `y=243, h=19, bottom=262`；文字叶「脉距 PULSE AGE」rect: `y=246, h=13, bottom=259`。
- A 容器：`y=95, h=176.5, bottom=271.5`，`scrollHeight=177 ≤ clientHeight=177`（overflow hidden）。
- `textBottomLEArea=true`（259 ≤ 271.5）；`rowBottomLEArea=true`（262 ≤ 271.5）；`clipped=false`；链线文字在 A 容器内完整可见。→ **PASS**（首轮被裁 6.4px 的问题已消除）。

### 4.3 D 区 13 格网格

- `cellCount=13`（U0,U1,U2,U3,U6,U4,U5,U7,U5p,M9,M8,HSG,CUI）；grid rect: `y=415.5, h=62, bottom=477.5`。
- 三行：行1 `y=415.5–433.5`（U0,U1,U2,U3,U6）；行2 `y=437.5–455.5`（U4,U5,U7）；行3 `y=459.5–477.5`（U5p,M9,M8,HSG,CUI）；每格 h=18。
- D 容器：`y=388.5, h=100.5, bottom=489`，`scrollHeight=101 = clientHeight=101`。
- `maxCellBottom=477.5 ≤ areaBottom=489`（`maxBottomLEArea=true`）→ 13 格全部在容器内，无裁切。→ **PASS**（首轮第 3 行被裁 5px 的问题已消除）。

### 4.4 B 区会话行

- B 容器：`y=272.5, h=115, bottom=387.5`；30 行会话（既有列表显示 30/共 1742，overflow hidden）。
- 前 4 行 rect（均为 h=19）：
  1. `y=299.5–318.5`（完整）
  2. `y=318.5–337.5`（完整）
  3. `y=337.5–356.5`（完整）
  4. `y=356.5–375.5`（完整；bottom 375.5 ≤ 387.5）
  5. `y=375.5–394.5`（部分，属既有截断策略）
- `B_fourthComplete=true`、`B_fullRowCount=4`；**至少 4 个完整会话行成立**。→ **PASS**（B 区 `scrollHeight=602 > clientHeight=115` 系 30 行列表既有 overflow hidden 设计，不是本次缺陷；要求仅 4 行完整）。

### 4.5 TIMELINE 底带

- panel rect: `(234,64,720,480) bottom=544`，`overflow=visible`，`boxSizing=border-box`。
- band rect: `y=489, h=56, bottom=545`，padding `4px 10px 2px`，overflow **visible**；行内子项：bars/EXPORT 行 `y=494–533`（h=39）、scale 行 `y=533–543`（h=10）。
- 4 个刻度 span（`-5m/-3m/-1m/now`，font 9px，line-height **14.4px**，position absolute）：rect `y=533, h=14.4, bottom=547.4`，超出 band bottom 545 约 **2.4px**、超出 panel bottom 544 约 **3.4px**；但 band/panel 及其祖先 `overflow=visible`（无 overflow hidden 裁切），全部刻度文字实际可见。
- 判定：**不裁内容 = PASS**（无任何 overflow hidden 祖先裁切；`scrollH 57/clientH 55` 为刻度行 line-height 14.4 > 行高 10 导致的既有 2px 外溢，不是裁切）。记残余：刻度字基线越出底带/面板边框 2–3px，后续可把 scale 行 line-height 调小或调高 band 2px 清理（非阻塞）。
- 另有 `bbNodes=3`（含 chain 与 panel 等）与 `[data-blackbox="panel"]` 结构完好。

---

## 5. Ring / 指纹 / 测试 / T1 hold 冷却

### 5.1 Ring 与 dist 指纹

- 最新 ring（只读）：`C:\Users\jopsa\AppData\Roaming\EurekaAgent\blackbox_ring\ring_1797434312462.json`（与近期序列 4192/4222/4252/4282/4312 文件）：
  - `meta = {capturedAtMs:1797434312429, schemaVersion:"1.10.0", distMd5:{blackbox:"344f871ae44c60ec4908029135a818b5", idePanel:"be3bd9be30a2aa8a0d1ec09c83f20e3e"}}`
  - `selfState={blackboxOnline:true}`；`processBus.BRG={member:"BRG", state:"IDLE", latencyMs:15, asOfMs:1797434312103}`
- 当前模块10 `dist/index.js`（23:13:23，262736B）：MD5 **`344f871ae44c60ec4908029135a818b5`**（SHA256 前缀 `2EE8D9B2`，完整 `2EE8D9B20987A75686E6520C1E9283B4A5066C203587BDBCBA8FBC85910368E9`）→ `md5_match=true`，最新 ring 来自新 dist（不是旧包）。
- cherry `out/` 已重建（23:14:49/23:15:03），Electron main 33404（23:15:29）加载新包；面板数据源为新 dist。

### 5.2 独立执行测试

| 命令（cwd=`D:\eureka_agent`；`NO_PROXY=127.0.0.1,localhost`；`PYTHONDONTWRITEBYTECODE=1`；pytest `-B -p no:cacheprovider`） | 结果 |
|---|---|
| `-m pytest modules/模块0_核适配层/test_bridge_kernel_transport_sampling.py -q` | **11 passed in 2.50s**（与期望 11 一致；新增 `test_alternating_ok_failure_is_not_permanently_absorbed` 通过） |
| `python modules/模块10_黑盒真相感知/launcher.py pnpm test` | **39 files / 465 tests passed（4.87s）**（panelLayout 14 tests 通过） |
| `-m pytest test_bridge_p1_hardening.py test_m17_comm_healthz_block.py test_healthz_channel_truth.py test_comm_health.py test_comm_health_transport.py test_u0_module17_wiring.py test_w2_healthz_prewarm_decouple.py -q` | **113 passed in 2.73s** |

### 5.3 T1 hold 冷却窗代码核对

- 常量 `u0_http_bridge.py:4522-4526`：`BRIDGE_TRANSPORT_HOLD_COOLDOWN_S = _env_float("EUREKA_BRIDGE_TRANSPORT_HOLD_COOLDOWN_S", 15.0)`；`BRIDGE_TRANSPORT_HOLD_COOLDOWN_INTERVALS = 3.0`。
- 接线 `:4747-4754`：`hold_cooldown_s = max(interval_s * BRIDGE_TRANSPORT_HOLD_COOLDOWN_INTERVALS, BRIDGE_TRANSPORT_HOLD_COOLDOWN_S)` → 默认 `max(3×1s, 15s) = 15s`；传入 `_wrap_bridge_transport_transient_hold(raw_fn, hold_s=hold_s, cooldown_s=hold_cooldown_s)`。
- 包装逻辑 `:4654-4713`：
  - 成功分支（`:4692-4696`）只更新 `last_ok_rtt / last_ok_t / failure_since_ok=False`，**不触碰 `cooldown_until_t`（成功不重置冷却窗）**。
  - 失败分支：`cooldown_active = cooldown_until_t is not None and now < cooldown_until_t`（`:4699-4702`）；仅当 `not cooldown_active and not failure_since_ok and last_ok_t 存在 and now-last_ok_t <= hold_s` 才吸收一次并置 `failure_since_ok=True, cooldown_until_t=now+cooldown_limit_s`（`:4703-4711`）；否则返回真实失败（`:4712-4713`）。
- 新测试 `test_alternating_ok_failure_is_not_permanently_absorbed`（`test_bridge_kernel_transport_sampling.py`）验证：t0 ok → t1 首次失败被 hold（healthy）→ t2 成功（不重置冷却）→ t3 失败落在冷却窗 → 立即 `unknown`（非 healthy/dead），`transport_health != normal/disconnected_confirmed`。与 11 passed 一致。
- 残余：冷却窗（15s）到期后，若再次出现「成功紧跟单次失败」，仍可再吸收 1 次（上限 1 次/≥15s，不能持续掩平交替失败）；这是设计边界，不构成 FAIL。

---

## 6. 日志只读扫描（23:15 起）

### 6.1 app（`EurekaAgent\logs\app.2026-12-16.log`，近期 JSON 行 139）

非 I18N 的 error/warn：
- 3 条 warn（23:15:34）：`Failed to update memory config: Cannot use 'in' operator to search for 'provider' in undefined`（启动期既有）
- 1 条 warn（23:16:00，module `EurekaEngage`）：`EurekaRuntimeManager disabled (lazy_runtime_disabled); legacy rollback engage`（启动期既有）
- 4 条 error（`bb-probe`，23:15:34 / 23:16:00 / 23:16:02 / 23:16:06）：验证探针日志（新 reload 期探针；其中 23:16:02/06 已显示 `path=#/agents, nav=true, bbNodes=3`，但以 error 级记录，属历史探针噪声）
- I18N `Missing key: eureka.contextUsage.attributedModel` 已按约定排除（不记故障）
- 关键词（bridge/stream/SSE/drop/disconnect/traceback/unhandled）：仅 info `global event stream connected subscriberCount=0`（23:15:46）、`delegation presentation backfill started/done`（failed:0）等；**无 bridge/stream drop、无崩溃/未捕获异常**。

### 6.2 bridge（`modules/模块0_核适配层/data/logs/bridge.log`，23:15 起 3308 行）

- **Traceback = 0**（全文件 0）。
- 非探针（排除黑盒探针 `e35-errsem-invalid`）：`[ERROR]` **4 条**、非探针 5xx **1 条**：
  - `23:15:37` `GET /api/providers/catalog: ConnectionAbortedError: [WinError 10053]`（客户端中止已建立连接；日志紧随 200 后出现 `GET ... 500`，同请求标识；属渲染层启动请求取消）
  - `23:17:41 / 23:17:43 / 23:17:44` `GET /api/blackbox/ledger-tail: ConnectionAbortedError: [WinError 10053]`（客户端中止连接）
  - 均为客户端中止连接（WinError 10053），**非 traceback、非桥崩溃、非 SSE/stream 断流**；记为残余日志噪声（桥对客户端取消按 ERROR 级记录，未静默）。
- `[WARNING]` 176 条：172 条启动期 `submission awaiting_human 超时（86400.0s）未自动拒绝，标记 stale`；1 条 `healthz.b7 判陈旧（pid_dead）pid=6320`（23:15:28 启动瞬间旧 b7）；3 条 `madoka 切换后段同步/重载失败: POST /config/reload → 404 未知路径`（23:15:37 / 23:16:00 / 23:16:01，既有 warn 模式）。
- 黑盒探针 `e35-errsem-invalid` 请求的 502/400/404 为预期哨兵探针流量（日志 ERROR/502 仍存在，属噪声，非产品故障）。
- 结论：**无 bridge/stream drop、无 traceback、无桥崩溃**；给出上述 4 条客户端中止 ERROR + 1 条 500 + 既有 warn 残余。

---

## 7. 残余 / 未闭合清单

1. **SSE 全局共享扇出仍未做**（延续 `06/07` 残余）：每下游独立上游的结构性放大风险保留，需另波次/人类裁决；不计 PASS。
2. **T1 hold 残余（已缓解、仍存在边界）**：冷却窗 `max(3*interval, 15s)` + 成功不重置已由代码与 11 tests 验证，交替 ok/fail 不再被永久吸收（t3 即 unknown）；仍允许冷却窗到期后每 ≥15s 吸收 1 次孤立失败；HTTP 5xx/任意完整响应按传输成功（应用层全 5xx 时 comm 仍 healthy、readiness 可 ready）为既定语义边界。
3. **T4 prewarm 总时长 30s 为软上限**（单次 in-flight prewarm 可略超；daemon 线程不阻塞 healthz）；本轮 live `complete/stale=false`，时间字段齐全。
4. **TIMELINE 刻度字越界**：4 个绝对定位刻度 span（font 9/line-height 14.4）下缘到 547.4，越出 band bottom 545（2.4px）/panel bottom 544（3.4px），但 overflow visible 实际可见、未被裁切；建议后续把 scale 行 `lineHeight` 设为 10px 或 band 增 2px 清理（非阻塞）。
5. **日志残余**：4 条客户端 `ConnectionAbortedError [WinError 10053]` ERROR（含 1 条 providers/catalog 500）、3 条 madoka `POST /config/reload` 404 warn、172 条启动期 awaiting_human stale、1 条启动期 b7 stale、app 3 条 memory config warn + 1 条 EurekaEngage legacy rollback warn；`bb-probe` error 为验证探针噪声（探针脚本可改 info/清理）；均非 bridge/stream drop/traceback。
6. **B 区 30 行列表只完整显示前 4 行**（第 5 行起按既有 overflow hidden 截断）；本轮验收只要求 ≥4 行完整，满足。D 区 `scrollHeight=101=clientHeight=101` 为 1px 取整容差内；13 格全部 bottom 477.5 ≤ 489，无裁切。
7. **未做**：未做截图/像素级人工观感裁决（DOM 几何已实测通过）；未做故障注入（本次为正常路径只读）；未做 CSS 缩放/多 DPI 复验（device-scale-factor 1.5 下实测通过）。

---

## 8. 逐项最终判定

| 项 | 判定 | 依据 |
|---|---|---|
| 1 进程/健康 | **PASS** | 新桥 41624（23:15:27）/ Electron 33404（23:15:29）；端口 owner 对账一致；healthz 200，comm healthy、transport normal、readiness ready/true/[]、prewarm complete/stale=false、build.stale=false |
| 2 8s+ 稳定性 | **PASS** | 5 次（间隔 2s）全 healthy/normal/ready，sampled_at_ms 前进，无脉冲/降级 |
| 3 UI 文本/状态 | **PASS** | `#/agents`、Eureka 壳层 + `madoka_enabled=true/sage`、面板已开；`[data-session-status]` 为「完成 / 传输：连接正常」（normal/observed=true），无「连接异常/检测中」；面板含 `IDLE · 在位·空闲`、`channel up · checked` |
| 4 DOM 几何 | **PASS** | A/B/D 标题单行 18px；A scrollH=clientH=177、链线文字 bottom 259 ≤ 271.5、clipped=false；D 13 格 max bottom 477.5 ≤ 489、scrollH=101=clientH；B 第 4 行 bottom 375.5 ≤ 387.5（4 完整行）；TIMELINE 无 overflow hidden 裁切（刻度字 2.4–3.4px 越界但可见，残余） |
| 5 Ring / 测试 / T1 hold | **PASS** | ring distMd5.blackbox == 新 dist MD5（344f871a…）；BRG IDLE / selfState 正常；kernel 新测 11 passed；模块10 全量 465 passed；T1 冷却窗 max(3*interval,15s)+成功不重置已验证 |
| 6 日志 | **PASS（残余告知）** | 无 traceback、无 bridge/stream drop、无崩溃；4 条客户端中止（WinError 10053）ERROR + 1 条 500 与既有 warn 列残余 |
| 7 残余/未闭合 | 已列 §7 | 无硬 blocker；SSE 共享扇出等保留残余 |

**总判定：本轮 live 复核无 FAIL 项；此前 07 的 T3 布局裁切 FAIL 已修复并通过 DOM 几何实测。** 本报告只作独立复核结论，不替代主线程闭合。
