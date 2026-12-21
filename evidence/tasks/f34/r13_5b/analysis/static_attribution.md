# R13.5b · A 静态归因（只读 / 台账式）

> 叶身份：R13.5b 静态归因叶（非中层）。只写 `test_reports/f34/r13_5b/analysis/**` 与 `.../a0_static/**`。
> 加载：`popper-sword`（骨架）+ `popper-sword-coding`（域）+ `G0-zero-mask-meta-discipline-ritual`（lelouch，叶执行）。
> 探测模式纪律：本文件只产**异常候选**；三值判定，不自批闭合。所有 file:line 为当前工作区原文。
> 结论口径：`PASS` / `FAIL` / `BLOCKED` / `UNDECIDABLE`。本文件**不含**任何产品红/绿结论。

---

## 0. 观测面自检（先建观测，再谈判定）

| 观测面 | 落点 | 是否可采 | 证据 |
|---|---|---|---|
| 停止链预检腿耗时 | `f02R9b('pf_*' / 'kind_*' / 'truth_*')`，env `EUREKA_F02R9B_INSTRUMENT=1` | 可（默认 OFF） | `EurekaAgentService.ts:167-176` |
| 确认轮询耗时 | `f02R9b('confirm_poll_*' / 'wake_*')` | 可（同上） | `:5663-5680` |
| 渲染分段 | `window.__f02m`（stage→id→epoch ms），env `__eureka_f02_instrument=true` | 可（已有 21 例实采） | `cherry .../services/subagent/f02Probe.ts:32-42` |
| 核 busy 全集 | 桥 `GET /api/session/status` / 核 `GET /session/status` | 可 | `u0_http_bridge.py:3410-3428`；`u0_kernel_adapter.py:1782-1804` |
| U0 中止确认 | `/healthz.kernel_timing`（`A_main_kernel` 快照） | 可（strict 后端才写） | `u0_http_bridge.py:2589`；`u0_kernel_adapter.py:556-620` |
| A0 静态 D_commit/D_DOM/D_paint | `window.__a0`（in-page benchmark） | 可（n=100 ×3 变体，见 §D） | `r13_5b/a0_static/main.tsx` |

器械自检：A0 三变体均过 `anchor_hits>0 / total_nodes>0 / profiler_commits>0`（prod 例外见 §D-3），见
`a0_static/raw/*/last_run.json`。live 21 例的器械自检由既有探针负责（`out/.../timeline.json` `judge.selfcheck`）。

---

## A1. cherry 停止链：`EurekaAgentService.ts`（候选耗时来源）

### A1-1 `shouldShortCircuitTaskStop`（三腿，`:5049-5122`）

| 环节 | 代码事实 | 候选耗时来源 | 证据 | 置信 | 可判 |
|---|---|---|---|---|---|
| 腿① `readChildOriginKind` | 本地 `agents.db` 两次读：`getKernelSessionMapping` + `getSession().configuration.kind` | **本地 DB（SQLite）** | `:4983-5005`；超时 `STOP_PRECHECK_KIND_TIMEOUT_MS=500ms` `:152-154` | 高 | ✅ 可判（实测 kind p50 4ms） |
| 腿② 治理记录 | `GET {bridge}/api/governance/child/:sid/status`（用 **kernel** sid） | **桥 HTTP**（→ 治理账本查询） | `:5069-5078`；`GOVERNANCE_HTTP_TIMEOUT_MS=5s` `:130`；腿超时 `STOP_PRECHECK_LEG_TIMEOUT_MS=1500ms` `:157` | 高 | ✅ 可判（实测 gov p50 3ms，max 59ms） |
| 腿③ `settleTaskChildFromKernelTruth` | ①协调器内存态 ②busy 全集 ③父 task-part 守卫 | **桥 HTTP** + **本地 DB** + 父消息 HTTP（15s TTL） | `:4463-4550`；`:4483-4496`；`:4503`；`:4524` | 高 | ✅ 可判（实测 truth p50 30ms，max 78ms；其中 busy 腿 p50 29.5ms） |
| 腿①②③编排 | 腿①门控先跑，②③ `Promise.all` + 各腿独立超时 | 无额外 | `:5053-5109`；`precheckLegWithTimeout` `:5013-5027` | 高 | ✅ |
| 去重 | 停止周期内同子复用（默认 8s 周期） | 省外呼 | `:5152-5176`；`STOP_PRECHECK_DEDUP_MS=8000` `:207-215` | 高 | ✅ |

实测（n=21，`analysis/marks_recompute.json` 同源 `out/.../timeline.json`；汇总文件 `analysis/per_sample_r135b.json`）：
`preflight` p50 35ms（min 8 / max 85），三腿中 **truth 腿（=桥 busy 全集）为最大项**；gov 腿在 case2 出现 59ms 单点。

### A1-2 `getKernelBusySessionIdsSingleFlight` / `getKernelBusySessionIds`（`:4236-4275`）

| 项 | 事实 | 候选耗时 | 证据 |
|---|---|---|---|
| 端点 | 桥 `GET /api/session/status`，超时 5s | 桥 HTTP + 核全量枚举 | `:4240-4242` |
| 单飞 | 只合并并发在途，**无 TTL** | 并发时省一次 RTT | `:4267-4275`（注释 `:4260-4265`） |
| 桥侧缓存 | 桥 `_coalesced_read("session-status")`，**TTL 默认 500ms**；成功 list 才缓存 | **可返回 ≤500ms 陈旧快照**（延迟不增，准确度降） | `u0_http_bridge.py:3417-3427`；`u0_capacity_params.py:149` |
| 下游核 | `fetch_busy_session_ids` → 核 `GET /session/status`，`type != "idle"` 即 busy | **核全量会话枚举**（见 A2） | `u0_kernel_adapter.py:1782-1804` |
| 播种 mirror | 每次成功即 `seedKernelBusyMirrorFrom(ids)` | 顺带动作，无新增 fetch | `:4251`；`:4081-4093` |

### A1-3 `probeKernelBusyNearRealTime`（`:4100-4132`）

| 分支 | 条件 | 耗时来源 | 证据 |
|---|---|---|---|
| fast | `STOP_BUSY_PUSH=on`（默认）∧ `mirror.ready` ∧ `age ≤ STOP_BUSY_MIRROR_MAX_AGE_MS=1200ms` | **纯内存 Set**（无 HTTP、无 sleep） | `:4102-4111`；`:3970-3981` |
| fallback | 未就绪 / 过期 / 断连 | **桥 HTTP（coalesced，120ms TTL）** | `:4113-4124`；`STOP_BUSY_COALESCE_MS=120` `:203-206` |
| unknown | fetch 抛错 | 无证据（≠已停） | `:4125-4131` |

### A1-4 `applyKernelBusyMirrorEvent`（`:4057-4078`）

| 项 | 事实 | 候选耗时 | 证据 |
|---|---|---|---|
| 事件面 | 仅核原生 `session.status`（busy/retry→busy，idle→idle，其余忽略） | **SSE 事件投递 + 同步 Set 增删**（µs 级） | `:4056-4066` |
| seed 窗口 | `kernelBusyMirrorSeeding` 期间的增量入 `pendingDeltas`，seed 后叠加 | 无 | `:4067-4072`；`:4084-4088` |
| 唤醒 | `notifyKernelBusyMirrorWaiters(sid)` → `waitForKernelBusyChange`（≤250ms 上限） | 只作唤醒信号，不作 idle 证据 | `:4006-4010`；`:4012-4039`；`STOP_MIRROR_WAKE_MAX_TIMEOUT_MS=250` `:3996` |
| 实测 | `bridge_to_mirror_event` p50 5.84ms（n=22，**7 例为负** ⇒ 两进程时钟不同源，负值不可用）；`mirror_idle_to_main_poll` p50 2 拍 | — | `analysis/per_sample_r135b.json` |

> 时钟口径告警：`post_idle_est` / `bridge_to_mirror_event` / `idle_to_main_poll` 有负值（各 6~7/22），
> 说明这些派生量混用了主进程 `Date.now` 与渲染层 `timeOrigin+now`，**其绝对值不可作为结论**（只可作方向）。

### A1-5 `settleTaskChildFromKernelTruth`（`:4463-4550`）

| 分支 | 触发条件 | 返回 | 耗时来源 | 证据 |
|---|---|---|---|---|
| 关开关 | `EUREKA_TASK_CHILD_KERNEL_RECONCILE=off/0/false` | `null` | — | `:4316-4318`；`:4467` |
| 可信门 | 非 `ses_*` 且映射未命中 | `null`（fail-closed） | 本地 DB | `:4470-4481` |
| ① 协调器 | `getStatus().state ∈ {succeeded,failed}` | 终态 | **内存** | `:4482-4496` |
| ② busy 含 | `busyIds.includes(sid)` | `running` | **桥 HTTP**（单飞） | `:4503-4513` |
| ③ 父守卫 | `settleFromParentTaskPart`：子行 `parent_session_id` + `created_at` 宽限窗 180s + 父消息 task part | `running/failed/succeeded/null` | **本地 DB ×2 + 父消息 HTTP（15s TTL / 单飞）** | `:4389-4437`；`:4331`；`:4338-4368` |
| ④ 失败 | busy 不可达/形状非法 | `KERNEL_UNREACHABLE`（fail-closed） | — | `:4539-4548` |

### A1-6 `stopGovernanceChild` 的 confirm 轮询（`:5599-5803`）

| 项 | 事实 | 候选耗时 | 证据 |
|---|---|---|---|
| 短路判定 | `shouldShortCircuitTaskStopDeduped` 后分两臂 | 见 A1-1 | `:5681` |
| 短路臂 | 协调器 `stop()`：`interrupt=interruptKernelSessionById`（失败单发重试，退避 250ms） | **桥 HTTP** `POST /api/session/:sid/interrupt` | `:5688-5705`；`:4906-4913`；`:142-144` |
| 非短路臂 | `interruptGovernanceChildConfirmed` → 桥治理端点；`unknown` 再走会话流端点回收 | **桥 HTTP ×1~2** | `:5707-5743`；`:4679-4702` |
| 节奏 | `confirmIntervalMs=50` × `confirmAttempts=40`（睡眠预算 2000ms） | 轮询尾 | `:164-165`；`:5703-5704` |
| 每拍证据源 | `stopPollBusy = probeKernelBusyNearRealTime`（mirror 快路径 / coalesced 回退） | 内存 / 桥 HTTP | `:5663-5671` |
| 拍间等待 | `waitForChange`（≤250ms）与 50ms sleep 竞速；唤醒不参与判定 | 事件循环 | `ChildSessionCoordinator.ts:302-323` |
| 结算 | 仅 `probe === false` 才 `failed(human_aborted)` / `cancelled`；`unknown` 轮满落 `unknown` | — | `ChildSessionCoordinator.ts:233-251` |

**A1 判定**：停止链环节**全部可判**（`PASS` 作为「可归因」判定）。热项顺序（n=21）：
`truth(=桥 busy 全集) > preflight 总量 > gov > kind`；确认轮询尾由 mirror 快路径吸收（fallback 时才落 coalesced）。
风险候选（未证伪）：桥 `session-status` 500ms 读合并 TTL 会把「已 idle」延迟到下一拍可见（最坏 ≈500ms），
与 `STOP_CONFIRM_INTERVAL_MS=50` 的细粒度设计**语义不匹配**——是否真实发生需 fallback 臂专项观测（当前 21 例以 fast 路径为主）。

---

## A2. prokaryon 的 `/session/status` 是**全量**还是活跃集？

**结论：全量会话枚举（不是活跃集）。** 判定为 `PASS`（有 file:line 直接证据）。

| 层 | 事实 | 证据 |
|---|---|---|
| 核路由 | `GET /session/status` → `_opencode_session_status(app.service)` | `modules/模块i_EurekaProkaryon/session/http_api.py:392-395` |
| 实现 | 翻页累加 `service.list_sessions(cursor, 200, None)`，**最多 20 页 × 200 行**；逐行 `state=='busy' → busy`，否则 `idle` | `http_api.py:127-151`（尤其 `:135` 有界页数、`:150` 映射） |
| `list_sessions` | 先 `discover_shard_sessions()`，再 `[meta.list_row() for meta in self._meta.values()]`，按 `created_at_ms` 降序游标分页 | `session/router.py:454-479`（`:460-462`） |
| 语义 | **终态/空闲一律 `idle` 但仍占据结果集**（不是活跃集） | `http_api.py:131`、`:150` |
| U0 判读 | `fetch_busy_session_ids` 只保留 `type != "idle"`（即从全量集合中筛活跃） | `u0_kernel_adapter.py:1799-1804` |
| 与 opencode 差异 | opencode `/session/status` = 核内**状态表**（只含有状态的会话）；prokaryon = **全表投影** | 对照 `fetch_session_busy` 注释 `u0_kernel_adapter.py:1753-1779` |

⇒ prokaryon 的 `busy` 命中成本随**会话总数**增长（分页 + `discover_shard_sessions` + 排序），
而 opencode 为常数级状态表查询。**这是 F34 `A_main_kernel` / 停止链 busy 腿与 F701 M1 不可比的机制性根因之一**
（F701 M1 不查该端点，见 `f701_matrix.md`）。

### A2b `A_main_kernel`（`u0_kernel_adapter.py:1365-1439`）

| 项 | 事实 | 证据 |
|---|---|---|
| t_interrupt_request | abort **POST 之前**取 `time()*1000` | `:1391-1393` |
| 确认来源① | 核 abort 响应 `confirmedAt` ⇒ `confirm_source='abort_response'`，**不再发请求**（opencode 路径逐字不变） | `:1400-1407` |
| 确认来源② | `_is_strict_backend()`（= prokaryon）无 `confirmedAt` ⇒ **有界轮询 `fetch_session_busy`**（deadline 5s / 间隔 50ms，无 sleep 撞概率） | `:1408-1425`；常量 `:190-194` |
| t_idle_confirmed | `status_poll` 命中非 busy 的时刻（epoch ms） | `:1417-1419` |
| 快照读回 | `/healthz.kernel_timing` 的 `{metric,last,count,sumMs}` | `u0_http_bridge.py:2589-2600` |
| 关键 | prokaryon 轮询走**核直连** `/session/status`（不经桥 ⇒ 无 500ms 读合并），但仍是**全量枚举** | `:1766` |

---

## A3. 渲染侧：`store → commit` 的可分解子段与 D_DOM 候选

### A3-1 插桩点（file:line）

| 子段 | mark | 落点 | 语义 |
|---|---|---|---|
| store_pre / store_post | `f02Mark` | `cherry .../subagent/clusterTerminalFactsStore.ts:286`、`:293`（每事件一次） | `setFacts` 前后（`:247-248` 先 `evt`+`f02SetTerm`） |
| render_start | `f02Mark('render_start')` | `renderer .../ClusterTreeTrigger.tsx:1150`（组件体首行） | **只覆盖 PanelHost 自身函数体** |
| render_end | `f02Mark('render_end')` | `ClusterTreeTrigger.tsx:1693`（函数体末尾） | 同上（不含子树 render） |
| iso_start / iso_end | `r12Mark` | `modules/模块12/src/view/ClusterTreeIso.tsx:242` / `:596` | Iso 组件体 |
| iso layout | `r12Mark('iso_layout')` | `ClusterTreeIso.tsx:370-374`（`useLayoutEffect`） | **commit 内**（layout 相） |
| label_start / label_end | `r12Mark` | `LabelLayer.tsx:602` / `:932` | LabelLayer 组件体（含 `solveRenderedLabels`，定义 `:265`） |
| label layout | `r12Mark('label_layout')` | `LabelLayer.tsx:809-823`（`useLayoutEffect`，deps `[followMeasureKey,camera,viewport]`） | **commit 内**：逐标签 `getBoundingClientRect` |
| commit | `f02Mark('commit')` | `ClusterTreeTrigger.tsx:1604-1608`（`useLayoutEffect([vm,rootSessionId])`） | 父级 layout 相末点 |
| paint | `f02Mark('paint')` | `ClusterTreeTrigger.tsx:1609-1612`（**第 2 个 rAF**） | commit 后两帧 |
| settle | `f02Mark('settle')` | `cherry .../subagent/subagentTerminal.ts:346` | 状态机结算后（`:337-346`）；dispatch 经 `flushSync`（`:242-258`） |

### A3-2 实测分解（n=21，live，`analysis/mark_chain_recompute.json`）

| 子段 | 起止 | min | p50 | p95 | max | 判读 |
|---|---|---:|---:|---:|---:|---|
| store→render 调度等待 | `store_post → render_start` | 1.9 | **9.0** | 17.1 | 18.0 | 小 |
| PanelHost 自身 render 体 | `render_start → render_end` | 0.3 | **0.5** | 0.8 | 0.8 | 极小（**不含子树**） |
| 子树 render 体（Panel→Iso→Canvas→Label） | `render_end → label_end` | 9.4 | **13.3** | 116.3 | 143.6 | 中 |
| └ Iso 组件体 | `iso_start → iso_end` | 0.0 | 0.1 | 0.3 | 0.3 | 可忽略 |
| └ 标签体（含 label solve） | `label_start → label_end` | 0.2 | **1.4** | 15.1 | 29.9 | 小 |
| **render 完成 → label layout effect** | `label_end → label_layout` | 79.3 | **100.8** | 150.1 | 170.9 | **最大**（React commit mutation + 其间主线程争用） |
| 标签 layout 度量 → Iso layout effect | `label_layout → iso_layout` | 3.5 | 4.9 | 31.3 | 32.6 | 小 |
| Iso layout → 父 commit | `iso_layout → commit` | 0.0 | **0.0** | 0.1 | 0.1 | 父级 layout 相 ≈0 |
| 合计 `D_commit` | `store_post → commit` | 100.0 | **132.2** | 233.6 | 327.4 | 与实测 `r11_segments.store_to_commit` 逐字一致 |
| `D_DOM` | `commit → t_ui` | 27.2 | **36.0** | 69.3 | 95.2 | 见 A3-3 |
| 渲染总 `B_render` | `t_frame_emit → t_ui` | 139.0 | 190.6 | 467.7 | 619.6 | — |
| paint | `commit → paint(2×rAF)` | 35.2 | 52.8 | 289.1 | 308.5 | 含两帧底噪 |
| `render_wait` / `render_body` / `render_commit`（探针同名派生） | 定义 `probe_r13_5b.py:153-155` | — | 9.0 / 0.5 / **121.1** | 17.1 / 0.8 / 230.3 | — | 与上表一致 |

**候选归因（异常候选，非结论）**：live 的 `D_commit` ≈ 132ms 中，**约 101ms 落在「render 完成 → 首个标签 layout effect」**，
即 React commit 的 mutation 相（DOM 属性/样式写入，styled-components 类名应用）**加** 该窗口内被其它主线程任务抢占；
Iso 几何、标签求解、PanelHost 自身 render 均 <15ms，**不构成主项**。
可判性：`UNDECIDABLE`（静态只能定位窗口，无法区分 mutation 工作量 vs 抢占；需 A2-quiescent 臂或长任务记录对照）。

### A3-3 D_DOM 的「二次 commit / 长任务」候选（A0 给出硬证据）

A0-static（隔离、无流）同一组件、同一单节点状态变更：

| 变体 | n | commit/样本 | d_commit p50 | d_dom p50 | d_paint p50 |
|---|---:|---:|---:|---:|---:|
| dev 基线（P9 复用） | 100 | **2** | 16.85 | **21.00** | 58.80 |
| dev + `__eureka_r13_nplus` | 100 | **1** | 14.10 | **0.10** | 49.25 |
| prod build | 100 | 不可观测（profiler 0） | 7.10 | 5.15 | 52.60 |

⇒ **候选（高置信）**：dev 基线样本存在**第二次 commit**；`d_dom ≈ 21ms ≈ 1 帧(16.7ms)+ε` 正是「等到第二 commit 才翻转」的等待，
不是「DOM 写入耗时」。`nplus` 把 commit 数压到 1 后 `d_dom` 塌到 0.1ms，**同一组件的「写入耗时」不可能跨变体差 200×**，
故 `d_dom` 在 dev/2-commit 形态下**语义漂移**。对 live 的 `D_DOM`（p50 36ms）而言，这是首要候选解释之一。
判读：`UNDECIDABLE`（需逐样本 commit 计数 + 同实例 A/B；live 侧 profiler 计数未入 timeline）。

---

## A4 附：`subagentTerminal.ts` settle 段

| 项 | 事实 | 证据 |
|---|---|---|
| 帧受理→桥接事实 | `f02Mark('handle')` → `bridgeTerminalFrameFact` → `f02Mark('bridge')` | `subagentTerminal.ts:275-279` |
| 批量 dispatch | 同 tick `updateOneBlock`；提供 `deps.flushSync` 时经其**同步提交** | `:242-258`、`:315` |
| 去串行三相 | dispatch 先行 → settle/clear 提前 → persist `Promise.all` 收尾（`isTerminalFrameSerial()` 可回退） | `:300-362` |
| settle | `subagentStateRegistry.settleFromEvidence` 后 `f02Mark('settle')` | `:337-346` |
| 候选 | `flushSync` 强制同步提交会在**事件回调内**产生一次同步 React commit（可放大 D_commit / 与 SSE 回调争用） | `:248-253` |

---

## 汇总（三值）

| 项 | 判定 | 说明 |
|---|---|---|
| A1 停止链五函数的「耗时来源」归因 | **PASS** | 每腿来源有 file:line；实测腿耗时已给 |
| A1 桥 `session-status` 500ms TTL 是否真实污染停止判定 | **UNDECIDABLE** | 需 fallback 臂专项（当前 21 例以 mirror fast 路径为主） |
| A2 prokaryon `/session/status` = 全量枚举 | **PASS** | `http_api.py:127-151` + `router.py:454-479` |
| A3 子段分解（file:line + 实测） | **PASS** | 见 A3-2 表 |
| A3 「101ms 在 commit mutation vs 主线程抢占」 | **UNDECIDABLE** | 静态不可分辨；需 quiescent 臂/长任务对照 |
| A3 D_DOM = 二次 commit 等待 | **UNDECIDABLE**（候选高置信） | A0 dev 2 commit / nplus 1 commit 为硬旁证；live 侧未计 commit 数 |
| A4 flushSync 放大 | **UNDECIDABLE** | 需有/无 flushSync 的同实例 A/B |
