# W4 覆盖补齐 · 叶1 notes（U1/U7/U4 · UI/主进程）

> 性质：只读静态分析。未跑 live、未启/杀进程、未连 CDP/端口。所有 `file:line` 均为本叶实际读到的源码行。
> 基础：`_contract.md`（14 字段）、`final/gaps.json`（G01–G19，无 G18）、`r15-stop-scope-identity/tasks.md`（W1/W2 写面）。

---

## W4-01 · 1s 热扫（U1）

**(a) 实际读到的位置**

- `EurekaAgentService.ts:9430` `const DELEGATION_HOT_WATCH_INTERVAL_MS = 1000`
- `EurekaAgentService.ts:9454-9456`（tick 内选轻量源 + 调回填）
  ```
  const lister = source.listKernelSessionsHot ?? source.listKernelSessions
  void runDelegationBackfillOnce(lister, { hot: true }).catch(...)
  ```
- `EurekaAgentService.ts:1773` `ensureDelegationHotWatch()`（在 `subscribeTurn` 内，登记活动 turn 后调用）
- `EurekaAgentService.ts:9787-9794` `listKernelSessionsHotFromKernel()`：**仅 1 次请求**，`/api/session?limit=${KERNEL_MIRROR_PAGE_LIMIT}`；v2 不可用回落 `listKernelSessionsLegacy(PAGE_LIMIT)`
- `EurekaAgentService.ts:9608-9611` `KERNEL_MIRROR_PAGE_LIMIT` 默认 `200`
- `EurekaAgentService.ts:9449-9452` 自停：`listActiveKernelSessionIds().length === 0` ⇒ `stopDelegationHotWatch()`

**回答题面四问**

1. 触发条件：进入 `subscribeTurn` 且本会话有活动 turn（`:1773`）；deps 未接线（madoka 关/未启动）⇒ 零动作（`:9446-9448`）。无活跃 turn 时下一拍自停（至多一个空拍）。
2. 扫描范围：**单请求首屏 200 条**（`:9787-9790` 注释明写「仅 1 次请求／v2 首屏 time_created DESC／1 GET ≈ 200 条/拍」），不是全量分页、也不是 `~200 条全表`。
3. 成本模型：固定 1 req/1000ms/进程（多开线性叠加）；每拍序列化 200 行；payload 字节 **UNKNOWN**（无实测，只知「单页载荷仍小」，`:9607`）。热扫**不经桥**（`KERNEL_MIRROR_BASE_URL` 直连核）。
4. 能否事件化：核侧 `session.created` 存在（event 族），但热扫存在的原因是**事件投递腿可淤塞 ~11.6s**（`:9423-9425` 注释：核 created 16:41:32.610 → cherry 送达 16:41:44.174，消费侧本身 12ms）。所以缺口不是「缺事件」也不是「没人订阅」，而是**事件送达延迟/丢失未被消除**，另加一条不依赖投递腿的快扫。事件化前置 = G01 族送达修复；之后可降为低频兜底或按 since 增量。

**(b) 题面提示 vs 实际**

- 题面写「约 9600 行，先 grep interval/1_000/1000/poll/tick」——文件确为 9600+ 行；但 1s 常量名是 `DELEGATION_HOT_WATCH_INTERVAL_MS`（不是裸 `1_000`），`1_000` 只出现在 90s 看门狗的重试退避（`:119`）。
- 题面「是否单请求 ~200 条首屏/全量」——**是单请求首屏 200 条**（`:9607-9611`、`:9779-9785`），非全量。

**(c) 去重判断：新增，不并入 G13**

- G13 = `fetch_session_busy` 名为定向实为全表拉取（端点 `/session/status`、目的是 busy 谓词、消费者为主进程停止链 + 渲染哨兵）。
- 本卡 = `/api/session` 列表（目的是**发现新子会话并登记**）、1000ms、1 次 `GET /api/session?limit=200`、调用点 `ensureDelegationHotWatch`。**端点/频率/目的/调用点/消费者全不同** ⇒ 独立轮询，判新增。

**(d) 设计选择说明**：热扫是 F19 R4c 的有意补偿（注释给了实证根因与验收 ≤2s 标定），不是缺陷本身；判 `投影策略`（P2），修复方向是「送达修好后回收轮询」。

---

## W4-02 · 90s 无事件看门狗反查 /message（U1）

**(a) 实际读到的位置**

- `EurekaAgentService.ts:115` `TURN_WATCHDOG_IDLE_MS ... ?? 90_000`；`:111-114` 标定「实测最长首 token 静默 ~28s ⇒ 90s ≈ 3x」
- `EurekaAgentService.ts:1707-1709` `watchdogTimer = setTimeout(() => void runWatchdog(), delayMs)`
- `EurekaAgentService.ts:1720` `const state = await this.reconcileTurnState(kernelSessionId, turnStartedAt)`
- `EurekaAgentService.ts:1867-1871`
  ```
  const body = await this.requestJson(`/api/session/${kernelSessionId}/message`, { method: 'GET' }, { timeoutMs: TURN_RECONCILE_TIMEOUT_MS })
  ```
- `EurekaAgentService.ts:1735-1746` busy ⇒ `busyWindows += 1`，达 `TURN_WATCHDOG_MAX_BUSY_WINDOWS`(20) 失败关闭，否则 `armWatchdog()` 再等 90s
- `EurekaAgentService.ts:1749-1758` 不可达 ⇒ 重试 3 次、`RETRY_BASE × 2^(n-1)`（1s/2s/4s）后失败关闭
- `EurekaAgentService.ts:118-125` `MAX_RETRIES=3`、`RETRY_BASE_MS=1_000`、`MAX_BUSY_WINDOWS=20`、`RECONCILE_TIMEOUT_MS=10_000`

**回答题面四问**

1. 触发条件：回合内**零 chunk**（注释「流式期间 delta/reasoning 事件会持续重置本窗口，只有事件通路死亡才会触发」，`:113-114`）达 90000ms。
2. 反查动作：`GET /api/session/{sid}/message`（**不是** `/session/status`），每窗 1 次，超时 10s；桥不可达按 1s/2s/4s 退避最多 3 次；判据 = 本回合末条 assistant 的 `finish`（`step-finish`）或 `time.completed`（`:1874-1894`）。
3. 误触发面：正常长工具轮/慢 provider 只要**有任何事件**就不触发；真触发后先读证据、busy 则重臂而不是直接结算 ⇒ 不产生假终态。唯一假终态路径 = 判 `stalled`（本回合无 assistant 记录，`:1888`），即 prompt 确实未被受理。长静默上限 20×90s≈30min 后仍失败关闭（有意）。
4. 与 W4-01 关系：**不是同一循环**。W4-01 是进程级 `setInterval(1000)` 扫列表；本卡是**回合级 `setTimeout` 单发定时器**（随 turn 收口清理，`:1683-1688`）。二者唯一共性是都想绕过事件腿。

**(b) 题面提示 vs 实际**：题面写「打哪个端点、几次、是否退避」——端点确为 `/message`；但**退避只在桥不可达分支**（1s/2s/4s），busy 分支是等 90s 重臂，不是指数退避。

**(c) 去重判断：新增**。G13 是 `/session/status` 全表 busy；本卡是 `/message` 单会话整投影。无同根。

**(d) 设计选择说明**：90s/20 窗/3 次退避都有标定算式（`:111-125`），且明确「失败关闭、不谎报 success」⇒ 判 `设计选择`（P2），不是缺陷。

---

## W4-03 · 渲染层 5s/15s 回合收敛哨兵（U1）

**(a) 实际读到的位置**

- `turnConvergenceSentinel.ts:71-79`
  ```
  T_ACK_MS: 90_000, T_DIV_MS: 15_000, T_SELF_MS: 15_000, T_END_GRACE_MS: 3_000, POLL_INTERVAL_MS: 5_000, T_MAX_MS: 30 * 60_000
  ```
- `turnConvergenceSentinel.ts:114` `fetchFn(`${bridgeBaseUrl}/api/session/status`, { signal: AbortSignal.timeout(5000) })`（`probeKernelBusyFromBridge`）
- `turnConvergenceSentinel.ts:310-319` D_div：`hadExecutionEvidence && probe.reachable && !probe.busyIds.includes(kernelSessionId) && now - lastEventAt >= divTimeoutMs`
- `turnConvergenceSentinel.ts:265-271` D_end / D_ack
- `turnConvergenceSentinel.ts:327-343` `fire()`：异步探针返回后**再复核** `isMessageActive()`，已正常收口则不覆盖

**回答题面四问**

1. 5s = `setInterval` 节拍（`:230-235`）；15s = 两条**收敛阈值**（D_div「核已 idle 且静默 15s」、D_self「重连后 15s 无事件」），不是轮询周期、也不是「到期强制收口」。
2. 每 tick 打桥 HTTP `GET /api/session/status`（渲染层直连桥，非 IPC），响应 = busy id 全集 ⇒ **走的是与 G13 同一份全表数据**（同一端点、同一全表成本）。
3. 与主进程关系：互为兜底的不同层。主进程 1s 热扫管「新子会话登记」，T-01 90s 看门狗管「主会话 turn 收口」，本哨兵管「渲染侧 processing 悬挂」；三层各自独立计时，不共享状态（哨兵只看桥 busy 集合 + 本地时间戳）。
4. 假终态风险：**有界**。收敛前要求 (i) 已见执行证据、(ii) 探针可达、(iii) `sid ∉ busy`、(iv) 阈值到期；`fire()` 前再查活动集。故不会「15s 到期即强制收口」。剩余风险 = busy 集合本身不可信（漏 sid / 截断 / 陈旧）时提前收敛 —— 那是上游数据缺陷（G01/G13 族），不是哨兵判据错误；且收敛语义是**按中断结算**（`:131-136` 文案「已按中断结算，可重试」），不谎报成功。

**(b) 题面提示 vs 实际**：题面称「5s/15s 回合收敛哨兵，5000/15000 常量」——实际常量 5 个：`90_000 / 15_000 / 15_000 / 3_000 / 5_000 / 30min`；15s 是 **D_div 与 D_self 两个判据共用**，不是单一「15s 收口」。

**(c) 去重判断：整卡并入 G13**

- 轮询成本部分：同一端点 `/api/session/status`、同一全表 busy 载荷、同一「N 越大越贵」根因 ⇒ 必须并入 G13（不新开号）。
- 收敛/假终态语义部分：经上面核对为**有意的失败关闭**设计（多前置条件 + fire 前复核 + 只结算为中断），不构成独立缺陷；其真正的缺口是「canonical terminal 不被 UI 消费」（W4-06），已单独立卡。故整卡 `merge_into: G13`。

**(d) 设计选择说明**：失败关闭 + 不谎报 success 是文件头明写的哲学（`:8-9`「不保证不断，保证断了必收敛…失败关闭，不谎报 success」），标定为 R3 设计稿实测（悬挂 3/3、注入 2/2、正常轮 0/101 误报）。

---

## W4-04 · 1200ms 的准确语义（U7）

**(a) 实际读到的位置**

- `EurekaAgentService.ts:4256-4263`
  ```
  /** mirror 最大有效期（ms）：seed 之后超过此时长 ⇒ 视为不权威 ⇒ 回退 coalesced 并重播种。 */
  const STOP_BUSY_MIRROR_MAX_AGE_MS = parsePositiveMsEnv(process.env.EUREKA_STOP_BUSY_MIRROR_MAX_AGE_MS, 1200)
  ```
- `EurekaAgentService.ts:4265-4272` `seededAt` 注释：「仅 seed 刷新——事件不刷新（防『他会话事件拖住陈旧目标』）」
- `EurekaAgentService.ts:4558-4562`
  ```
  const age = Date.now() - kernelBusyMirror.seededAt
  const mirrorAuthoritative = STOP_BUSY_PUSH_ENABLED && kernelBusyMirror.ready && Date.now() - kernelBusyMirror.seededAt <= STOP_BUSY_MIRROR_MAX_AGE_MS
  ```
- `EurekaAgentService.ts:4690-4697`（停止专用探针）`mirrorBusy = ... && seededAt 龄 ≤ MAX_AGE && busy.has(sid)`；非 busy ⇒ 走 `probeKernelBusyNearRealTime(sid,{fresh:true})`
- `EurekaAgentService.ts:203-206` `STOP_BUSY_COALESCE_MS` 默认 `120`
- `u0_capacity_params.py:149` `BRIDGE_READ_COALESCE_TTL_MS = _env_int(500, ...)`

**回答题面四问**

1. **有效期（TTL），不是等待窗口**。语义 = 「mirror 距上次 seed 超过 1200ms 即不权威」，触发后立刻回退真实核读（coalesced/fresh），不等待、不阻塞。
2. 超龄后的行为：`mirrorAuthoritative=false` ⇒ 走 coalesced 真实核读（顺带 `seedKernelBusyMirrorFrom` 重播种）；读失败 ⇒ 探针返回 `'unknown'`（`:4551` 注释「不可达 ⇒ 'unknown'（T-13：unknown ≠ 已停）」）。**不重播、不 fail-closed-拒绝、不构造 idle**。
3. 三层逐层语义（「三层叠加」此前结论被推翻后的更正）：

   | 层 | 常量 | 管什么 | 谁在读 | 失效行为 |
   |---|---|---|---|---|
   | 进程内 mirror | 1200ms（seed 龄） | 停止确认快路径，免 HTTP | `probeKernelBusyNearRealTime` / `probeKernelBusyForStop` / `resolveRestoreFrameStatus` | 超龄 ⇒ 回退 coalesced + 重播种 |
   | 主进程 coalesced | 120ms TTL（单飞） | 合并同刻多子轮询 | `getKernelBusySessionIdsCoalesced` | 过期 ⇒ 发新请求；`fresh` 跳过 |
   | 桥读微缓存 | 500ms TTL（全局键 `session-status`） | 合并多进程/多请求的 `/api/session/status` | 任何桥读者 | 过期 ⇒ 回源；`fresh=1` 跳过 |

   **不是 1200+500+120 的串行等待**：读路径「命中即停」，mirror 命中 = 0 HTTP；mirror 未命中才落到 120ms 缓存（命中 = 0 HTTP）；再未命中才打桥（可用 500ms 缓存）。三者是**择一降级**。
   但作为**陈旧上界**可以相加：非 fresh 读最坏可能拿到 1200 + 120 + 500 ≈ **1820ms** 前的核状态（镜像过期边界 + 各级缓存仍在 TTL 内）。`fresh=1` 只 bypass 120 与 500，mirror 侧由 E11 有界复核兜底。
4. 误判面（镜像仍有效但真实已变）：停止确认最长可读到 1200ms 的旧 busy ⇒ 停止按钮多转 ≤1.2s（叠加两级缓存到 ≈1.8s）；反向（真实仍忙但镜像已过期）不会误判为 idle，因为过期只会回源。E11 已加有界 fresh：第 2 拍起、≤3 次、间隔 ≥50ms、超时 500ms（`:217-249`、`:4686-4712`）。

**(b) 题面提示 vs 实际**：题面给 `:4260-4261, 4562, 4693, 9509` —— 全部命中（另有 `:4256-4259` 注释与 `:203-206` 的 120ms、`:149`(py) 的 500ms 需补）。

**(c) 去重判断：不并入**。G13 是「全表拉取成本」；本卡是「镜像有效期语义 + 三层择一关系」，无成本根因重合，属语义澄清卡。

**(d) 设计选择说明**：1200 有标定（确认预算 2000ms ×0.6，且 ≫ 实测 0.731s），不调小；E11 明确「不删缓存、不改 1200/500/120」（tasks.md §零.5 R-C）。⇒ `设计选择`。

---

## W4-05 · 桥 500ms 微缓存与 fresh=1（U7）

**(a) 实际读到的位置**

- `u0_http_bridge.py:5246-5265`
  ```
  fresh = _is_fresh_flag(query_fresh) or _is_fresh_flag(header_fresh)
  result = self._coalesced_read("session-status", lambda: _run_async(_run()), cacheable=lambda r: isinstance(r, list), fresh=fresh)
  ```
- `u0_http_bridge.py:7809-7814`（`fresh=True` 不复用已完成条目，但仍可加入同刻在途领导者）
  ```
  if fresh:
      self._mark("fresh_request")
      if ent is not None and ent["done"]: ...
      ent = None  # fresh：不得复用已完成条目 ⇒ 本次成为新领导者
  ```
- `u0_capacity_params.py:149` `BRIDGE_READ_COALESCE_TTL_MS = _env_int(500, "EUREKA_BRIDGE_READ_COALESCE_TTL_MS")`
- `EurekaAgentService.ts:4856` `const path = options.fresh ? '/api/session/status?fresh=1' : '/api/session/status'`
- `EurekaAgentService.ts:4650` `getKernelBusySessionIdsCoalesced({ fresh: true })`（有界复核）；`:4697` 停止探针回退腿 `{fresh:true}`

**回答题面四问**

1. TTL 常量 = `BRIDGE_READ_COALESCE_TTL_MS` 默认 **500ms**（`u0_capacity_params.py:149`，单点定义）；键 = 字面量 **`"session-status"`**——**不含 sid、不含 fresh**（fresh 是旁路开关，不改键）。缓存条件 = 成功且载荷是 `list`（异常/非 list 不缓存，`:5262`）。
2. 谁在用 `fresh=1` / `X-Eureka-Fresh: 1`：全仓生产代码**只有停止确认链**——`getKernelBusySessionIds({fresh})`（`:4856`）、`getKernelBusySessionIdsCoalesced({fresh:true})`（`:4914`）、`readKernelBusyFreshBounded`（`:4650`）、`probeKernelBusyNearRealTime(sid,{fresh:true})`（`:4697`）。其余 43 处命中全在 `__tests__`（`r15StopFresh` / `r15StopBoundedFresh` / `r15Negative` 等）。
3. 漏用 fresh 的后果：停止确认读到 ≤500ms 旧 busy（再叠加主进程 120ms）⇒ 核已 idle 仍在轮询 ⇒ 停止按钮空转；E5R live 旁证：13 拍零 `?fresh=1`、`ageMs 24→951`、空转约 1s（`EurekaAgentService.ts:218-220` 注释）。用户可见 = 「点了停止，按钮转 ~1s 才结算」。
4. 与 W4-04 是否叠加：**不构成 1200+500+120 的串行延迟**；但**陈旧上界**可相加 ≈1820ms（见 W4-04 第三问表格）。fresh 路径 bypass 120/500，mirror busy 侧由 E11 有界复核覆盖。

**(b) 题面提示 vs 实际**：题面给 `4814, 5100-5105, 5246-5263, 7781-7803` —— 全部命中；额外确认 TTL 常量实体在 `u0_capacity_params.py:149`（题面未给）。

**(c) 去重判断：不并入**。与 G13（全表成本）不同根；本卡是「fresh 通道的消费者面 + 是否叠加」的语义卡。

**(d) 设计选择说明**：fresh 由 R15 W1-E3 有意引入（「默认请求逐字节旧行为；值集固定不做模糊匹配」，`:4812-4820`），且有「允许加入在途 = 新数据」的明确取舍（E3-d）。⇒ `设计选择`。
**「谁在用」结论不是 UNDECIDABLE**：生产消费方查到 1 处模块（停止链），全量列出如上；因此不需要按题面兜底写 UNDECIDABLE。

---

## W4-06 · 渲染终态只认 legacy / canonical 只到 settling / runId 不读（U4+U5）

**(a) 实际读到的位置**

- `subagentState.ts:294-311`
  ```
  case 'session.status':
    if (event.status === 'busy' || event.status === 'running') return { to: 'running' }
    if (event.status === 'idle') return { to: 'settling' }
    return null
  case 'session.idle':
    return { to: 'succeeded' }
  ```
- `subagentState.ts:684-688` `ingestKernelEvent(...)` = 唯一调用 `mapKernelEvent` 的地方
- `u0_http_bridge.py:4134-4137` canonical 形状约定：
  ```
  {sessionID, runId:"rs<run_start_seq>"|null, state:"terminal", status:"idle",
   terminal:{reason,confirmedAt,eventId,seq,terminal_event_id}}
  ```
- `u0_http_bridge.py:4164-4174` 实际帧 `type:"session.status"`、`state:"terminal"`、`status:"idle"`、`runId`、`durable:true`

**回答题面四问**

1. 收口判据读哪个字段：**只读 `event.status`**。`session.status` 只认 `busy/running/idle`，`state` 字段完全不读；`runId` 不读；`terminal` 载荷不读。真正让它进终态的是 legacy `session.idle`（→ succeeded）或 `step.failed`。
2. canonical `session.status{state:terminal,status:idle}` 进来后落 `settling`（因为 `status === 'idle'`）。之后谁 finalize：状态图里 `settling → succeeded/failed/cancelled/unknown` 的边存在（`:98`），但**驱动源只能再等一条 legacy `session.idle`**（或 Madoka status「execution_succeeded」）。而 R15 E6 已把 legacy idle 降为「仅 edge」并做幂等，canonical 帧本身不触发这条边（`:303-305`）。
3. `runId` 在渲染层有没有读者：**有，但不是状态机**。`runId` 被 f39 集群树/终止事实链消费（`terminalFacts.ts:97-99,229-253`、`clusterTerminalFactsStore.ts:252-254,279`、`useClusterTerminalFacts.ts:253,574-582`、`ClusterTreeTrigger.tsx:1384-1422,1541`）；`subagentState.ts` 的 `driveTo`/`ingestKernelEvent` **不接受 runId 形参**（`:684` 形参只有 `{type,status}`）⇒ U5 口径应为「runId 被集群树读、被状态机不读」，比题面「渲染层无读者」更精确。
4. 准确定性（三选一）：**「没接」是主判据**。全仓 grep `ingestKernelEvent`：生产代码 **0 处调用**，仅 `subagentState.test.ts:403`、`subagentStateWiring.test.ts:90/108/205` 4 处测试调用 ⇒ kernel-event→状态机这条边在生产是死代码。附带的第二层问题（即使接上也降级）：判据只看 `status`、不看 `state`/`runId`，且 `settling → succeeded` 不由 canonical 驱动 ⇒ 接了也只能停在 settling。
5. 用户可见后果：子代理已结束但委派块仍处 `settling`（`isActiveState` 含 settling，`SubagentBlock.tsx:75,101`）⇒「还在动」的观感、终止按钮/四态判定错位，直到 legacy idle 或镜像回填。与 G01 的边界：G01 是「事件没到（投递丢）」；本卡是「**到了也没有消费者、判据也不认**」。两者不是同根，且本卡在 G01 修复后依然存在（R15 E14 已旁证：canonical 送达、historicalSuppressed=0，但结算非 canonical 驱动）。

**(b) 题面提示 vs 实际**：题面给 `subagentState.ts:294-311` —— **精确命中**。题面说「runId 在渲染层有没有任何读者（U5：核给了但没消费）」——实际有读者（f39 集群树），但状态机不读；已在卡内改写为精确口径。

**(c) 去重判断：不并入 G01**。G01 = SSE 端口耗尽导致 terminal 不投递（数据在、投递丢）；本卡 = 终态帧已进渲染层却无消费者 + 判据错配。证据：R15 W1-E14 独立栈 `historicalSuppressed=0`、valid 累计 canonical 42、21/21 镜像清 busy，但 `branch=fast` 0/21（见 `tasks.md` §四.11）。

**(d) 设计选择？** 不是。这不是「有意的保守阈值/兼容层」，而是状态机与 canonical 契约之间的**接线缺口 + 判据缺口**。

---

## W4-07 · mirror 绕桥直连核 + 回落 4096（U4）

**(a) 实际读到的位置**

- `EurekaAgentService.ts:9600`
  ```
  const KERNEL_MIRROR_BASE_URL: string = process.env.EUREKA_KERNEL_BASE_URL ?? 'http://127.0.0.1:4096'
  ```
- `EurekaAgentService.ts:9596-9598` 注释：「本处为登记链只读对账源（GET /session 全量 + GET /session/:id 反查），桥接无对应端点（u0_http_bridge.py 路由表无 list/get）」
- 使用点：`:8098`（children）、`:9696`（legacy list）、`:9751`/`:9789`（v2 list）、`:9799`（单条）；定义在 `:9600`
- `OpenCodeKernelManager.ts:231-234`
  ```
  /** prokaryon 唯一端点源（EUREKA_KERNEL_BASE_URL trim + 去尾斜杠；缺省 = 空串 → fail-closed）。 */
  return (process.env.EUREKA_KERNEL_BASE_URL ?? '').trim().replace(/\/+$/, '')
  ```
- `OpenCodeKernelManager.ts:384-396`
  ```
  if (!baseUrl) {
    logger.error('kernel backend=prokaryon 缺少显式 EUREKA_KERNEL_BASE_URL（fail-closed：不回落 4096）', ...)
    throw new Error('kernel backend=prokaryon 需要显式 EUREKA_KERNEL_BASE_URL（fail-closed：不得回落旧核 4096）。' ...)
  ```
- `OpenCodeKernelManager.ts:220` 注释：「4096 不在路径上，任何 spawn / attach / health 探测都是对旧核的越界触碰」

**回答题面四问**

1. 谁在用：`KERNEL_MIRROR_BASE_URL` 5 个使用点（children / legacy list / v2 list / 单条），全部属**委派登记与回填链**（D1/K2C 对账源），不经桥。
2. 端口漂移时行为：`EUREKA_KERNEL_BASE_URL` 缺失或空串 ⇒ **静默回落 4096**。
   - 旧核不在线：每次 fetch 失败，仅各调用点局部 warn / 返回 null（`:9685-9687` 4xx 返 null），**无全局错误面、无桥计数器**。
   - 旧核在线（最坏）：把**旧核**的会话登记进委派树（`registerChildSession` 按核 id 幂等），K2C=0 口径被污染，且用户会看到不属于当前 prokaryon 的委派节点。
   - 与 `OpenCodeKernelManager` 的 `'prokaryon'` backend 门**自相矛盾**：一处 fail-closed 抛错「不得回落旧核 4096」，一处静默回落。
3. 绕桥丢了哪些桥能力：桥令牌/鉴权（`resolveBridgeBaseUrl` 链路）、读合流 single-flight + 500ms 微缓存、runId/canonical 终态投影（E6/E10）、`/healthz.bridgeCounters` 可观测（`terminalNativeFrames` 等）、连接池/准入。本卡走的是裸核 HTTP。
4. 判定：**同进程两套端点策略 = 高可信度契约错配**。有注释证据（`:220` vs `:9600`）+ 代码证据（`:231-234`、`:384-396` vs `:9600`）。按 `_contract.md` §4 不用 `设计选择` 掩盖：这不是「兼容层正则/保守阈值」，而是两条互斥口径同时在生产路径上生效。

**(b) 题面提示 vs 实际**：题面给 `EurekaAgentService.ts:9600`（`KERNEL_MIRROR_BASE_URL`）+ `OpenCodeKernelManager.ts:231-233,381-394` —— 实际 fail-closed 抛错体在 `:384-397`（题面 381-394 覆盖注释与判据，抛错跨到 397），已按实际行号记录。

**(c) 去重判断：不并入**。G12 是「run_start_seq 不采信核值 + 预读 /state」；G03 是「/state 终态 503」。本卡是**端点选择策略冲突**，无同根。

**(d) 设计选择？** 否。若坚持「设计选择」，必须解释为何同仓两份注释互相否定；无法解释，故判 `契约错配`。

---

## W4-08 · title 正则合成 / 能力账本覆盖（U4）

**(a) 实际读到的位置**

- `u0_task_subagent_synthesizer.py:55-56`
  ```
  # task.ts:159 title 签名：` (@<agent> subagent)` 结尾（首尾空白容忍）
  _TASK_TITLE_SIGNATURE = re.compile(r"\(@\S+ subagent\)\s*$")
  ```
- `u0_task_subagent_synthesizer.py:233-234`
  ```
  if not _TASK_TITLE_SIGNATURE.search(title):
      return []  # 治理族 spawn（核默认 title 无签名）⇒ 零合成（防双发）
  ```
- `u0_task_subagent_synthesizer.py:238-250` `task` 字段 = title（注释「title = 任务摘要源（E5）」）⇒ 合成 `subagent-start` 的展示摘要直接来自 title
- `modules/模块i_EurekaProkaryon/session/builtin_tools.py:690-694`
  ```
  # P11：child 出生即带「核 task 签名形态」title 与 parentID——
  # `<description> (@<agent> subagent)`；缺它则零合成（委派区/agents.db 无行）。
  child_title = f"{label} (@{subagent_type} subagent)"
  ```
- `u0_capability_ledger.py:57-63`
  ```
  LEDGER_CREATIVE_CAPABILITIES = frozenset({"fork", "branch"})
  REPLAYABLE_CAPABILITIES = frozenset({"fork", "branch", "compact"})
  SESSION_RESOURCE_CAPABILITIES = frozenset({"fork", "branch"})
  ```
- 参照（旧核参考仓）：`opencode/packages/opencode/src/tool/task.ts:206` `title: params.description + ` (@${next.name} subagent)``

**回答题面四问**

1. 正则匹配什么/合成什么/给谁看：匹配子会话 title 末尾 `(@<agent> subagent)`；命中才合成 `subagent-start` / `subagent-finish` 事件并登记 `self._started[child_id]`（`:238-250`）；`task` 字段（= title）作为委派块任务摘要展示给用户。
2. 新核为什么反向复制 title：因为消费方（合成器）**只按 title 正则认子会话**，不命中即 `return []`（零合成）。prokaryon 侧注释直说「缺它则零合成（委派区/agents.db 无行）」⇒ 新核主动把自己的 title 造成旧格式。
3. 能力账本覆盖缺口：`REPLAYABLE_CAPABILITIES` 只有 `fork/branch/compact`；`spawn_subagent`（治理三族启动）与核 `task` 工具拉起**不入账本** ⇒ 桥层重放/重试时没有幂等键可去重，可能重复 spawn 子会话（重复计费/重复登记）。实际发生率 UNKNOWN（无重放故障注入）。
4. 准确定性：**设计选择（兼容层耦合）**，不升级为契约错配。理由（按题面纪律）：要升级必须证明「新核为兼容旧正则改变了自身行为 / 放弃更优 title 语义」。证据只到「新核追加了兼容后缀」——这是**additive**（`<description>` 原样保留在前，后缀附加），没有丢弃或改变更优语义；且其动机是消费方零合成（功能可用性），不是损害自身表达。⇒ 判 `设计选择`（P2），把「正则反向耦合」登记为技术债；账本 spawn 缺项作为同卡子项登记（不单开号，避免与 f28 账本契约面重复）。

**(b) 题面提示 vs 实际**：题面给 `opencode/packages/opencode/src/tool/builtin_tools.py:690-694` —— **该路径不存在**（`glob opencode/**/builtin_tools.py` 无结果）。实际两处：旧核参考仓 = `opencode/packages/opencode/src/tool/task.ts:206`；新核 = `modules/模块i_EurekaProkaryon/session/builtin_tools.py:690-704`。题面「690-694 反向复制 title」实指**新核 prokaryon** 的 `builtin_tools.py`，已按实际文件记录。

**(c) 去重判断：不并入**。G03/G12/G16 均在桥/适配 run 语义；本卡是「身份识别靠 title 文本 + 账本覆盖」。无同根。

**(d) 设计选择说明**：见第 4 答；纪律要求默认判设计选择，本卡未找到「新核放弃更优语义」的证据，故不升级。

---

## 自检

- 8 卡 × 14 字段：`id/u_dim/title/judgment_type/code_loc/impact_chain/impact_magnitude/fix_surface/priority/r15_conflict/depends_on/confidence/merge_into/potential_block` 全填（`cards.json`）。
- 每个 `code_loc` 均来自本叶 Read/python 只读读取的实际行；题面提示与实际不一致处已在各卡 (b) 段登记（W4-01 常量名、W4-02 退避仅不可达分支、W4-03 五个阈值、W4-06 runId 有集群树读者、W4-08 builtin_tools 路径）。
- 无 live 痕迹：本文件未记录任何进程启动/连接/CDP/端口操作。
- 未写 `modules/**`、`public/**`、`cherry-studio-v1.9/**`、`final/**`；仅写 `_leaf1/**`。
