# R10.1 · WP2 证据索引（结论 → 代码行 / 证据字段 / 复算方式）

> 只读分析；所有路径相对工程根 `D:\eureka_agent`。
> 复算纪律：`[实测]` 项必须有可执行复算命令；`[推断]` 项标出推导依据，不得被当作实测引用。

---

## 一、数值证据（JSON）

| # | 结论 | 证据字段（逐字） | 复算方式 |
|---|---|---|---|
| N1 | 基线 p50 = 363.4ms / p95 = 757.1ms | `evidence/tier_metrics.json` → `tiers.single.D_total_click.{p50,p95}` = `363.4 / 757.1` | `python -c "import json;d=json.load(open(r'test_reports/f34/r10_1/evidence/tier_metrics.json',encoding='utf-8'));print(d['tiers']['single']['D_total_click'])"` |
| N2 | 分段构成 | `evidence/derived_models.json` → `base_single.segments` = `{A_main:119.0, B_render:231.4, frame_to_stream:4.8, stream_to_store:2.4, store_to_commit:170.4, commit_to_dom:48.4, click_and_pre:17.8}` | 同上（换 `derived_models.json`，键 `base_single.segments`） |
| N3 | commit 占投影面 47.8% | `derived_models.json` → `base_single.commit_share_of_D_proj_pct = 47.8` | 直接读键；或 `170.4 / (363.4-17.8) ≈ 49.3%`（口径随分母，以文件值 47.8 为准） |
| N4 | 尾部 p95−p50 稳定在 344–486ms | 见下表，由 `tier_metrics.json` 七个 tier 的 `D_total_click.p95 - p50` 计算 | `python -c "import json;d=json.load(open(r'test_reports/f34/r10_1/evidence/tier_metrics.json',encoding='utf-8'));[print(k,round(v['D_total_click']['p95']-v['D_total_click']['p50'],1)) for k,v in d['tiers'].items()]"` |
| N5 | mirror A/B：帧提前 378ms，但 store→commit 变差 | `tier_metrics.json` → `ab_paired.mirror.frame_to_stream.{mean_delta:-378.1, t:-7.34, wins_on:7, wins_off:0}`；`ab_paired.mirror.D_total_click.{mean_delta:-64.7, t:-2.26}`；`ab_paired.mirror.store_to_commit.{mean_delta:13.9, t:4.07, wins_on:0, wins_off:7}` | 直接读 `ab_paired.mirror` |
| N6 | 2 个 DOM 节点却有 685–1111 次 mutation | `tier_metrics.json` → `tiers.single.dom_nodes.p50 = 2`、`tiers.single.mutation_events.{p50:685, p95:1111}` | 直接读键 |
| N7 | 多会话污染下界（p95 +107ms） | `tiers.multi-session.D_total_click.p95 = 864.1` vs `tiers.single...p95 = 757.1` | 相减；同理 mutation `1091.5 vs 685` |
| N8 | 20 份历史快照的重算成本随 N 增长 | `derived_models.json` → `amdahl.100.history_20_ms = 10.122`、`amdahl.500.history_20_ms = 50.612` | 直接读键（`history_20_ms` 已按 20×单份成本给出） |
| N9 | 全部杠杆叠加后 p50 带 [229.4, 328.4] | `derived_models.json` → `projection_300ms.p50_band_after_all_levers_ms = [328.4, 229.4]` | 直接读键 |
| N10 | 投影不解决 p95（需要 lane/priority/backpressure） | `derived_models.json` → `projection_300ms.residual_note` = `"projection does not address p95 757ms busy-window collisions; needs lane/priority/backpressure"` | 直接读键（本 WP 即该 residual 的展开） |

### N4 附表（复算输出，`[实测]`）

| tier | p50 | p95 | p95−p50 |
|---|---|---|---|
| chain | 353.2 | 794.4 | 441.2 |
| deep | 472.8 | 816.8 | 344.0 |
| long-tail | 456.6 | 831.5 | 374.9 |
| multi-session | 378.6 | 864.1 | 485.5 |
| parent | 440.0 | 839.4 | 399.4 |
| single | 363.4 | 757.1 | 393.7 |
| tool-in-flight | 361.7 | 783.4 | 421.7 |

---

## 二、代码证据（五跳逐跳）

| # | 结论 | 文件:行（逐字证据） | 复算方式 |
|---|---|---|---|
| C1 | 桥是唯一"有车道"的一跳：delta 可丢、terminal 直通保序 | `modules/模块0_核适配层/u0_http_bridge.py:1982` `class _DroppingQueue:`；`:1995` `def put_delta(self, item: Any) -> bool:`；`:2002` `def put_terminal(self, item: Any) -> None:` | `Select-String -Path "modules\模块0_核适配层\u0_http_bridge.py" -Pattern "class _DroppingQueue\|def put_delta\|def put_terminal"` |
| C2 | 桥的投放点按事件类型分流 | `u0_http_bridge.py:4743` `queue = _DroppingQueue(EUREKA_SSE_DROP_QUEUE_SIZE)`；`:4764-4767` `if _is_delta_event(event): queue.put_delta(frame) else: queue.put_terminal(frame)` | 同上，`-Pattern "_DroppingQueue\(EUREKA_SSE_DROP_QUEUE_SIZE\)\|put_delta\(frame\)"` |
| C3 | delta 分类只有 2 个事件类型 | `u0_http_bridge.py:1969-1974` `DELTA_EVENT_TYPES = frozenset({"session.next.text.delta","session.next.reasoning.delta"})`；`:1977` `def _is_delta_event` | `-Pattern "DELTA_EVENT_TYPES"` |
| C4 | 桥写合并 20ms / 4MB 上限 / 客户端 token 池 8 / 只读微合流 500ms | `modules/模块0_核适配层/u0_capacity_params.py:119` `SSE_COALESCE_FLUSH_MS ... _env_int(20, ...)`；`:125` `SSE_COALESCE_MAX_BUFFER_BYTES ... 4194304`；`:141` `BRIDGE_SSE_CLIENT_MAX ... _env_int(8, ...)`；`:149` `BRIDGE_READ_COALESCE_TTL_MS ... 500` | `Select-String -Path "modules\模块0_核适配层\u0_capacity_params.py" -Pattern "SSE_COALESCE_FLUSH_MS\|BRIDGE_SSE_CLIENT_MAX\|READ_COALESCE_TTL"` |
| C5 | 主进程总线 per-session 同步扇出、无队列、无订阅者即丢 | `cherry-studio-v1.9/src/main/services/agents/services/channels/SessionStreamBus.ts:77` `publish(sessionId, event)`；`:85` `if (this.listenerCount(sessionId) === 0) {`；`:112` `this.emit(sessionId, event)` | `Select-String -Path "...\SessionStreamBus.ts" -Pattern "publish\(sessionId\|listenerCount\(sessionId\) === 0\|this.emit\("` |
| C6 | 主进程投递：16ms 合帧 / 2000 上限 / terminal 优先 | `.../channels/sessionStreamDelivery.ts:3` `export const DEFAULT_STREAM_DELTA_FLUSH_MS = 16`；`:4` `export const DEFAULT_MAX_PENDING_CHUNKS = 2000`；`:125` `export function createSessionStreamDelivery(`；`:170-175` `if (pending.length >= maxPendingChunks) { flush(sessionId); return }`；`:181-192` terminal 优先分支；`:195-198` text-delta 入队 | `Select-String -Path "...\sessionStreamDelivery.ts" -Pattern "DEFAULT_STREAM_DELTA_FLUSH_MS\|DEFAULT_MAX_PENDING_CHUNKS\|isTerminalFrameChunk\(chunk\)"` |
| C7 | 2000 上限**只提前 flush，不下压上游**（无背压） | 同 C6 的 `:166-175`：`enqueueDelta` 满即 `flush`，返回；无 `throw`/无 credit/无 ack | 读 `:166-175` 原文 |
| C8 | terminal 专用 IPC 通道**默认 OFF**，理由=renderer 主线程可用性 | `cherry-studio-v1.9/src/renderer/src/services/subagent/terminalFrameChannel.ts:52-59`：`export function isTerminalDedicatedChannelEnabled()`；注释「默认 OFF（R9 A/B 定案：专用通道未取得统计显著收益；帧→renderer 的真实瓶颈是 / renderer 主线程可用性，不是 chunk 队列）」；`:58` `return false` | `Select-String -Path "...\terminalFrameChannel.ts" -Pattern "isTerminalDedicatedChannelEnabled\|默认 OFF"` |
| C9 | IPC 单通道承载所有会话与语义 | `.../channels/sessionStreamIpc.ts:228` `mainWindow.webContents.send(IpcChannel.AgentSessionStream_Chunk, chunk)`；`cherry-studio-v1.9/src/preload/index.ts:977` `ipcRenderer.on(IpcChannel.AgentSessionStream_Chunk, listener)` | `Select-String -Path "...\sessionStreamIpc.ts" -Pattern "AgentSessionStream_Chunk"`；`...\preload\index.ts` 同 |
| C10 | renderer 逐 chunk 回调、只按 sessionId 过滤（无 lane） | `cherry-studio-v1.9/src/renderer/src/hooks/agents/useSessionStream.ts:31-34` `onChunk((chunk) => { if (chunk.sessionId !== sessionId) return; stableOnChunk(chunk) })` | `Select-String -Path "...\useSessionStream.ts" -Pattern "sessionId !== sessionId"`（实际为 `chunk.sessionId !== sessionId`） |
| C11 | 块级有帧预算：rAF 合并 + 150ms 节流 + 每 5 次 delta 强制提交 | `.../store/thunk/messageThunk.ts:1011` `const commitBlockUpdateToStore = (id: string, blockUpdate: any) => {`；`:1014-1016` 帧内合并 latest-wins；`:1019` `const rafId = requestAnimationFrame(`；`:970` `}, 150)`；`:992` `const F2_FORCE_COMMIT_DELTAS = 5` | `Select-String -Path "...\messageThunk.ts" -Pattern "commitBlockUpdateToStore\|requestAnimationFrame\(\) =>|F2_FORCE_COMMIT_DELTAS"` |
| C12 | 集群树直接双订阅 messages + messageBlocks | `cherry-studio-v1.9/src/renderer/src/pages/agents/components/ClusterTreeTrigger.tsx:893-897` `const messagesState = useSyncExternalStore(store.subscribe, () => store.getState().messages, ...)`；`:898-902` 同 `messageBlocks` | `Select-String -Path "...\ClusterTreeTrigger.tsx" -Pattern "useSyncExternalStore\("` |
| C13 | 每次 delegatedSessions 变化 ⇒ vm 重建 + layout | `ClusterTreeTrigger.tsx:1433` `const vm = useMemo(() => {`（依赖数组 `:1451-1459` 含 `scopedWithOptimistic`）；`:1507` `const layout = useMemo(() => (vm ? memoizedLayoutClusterTree(vm) : null), [vm])` | 同上，`-Pattern "const vm = useMemo\|memoizedLayoutClusterTree"` |
| C14 | 同一次变化再触发 20 份历史快照重算 | `ClusterTreeTrigger.tsx:1530-1549` `const buildTurnSnapshot = useCallback(... [arbitrationTick, delegatedSessions, rootSessionId, stateOfChildStatic])`；`:1551-1555` `const turnHistory = useClusterTurnHistory({ sessionId, plan: turnPlan, buildSnapshot: buildTurnSnapshot })`；`.../hooks/useClusterTurnHistory.ts:20` `export const MAX_CLUSTER_TURN_HISTORY = 20`；`:41-52` 循环 `buildSnapshot(turn)` | `Select-String -Path "...\useClusterTurnHistory.ts" -Pattern "MAX_CLUSTER_TURN_HISTORY\|buildSnapshot\(turn\)"` |
| C15 | 子树活动 = 1.5s 定时器 × N 节点并发查询 | `ClusterTreeTrigger.tsx:1310` `const timer = window.setInterval(() => setSubtreeRefreshTick((value) => value + 1), 1500)`；`:1277-1286` `void Promise.all(subtreeActivityNodeIds.map(async (nodeId) => { ... await subtreeActivityApi(sessionIdOf(nodeId)) ... }))` | `Select-String -Path "...\ClusterTreeTrigger.tsx" -Pattern "setInterval\(|Promise.all\(subtreeActivityNodeIds"` |
| C16 | 委派区 reload：多边沿 + 60ms 去抖 + 全量 BFS（≤64） | `.../hooks/agents/useChildSessions.ts:55-103` `collectChildSessionsBfs`；`:219-222` `timer = setTimeout(() => { timer = null; void reload() }, 60)`；`:30` `export const MAX_SUBTREE_NODES = 64` | `Select-String -Path "...\useChildSessions.ts" -Pattern "MAX_SUBTREE_NODES\|}, 60\)"` |
| C17 | 桥的完整 counters（sseWrite*/sseClient*/readCoalesce*）存在，但主进程/renderer 段无对应队列指标 | `u0_http_bridge.py:5129-5146`（`sseWriteBatches / sseWriteFrames / sseWriteMaxBatchMs / sseWriteDrops / sseClientBusy / sseClientCapacity / readCoalesceLeaders / readCoalesceTtlMs`…）；主进程侧仅 `pendingCount(sessionId)`（`sessionStreamDelivery.ts:220`）无对外暴露 | `Select-String -Path "modules\模块0_核适配层\u0_http_bridge.py" -Pattern "sseWriteBatches\|sseClientBusy\|readCoalesceTtlMs"` |
| C18 | R10 P1（共享 facts store 单订阅）实测**变差** | `cherry-studio-v1.9/src/renderer/src/services/subagent/f02OptimizationSwitches.ts:19-23`：注释 `A/B 证伪（useSyncExternalStore 双订阅触发两次同步提交，D_total +121ms / B_render +125ms）⇒ 生产默认 OFF`；`:21-23` `isSharedFactsStoreEnabled()` 返回 `readFlag('__eureka_facts_store_shared', false)` | `Select-String -Path "...\f02OptimizationSwitches.ts" -Pattern "121ms\|__eureka_facts_store_shared"` |
| C19 | P2/P3 已回滚（不显著 / 无差），保留 opt-in | 同文件 `:25-29`（`isSkipTerminalSubtreeProbeEnabled` 注释「14 对交错 A/B：D_total −10.6ms / t=−0.80（不显著）」）；`:31-35`（`isStableTreeNodesEnabled` 注释「7 对交错 A/B：D_total −0.2ms / t≈0」） | 同上 |
| C20 | 多实例端口谱（跨实例公平分析的载体） | `AGENTS.md:460`（vite=5173+N / cdp=9333+N / api=23333+N）；`STARTUP.md:107-108` | `Select-String -Path "AGENTS.md" -Pattern "5173\+N"` |

---

## 三、缺口 → 证据映射（S1–S12）

| 缺口 | 主证据 | 反证/旁证 |
|---|---|---|
| S1 renderer 无优先级 | C10（`useSessionStream.ts:31-34` 只按 sessionId 过滤） | C8（传输级优先实测无收益 ⇒ 缺的是渲染级） |
| S2 无跨层优先级契约 | C3（桥只 2 类型）+ C6（主进程只看 `subagent-terminal`）+ C10（renderer 无） | 三层各自重算同一判定 |
| S3 无帧内预算 | C11（块级有）+ C12/C13（树/历史无） | 685 mutation / 2 节点（N6） |
| S4 事件风暴放大器 | C13 + C14 + N8 | `derived_models.amdahl.*.history_20_ms` |
| S5 轮询放大器 | C15 | `u0_capacity_params.py:133-136`（只读轮询风暴前科，1.3–13.4s 排队） |
| S6 无背压 | C7（2000 只提前 flush）+ C17（无队列指标） | 桥有 dropping（C1）⇒ 压力后移 |
| S7 无跨会话合拍 | C6（`pendingBySession` / `timerBySession` 每会话一个定时器） | N7（multi-session p95 864 vs 757） |
| S8 饥饿/不公平 | C9（单通道）+ S1（无 aging） | C8（绕过队列无收益 ⇒ 终点无车道） |
| S9 跨实例无公平 | C4（client 池 8 先到先得） | `u0_capacity_params.py:133-136` |
| S10 长任务无切片 | C13（同步 build+layout）+ C16（同步 BFS） | N2（`commit_to_dom 48.4ms` ≈ 3 帧） |
| S11 终态只有传输级快车道 | C8（实测无收益、默认 OFF） | 渲染级快车道不存在（无 terminal-only patch 路径） |
| S12 队列不可观测 | C17 | 只有桥 counters；主/渲染段空白 |

---

## 四、候选 → 收益依据映射（C1–C7）

> 全部收益区间为 `[推断]`，下表只说明**推导依据**，不构成实测。

| 候选 | 收益依据（逐条可查） |
|---|---|
| C1 多车道 | ①`p95−p50 = 393.7ms`（N4）是"等待"；②C8 证明"传输级车道"无效 ⇒ 收益只在渲染级；③`commit_to_dom 48.4ms`（N2）是车道后的下界参考 |
| C2 帧预算 | ①`derived_models.projection_300ms.levers` L1（−10~−45）/ L3（−20~−60）；②N6（重复提交直接证据）；③C11（块级预算已存在 ⇒ 范式可复制） |
| C3 跨会话合拍 | ①N7（multi vs single）；②C6（每会话定时器结构）；③N8（历史重算随 N 增长） |
| C4 终态渲染级快车道 | ①C8 的失败理由；②`stateOfChild`/`terminalFacts` 已是独立读面（C13 依赖数组）；③N2 的 `store→commit 170.4` 是终态当前要付的成本 |
| C5 背压 | ①C7（无下压）；②C1（桥侧 dropping 模式已验证可行）；③C17（无指标 ⇒ 无法证明不需要） |
| C6 准入 | ①N4/N7（p95 与 N 同向）；②`derived_models.memory.feasibility`（100 并发在 8G 不可行，`hot` 才是现实目标） |
| C7 切片 | ①N2 `commit_to_dom 48.4ms`；②C13/C16 同步不可中断；③`derived_models` 未把切片列为杠杆（间接表明优先级低） |

---

## 五、不可判定项 → 需要的测量（交 group lead / R11）

| 项 | 需要的观测 | 建议探针 | 时间/资源墙 |
|---|---|---|---|
| U1 commits/termination | React Profiler `onCommit` + `PerformanceObserver('longtask')` | F02 既有 f02Mark 插桩点（`ClusterTreeTrigger.tsx:1509-1527` 已有 `vm`/`commit`/`paint` 打点）扩展计数 | ≤120s/案（F40 适配器入口） |
| U2 queueDepth（主/渲染） | 主进程 `pendingCount(sessionId)` 采样；renderer 每 flush ack | `sessionStreamDelivery.pendingCount` 已是公开方法（`:220`） | 同上 |
| U3 跨会话污染量 | 会话 A 持续 streaming 时测会话 B 终态 | 交错 A/B（R10 P1–P3 范式） | ≥14 对 |
| U5 风暴频率/丢弃率 | synthetic 100 subagent 事件率 | 复用 `u0_http_bridge.py` counters（C17）+ 主进程新增 depth | 单轮 ≤5min |
| U7 跨实例公平 | 双 offset 实例，一端风暴 | `EUREKA_SPECTRUM_OFFSET` + `OFFSET_REGISTRY.md` | 串行启动，avail ≥6144MB |

---

## 六、诚实边界

1. 本 WP **未新增任何测量**；所有 `[实测]` 均转引自 `evidence/*.json`（R10 采样复算）与代码原文。
2. 所有 p50/p95 改善区间、组合投影均为 `[推断]`，**必须 R11 A/B 验证**；不得在 R11 前作为承诺引用。
3. C6 的 K 值（8–16）依赖 WP4 的 `m_session` 边际，而该值在 `derived_models.json:194` 明确标为 `UNMEASURED` ⇒ 本 WP 的 K 只是占位建议。
4. 未触达：f37/f39/f27/blackbox/模块8/10/12 的消费面（跨支线复用归 WP5）；多实例架构归 WP3；内存公式归 WP4。
5. 未进入 live：本轮不触发 §4.16 资源门，也不构成任何产品红/绿判定。
