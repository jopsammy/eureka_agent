# R10.1 · WP2（Q3 排队/调度）现状图 + 缺口清单 + 候选方案

> **角色**：WP2 叶执行者（general）。Group lead = 上游 S5 权威代表。本文件只做 WP2 正文，不向下委派。
> **性质**：只读静态分析 + 引用既有实测；**未起实例、未跑 live、未改任何产品/核/public/根 AGENTS**。
> **唯一依据**：`.trae/specs/f34-subagent-hang-guard/ledger/R10_1_RESEARCH_PLAN.md`（§5 Q3 / §7 / §8 / §9 / §14）。
> **基线来源**：`test_reports/f34/r10_1/evidence/tier_metrics.json`、`derived_models.json`（均 `[实测]`，R10 采样复算）。
> **标注约定**：`[实测]` = 有 JSON 证据字段或代码行可直接复核；`[推断]` = 由实测/代码结构推导，**必须 R11 A/B 验证**；`[UNMEASURED]` = 本轮无法取得，附测量方案。

---

## 0. 一句话结论

**瓶颈不在"帧送不到"，而在"帧到了之后没有车道、没有帧预算、没有背压"——即 renderer 内部（IPC 接收 → store 提交 → React commit）这一跳是唯一的无调度区（唯一例外：消息块这一条语义有块级 rAF 预算，见 §1 跳 4）。** 上游桥已有 delta/terminal 双车道 + 写合并 + 有界 dropping 队列 `[实测代码]`，主进程已有 16ms text-delta 合帧 + terminal 优先 `[实测代码]`，但**一旦跨过 IPC，所有会话、所有语义域、所有优先级塌缩成同一条同步 commit 队列**。R10 的 mirror A/B 已把这一结论钉死：`帧→renderer −378.1ms（t=−7.34，7/7 wins）` 而 `store→commit +13.9ms（t=4.07，0/7 wins，即变差）` `[实测]`——帧提前到了，只是更早地排进更忙的队列。

---

## 1. 现状三层五跳（含每跳的队列/车道/背压实况）

```
┌───────────────────────────────────────────────────────────────────────────────────────┐
│ 跳 0  核 opencode（单 loop）                                                            │
│   逐事件 SSE 发布：session.next.text.delta / step.ended / message.updated / session.*   │
│   无 per-session 合批；每 token 一帧                                                 │
│   证据：桥侧 DELTA_EVENT_TYPES = {session.next.text.delta, .reasoning.delta} [实测代码] │
└──────────────────────────────────┬────────────────────────────────────────────────────┘
                                   │ ① SSE（HTTP 长连接，全量事件、不按会话过滤）
┌──────────────────────────────────▼────────────────────────────────────────────────────┐
│ 跳 1  桥 u0_http_bridge.py（多线程 HTTP server + 全局 asyncio loop）                    │
│   ┌─ SSE 客户端 token 池 = 8（BoundedSemaphore，槽满 503 快速失败）  [实测代码]          │
│   ├─ 写合并泵：20ms 批刷 / 单次 ≤256KB / 4MB 硬上限  [实测代码]                         │
│   ├─ 有界 dropping 队列 256：**delta 可丢 / terminal 直通保序**  [实测代码]              │
│   ├─ 只读端点微合流 TTL 500ms（in-flight+缓存）  [实测代码]                             │
│   └─ 治理消费出读循环（独立线程 + 有界队列，overflow 丢最新+计数）  [实测代码]            │
│   ⇒ 结论：**桥是当前唯一"有车道 + 有背压 + 有观测"的一跳**                              │
└──────────────────────────────────┬────────────────────────────────────────────────────┘
                                   │ ② 内存分发（主进程内 in-process）
┌──────────────────────────────────▼────────────────────────────────────────────────────┐
│ 跳 2  主进程 SessionStreamBus.publish（per-session EventEmitter，同步扇出）             │
│   无 per-session 队列；无合批；无优先级；listenerCount=0 ⇒ 丢帧+告警（不阻塞）           │
│   证据：SessionStreamBus.ts:77-113 [实测代码]                                          │
│                                                                                        │
│   紧接 SessionStreamDelivery（主进程侧唯一的调度器）：                                 │
│   ├─ text-delta：16ms 合帧（同 session+同 partId 才合并）  [实测代码]                   │
│   ├─ maxPendingChunks = 2000（满 ⇒ 提前 flush，**不对上游施压**）  [实测代码]           │
│   └─ terminal：优先 sendTerminal（专用 IPC 通道）否则 sender.send  [实测代码]           │
└──────────────────────────────────┬────────────────────────────────────────────────────┘
                                   │ ③ IPC：**单通道** IpcChannel.AgentSessionStream_Chunk
                                   │    所有会话 + 所有语义（delta/终态/控制）共用一条流
                                   │    terminal 专用通道已实现但 renderer 侧 **默认 OFF**（R9 A/B 无显著收益）
                                   │    证据：terminalFrameChannel.ts:52-59 [实测代码]
┌──────────────────────────────────▼────────────────────────────────────────────────────┐
│ 跳 3  renderer preload → useSessionStream.onChunk（逐 chunk 回调，按 sessionId 过滤）   │
│   证据：useSessionStream.ts:31-34；preload/index.ts:977-978 [实测代码]                  │
└──────────────────────────────────┬────────────────────────────────────────────────────┘
                                   │ ④ 逐 chunk → store dispatch（无跨会话合拍）
┌──────────────────────────────────▼────────────────────────────────────────────────────┐
│ 跳 4  renderer store（messageThunk）——**局部有帧预算**                                   │
│   ├─ 块更新：150ms throttle + rAF 帧内合并（latest-wins，每帧最多 1 次提交/块）          │
│   ├─ F2 强制提交：每累计 5 次节流调用强制一次可见提交（保证 frames_per_delta ≥0.2）      │
│   └─ 证据：messageThunk.ts:965-976 / 992 / 1000-1055 [实测代码]                          │
│   ⇒ **只覆盖"单个消息块"这一条语义**，不覆盖集群树 / 终态 / 治理事实 / 归档             │
└──────────────────────────────────┬────────────────────────────────────────────────────┘
                                   │ ⑤ useSyncExternalStore → React 同步提交
┌──────────────────────────────────▼────────────────────────────────────────────────────┐
│ 跳 5  React commit（**本链路唯一无调度、无预算、无背压的一跳**）                         │
│   ├─ ClusterTreeTrigger 直接订阅 messages + messageBlocks 两个 store 切片                │
│   │    证据：ClusterTreeTrigger.tsx:893-902 [实测代码]                                  │
│   ├─ 每个 delegatedSessions 变化 ⇒ vm 重建（buildHostClusterTree）+ memoizedLayout      │
│   │    证据：ClusterTreeTrigger.tsx:1433-1459、layout:1507 [实测代码]                   │
│   ├─ 同一变化再 ⇒ 20 份历史回合快照重算（MAX_CLUSTER_TURN_HISTORY=20）                  │
│   │    证据：useClusterTurnHistory.ts:20/38-64 + ClusterTreeTrigger.tsx:1530-1555 [实测]│
│   ├─ 子树活动探测：1.5s 定时器 × N 个节点并发 Promise.all（N = 根 + 全部当前树节点）     │
│   │    证据：ClusterTreeTrigger.tsx:1277-1286 / 1308-1312 [实测代码]                    │
│   └─ 委派区 reload：多层触发边沿 + 60ms 去抖 + 全量 BFS（≤64 节点）                      │
│        证据：useChildSessions.ts:146-176 / 208-228 / 236-245 [实测代码]                  │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

### 1.1 各跳实测代价（base_single，`[实测]`，`derived_models.json:4-16`）

| 段 | p50 ms | 归属跳 | 备注 |
|---|---|---|---|
| `click_and_pre` | 17.8 | 0 | 点击+前置 |
| `A_main` | 119.0 | 0→2 | 主进程取数/唤醒 |
| `frame_to_stream` | 4.8 | 2→3 | **P4 修后已不是瓶颈** |
| `stream_to_store` | 2.4 | 3→4 | 入 store |
| `store_to_commit` | **170.4** | 4→5 | **占 D_proj 47.8%** |
| `commit_to_dom` | 48.4 | 5 | 布局/绘制 |
| **D_total_click p50 / p95** | **363.4 / 757.1** | — | `tier_metrics.json:188-193` |

### 1.2 尾部分布（`[实测]`，`tier_metrics.json`）

| tier | p50 | p95 | p95−p50 | mutation_events p50/p95 | DOM 节点 p50 |
|---|---|---|---|---|---|
| single | 363.4 | 757.1 | **393.7** | 685 / 1111 | 2 |
| tool-in-flight | 361.7 | 783.4 | 421.7 | 757 / 1271 | 2 |
| multi-session | 378.6 | 864.1 | **485.5** | 1091.5 / 2192.2 | 0 |
| long-tail | 456.6 | 831.5 | 374.9 | 1028.5 / 1647.6 | 4.5 |
| parent | 440.0 | 839.4 | 399.4 | 902.5 / 1430.8 | 3.5 |
| deep | 472.8 | 816.8 | 344.0 | 959.5 / 1488 | 4 |
| chain | 353.2 | 794.4 | 441.2 | 811 / 1301 | 2 |

**读法（关键）**：single 只有 2 个 DOM 节点，却有 685–1111 次 DOM mutation ⇒ 提交量不是"树上节点多"，而是**同一语义被反复提交**。p95−p50 稳定在 **344–486ms**，与 mutation 数同向（multi-session 最大）⇒ 尾部 = **排队等别人的提交**，不是本职工作量。

---

## 2. 缺口清单（S1–S12）

> 编号沿用 R10.1 §9「现状排队图 + 缺口清单（S1–S11 式）」。每条给出代码/证据定位与"为什么是缺口"。

| # | 缺口 | 代码 / 证据定位 | 判据（为什么成立） |
|---|---|---|---|
| **S1** | **渲染层无优先级**：跨过 IPC 后不分 terminal / control / turn-boundary / delta | 跳 3–5 全链无 priority 参数：`useSessionStream.ts:31-34`（`onChunk` 只按 sessionId 过滤）、`sessionStreamDelivery` 的优先级**止步于主进程**（`sessionStreamDelivery.ts:177-202`） | 桥有 2 车道、主进程有 terminal 优先，但 renderer 收到时**只剩"一个 chunk 回调"**；优先级信息在 IPC 边界丢失 |
| **S2** | **无跨层统一优先级契约**：4 层各自定义、语义不一致 | 桥：`DELTA_EVENT_TYPES` 只有 2 类型（`u0_http_bridge.py:1969-1974`）；主进程：`isTerminalFrameChunk` 只看 `rawValue.type==='subagent-terminal'`（`sessionStreamDelivery.ts:17-21`）；renderer：无 | 同一事件的"是否可丢/是否优先"在每层重算且口径不同 ⇒ 无法做端到端 SLO，也无法对账 |
| **S3** | **无帧内预算（无 amortization）**：提交不按帧计预算，事件来多少提交多少 | 局部有：`messageThunk.ts:1000-1028`（块级 rAF 合并）、`:1049-1051`（每 5 次 delta 强制一次）。**但** `ClusterTreeTrigger.tsx:893-902` 的 `useSyncExternalStore` 在 store 每次变更后同步提交，无预算门 | 局部预算只保护"主文本块"，不保护集群树/终态/归档；跨语义的提交总量无上限 |
| **S4** | **事件风暴放大器（1 事件 → N 份派生重算）** | `ClusterTreeTrigger.tsx:1185-1193`（turnPlan 重算）→ `:1530-1549`（`buildTurnSnapshot` 依赖 `delegatedSessions`）→ `useClusterTurnHistory.ts:38-64`（对 **20** 个历史回合逐个 `buildSnapshot`）→ `:1433-1459`（当前 vm 同时重建） | 一个 `delegatedSessions` 变化 ⇒ 20+1 次 VM 构建 + 1 次 layout；R10 已量化 20×0.025ms@≤5 节点（`derived_models.json:24`），在 500 节点 = 20×2.53ms ≈ 50.6ms/事件（`derived_models.json:43-50`）`[推断]` |
| **S5** | **轮询放大器（1.5s × N 节点的并发 IPC）** | `ClusterTreeTrigger.tsx:1308-1312`（`setInterval 1500`）+ `:1277-1286`（`Promise.all(subtreeActivityNodeIds.map(...))`） | N=100 时 = 每 1.5s 100 个主进程查询；与 §Q4 的"只读轮询风暴"同族（`u0_capacity_params.py:133-136` 已记录该前科） |
| **S6** | **无背压（renderer → main 方向完全缺失）** | `sessionStreamDelivery.ts:4`（`maxPendingChunks=2000` 只是**提前 flush**，不下压上游）；`:170-175`（满即 flush，无拒绝/无 credit）；主进程无 `queueDepth` 暴露给 healthz | 桥侧有 dropping 队列（`u0_http_bridge.py:1982-2009`），主进程侧只有"提前吐出去"⇒ **压力被推到 renderer**，而 renderer 是最不能丢的地方 |
| **S7** | **无跨会话合拍（coalescing 只在会话内）** | `sessionStreamDelivery.ts:135-175`：`pendingBySession` + `timerBySession` **每会话一个 16ms 定时器**；无全局 flush 节拍 | 多会话时 = 多个定时器 + 多个 flush + 多次跨会话提交；multi-session p95 864 vs single 757（`tier_metrics.json`）`[实测]` 正是这种污染的下界证据 |
| **S8** | **饥饿 / 不公平（busy 会话阻塞别的会话的终态）** | 结构性：IPC 单通道（`preload/index.ts:977`）+ React 单线程同步提交；无 per-session 配额、无 aging | 一个会话的重提交窗口可直接把另一会话的 terminal 推到下一窗口之后；专用 terminal 通道无收益（`terminalFrameChannel.ts:56-58`）即为该饥饿的**反证**：绕过队列没用，因为终点无车道 |
| **S9** | **跨实例无公平** | 桥 `BRIDGE_SSE_CLIENT_MAX = 8`（`u0_capacity_params.py:141`）为**先到先得 token 池**，无 per-instance 配额、无权重 | N 实例中任一实例的连接风暴可占满 8 槽（如复刻 `u0_capacity_params.py:133-136` 记载的 1.3–13.4s 交互路径排队） |
| **S10** | **长任务无切片（不 yield）** | `layout:1507 memoizedLayoutClusterTree(vm)`、`buildHostClusterTree:1438`、`useChildSessions.collectChildSessionsBfs:55-103`（长 BFS）全为同步不可中断 | 单次同步工作超过一帧 ⇒ 后续 terminal 只能等；R10 的 `commit_to_dom 48.4ms` `[实测]` 已接近 3 帧 |
| **S11** | **终态无"渲染级"快车道（只有"传输级"）** | 传输级已做且判死：`terminalFrameChannel.ts:52-59`「默认 OFF（R9 A/B 定案：专用通道未取得统计显著收益；帧→renderer 的真实瓶颈是 renderer 主线程可用性）」`[实测代码 + 实测 A/B 结论]`。渲染级（终态单次 patch、绕开 vm/历史重算）**不存在** | 现有快车道只改变"谁先到"，不改变"到了之后要付多少" ⇒ 与实测一致（无收益） |
| **S12** | **队列不可观测** | 桥有完整 counters（`u0_http_bridge.py:5129-5146`：sseWrite*/sseClient*/readCoalesce*）；**主进程与 renderer 段零队列指标** | 无法回答"p95 里有多少是排队" ⇒ p95 归因只能靠 A/B 反推（R10 已用此法）`[推断]` |

### 2.1 缺口之间的因果（不是并列清单）

```
S2（无统一优先级）
   ├─ S1（renderer 无车道）
   ├─ S7（无跨会话合拍）
   └─ S8（饥饿）
S3（无帧预算）+ S4（N 份派生）+ S10（无切片）
   → 单次提交窗口变长 → p95−p50 变大
S6（无背压）
   → 压力后移到 renderer → 队列深度不可见 → S12
S9（跨实例无公平）
   → 一个实例可耗尽桥池 → 其它实例 A_main 变长（119ms 的上界抬升）
```

---

## 3. 候选方案（含收益区间 / 置信度 / 九维永久账单）

> **所有 p50/p95 区间均为 `[推断]`，必须 R11 A/B 验证**；区间依据写在每行 basis。
> **区间不可相加**：候选间高度重叠（见 §3.9 组合投影）。

### C1 多车道优先级（渲染层，非传输层）

**做法**：在 IPC 边界保留 `lane` 字段（`terminal > control > turn-boundary > delta`），renderer 侧按 lane 维护 3–4 个有界队列，**每帧按 lane 顺序取一批**（terminal 每帧必走，delta 至多 1 批/帧/会话）。

| 项 | 内容 |
|---|---|
| 预期 p50 | **−5 ～ −15ms** `[推断]`。basis：p50 时队列浅，terminal 已在同批内，收益主要来自去掉重复 vm 重算之外的排序开销 |
| 预期 p95 | **−80 ～ −200ms** `[推断]`。basis：p95−p50 = 393.7ms `[实测]` 是"等别人"；车道把 terminal 的最坏等待压到 1 帧（16.7ms）+ 自身 commit（≈48.4ms `[实测]`） |
| 置信度 | **中低**。反证已在手：传输级车道（terminal 专用 IPC 通道）**实测无收益** ⇒ 收益只在"渲染级"成立，而渲染级尚未实现，无直接实测 |
| 九维账单 | ①架构债：跨 4 层 lane 语义必须**单点定义**（现已在 4 处各写一份：S2）②维护：新增 lane 状态机 + 顺序不变式测试 ③运行时：4 个有界队列，常驻 KB 级 ④正确性：**重排序风险**（T-13 / 三值 / 归档顺序）— 最大风险 ⑤平台：无锁定 ⑥测试矩阵：需 dual-path A/B + 顺序不变式 + 丢帧语义 ⑦故障域：不扩大 ⑧治理：不得让 delta 丢弃影响对账（**只延时不丢弃**）⑨可观测：需 per-lane depth/age 指标 |
| 分类 | **条件收益**（依赖 S2 一并落地，否则只是又一层局部优先级） |

### C2 帧内预算（统一 commit 预算器）

**做法**：全局帧预算器：`rAF` 内按 8ms 软预算耗尽即让出，剩余工作进下一帧；**每帧至少 1 次 terminal 提交**；非关键语义（历史快照、归档、治理事实）走"空闲额度"（预算剩余时才做）。

| 项 | 内容 |
|---|---|
| 预期 p50 | **−25 ～ −70ms** `[推断]`。basis：`derived_models.json:74-98` 的 L1（−10~−45）+ L3（−20~−60），二者本质都是"减少提交次数/缩小提交树"，帧预算为其通用化 |
| 预期 p95 | **−70 ～ −180ms** `[推断]`。basis：把长提交窗口切成 ≤1 帧片后，后续 terminal 不必等整块完成 |
| 置信度 | **中**。L1/L3 的区间本身是 `[推断]`（derived_models 自标 `medium` / `low-medium`），但 685 mutation / 2 节点 `[实测]` 提供了"重复提交确实存在"的直接证据 |
| 九维账单 | ①架构债：**必须定义一个"提交优先级分类表"**，长期随语义增长维护 ②维护：预算器 + 分类表 + 降级路径 ③运行时：rAF 调度开销（微秒级），可能增加总帧数 ④正确性：延迟可见性（用户在极端负载下看到"非关键信息慢半拍"）⑤平台：依赖 rAF（Chromium 可）⑥测试：需帧序断言 + 可见性时序断言 ⑦故障域：不扩大 ⑧治理：历史/归档延后须仍可幂等重算（现设计已是纯派生，`useClusterTurnHistory.ts:1-12` 声明幂等 ⇒ 兼容）⑨可观测：提交次数/帧、超预算帧数 |
| 分类 | **纯收益为主**（无新增失败模式；仅"可见性延后"这一语义代价，且已有三值/幂等兜底）。**但** 落地前提是 C1 的 lane 概念存在，故与 C1 合价 |

### C3 跨会话合拍（coalescing）

**做法**：把"每会话一个 16ms 定时器"改为**单一全局 flush 节拍**（1 帧一次），每次 flush 对所有 dirty 会话各出一批；renderer 侧对同一语义域（终态事实 / 树 vm / 历史）做 dirty-set 合并，同一帧内同域多次失效只算一次。

| 项 | 内容 |
|---|---|
| 预期 p50 | **−10 ～ −35ms** `[推断]`。basis：multi-session mutation 1091.5 vs single 685（+59%）`[实测]`，其一半可归因于跨会话重复失效 |
| 预期 p95 | **−60 ～ −160ms** `[推断]`。basis：multi-session p95 864 vs single 757（+107ms）`[实测]` 为下限 |
| 置信度 | **中**。有直接的分层对比实测（tier 差值），但"合并能拿回多少"未测 |
| 九维账单 | ①架构债：全局 flush 成为单点（也是单写者，符合治理偏好）②维护：定时器语义从"每会话"变"全局"，需重写 `sessionStreamDelivery` 的 timer 域 ③运行时：更低（定时器数 O(1) 而非 O(会话)）④正确性：**跨会话帧序不变**（仍保每会话 FIFO），但"同帧多会话"的可见性顺序失去时间戳区分 ⑤平台：无 ⑥测试：多会话交错 + 顺序不变式 ⑦故障域：**全局 flush 挂 = 全部会话停**（单点故障，需 watchdog）⑧治理：单写者更优 ⑨可观测：flush 周期、每 flush 批大小 |
| 分类 | **纯收益**（运行时更低、定时器更少），唯一代价是全局接拍的单点与"同帧序"语义需写清 |

### C4 终态渲染级快车道（terminal-only patch）

**做法**：终态不再走"通用 chunk → store → 全树 vm → 20 份历史"的路径，而是写一个**独立的 terminal-facts 切片**，并由一次 `rAF` 单点 patch 提交（只 patch 受影响节点的 `data-state`/时间戳），树 vm/历史走 C2 的空闲额度延后重算。

| 项 | 内容 |
|---|---|
| 预期 p50 | **−15 ～ −45ms** `[推断]`。basis：终态当前要付 `store→commit 170.4` 的一段 + 20 份历史重算；快车道把终态的**关键可见**压到接近 `commit_to_dom 48.4` `[实测]` |
| 预期 p95 | **−40 ～ −110ms** `[推断]`。basis：同 C1，但只针对终态路径，收益上界低于 C1（不解决 delta 占道） |
| 置信度 | **中**。代码结构上可行（terminalFacts 已是独立切片，`ClusterTreeTrigger.tsx:1337-1358` 读它），且传输级快车道失败恰恰说明"要改的是渲染级"这一因果；但绝对毫秒未测 |
| 九维账单 | ①架构债：终态变成**双路径**（fast patch + 后续重算），必须保证二者收敛（幂等）②维护：双路径一致性测试 ③运行时：略增（一次额外 patch）④正确性：**双路径分叉风险**——fast patch 与后续 vm 重算若不一致会出现"闪回" ⑤平台：无 ⑥测试：需 fast/slow 收敛断言 + 重放 ⑦故障域：不扩大 ⑧治理：终态三值/runId 不得被 fast path 合成（现已有 `noteRunIdEvidence` 禁止 renderer 合成的纪律，`ClusterTreeTrigger.tsx:1314-1332`）⑨可观测：fast path 命中率、收敛延迟 |
| 分类 | **条件收益**（双路径是永久债；只有与 C2 的"空闲额度重算"合并才不产生双路径） |

### C5 背压（renderer → main credit/ack + 队列可观）

**做法**：renderer 每次 flush 回一个 `ack(seq, queueDepth)`；主进程在 `pending` 超阈值时**降级为合帧更粗**（16→50ms）或对 delta 走 drop-and-mark（丢中间态，回一个 `dirty` 信号让 renderer 事后强拉快照）；healthz 暴露主进程/渲染层 queueDepth。

| 项 | 内容 |
|---|---|
| 预期 p50 | **0 ～ −5ms** `[推断]`。basis：低负载时背压不触发（不改变稳态） |
| 预期 p95 | **−50 ～ −150ms（仅风暴期）；平静期 0** `[推断]`。basis：把"无界等待"换成"有界丢弃 + 事后快照"，与桥既有 dropping 语义同构（`u0_http_bridge.py:1982-2009`），桥侧已验证该模式的可行性 |
| 置信度 | **中低**。收益高度依赖"风暴发生频率"，而本轮**没有队列深度实测** `[UNMEASURED]` |
| 九维账单 | ①架构债：新增 ack 协议（跨 IPC 契约，非 public）②维护：ack 通道 + 降级状态机 ③运行时：每 flush 一帧 ack（小）④正确性：**丢 delta 会改变"流式可见性"**，必须与 F2 的 frames_per_delta≥0.2 目标对齐（`messageThunk.ts:978-990`）⑤平台：无 ⑥测试：风暴注入 + 丢帧后快照收敛 ⑦故障域：ack 丢失 ⇒ 需超时降级（否则死锁）⑧治理：丢帧必须可对账（drop record 已有范式，`SessionStreamBus.ts:46-58`）⑨可观测：queueDepth/ack 延迟/丢弃率 |
| 分类 | **永久税（轻）**：新增跨进程协议与降级状态机，换来风暴期有界。**平静期无收益** ⇒ 需人类判断是否值得 |

### C6 准入控制（hot set K，冷节点走快照）

**做法**：授权"同时处于 hot（实时订阅 + 全量重算）"的会话数 K（建议 8–16，与 WP4 内存模型对齐）；超出者进入 cold（只保留快照 + 终态边沿，进面板时再拉）。配套"热点切换"必须显式（用户可见），不得静默降级。

| 项 | 内容 |
|---|---|
| 预期 p50 | **N=1：0**；**N=10–100：把 p50 钉在 single 档附近（≈360–390ms），而非随 N 线性恶化** `[推断]`。basis：multi-session p50 378.6 vs single 363.4、p95 864.1 vs 757.1 `[实测]`（`tier_metrics.json`），说明"多会话"已经开始抬 p50/p95，而 deep 472.8 / long-tail 456.6 / parent 440.0 说明深度与长尾另有抬升源 |
| 预期 p95 | **从"无上界"变为 ≤ single p95 量级（≈760–900ms）** `[推断]`。basis：p95 由排队长度决定，K 为排队长度上界 |
| 置信度 | **中**。这是唯一能把 100 subagent 从"必然崩"变成"有界"的候选；但收益形态是**有界性**而非某具体毫秒 |
| 九维账单 | ①架构债：**产品语义债最重**——必须定义"不 hot 意味着什么"（不可见？灰显？只显示终态？）②维护：hot/cold 状态机 + 转换 + 一致性 ③运行时：**降低**（少订阅少重算）④正确性：cold 节点的"实时性"承诺作废，需显式三值 ⑤平台：无 ⑥测试：矩阵（N×K）+ 转换一致性 + 用户可见性 ⑦故障域：**缩小**（热点隔离）⑧治理：与"单核单真相"兼容（真相仍在核/DB，热只是投影）⑨可观测：hot 数、切换次数、cold 延迟 |
| 分类 | **条件收益**（收益大但语义代价必须人类拍板；D4/D5 范围内） |

### C7 长任务切片

**做法**：`buildHostClusterTree` / `memoizedLayoutClusterTree` / `collectChildSessionsBfs` 改为可中断分片（每 5ms 让出一帧），并在分片之间允许 terminal 提交。

| 项 | 内容 |
|---|---|
| 预期 p50 | **0 ～ −8ms** `[推断]` |
| 预期 p95 | **−30 ～ −90ms** `[推断]`。basis：`commit_to_dom 48.4ms` `[实测]` 已含长任务成分 |
| 置信度 | **中低**。切片开销可能抵消收益（这是典型反例领域，§14-4 已警告"naive 方案"） |
| 九维账单 | ①架构债：每个长函数都要变生成器/状态机 ②维护：高（多处改造 + 中断恢复语义）③运行时：切片边界开销 ④正确性：**中途可观测到半成品**（必须保证中间态不渲染）⑤平台：`scheduler.postTask` 可用性 ⑥测试：分片恢复 + 中间态不可见 ⑦故障域：不扩大 ⑧治理：无 ⑨可观测：切片数、每片耗时 |
| 分类 | **永久税（重）**：与收益不成比例，建议**不做**，或仅在 C2 落地后按 Profiler 实测长任务清单**逐点**做 |

### 3.9 组合投影（不可相加，取重叠上界）

| 组合 | p50 | p95 | 说明 |
|---|---|---|---|
| 现状 `[实测]` | 363.4 | 757.1 | `derived_models.json:4-5` |
| C1+C2（车道 + 帧预算）| **300 ～ 330** `[推断]` | **480 ～ 600** `[推断]` | 与 derived L1/L3 重叠 |
| C1+C2+C3 | **280 ～ 315** `[推断]` | **430 ～ 560** `[推断]` | 跨会话污染被合拍吃掉 |
| C1+C2+C3+C4 | **250 ～ 300** `[推断]` | **380 ～ 520** `[推断]` | 与 `derived_models.json:118-121` 的 p50 带 [229.4, 328.4] 一致 |
| +C5+C6 | p50 同上；**p95 变为"有界"** | 上界 = single p95 量级 | 主要作用在 N≥10 |

> **对 Q8（300ms）的含义**：**p50 < 300 在 C1+C2+C3+C4 组合下"可能但不保证"**（落点 250–300 跨线）；**p95 < 300 在本轮所有候选下都不成立**（结构性：单次 commit→DOM 已 48.4ms，p95 的排队项无法压到 0）。这支持 R10.1 §13 D3「300ms 是人感目标而非硬门禁」的推荐。

---

## 4. 为什么这些候选不是"抄一遍已有方案"

| 已有 | 在哪 | 为什么不够 |
|---|---|---|
| delta/terminal 双车道 | 桥 `u0_http_bridge.py:1982-2009` | 只保护"上游到桥"；桥→主进程→IPC 已开始退化（主进程只剩 terminal 一个特判），到 renderer 完全消失 |
| text-delta 合帧 16ms | 主进程 `sessionStreamDelivery.ts:3/195-198` | 按会话独立定时器（S7），不跨会话；只合并 `text-delta` 一种 part |
| 块级 rAF 合并 + 150ms 节流 + F2 强制提交 | renderer `messageThunk.ts:1000-1055` | 只覆盖"单个消息块"；集群树/终态/归档不在此机制内（S3） |
| terminal 专用 IPC 通道 | `terminalFrameChannel.ts`（默认 OFF） | **实测无收益**（`terminalFrameChannel.ts:56-58`），恰好证明"传输级优先级不解决问题" |
| 共享 facts store 单订阅（R10 P1） | `f02OptimizationSwitches.ts:19-23` | **实测变差 +121ms**（双 `useSyncExternalStore` 触发两次同步提交）⇒ 直接证明"合并订阅 ≠ 合并提交"，必须做**提交预算**而不是**订阅合并** |
| 有界 dropping + 只读微合流 | 桥 `u0_capacity_params.py:119-159` | 都在桥；renderer 段无对应物 |

**R10 三条 ROLLBACK 的调度学解读**（`[实测]` 结论 + `[推断]` 归因）：
- P1（共享 store 单订阅）失败 ⇒ `useSyncExternalStore` 的"订阅数"与"提交数"非单调；**先做预算，再做订阅**。
- P2（跳过已终态子树重探）不显著（−10.6ms, t=−0.80）⇒ 轮询不是 p50 主项（但 S5 在 N=100 时会变成主项 `[推断]`）。
- P3（结构/状态分段）无差 ⇒ "稳定节点对象"不是瓶颈；**瓶颈是提交频率，不是 props 比较**。

---

## 5. 器械自检（防空转假绿）

> 本节是验收项：证明"我确实读到了具体行/导出名"，而非凭摘要推断。

| # | 声明 | 自检证据（逐字） |
|---|---|---|
| 1 | 读到 `sessionStreamDelivery.ts` 的真实导出与常量 | `export const DEFAULT_STREAM_DELTA_FLUSH_MS = 16`（:3）、`export const DEFAULT_MAX_PENDING_CHUNKS = 2000`（:4）、`export function createSessionStreamDelivery(`（:125）、`export function mergeTextDeltaChunks(`（:41） |
| 2 | 读到 terminal 专用通道 **默认 OFF** 及其理由原文 | `terminalFrameChannel.ts:56-58`：`// 默认 OFF（R9 A/B 定案：专用通道未取得统计显著收益；帧→renderer 的真实瓶颈是 / renderer 主线程可用性，不是 chunk 队列）。保留 opt-in 作为重 backlog 应急杠杆。` |
| 3 | 读到桥的 delta/terminal 双车道类与两个投递方法 | `u0_http_bridge.py:1982 class _DroppingQueue`、`:1995 def put_delta`、`:2002 def put_terminal` |
| 4 | 读到桥的有界队列实参与投递点 | `u0_http_bridge.py:4743 queue = _DroppingQueue(EUREKA_SSE_DROP_QUEUE_SIZE)`、`:4762 def _enqueue(event: dict)`、`:4764-4767 if _is_delta_event(event): queue.put_delta(frame) else: queue.put_terminal(frame)` |
| 5 | 读到桥容量单点定义的具体值 | `u0_capacity_params.py:141 BRIDGE_SSE_CLIENT_MAX: int = _env_int(8, ...)`、`:119 SSE_COALESCE_FLUSH_MS: int = _env_int(20, ...)`、`:149 BRIDGE_READ_COALESCE_TTL_MS ... 500` |
| 6 | 读到 renderer 的块级帧预算（rAF + 150ms + 每 5 次强制） | `messageThunk.ts:1011 const commitBlockUpdateToStore = (id: string, blockUpdate: any) =>`、`:1019 const rafId = requestAnimationFrame(`、`:970 }, 150)`、`:992 const F2_FORCE_COMMIT_DELTAS = 5` |
| 7 | 读到 P1 被证伪的原始记录 | `f02OptimizationSwitches.ts:19-23`：`A/B 证伪（useSyncExternalStore 双订阅触发两次同步提交，D_total +121ms / B_render +125ms）⇒ 生产默认 **OFF**` |
| 8 | 读到集群树双 store 订阅与 20 份历史重算的真实挂点 | `ClusterTreeTrigger.tsx:893-902`（`useSyncExternalStore(store.subscribe, () => store.getState().messages ...)` 与 `messageBlocks`）、`:1433 const vm = useMemo(() => {`、`:1530 const buildTurnSnapshot = useCallback(`、`:1551 const turnHistory = useClusterTurnHistory({`）、`useClusterTurnHistory.ts:20 export const MAX_CLUSTER_TURN_HISTORY = 20` |
| 9 | 读到 1.5s × N 轮询的真实实现 | `ClusterTreeTrigger.tsx:1310 const timer = window.setInterval(() => setSubtreeRefreshTick((value) => value + 1), 1500)`、`:1277 void Promise.all(`、`:1278 subtreeActivityNodeIds.map(async (nodeId) => {` |
| 10 | 读到委派区刷新边沿与去抖 | `useChildSessions.ts:219 timer = setTimeout(() => {`、`:222 }, 60)`、`:146 const reload = useCallback(async () => {`、`:30 export const MAX_SUBTREE_NODES = 64` |
| 11 | 读到 IPC 单通道与 preload 订阅 | `preload/index.ts:977 ipcRenderer.on(IpcChannel.AgentSessionStream_Chunk, listener)`、`:978 return () => ipcRenderer.off(IpcChannel.AgentSessionStream_Chunk, listener)`；`sessionStreamIpc.ts:228 mainWindow.webContents.send(IpcChannel.AgentSessionStream_Chunk, chunk)` |
| 12 | 读到 SessionStreamBus 无队列、无订阅者即丢的语义 | `SessionStreamBus.ts:85 if (this.listenerCount(sessionId) === 0) {`、`:112 this.emit(sessionId, event)` |
| 13 | 读到底座 p50/p95 与分段 | `tier_metrics.json:188-193`（single `D_total_click` p50 **363.4** / p95 **757.1**）；`derived_models.json:7-16`（`A_main 119.0 / B_render 231.4 / store_to_commit 170.4 / commit_to_dom 48.4`） |
| 14 | 读到 mirror A/B 的三段结论 | `tier_metrics.json:652-668`（`frame_to_stream mean_delta −378.1, t −7.34, wins_on 7 / wins_off 0`）、`:584-599`（`D_total_click −64.7, t −2.26`）、`:635-650`（`store_to_commit +13.9, t 4.07, wins_on 0`） |

**时间/资源墙**：本轮全部为只读文件读取，无 spawn、无实例、无探针 ⇒ 不触发 §4.16 时间墙与资源门；`[实测]` 数字一律来自既有 `evidence/*.json`，本 WP 未新增测量。

---

## 6. 未决 / 未测（诚实边界）

| # | 项 | 状态 | 为什么不可决定 | 测量方案（交 R11 / group lead） |
|---|---|---|---|---|
| U1 | **每次终态到底触发多少次 commit** | `[UNMEASURED]` | 只有 DOM mutation 计数（685/1111），无 React commit 计数 | R11：Profiler `onCommit` 计数 + `PerformanceObserver('longtask')`；判据：commits/termination、>50ms 长任务数 |
| U2 | **队列深度分布（主进程 / renderer）** | `[UNMEASURED]` | 两段都无指标（S12） | R11：主进程 `pendingCount(sessionId)` 采样 + renderer ack 回传；判据：queueDepth p50/p95、超阈次数 |
| U3 | **多会话污染量（会话 B 的 terminal 被会话 A 推迟多少）** | `[UNMEASURED]` | tier 差值只是聚合证据 | R11：交错 A/B——会话 A 持续 streaming 时测会话 B 的 terminal p50/p95 |
| U4 | **C1/C2/C3 的真实毫秒收益** | `[推断]` | 未实现，无法测 | R11：开关化 dual-path A/B（同实例交错，如 R10 P1–P3 范式），≥14 对，报 t 与 wins |
| U5 | **风暴期频率（背压是否值得）** | `[UNMEASURED]` | 无风暴发生频次数据 | R11：合成 100 subagent 事件率（synthetic/replay，无需 live），测 queueDepth 与丢弃率 |
| U6 | **C6 的 K 与 WP4 内存模型的交点** | 待 WP4 | 依赖 WP4 的 `m_session` 边际（`derived_models.json:194` 标 `UNMEASURED`） | WP4 回填 K 候选；本 WP 只给 8–16 的建议区间 `[推断]` |
| U7 | **跨实例公平的具体失真** | `[推断]` | 桥池 8 无配额是代码事实，但"某实例能占满"未实测 | R11：双 offset 实例，一端风暴；判据：另一端 A_main p50 抬升量 |
| U8 | **300ms 是否硬门禁** | 需人类 | 本 WP 只能给"p50 可达 / p95 不可达"的证据 | 呈 D3 裁决（§13） |

---

## 7. 对 R11 的直接输入（本 WP 切片）

1. **优先级契约必须跨 4 层单点定义**（核/桥/主进程/renderer），否则每层各写一份（S2 现状）——建议以 `lane` 字段为唯一载体，落点由 R11 定（非 `public/`，故不走 s0601；但若跨进程，仍是契约级取舍 ⇒ 按 §4.11 呈裁）。
2. **不要先做"订阅合并"**：P1 已证伪（+121ms）。先做**提交预算**（C2），订阅结构后置。
3. **传输级快车道已被判死**：terminal 专用通道默认 OFF 且有实证理由。任何"再开一个优先通道"的提案必须先解释为何这次会不同。
4. **C3（跨会话合拍）性价比最高**：纯收益、降低运行时（定时器 O(1)）、与治理单写者一致；建议 R11 第一刀。
5. **C6（准入）是 100 subagent 的唯一有界手段**，但语义债最重，必须人类拍板（D4/D5 边界内）。
6. **C7（切片）建议不做**——永久税重、收益不确定，属 §14-4 警告的 naive 方案族。

---

## 8. 三段交接（rules-5）

- **(1) 工程过程**：读 R10.1 计划 → 读 `tier_metrics.json` / `derived_models.json` → 定位并读 6 处代码热点（delivery / terminal channel / IPC / bus / messageThunk / ClusterTreeTrigger / useChildSessions / turnHistory / 桥 x2）→ 出五跳图、S1–S12、C1–C7、九维账单、组合投影。
- **(2) 交接状态**：WP2 **已闭合（本切片）**；三值 = **已闭合**（Q3 四个子问均有答；未测项已显式标 `[UNMEASURED]` 并给测量方案）。**全局未闭合**（R11 输入包 = WP6 收口）。
- **(3) 最终结果**：本文件 + `evidence_index.md`；无产品/核/public/AGENTS 变更；未起实例、未跑 live。
