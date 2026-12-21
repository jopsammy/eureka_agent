---
audit_id: "bridge_truth_audit_20261216-02"
auditor: "只读审计叶（subagent）"
timestamp: "2026-12-16 21:08 CST（采样窗 20:25:46–21:08:21 live）"
scope: "blackbox 是否对应真相源：端到端数据链 / BRG=IDLE 因果 / UI 呈现语义 / 真相面对应 / 契约冻结判定"
readonly: true
---

# 02 · Blackbox 真相审计（bridge/blackbox live，2026-12-16）

> 边界：只读审计；未改业务代码/锚点/契约，未重启/终止任何进程，未直连 CDP/DOM；sqlite 只读 URI；临时脚本在系统临时目录。像素级呈现未截图/未抓 DOM，相关项显式标注 `UNDECIDABLE`。本报告仅回答「blackbox 当前是否对应真相源、哪里错位、要不要修/修什么」。

## 〇、三值结论总表

| # | 审计项 | 判定 | 一句话依据 |
|---|---|---|---|
| 1 | 端到端数据链：外头链/余温 vs 面板是否同源 | **PASS（同源）** | 两者均由同一 `BlackboxOrchestrator.results` 判定结果派生：外层 `runChainTier()`→`ChainFrame.nodes[].state`，面板 `buildProcessBus()`→`ProcessBusRow.state`（`orchestrator.ts:1210-1212,1261-1288,1548-1569`）。 |
| 2 | BRG=IDLE 精确因果（探针真实 vs 状态语义） | **PASS（数据为真）** | N1 `/healthz` 实时 200（3–40ms），但 `verdictOf` 对 N1 `T_idle_ms=10000`：ok + 10s 内无活动 → `IDLE`（`verdict.ts:57-79`）。BRG 活动注入**仅**来自核 SSE 事件 `appendKernelEvent`（`orchestrator.ts:989-992`）；最新 10 分钟无新核事件 → IDLE。**IDLE=在位未动，不是桥死**。 |
| 3 | 外头「在位/全链在位」vs 面板 `IDLE` 不一致 | **FAIL（呈现/语义错位，非真相分叉）** | 同一 `state='IDLE'` 经面①压缩 `compress(IDLE)='present'`→「在位」+实心节点（`compress.ts:25-37`, `BlackboxChain.tsx:64-68,146-151`）；面③显示五态原名 `IDLE`+空心方点（`compress.ts:45-51`, `panelModel.ts:50-64,67-69`, `BlackboxPanel.tsx:416-434`）。两种正确表象混读成「外头活着、面板说 idle」。 |
| 4 | 面板 IDLE 行是否仍可读出「桥健在」 | **FAIL（高置信静态推断）/ 像素级 UNDECIDABLE** | 12-15 已加 BRG extras（`panelModel.ts:231-271`），最新 ring 实算为 `channel up / checked 1s ago / backend state=unknown health=null`（21:05:21 帧）；但右侧栏仅 272px（FULL 300px），单行 flex nowrap overflow hidden（`panelLayout.ts:28,34`, `BlackboxPanel.tsx:417-433`），整串长度远超列宽，extras 大概率被裁掉，视觉只剩 `IDLE`。未截图，像素结论不作硬判定。 |
| 5 | 其他真相面对应：healthz / 会话 / pending / units | **PASS（带边界）** | ring 与 live 对齐：bridge `/healthz` 200、pid 40472、uptime 2.30M ms、`kernelChannel=up`、`bridgeCounters.accepted=748/rejected=0/sseWriteFailures=0`；live pending 172 条/48h 新鲜 **6** = ring `pendingCount=6`；DB `sessions` 1765 行/非空 `agent_session_id` **1742** = ring `totalCount=1742`；live units 与 ring moduleMatrix U0/U1/U2 时间戳一致。 |
| 6 | `selfState.blackboxOnline` / kernel active 口径 | **GAP / UNDECIDABLE（不可作独立真相）** | `selfState.blackboxOnline` 在编排器硬编码 `true`（`orchestrator.ts:1432`），240/240 帧恒 true，无证伪路径。另核 `/session/status` 362 条中 7 条 `lifecycle=running`（旧会话 id），而 blackbox `activeCount=0` 与桥 `/api/session/status` `[]`、cherry `activeTurns` 一致——这是核侧状态源与 cherry 活跃轮口径分叉，非 blackbox 造假。 |
| 7 | 契约归属：N1/T_idle 是冻结契约还是实现 | **PASS（冻结契约 + 实现注入源）** | `probes.schema.json:71` 逐字段 const 钉死 N1 `T_idle_ms=10000`、`timeoutMs=300`；`probes.registry.json:24` 同值；`presentation.compressRange.present=['ACTIVE','IDLE']` 亦冻结（`probes.schema.json:110`, `probes.registry.json:47`）。**BRG 活动只来自核 SSE 事件的注入实现**不在契约内（`orchestrator.ts:989-992`）。 |
| 8 | 是否该修 / 修法 | **建议修（先 UI 最小修，语义修另议）** | 不改契约可修：面板行/文案/换行/tooltip 让「在位·空闲」与 `channel up` 可见；改 verdict 语义或 N1 `T_idle_ms`/增加字段须走 **s0601 + 人类批准**。 |

---

## 一、端到端数据链与「同源」核验

### 1.1 两条可见面的真实链路

| 可见面 | 组件 | 数据源 | 代码路径 |
|---|---|---|---|
| 外头常驻链（节点 + 链线 + 余温） | `BlackboxCorner` → `BlackboxChain` / `ChainModel` | 主进程 IPC `Blackbox_Pulse`（500ms 恒发）+ `Blackbox_Chain`（500ms 链层采样，电平帧） | `runtime.ts:44-67`；`BlackboxCorner.tsx:98-158`；`BlackboxChain.tsx:93-224`；`chainModel.ts:140-157` |
| 点开的面板（五区） | `BlackboxPanel` / `PanelModel` | 面板展开才订阅 `Blackbox_Snapshot`（500ms tier3）+ 首帧 `blackbox:getSnapshot` | `runtime.ts:74-104`；`blackboxHost.ts:144-162`；`blackbox/index.ts:386-390`；`panelModel.ts:379-441,490-560` |
| 后台 ring 落盘（30s/帧，保留 240≈2h） | `startBlackboxRing` | `rt.orchestrator.getSnapshot()` | `blackbox/index.ts:457-493`（`RING_KEEP=240` 已生效，见 §5） |

### 1.2 同源结论

- 链层与面板层**消费同一 `BlackboxOrchestrator` 实例**：`BlackboxRuntime` 只持有一个 `orchestrator`（`runtime.ts:41`），`runChainTier()` 执行 tier2 探针并写入 `this.results`（`orchestrator.ts:1232-1256,1261-1268`），`getSnapshot()` / `buildProcessBus()` 从同一 `this.results` 取 `r.state`（`orchestrator.ts:1548-1569`）。
- 因此同一时刻 BRG 的底层 state 只有一个值：此刻为 `IDLE`。外头「在位」与面板「IDLE」不是两份数据打架，而是**同一 `IDLE` 经三面词表的不同投影**：
  - 面①（链）：`compress('IDLE') → 'present'`（`compress.ts:25-30`），标签 `在位`（`FACE1_LABEL`，`compress.ts:33-37`）；tooltip 首行由 `chainHeadline()` 统计 `ACTIVE||IDLE` 为在位（`verdictCopy.ts:143-152`），故显示「全链在位」。节点颜色：非 failed/unknown 时为 `warm ? #E8E4D0 : #C8C2A5`（`BlackboxChain.tsx:64-68`）——**非 warm 也是实心在位点**。设计稿明确「无周期呼吸/频闪」（`20260915_模块10_BlackBox真相感知系统规划_oc_ds.md` §一/§4.4）；「呼吸灯」感知若存在，只能是 400ms 活动余温（`WARM_DECAY_MS`，`noteActivity` 设 `atMs+400`，`orchestrator.ts:759-762`）或实心点，不是 liveness 动画。
  - 面③（面板）：五态原名 `IDLE` + 空心方点（`face3Mark` 的 IDLE：`fill:null,border:'solid'`，`panelModel.ts:50-64`），且**没有**把 IDLE 译成「在位·空闲」或把 N1 探活成功/`channel up` 作为主标签。面板 A 区标题虽为 `5/6 有应答 · 最慢 3ms（桥）`（`areaAHeadline`，`verdictCopy.ts:161-186`；对最新 ring 帧实算结论一致），但单行视觉焦点落在 `IDLE`。
- **面板 extras 已有，但视觉大概率被裁**：12-15 批给 `busRowExtras` 增加 BRG 分支（`panelModel.ts:231-271`）。本审计用 live `dist/index.cjs` 对最新 ring 帧只读复算（Node require，无写操作）得到：
  - `member:'BRG', state:'IDLE', label:'IDLE', mark:{fill:null,border:'solid'}, latencyMs:3, extras:["channel up","checked 1s ago","backend state=unknown health=null"]`（21:05:21 帧；当时 cached backend health TTL 刚过期）。
  - 渲染串拼接为：`◆ 桥 BRG [6px 空方] IDLE 3ms channel up checked 1s ago backend state=unknown health=null 探于 HH:MM:SS`（`BlackboxPanel.tsx:416-434`）。右侧栏宽 272px/FULL 300px、单项单行 `whiteSpace:nowrap; overflow:hidden`（`panelLayout.ts:28,34,39`；`BlackboxPanel.tsx:293,417-433`），该串远超列宽，`IDLE` 之后的 extras 视觉上极可能被裁切。
  - 结论分层：**代码层面 extras 存在且正确（PASS）**；**「用户是否能在面板上看到 extras」UNDECIDABLE（未抓 DOM/截图，只读审计不做 CDP）**；但静态几何足以解释「点进去只看到 idle」。

---

## 二、BRG=IDLE 的精确因果（live 证据）

### 2.1 N1 规则（契约 + 实现）

- 契约：N1 = `GET {bridgeBase}/healthz`，`timeoutMs=300`，`T_idle_ms=10000`，`verdictRules=[tcp_refused,tcp_timeout,http_5xx,probe_self_failure]`，`chainSegment=3`（BRG）（`public/schema/blackbox/probes.registry.json:24`；`probes.schema.json:71` 逐字段 const）。
- 判定：`verdictOf(entry,outcome,lastActivityAtMs,nowMs)`（`collector/verdict.ts:57-79`）：
  1. `expectStatus` 不适用于 N1；
  2. `!outcome.ok` → 查冻结六条（FAILED/UNKNOWN）；
  3. `outcome.ok` 且 `T_idle_ms === null` → `ACTIVE`（KRL-HEALTH 即此路径，`registry.json:31` `T_idle_ms:null`）；
  4. `outcome.ok` 且 `T_idle_ms` 非空：`lastActivityAtMs === null` 或 `nowMs - lastActivityAtMs > 10000` → `IDLE`，否则 `ACTIVE`。
- 活动源：`runProbe` 取 `this.activityAt.get(member)`（`orchestrator.ts:1209-1211`）。BRG 唯一 `noteActivity('BRG')` 调用点在 `appendKernelEvent`（`orchestrator.ts:989-992`），其上游是 cherry `globalEventStream.tap(event => appendKernelEvent(...))`（`blackbox/index.ts:346-349`）。**桥的 HTTP 请求、N1 自身探活、面板 getSnapshot、渲染层上报均不注 BRG**（getSnapshot/renderReport 注的是 `RND`，`blackbox/index.ts:388,393,409`；watcher 帧注 `WCH`，`orchestrator.ts:783-784`）。
- 语义后果：**BRG 的 ACTIVE/IDLE 实为「过去 10s 是否有核 SSE 事件流经」的代理**；N1 返回 200 只保证它不落 FAILED/UNKNOWN，不保证 ACTIVE。KRL-HEALTH 因 `T_idle_ms:null`，只要 `/api/health` 200 恒 `ACTIVE` ——同一快照出现 `KRL=ACTIVE, BRG=IDLE` 是冻结契约 + 活动源不对称的直接结果。

### 2.2 Live 实测（2026-12-16 21:03–21:12 采样）

| 源 | 实测 |
|---|---|
| `GET 127.0.0.1:8770/healthz` | **200**，延迟 3.5–38.8ms（多次采样，远低于 N1 300ms）；`pid=40472`；`uptimeMs≈2,302,734`；`kernelChannel=up`；`kernelChannelSource=kernel_channel`；`kernelChannelAgeMs` 实测 48–2512ms；`kernel_backend` 多数 `state=up,health=true`，短窗内出现 `state=unknown,health=null`（5s cached-health TTL 过期，随后恢复；见 §2.3）；`bridgeCounters`：`accepted=748,rejected=0,queueDepth=0,queueDepthMax=1,workerBusy=0,workerCapacity=24,sseWriteFailures=0,sseWriteDrops=0,sseDeltaDrops=0,sseClientBusy=2,sseClientCapacity=48,listenBacklog=128`；`f34_guard.alive=true/fresh=true/heartbeatAgeMs≈81`。 |
| `GET 127.0.0.1:23336/healthz`（核） | **200**，4.2ms；`ok=true,role=executor,pid=12816,ready=true`；`pool.shards[0]={pid:9052,sessions_active:2,sessions_total:7,health:"healthy"}`。 |
| `GET 127.0.0.1:8770/api/session/status` | **200** `{"data":[]}`（桥 busy 集为空）。 |
| `GET 127.0.0.1:8770/api/blackbox/units` | **200**：`U0 lastActivityAtMs=1797426246925`、`U1=1797423944948`、`U2=1797425831361`（仅 U0/U1/U2；与 ring moduleMatrix 同源）。 |
| `GET 127.0.0.1:8770/api/blackbox/pending` | **200**：**172 条**；按 48h 新鲜窗统计 **6 条**（`anyaforger-full-wiring-20261215-01-stateview` 等，updatedAt 2026-12-15T20:00，距今≈25.1h）；其余 166 条为 8 月～12-08 陈账。ring 最新 `governance.pendingCount=6`、`pendingList.length=6` 完全一致。 |
| `GET 127.0.0.1:8770/api/blackbox/ledger-tail?n=5` | 200（121.5ms），seq 12452–12456；ring 消费侧展示最近账本摘要（N3），非本次焦点。 |

### 2.3 Ring 历史窗口统计（240 帧，30s/帧，旧 19:08:41 → 新 21:08:21；含 20:25:46 新栈重启）

- 全窗（240 帧，跨多栈）：`BRG` = `IDLE 208 / ACTIVE 32`（**IDLE 86.7%**）；`KRL` = `ACTIVE 239 / FAILED 1`；`APP=ACTIVE 240`；`RND=ACTIVE 240`；`WCH=ACTIVE 117 / ABSENT 123`；`DEV=ABSENT 232 / UNKNOWN 8`。
- 最新栈（启动 20:25:46，85 帧）：`BRG` = `IDLE 64 / ACTIVE 21`（IDLE 75.3%）；`KRL=ACTIVE 85/85`；`WCH=ACTIVE 50 / ABSENT 26`（watcher 宿主未建/未启用期 ABSENT，建后 ACTIVE；`enabledWhen watcher_host_enabled===true`）；`BRG kernelChannel=up 85/85`；`checkedAge`（ring 采样时刻 − `kernelCheckedAtMs`）0.18–2.6s，**从未 stale**。
- `BRG kernel_backend` 最新栈 85 帧：`up/true 78`、`unknown/None 7`（8.2%；其中 1 帧 BRG 仍 ACTIVE、6 帧 IDLE）；全窗 `up/true 218`、`unknown/None 22`（9.2%）。健康 `cached_only` TTL 过期会被如实显 `unknown`（不是误报 down；`u0_http_bridge.py:4571-4594` `kernel_backend_healthz_block` 明确只读缓存不探测，缺失=unknown）。live 0.5s 连续采样也复现 `up → unknown → up` 短抖（21:05:39–21:05:40）。
- `BRG` 状态迁移与核事件 seq 的对应（新栈）：
  - `IDLE 20:26:51→20:32:51` 期间 `seqCursor=103` 不变；`20:33:21` 跳 `103→820` → `ACTIVE`；随后 `20:33:51` 回 `IDLE`（seq 820）。
  - `20:36:21` `seq 827→2260` → `ACTIVE`；`20:43:51` 至 `20:44:21` 后 etc 均随 seq 突发对齐。
  - `20:49:51→20:56:21` IDLE（seq 2875→2900 仅零星），`20:56:51` ACTIVE（2900→2913）；`20:57:21` 起 IDLE，至最新 `21:08:21` `seqCursor=2920` 长期不变 → BRG IDLE。
- 结论（判定：**PASS，探针真实 + 语义符合设计**）：BRG=IDLE 是「N1 健康应答 200 + 过去 10s 无核 SSE 事件」的必然结果；不是桥探活失败，也不是缓存陈旧，更不是 blackbox 把桥误判为死。`kernelChannel` 与 ring 的 `build.stale=false`、`distMd5` 匹配当前 dist（`7b28bc8b99428585cc5a140b68b9ddf6`）排除旧代码/陈旧快照因素。

---

## 三、其他真相面对应与边界

### 3.1 已对齐（PASS）

| 事实 | Blackbox/ring（21:03–21:08 帧） | 独立源 | 判定 |
|---|---|---|---|
| 会话全量 | `sessionRing.totalCount=1742`（`omittedCount=1712`，窗口 30 行） | `agents.db` `sessions` 总行 1765，非空 `agent_session_id` **1742**（空串遗留 23 行被过滤） | 对齐 |
| 会话来源 | ring 行 `source` 来自 `agents.db.sessions.source`（`delegation 418 / governance 17 / user 1330` 分布） | DB 同列统计一致 | 对齐 |
| 活跃计数 | `activeCount=0`；面板 30 行皆 `idle` | 桥 `/api/session/status` = `[]`；cherry `sessionRelay.listActiveKernelSessionIds()` = `[...activeTurns]`（`EurekaAgentService.ts:4924-4927`），当前无在飞轮 | 对齐 |
| 待裁决 | `governance.pendingCount=6`，`pendingList` 6 条（48h 新鲜窗过滤，`cadence.ts:78-91`；`orchestrator.ts:596-603`） | 桥 `/api/blackbox/pending` 172 条中新鲜 6 条 | 对齐（陈账 166 被设计性过滤，非丢失） |
| 模块单位 | ring U0/U1/U2 与 live units 一致；U3/U6 `UNKNOWN/not_instrumented`；U4/U5 `UNKNOWN/no_truth_surface_yet`；U7/U5p `ABSENT/enabledWhen=S5 首次启用`；M8/M9/HSG/CUI 在场 | 桥 `/api/blackbox/units` 只返回 U0/U1/U2（未自报 = 不出现；`u0_http_bridge.py:4819` 注释） | 对齐（非伪绿，诚实缺席） |
| 事件通道 | `eventTail.channelAlive=true`（240/240 ring 帧），`seqCursor=2920`，`droppedCount=548`，`visible=200` | cherry `globalEventStream.isConnected`（`blackbox/index.ts:201`） | 对齐 |
| 渲染层上报 | `rendererProbe.reportAgeMs=481–837ms`，`pulseAgeMs=512–513ms`，`lineState=continuous` | 常驻 pulse 500ms + 1Hz renderReport（`blackboxHost.ts:189-284`）；`chainLine.state` 在 snapshot 由渲染层上报回填（`orchestrator.ts:1390-1394`） | 对齐 |
| 快照时效 / 代码锚 | 最新 ring `capturedAtMs` 21:08:21（每 30s），`meta.distMd5.blackbox=7b28bc8b…` = 当前 `dist/index.js`；cherry `out/main/index.js` mtime 2026-12-16 20:24:46；live 栈 20:25:46 启动 | 当前活动栈已加载 12-15/12-16 构建；ring 240 份已生效（`RING_KEEP=240`，`blackbox/index.ts:457-493`） | 对齐 |

### 3.2 未对齐 / 边界（GAP / UNDECIDABLE）

1. **`selfState.blackboxOnline` 不是活体探针证据**：编排器 `buildSnapshot` 直接写 `{blackboxOnline: true}`（`orchestrator.ts:1432`），240/240 ring 帧恒 `true`；无任何路径置 `false`。契约说 false 时面板须显 OFFLINE（`snapshot.schema.json:501`），但当前该字段不能证伪；若 blackbox 崩溃则根本无快照/无 ring 帧（只能从"快照停止更新"旁证）。**结论：该字段不可当 liveness 真相（UNDECIDABLE / 退化常量）**。
2. **kernel `/session/status` 与 blackbox `activeCount` 的分叉**：核 `/session/status` 当前返回 **362** 条，`type` 全 `idle`，但 `lifecycle` 计：`completed 164 / starting 137 / interrupted 40 / failed 14 / running 7`；7 个 `lifecycle=running` 的 id（如 `ses_slfjqb…`、`ses_lhhz…`）对应 `agents.db` 中 12-13 / 12-16 09:53 的旧会话行。桥 `/api/session/status` 返回 `[]`（busy 集），cherry `activeTurns` 为空 → blackbox `activeCount=0` 与 cherry/桥一致，但与核状态表 `lifecycle=running` 不一致。**归因：核状态面存在陈旧 running/starting 记录，或桥 busy 投影只看 `type=busy`；非 blackbox 伪造**，是否修在核/桥 owner，blackbox 目前只能如实投影 cherry 活跃轮。
3. **健康 `kernel_backend` 的短抖 unknown**：bridge `/healthz` 的 `kernel_backend` 读 `kernel_backend_info(cached_only=True)`（`u0_http_bridge.py:4571-4594`），5s 缓存过期且无新核请求时 `state=unknown/health=null`；ring 9.2%（22/240）帧如此，live 0.5s 采样可见 1–2s 闪断。**不是 down，也不影响 `kernelChannel=up`**（顶层通道由 `effective_kernel_channel_block` 用 `KERNEL_CHANNEL_STALE_MS=60s` + backend 佐证判，`u0_http_bridge.py:4522-4568`）。但面板 BRG extras 会间歇出现 `backend state=unknown health=null`，容易被误读成故障。
4. **桥 `/healthz` 的 `comm` 块**显示 `bridge_to_kernel state=unknown reason=kernel_channel:up;unwired`、`transport_health state=abnormal reason=no_transport_sample`（`u0_http_bridge.py:4455-4517` 设计为无真实采样时不伪报 healthy）；blackbox 面板不消费该块，但导出包/ring 里存在，属诊断边界而非面板误报。
5. **WCH 初始 ABSENT**：新栈前 26/85 帧 WCH=ABSENT（`enabledWhen watcher_host_enabled===true`，`idePanelService.getWatcherHealthSnapshot()===null`），之后 watcher 宿主建立即 ACTIVE（heartbeat seq 709+）。属契约 enabledWhen 正常语义，非故障。

### 3.3 真相源边界（「黑盒是否是真相源」）

- **是「观测/读模型」而非 canonical 真相源**：模块10 自述「仅观察/非关键路径/不构成死亡证据源」（`20261215_模块10_黑盒canonical词汇对齐.md`；`BLACKBOX_NON_CRITICAL_PATH=true` / `BLACKBOX_IS_DEATH_EVIDENCE_SOURCE=false`）；`SessionStatus`/`FiveState` 是观测词表，不是 canonical 四轴 lifecycle（`types.ts` 映射声明）。
- 它对齐的是**被观测面的实时读数**：N1 healthz（桥 liveness）、N5/N6/WCH 内部探针、N2 `/api/blackbox/units`、N3 账本、N4 pending、cherry `SessionService` + `sessionRelay` + `gateEvaluator` + `globalEventStream`。会话总数/pending/units/healthz 已逐项对上独立源（§3.1）；其「IDLE」只是活动窗判定，不是存活判定。
- 它**不承载**：核 canonical 四轴终态、治理裁决权重、判死/终止、长期状态历史（ring 仅约 2h 因 240×30s；此前 12-15 前为 10 帧≈5min，本审计时 12-15 修复已生效为 240 帧）。`selfState.blackboxOnline` 为常量占位，不能作为独立存活凭据。

---

## 四、契约归属与候选修法

### 4.1 哪些是冻结契约 / 哪些是实现

| 项 | 属性 | 证据 |
|---|---|---|
| N1 = `GET {bridgeBase}/healthz`、`timeoutMs=300`、`T_idle_ms=10000`、`verdictRules`、`chainSegment=3` | **冻结契约**（probes 1.4.0；schema 逐字段 const） | `probes.schema.json:71`；`probes.registry.json:24` |
| KRL-HEALTH `T_idle_ms=null` | **冻结契约** | `probes.schema.json:78`；`probes.registry.json:31` |
| 五态词表 `ACTIVE/IDLE/ABSENT/UNKNOWN/FAILED`、面①压缩 `present=['ACTIVE','IDLE']` | **冻结契约** | `probes.schema.json:45-46,110`；`probes.registry.json:47`；`snapshot.schema.json:522` |
| 面③标签固定「五态原名」 | 设计/实现约束（`compress.ts:45-51` + 单测 `panelModel.test.ts:332-336`；非 probes schema 强制的英文字面） | `compress.ts:44-51`；`compress.test.ts`；`panelModel.test.ts` |
| BRG 活动注入只来自 `appendKernelEvent`（核 SSE） | **实现**（契约未声明活动源） | `orchestrator.ts:989-992`；`blackbox/index.ts:346-349` |
| BRG extras（channel/checked/backend/build） | **实现/展示层**（2026-12-15 修复；不改契约字段，snapshot `detail` additionalProperties=true） | `panelModel.ts:231-271`；`snapshot.schema.json:526-530`；`20261215_模块10_blackbox判别与历史窗口修复.md` |
| `selfState.blackboxOnline` 恒 true | 实现退化（契约期望可 false，但当前无写入路径） | `orchestrator.ts:1432`；`snapshot.schema.json:501` |
| snapshot `ProcessBusRow.detail` 描述写「KRL/BRG = 探活延迟」但实现已放整段 healthz payload | 契约描述陈旧（additionalProperties 允许，不违反结构） | `snapshot.schema.json:526-530`；ring BRG `detail={data:{…healthz payload…}}` |

> 参证文档：`20261215_模块10_blackbox判别与历史窗口修复.md` §3 已登记 N1 300ms 超时与 BRG 状态迁移持久化待 s0601；`test_reports/incident_20261215_bridge/verify_blackbox.md` §2.3/§4 也认定「BRG 行仍可能 IDLE/ACTIVE，extras 增判别信息，不改五态」为已登记残差。该文档描述「KRL/BRG = 探活延迟」与现状不一致属已知口径滞后。

### 4.2 候选修法（按侵入度排序）

**A. 最小修（不改契约、no s0601；推荐先做）——只改模块10展示投影/文案**

1. 面板 A 区 BRG 行把状态语义说清楚：如 `· 空闲（在位未动）` 或在行首加 `在位` 徽标；`IDLE` 不单独裸露。（改 `panelModel.ts` / `verdictCopy.ts` / `lexicon.ts`；更新相应 panelModel/verdictCopy/lexicon 测试。）
2. 修可见性：把 `channel up / checked … / backend …` 移到 IDLE 之前或拆两行/挂 tooltip；或缩短为 `桥活·空闲 ch up 1s backend up`；保证 272/300px 列宽内先看到「桥活」再看到「空闲」。（改 `panelModel.ts` extras 文案/排序 + `BlackboxPanel.tsx` 行结构/面板布局；需跑模块10全量测试 + typecheck + build，并考虑浏览器测/活测。）
3. 面板 header/tooltip 明示：`ACTIVE/IDLE = 活动分界（近 10s 是否有核事件），不等于桥死活；桥死活看 N1 应答/channel`。可在 `panelModel`/`verdictCopy` 或 tooltip 实现，风险低。
4. 同时补 `selfState.blackboxOnline` 真实来源或注明其为占位（可选；改契约需谨慎——不改契约时至少文档标注）。
- 影响消费者：仅模块10 UI/导出文案；ring/snapshot 数据结构不变；cherry 主进程无需改；无 public/ 变更。风险：既有文案/快照断言（`verdictCopy.test.ts` 模板闭集、`panelModel.test.ts`、`lexicon.test.ts`）需同步更新；三面词表/面③「五态原名」纪律需与设计口径一致，建议只加中文注记不改英文态名。

**B. 实现级语义修（不改 `public/` 契约，但改运行期判定/活动源；需人类确认方向）**

- 方案 B1：把 BRG 活动源扩为「桥侧真实活动」（如 `bridgeCounters.accepted` 增量、非探针请求）而不是仅核 SSE 事件。优点：IDLE 更贴近"桥自身活动"；缺点：需要主进程获取桥计数（目前 N1 只 300ms 超时 + `ProbeOutcome.data` 已带回 bridgeCounters，可在 orchestrate 侧解析增量，或新增 N2 类似自报）→ 需改实现与测试；且「静默期桥无请求」仍 IDLE（合理）。
- 方案 B2：让 N1 成功本身注 BRG 活动（或直接令 BRG 走与 KRL 相同的 `T_idle_ms=null` 效果）→ 桥活即 ACTIVE、IDLE 不再出现；但这实质废弃 N1 的活动区分，属于**契约语义变更**（见 C），不应以实现绕过。

**C. 契约语义修（必须 s0601 + 人类批准，改 `public/schema/blackbox/**`）**

- 方案 C1：`probes.schema.json:71` 与 `probes.registry.json:24` 把 N1 `T_idle_ms` 由 `10000 → null`（对齐 KRL-HEALTH：桥 `/healthz` 200 即 ACTIVE）。后果：外头与面板均不再出现 BRG IDLE；桥 liveness 由 state 直接承载；代价 = 桥活动度不再在链/面板体现，且 `T_idle_ms` 是 thresholds 外的探针级 const，需同步版本号/CHANGELOG/契约测试/投影；`compressRange.present` 不用改（仍含 IDLE 供其他探针）。
- 方案 C2：新增独立 liveness/activity 字段（如 `ProcessBusRow.liveness` 或新探针/新态）→ 触碰 snapshot/probes schema 与版本化，改动面更大；不推荐短期。
- 方案 C3：仅同步 snapshot.schema 中 `detail` 描述（BRG/KRL 已带 healthz payload）——PATCH/文档同步，非行为变更；可与任一方案并行但非必须。

**建议排序**：先做 A（1–3）立即消解用户困惑；B1 作为可选增强需评估 N1 300ms 超时与 `bridgeCounters` 解析成本；C1 仅在人类明确要「桥不再显示 IDLE」时走 s0601。N1 300ms 超时（`probes.schema.json:71`）虽本次 live 未触发（实测 3.5–38.8ms，偶发 26–38ms 抖动仍 <300ms），仍属前批登记待裁决项。

---

## 五、证据索引与复算命令

### 5.1 代码证据（file:line）

- `cherry-studio-v1.9/src/main/services/blackbox/index.ts:201,346-349,386-410,457-493`：宿主注入、SSE tap→核事件、IPC 活动注入 `RND`、`RING_KEEP=240` 与 30s ring。
- `cherry-studio-v1.9/src/main/services/blackbox/runtime.ts:44-104`：pulse/chain 500ms 常驻 + panel 500ms 可见性闸门。
- `cherry-studio-v1.9/src/main/services/blackbox/handlers.ts` / `executors.ts:35-78`：N1 HTTP 执行体（300ms timeout；ok=200+JSON）。
- `cherry-studio-v1.9/src/renderer/src/pages/agents/blackboxHost.ts:110-126,144-162,189-284`：帧源装配、面板订阅、1Hz renderReport。
- `modules/模块10_黑盒真相感知/src/collector/orchestrator.ts:759-762,783-784,989-992,1202-1228,1232-1289,1371-1434,1548-1569`：活动注入、probe 判定、链帧、快照、selfState 硬编码。
- `modules/模块10_黑盒真相感知/src/collector/verdict.ts:57-79`：ACTIVE/IDLE/FAILED/UNKNOWN 判定。
- `modules/模块10_黑盒真相感知/src/shared/compress.ts:25-58`：三面映射与 `compress`。
- `modules/模块10_黑盒真相感知/src/shared/verdictCopy.ts:131-186`：链/区判词与计数（ACTIVE+IDLE 计为在位）。
- `modules/模块10_黑盒真相感知/src/ui/chainModel.ts:140-157`、`BlackboxChain.tsx:64-68,143-200`：链节点视觉/warm/tooltip。
- `modules/模块10_黑盒真相感知/src/ui/panelModel.ts:50-69,222-306,379-441,490-560`：面③标记/标签、BRG extras、视图投影、缓存。
- `modules/模块10_黑盒真相感知/src/ui/BlackboxPanel.tsx:293,416-434`、`panelLayout.ts:28,34,39`：单行渲染与列宽（裁切推断依据）。
- `modules/模块0_核适配层/u0_http_bridge.py:4522-4568,4571-4594,4455-4517,10667-10826,10910-10936`：healthz 护栏/backend 缓存读、comm、N1–N4 路由实现。
- `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:4924-4927`：`listActiveKernelSessionIds` = 主进程 `activeTurns`。
- 契约：`public/schema/blackbox/probes.schema.json:45-46,71,78,110,189`；`public/schema/blackbox/probes.registry.json:24,31,47`；`public/schema/blackbox/snapshot.schema.json:56,64,501,516-530`。
- 参考档：`.trae/documents/20261215_模块10_blackbox判别与历史窗口修复.md`；`test_reports/incident_20261215_bridge/verify_blackbox.md`；`.trae/documents/20261215_模块10_黑盒canonical词汇对齐.md`；`.trae/documents/20260915_模块10_BlackBox真相感知系统规划_oc_ds.md` §2.1/§4.4/§5.2/§5.3。

### 5.2 实时/快照复算结果（关键数字）

- ring：240 帧（19:08:41→21:08:21，30s/帧）；全窗 BRG `IDLE 208 / ACTIVE 32`；新栈 85 帧 `IDLE 64 / ACTIVE 21`；`kernelChannel up 85/85`；`kernel_backend up/true 78 / unknown/None 7`；`checkedAge 0.18–2.6s`；`KRL ACTIVE 85/85`；`eventTail.channelAlive true 240/240`；`selfState.blackboxOnline true 240/240`。
- live bridge 8770 `/healthz` 200；pid 40472；uptime 2,302,734ms；`kernelChannel=up`；`kernel_backend` 多数 up/true、短时 unknown/None；`bridgeCounters accepted=748,rejected=0,sseWriteFailures=0,sseDrops=0`；`f34_guard alive/fresh=true`。
- live kernel 23336 `/healthz` 200，pid 12816，ready；`/session/status`: 362 条，lifecycle `{completed:164, starting:137, interrupted:40, failed:14, running:7}`；bridge `/api/session/status` `[]`。
- live pending 172 总 / 6 新鲜（48h）= ring `pendingCount` 6；DB `sessions` 1765 行 / 非空 agent_session_id 1742 = ring `totalCount` 1742。
- 对最新 ring 帧用 `dist/index.cjs` 只读复算 `projectPanelView`：BRG 行输出 `state:'IDLE', label:'IDLE', mark.fill:null/border:'solid', latencyMs:3, extras:['channel up','checked 1s ago','backend state=unknown health=null']`；A 区标题 `5/6 有应答 · 最慢 3ms（桥）`。
- 复算脚本（临时，非正式证据入口）：`%TEMP%/opencode/audit_bb.py`、`audit_bb2.py`（只读 ring/HTTP/sqlite；本次未跑测试、未写业务/契约文件）。

### 5.3 未闭合 / 未判定项

1. **DOM/像素级验证未做**：无法确认用户当时看到的面板版本/宽度/是否 FULL 模式、extras 是否被裁切；「用户只看到 idle」依据 live dist 复算 + 行宽静态几何（高置信推断，未截图取像素）。建议在人类活测窗口用 CDP 截图/可访问性树补证（本审计只读，未触 live 栈）。
2. **`selfState.blackboxOnline` 的真实失败面**：当前无 false 写入路径，是否补独立 heartbeat 或文档标注为占位需 owner 决定。
3. **kernel `lifecycle=running 7` / `starting 137` 的语义归属**：核状态表陈旧/半开记录与 cherry 活跃口径差异，需核/桥 owner 裁定是否属待清理状态，不是 blackbox 显示层修复范围。
4. **N1 300ms 超时 / BRG 状态迁移持久化**：沿用 12-15 登记为待 s0601/人类批准残差（本审计未改）。
5. **BRG 活动源定义**（核 SSE 事件 vs 桥自身请求）未在契约成文；是否扩活动源需产品/主线程裁决，避免以实现悄悄改语义。

---

## 六、最终回答（给主线程/人类）

- **blackbox 现在是否对应真相源？** 作为「观测/读模型」，其对被观测面的实时读数**基本对应**：桥 `/healthz` 200、核健康、会话总数（1742）、pending 新鲜数（6）、模块 units、事件通道、renderer 上报均与独立源吻合，且活跃栈加载的是最新 dist（`7b28bc8b…`）。
- **为什么外头看桥健在、点进 panel 显示 idle？** 不是 blackbox 数据分叉：外头链把同一 `IDLE` 按面①压成「在位」（设计上 ACTIVE/IDLE 都是在位，仅余温表示近 400ms 活动）；面板面③保留五态原名 `IDLE`。而 BRG 的 ACTIVE/IDLE 实际由「近 10s 是否有核 SSE 事件」决定（N1 `T_idle_ms=10000` 冻结），桥 `/healthz` 200 只保证不是 FAILED/UNKNOWN。面板 12-15 已加 `channel up / backend` extras，但右栏 272px 单行布局会把它们裁掉，肉眼只剩 `IDLE`。
- **该不该修？** 建议修：先做**不改契约的展示修**（把 IDLE 标成「在位·空闲」或前置 visible 的 `channel up`/拆行/tooltip 解释活动 vs liveness），更新模块10测试与构建；若产品要求桥「健在即 ACTIVE」或跨 restart 保留状态/新增字段，再走 **s0601** 改 N1 `T_idle_ms` 或 schema。不建议静默用实现绕过契约语义。
