# _leaf2 notes（W4-09..12）· 只读静态分析

> 叶2（容量/采集/U8，U6/U2/U8）。基线：`_contract.md`（14 字段）、`final/gaps.json`（18 条 + N1–N5）、`r15-stop-scope-identity/tasks.md`（W1/W2 写面）。
> 召回：本叶与所有下级节点逐节点召回 `G0-zero-mask-meta-discipline-ritual`（lelouch/Zero）；本叶未向下委派（单叶、只读、4 卡）。
> 只读声明：未跑 live、未启/杀进程、未连端口、未起浏览器；仅 Read/Grep + `python` 读文本（`public/**` 经 read 工具读，走 bash 被策略拒绝，未绕过）。
> 未执行任何测量：W4-12 只给测量设计。

---

## W4-09 · U6 · AEP 128 槽 / 409 / 扩缩不对称

### 实际 file:line 与引文
- `aep/pool.py:724`：`capacity = max(1, int(self.config.target_sessions_per_shard))`
- `aep/pool.py:737-740`：`if remaining <= 0:` … `f"无空闲执行槽（每分片上限 {capacity}，fail-closed）"` → `raise ExecutionError("EUREKA_SHARD_DOWN", reason, details={... capacity_per_shard: capacity})`
- `aep/pool.py:325-326`（`ShardHandle.active_sessions`）：`return sum(1 for state in self.sessions.values() if state != "terminal")`

补充已核位置：`pool.py:136-137`（8/16 默认）、`:149-150`（`place_wait_ms=5000`）、`:713-745`（place 全段）、`:764-771`（`bind_session` 按 session_id 记账）、`autoscaler.py:65-66`、`:336-371`、`:446-464`、`session/config.py:101`（`autoscale_interval_ms=1000`）、`session/router.py:457/470`、`session/errors.py:35`（`"EUREKA_SHARD_DOWN": 409`）、`README.md:27-28`。

### 四问答（题面要求）
1. **容量计算与分母**：8 × 16 = 128；分母 = **每个分片上 `sessions` 字典中 state≠terminal 的会话数**（`pool.py:325-326`），`place()` 以 `session_id` 为键（`:726-735` 只按 `active_sessions < capacity` 选片；`bind_session` 不区分 parent）。
2. **409 精确触发**：`place()` 循环内 `free` 为空 → 指数退避（0.01→0.2 上限）等到 `deadline = now + place_wait_ms`（默认 5000ms）→ `remaining<=0` 时 `pool.py:738-743` 抛 `EUREKA_SHARD_DOWN`；调用链：`router.create_session` → `pool.place`（`router.py:457`）→ `ExecutionError` → `errors.py:35` 映射 **409**。语义 = **有界等待后 fail-closed**（不是 fail-fast、不是可重试承诺、不是排队）。
3. **扩/缩速率（不对称）**：tick = 1s（`config.py:101` + `server.py:99-100`）。扩容：`autoscaler.py:351-356` 取 `desired = clamp(max(ideal, n_current+1))`，`ideal = ceil(active/16)` ⇒ **单次可跳多片**（目标寻的）。缩容：`:357-361` 与 `:364-367` 均为 `min(ideal, n_current - 1)` ⇒ **单次至多 −1 片**；且动作受 `cooldown_ms=5000`（`:373-380`，只有 `applied` 才写 `_last_action_ms`，`:417-418`）⇒ **有效缩容 ≤ 1 片 / 5s**。⇒ 扩缩**不对称**（扩可跳、缩 −1/5s），这是本卡的核心事实。
4. **超界行为**：新建会话**失败**（409），不是排队；5s 内到空槽则成功。
5. **与 N5 的关系**：N5 已判「128 是容量上界不是缺陷」⇒ 本卡 `merge_into: "N5"`。**口径修正（不构成新缺陷）**：N5 表述为「≈128 **root** 会话」，代码显示计数对象是**所有非终态会话**——子会话经 `builtin_tools.py:699-706` 的 `create_session(parentID)` → 同一 `router.py:457` → 同一 `place`，因而**与 root 共享同一 128 预算**。另登记 `PoolController.decide` 的 `scale_deadband_pct`（`pool.py:976-983`：`abs(desired-n) <= round(0.2*n)` ⇒ n≥3 时 +1 目标被抑制）；生产启动路径走 Autoscaler（`server.py:91-100`），该 deadband 路径是否参与生产**未证实**，仅留痕。

### 题面 vs 实际
- 题面 `714-739` → 实际 `place()` = **713-745**（抛出点在 738-743）。
- 题面「缩容 −1/tick（1s）」→ 实际 **−1 片/次动作，动作间隔受 5000ms cooldown** ⇒ 有效 1 片/5s（1s 只是 tick）。
- 题面「409『无空闲执行槽』触发面」→ 实际**先有界等待 5000ms** 才 409（`EUREKA_PLACE_WAIT_MS`）。
- N5 的「root 会话」→ 实际**含子会话**。

### 去重依据
同一根因（容量上界/满槽拒绝）= N5；本卡不新开号，只补 ①计数对象口径 ②扩缩不对称（缩 −1/5s）③5s 有界等待三点事实。

---

## W4-10 · U6 · 并发 0/0 + task 同步阻塞 + 深度 2

### 实际 file:line 与引文
- `session/builtin_tools.py:246-247`：`DEFAULT_TASK_TIMEOUT_S = 600.0` / `DEFAULT_TASK_MAX_DEPTH = 2`
- `session/builtin_tools.py:744-747`：`if time.monotonic() > deadline:` → `_safe_interrupt` + `task_timeout`；`time.sleep(max(0.01, min(TASK_POLL_S, 1.0)))`
- `public/config_template/subagent_limits.schema.json:22-26`：`"maxParallelPerBatch": { ... "default": 0, "description": "单批并行上限。0 = 该维不设硬上限：桥侧固定并发锁（原 2）已退役…真实并发容量由新核 AEP 承担（16/shard × 8 shards…）" }`

补充已核：`builtin_tools.py:244-249`（白名单/env 键）、`:664-672`（depth 超限 `task_depth_exceeded`）、`:699-706`（`create_session` + `parentID`）、`:719-747`（同步轮询体）；`u0_subagent_batch.py:164`（"上限 = 0 ⇒ 不设该维上限"）、`:188-201`（`if self.max_parallel_global` / `if batch_id is not None and self.max_parallel_per_batch` 两处 **0 即短路**）、`:358-371`（`admit_batch` 真实执行点）；`u0_governance_consumer.py:69`（`_SPAWN_BUDGET = ConcurrencyBudget(DEFAULT_LIMITS)`）、`:929-939`（真实 spawn 前准入，拒绝 fail-loud）。

### 四问答
1. **「并发默认 0/0」的准确含义**：**0 = 该维不设硬上限**（不是「禁止并发」，也不是「未配置」）。代码判据双重：`ConcurrencyBudget` docstring「上限 = 0 ⇒ 不设该维上限」+ `if self.max_parallel_global and ...`（0 为假 ⇒ 跳过校验）；契约 v2.0.0 原文同口径（`schema.json:22-33`，2026-11-17 由 2→0、3→0）。语义外延：真实容量**下移到新核 AEP**（128 槽 + place/409）。
2. **三个参数当前位置**：① `maxParallelPerBatch` / `maxParallelGlobal`：`public/config_template/subagent_limits.schema.json`（默认 0/0）→ `u0_subagent_batch._load_limits`（`DEFAULT_LIMITS`）→ `u0_governance_consumer._SPAWN_BUDGET`（生效点 = `_admit_spawn`，`consumer.py:75+`/`929`）。② 深度：`builtin_tools.py:247` 常量 + `ENV_TASK_MAX_DEPTH`，生效点 `:669-672`。③ 同步超时：`builtin_tools.py:246` 常量 + `ENV_TASK_TIMEOUT_S`，生效点 `:719-747`。
3. **与 G17 关系**：深度与 600s 已被 G17 覆盖；并发 0/0 是**独立参数**（不同文件、不同契约面、不同执行点）⇒ 本卡 `merge_into: null`、`depends_on: ["G17"]`。
4. **未释放点**：新核给了「128 槽 + 异步事件 + 多 worker」，但 `task` 工具在**父 worker 线程内同步轮询 child 至终态**（`:721-747`）⇒ 同一父会话的委派并发被结构性地钉成 **1**；并行只发生在「不同父会话」之间。这是调用点结构约束，不是并发参数本身。
5. **task 同步阻塞的推论**：即使把 0/0 改成显式大数，父 worker 仍被占住（600s 上限），故「并发参数放开」**不等于**「父 turn 并行度提升」——本卡结论按此写（`设计选择`，P2）。

### 题面 vs 实际
- 「并发默认 0/0」**不在** `builtin_tools.py`（该文件无并发参数）；实际在 `public/config_template/subagent_limits.schema.json` + `u0_subagent_batch.py` + `u0_governance_consumer.py`。
- 题面 4 组行号均命中且吻合（244-249 / 664-672 / 699-706 / 719-747）。
- 附带文档漂移（非缺陷）：`u0_governance_consumer.py:541-542` docstring 仍写「None = 用冻结契约默认（2/3）」，与 v2.0.0 的 0/0 不一致。

### 去重依据
并发参数与深度/600s **不同根因且不同执行点** ⇒ 不与 G17 合并，只登记 `depends_on: G17`（题面口径 ③）。

---

## W4-11 · U2 · 集群树 BFS 256 / 2000ms

### 实际 file:line 与引文
- `useChildSessions.ts:39,42`：`export const DEFAULT_SUBTREE_COLLECT_LIMIT = 256` / `export const DEFAULT_SUBTREE_COLLECT_TIME_BUDGET_MS = 2000`
- `useChildSessions.ts:219-224`：`if (childSessions.length >= maxNodes) { omitted += 1; overflowIds.add(row.id); … truncatedReason = truncatedReason ?? 'limit'; continue }`
- `useChildSessions.ts:186`：`const response = await withQueryTimeout(list(agentId, current), remainingMs)`

补充已核：`:142-149`（`maxNodes`/`deadline`；`timeBudgetMs=0/负数 ⇒ Infinity`）、`:167`（队列入口 = `resumeParents` 或根）、`:175-230`（BFS 主循环 + 行循环每 64 行查一次预算）、`:232-240`（返回 `visitedIds/nextParents/truncated/truncatedReason/omitted/queryTimeouts/orphans`）、`:301-334`（reload → 一次 BFS → setState）、`:342-356`（`SUBAGENT_MANIFESTED` 仅触发 reload）、`:366-386`（`AgentSession_ListChanged` → 60ms 去抖 reload）、`api/agent.ts:256-266`（`GET {base}/{parentId}/children`）、`SessionService.ts:994-999`（`where(eq(parent_session_id, parentSessionId))`）、`routes/agents/index.ts:742`、`DataMigrationService.ts:277`（parent 复合索引）。

### 五问答
1. **256 是什么 / 2s 是什么**：256 = **单次采集返回的节点数上限**（`maxNodes`，且注释明示「非产品硬上限」，可经 `globalThis.__eureka_subtree_collect_limit` 覆盖）；2000ms = **单次采集的总时间预算**（覆盖单次 `await list()` + 行循环），不是单层预算。
2. **每次展开/翻页的 HTTP/IPC**：每个**已展开节点** 1 次 `GET /agents/{agentId}/sessions/{parentId}/children`（`api/agent.ts:257`）→ 主进程 handler → `SessionService.listChildSessions` 按 `parent_session_id` 做**索引查询**（非全表）。调用数 ≈ 已展开节点数 + 1；payload = 该父的直接子行。**与 G13 的 busy 全表不同**：这里不是 `/session/status` 全表，而是 cherry `sessions` 表的定向 SQL。
3. **超界行为**：**显式截断**（`omitted` 计数 + `truncated=true` + `truncatedReason ∈ {limit,time_budget}` + `nextParents` 可续采），单节点查询失败为 fail-soft（`catch { continue }`）并计入 `queryTimeouts`（time_budget 分支）。⇒ 题面「静默截断是用户可见后果」**不成立**（已非静默）；残留后果是「深树需多次续采、部分子树晚到」。
4. **能否事件化**：事件**已经在用**（`SUBAGENT_MANIFESTED`、`AgentSession_ListChanged`、`DELEGATION_SUBTREE_REFRESH`），但只当「重拉」边沿（payload 不含行数据），故仍需 BFS 重扫；要真事件化需主进程/桥在事件里带新登记行（契约面）。
5. **与 G10 关系**：**非同根因**。G10 = 核内 `_sessions` 内存表只增不删 + `list_sessions` 全量物化；本卡 = cherry SQLite 按 parent 索引的逐节点查询 + 渲染层 BFS 界。⇒ 不并入 G10（`merge_into: null`，`depends_on: ["无"]`）。

### 题面 vs 实际
- 「256 = 节点上限还是批次上限」→ 实际 **节点上限**（`maxNodes`，单次返回节点数）。
- 「2s 是单次采集总预算？单层？」→ 实际 **单次采集总预算**（含行循环）。
- 「超界静默丢」→ 实际 **显式截断 + 可续采**（R3 已修）。
- 结论：本卡按「投影策略（枚举式采集）」登记，不按「能力缺失」；可信度 = **已证实**（常量 + 调用点 + 端点 + SQL 全部读到）。

### 去重依据
BFS 有自己的按父查询与分页/续采语义 ⇒ 独立成卡，不并入 G10/G13；仅在请求成本上与 G13「按 N 线性付费」同族，留作交叉引用。

---

## W4-12 · U8 · 桥进程内治理消费者 / B7 轮询 / prompt 兜底 与请求处理同进程

> **本卡未执行任何测量，仅为测量设计。** `confidence: UNDECIDABLE`、`judgment_type: UNDECIDABLE`、`impact_magnitude: UNKNOWN(no_profile)`。

### ① 静态清单表

| 对象 | 文件:line | 保护什么 | 谁等待谁 | 与请求处理共享线程/loop？ |
|---|---|---|---|---|
| `_global_loop` + `eureka-bridge-loop` 线程 | `u0_http_bridge.py:262-278` | 单例共享 `httpx` client / 全部协程 | 所有 handler 线程 → 该 loop | **共享**：全部请求协程 + SSE 长连都在这一个 loop |
| `_run_async()` | `:281-288` | — | handler 线程 `future.result()` **阻塞等 loop** | **共享**：每请求一线程阻塞，转换点在 loop |
| `_BoundedThreadingHTTPServer` | `:7912`（+`:8048` ThreadingMixIn 覆盖） | worker/conn 准入槽、daemon 线程 | 新连接等准入槽 | 否（线程池有界，排队发生在准入） |
| 治理事件队列 + `eureka-gov-consumer` | `:551-567`, `:620-623` | 队列 `Queue(maxsize=4096)` | 消费线程 `q.get()`；生产者 **不等待**（`put_nowait`，满则丢+计数 `:626-645`） | 否（独立线程）；但**溢出丢帧**是既有语义 |
| `GOVERNANCE_WAIT_TIMEOUT_S`=300 | `:2294`, `:6285-6287` | — | `await asyncio.to_thread(...,300s)` ⇒ 占默认 executor 线程 | 协程在共享 loop；**阻塞发生在默认线程池** |
| `_SingleFlight`（读合流） | `:7792-7859` | `_entries` + 每 key `threading.Event` | leader 锁外执行 `fn()`；follower `event.wait(≤300s)` **阻塞调用线程** | 调用方 = handler 线程（`:5096-5105`），等待发生在 handler 线程 |
| `_DroppingQueue`（每流） | `:2020-2048` | 无锁（单 loop 线程内） | 满时丢 delta；terminal 直通 | 共享 loop（设计上单线程访问） |
| `_CoalescingWriter` 泵 | `:2079-2087` | `threading.Lock` 护写缓冲 | loop 侧零 socket write；泵线程批 sendall | 否（每连接 1 泵线程，写离 loop） |
| B7 宿主 watchdog | `:977-1002`, `:1185-1249` | `_B7_HOST_LOCK` 护宿主状态 | 1s tick 看护 worker | 否（独立线程） |
| B7 outbox committer | `:1295-1330`, `:1447-1457` | `self._lock` 只护 `stats`/`_recent`；`ledger.append` 在锁外（`:1408-1418`） | 0.2s 轮询自跑 | 否（独立线程） |
| `f37-b7-prompt-poll` | `:1758-1793` | `_ACTIVE_PROMPT_TURNS_LOCK`、`_B7_PROMPT_POLL_STOP` | 每 prompt 1 线程，1s tick / 120s deadline | 否（但**每 prompt 起 1 线程**，并发 prompt ⇒ 线程数线性增长） |
| `_Bp3TerminalTracker` | `:4411-4425` | `threading.RLock` 护游标/缓存/订阅表 | 短临界区 | 否；锁内未见 IO（声明式登记） |
| 治理消费者内部锁 | `u0_governance_consumer.py:69-72,252,309,343-391` | `_SPAWN_GATE_LOCK`（token 映射）/`_INIT_LOCK`/`_B7_LOCK` | 短临界区；B7 flusher 是独立线程 | 否（消费线程自身）；spawn 协程经 `create_task`/一次性 `asyncio.run` |

### ② 是否可能形成排队的机制判断

**`可能`**（假设，未测）。判据：
- （a）**唯一全局 loop + handler 线程 `future.result()`**（`:281-288`）：任何在 loop 内做同步 IO/长 CPU 的协程会**串行化全部请求**；loop 无并行逃生门。
- （b）**`await asyncio.to_thread(..., 300s)`**（`:6285`）：默认 executor（Python 默认 `min(32, cpu+4)`）被 `wait=true` 治理上交长期占用；同时 ≥池上限的等待者 ⇒ 后续 `to_thread` **排队**。
- （c）**合流 follower `Event.wait(≤300s)`**（`:7854`）：阻塞 handler 线程；handler 线程受准入槽有界 ⇒ follower 堆积时新请求在**准入槽**排队。
- （d）**反证（为什么不是必然）**：临界区普遍短、锁内无 IO（outbox 锁只护 stats，`ledger.append` 在锁外）；治理队列用 `put_nowait` 丢弃而非阻塞；SSE 写已离 loop。⇒ 排队**不是**由锁竞争直接产生，而是由「loop 内阻塞」与「长等待占线程池」产生。
- （e）因此本卡不判「已发生」，也不判「不可能」；需 instrument 才能定。

### ③ 测量设计（只设计，不执行）

- **instrument 点**
  1. `_run_async`（`:281-288`）：提交→完成耗时；`future.result()` 前 loop 待处理任务数。
  2. loop lag：`eureka-bridge-loop` 线程内每 100ms 记录 `scheduled_at` 与 `actual_at` 差（`loop.call_soon` 心跳，开销 O(1)）。
  3. `asyncio` 默认 executor：埋点包 `asyncio.to_thread`（仅治理 wait 路径 `:6285`）记录提交/开始/结束（排队时长 = 开始−提交）。
  4. `_SingleFlight.run`：`leader/joined/cache/fresh_bypass`（已有 `_mark`，`:7861-7873`）+ follower 等待时长分布。
  5. 治理队列：`_governance_event_dropped` 增量（`:639`）与队列 `qsize()` 采样。
  6. 准入槽：等待准入的时间（`_AdmissionLease` 获取处）。
- **判据（预注册，四值）**
  - `PASS`：并发施加下 `loop_lag_p95 ≤ 50ms` 且 `executor_queue_wait_p95 ≤ 50ms` 且 `admission_wait_p95 ≤ 100ms`，且 `governance_dropped` 增量 = 0。
  - `FAIL`：任一 p95 超阈 **且** 器械自检通过（观测动作确实发生：埋点被调用次数 > 0、并发窗口内请求数 = 预期）。
  - `BLOCKED`：前置不满足（实例/端口/agent API/资源门/埋点未装载）。
  - `UNDECIDABLE`：埋点命中 0 或计时源不可信（如 loop 心跳与埋点不同源），**不得报红/绿**。
- **代码级时间墙**：单案 ≤120s（预热 ≤20s + 稳态 ≥60s + 收尾）；单步 ≤30s；stall = 30s 内无新样本 → `STALL`；整轮 ≤5min；资源：本进程 RSS >1GB 或系统 avail <6144MB 立即停手；`finally` 按**自身 PID 树**精确清理（禁按名/端口模糊杀）。
- **红先证**：同一判据两跑——RED = 人为在 loop 内注入 100ms 同步睡眠（反事实，期望 FAIL）、GREEN = 移除注入（期望 PASS）；两者同时成立才认判据非恒真。
- **清理边界**：只清理本轮自己 spawn 的实例/桥/浏览器 PID 树；共享核/共享桥不触碰。
- **风险**：埋点本身改代码属产品面（`u0_http_bridge.py` 在 R15 写面）⇒ 测量须走受控分支或外部旁路（如只读 `/healthz` 计数器 + 本地采样），不在本卡执行。

### 题面 vs 实际
- 题面 `u0_governance_consumer.py` 的「`threading.Lock`、asyncio 派发、队列」→ 已核：`_SPAWN_GATE_LOCK`/`_INIT_LOCK`/`_B7_LOCK`/`_AUTO_CONTINUE_LOCK` + `create_task`/`asyncio.run` 双路径（`:1026-1040,1411-1413,2099-2107`）；队列**不在**该文件，在 `u0_http_bridge.py:551-645`。
- 题面「B7 轮询线程 / prompt 兜底线程与请求处理同进程」→ 证实：B7 宿主 1s watchdog + outbox 0.2s + prompt poll 1s 均在桥进程内，但**各有独立线程**；真正与请求处理共享的是**唯一全局 loop**（题面未点出，是本卡最重要事实）。
- 题面预期 `impact_magnitude` 写 `UNKNOWN(no_profile)` → 已照写。

### 去重依据
无既有 Gxx 覆盖「桥进程内 loop/线程池串行面」（G04=SSE 扇出、G12=桥预读、G13=busy 全表，均非本根因）⇒ 独立成卡，`merge_into: null`。

---

## 自检

- [x] 4 卡 × 14 字段（`id/u_dim/title/judgment_type/code_loc/impact_chain/impact_magnitude/fix_surface/priority/r15_conflict/depends_on/confidence/merge_into/potential_block`）无缺。
- [x] 每个 `code_loc` 均在本次只读阅读中实际命中（引文见各节）。
- [x] 无 live 痕迹：未启/杀进程、未连端口、未跑测试、未 profile。
- [x] W4-12 明确标注「未执行测量，仅设计」。
- [x] 未给改动成本估值；无数字处写 `UNKNOWN`；「设计选择」未升格为 P0。
- [x] 去重：W4-09 → N5（并入）；W4-10 → 不并入 G17 但 `depends_on: G17`；W4-11/W4-12 → 独立。
