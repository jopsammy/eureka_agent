# F34 · B0 v3 · 检测器落点 / 存活矩阵 / 检测器生产生命周期 —— 取证与设计依据

> ⚠️ **superseded（v6/v7 权威，2026-10-19）**：**字段/行号以 `ledger/B0_design.md` v7 为准**。已知冲突：本件 `timeouts.hangMs`（应为 per-task `hangWindow`）与「引用 `B0_design §2.3`」（v7 无该节）—— 作废，按 v7 读。

> **锚位**：`f34-subagent-hang-guard` B0 **v3（定向改核路线）** 设计输入件（`ledger/v3/placement.md`）——为决策点 **②（F34-E 落点）/ ③（F34-D 落点）/ ⑬（F34-D 人类可见最小通道）** 提供行级取证与判据。
> **口径**：**只读**——未修改任何代码/文件（仅本文件为产出）。行级证据（`file:line`），为取证时实际行号。
> **日期**：2026-10-19。**依据**：人类 2026-10-19「定向改核」裁决（`spec.md §九`）+ `note.md §⑪/§⑫/§⑬` + `ledger/B0_design.md §十二`（E-1~E-6）+ 同批取证 `ledger/v3/{eng_terminate,signal,assets}.md`（**不重复其结论，只做落点/存活/生命周期正交切面**）。

---

## 〇、结论速览（先给判定）

| # | 结论 | 证据层 |
|---|---|---|
| **P-a** | **判据通道与动作通道必须同时独立于「桥」这一中间件**。桥是 I2 明列的被防故障面，且是 abort/上报的必经载体；若检测器只读桥、只走桥动作，则「桥卡死」会**同时**杀死「判据（无业务帧）」与「动作（abort 不可达）」——检测器存活却**全链失能**。 | `u0_http_bridge.py:2019-2055`（healthz 自报）· `EurekaAgentService.ts:4764-4861`（动作经桥）· `GlobalEventStream.ts:216-268`（GES 只接桥） |
| **P-b** | **「通道活性」≠「会话活动」，二者必须分离**。会话活动 = 白名单业务帧（含 `delta`）；通道活性 = 核 SSE `server.heartbeat`（每 **10s**）。缺后者，「会话静默」与「通道死」不可区分 ⇒ 全量误杀。 | `opencode/.../handlers/event.ts:63-65`（heartbeat 10s）· `signal.md §2/§5.2`（delta 不落库） |
| **P-c** | **GES `isConnected` 不能当通道活性判据**。桥对客户端写的是 SSE 注释帧 `:hb`（`GlobalEventStream.decodeFrame` 对无 data 行返回 undefined 丢弃），且桥停摆时 TCP **半开**仍可读 ⇒ `isConnected` 恒 true。 | `GlobalEventStream.ts:24-25,270-303`（consume/断流语义）· `u0_http_bridge.py:2430-2440`（`:hb` 注释帧） |
| **P-d** | **桥 healthz 与桥 SSE 循环解耦**：healthz 为**同步 handler 线程**内的纯进程内自报（不依赖 asyncio 全局 loop），全局 loop 停摆时 healthz **仍 200** ⇒ 把检测器放进桥的 SSE loop，会出现**「检测器死而桥绿」**，且既有 `bridge_guardian`（只探 healthz）**检测不到**。 | `u0_http_bridge.py:2019-2055`（healthz 同步）· `:2125`（SSE 走 `_run_async`）· `bridge_guardian.py:816-837`（poll 只判 healthz） |
| **P-e** | **「独立看护进程 + 代码守护」是本工程既有成熟模式**，可直接复用为 F34-D/F34-E 检测器的承载与自愈骨架：独立 launcher（脱离任一栈树）+ 逐条 env 消毒 + guard pidfile + 单实例拒绝双看护 + 精确单 PID 停 + 守护 `healthz` 判活/跨进程锁/`miss_threshold`/respawn。 | `u0_bridge_standalone.py:1-48,97,109-129,135-172,341-417,495-498` · `bridge_guardian.py:500-549,672-747,750-791,801-851` |
| **P-f** | **调度器单发（OS 定时任务）不能承担主检测器**：单发无法维持常驻 SSE，而唯一流式活动（`delta`）**不落库**；两次运行之间无法观测活动 ⇒ 判据不成立。仅可作「**监督者之监督**」（freshness 审计/兜底）。 | `signal.md §1.2/§5.2`（delta 仅实时）· `assets.md §三`（`session.time_updated` 流式期不刷新） |
| **P-g** | **「检测器自身死亡无人看护 = 假绿」的兜底 = freshness（可判活的 liveness 证据）**：消费者只能把「新鲜 liveness 证据」当作「绿」的先决；证据过期 ⇒ 显式「守卫失明（红）」，不得把「无异常报告」读作「无异常」。 | 本文 §3.5 · `assets.md §5.2 V13`（杀看护进程须重启或标红）· `AGENTS.md §4.13`（器械自检/红先证） |

---

## 一、F34-E（eureka 侧）落点候选 + 存活矩阵

### 1.1 候选定义与行级依据

**E-A · cherry 主进程服务（复用 GES + turn watchdog 家族）**

- **落点**：主进程内新增「per-session 活动时间戳注册表」+ 仲裁器；活动源 = `GlobalEventStream.tap()`（全局观察者，先于频道分发）；动作 = 复用主进程停止链。
- **现成基础**：
  - GES 常驻单条 SSE + tap 观察者语义 + 连接态边沿 + 15s 自愈看护（`GlobalEventStream.ts:88-114,140-159,205-268,305-340`）。
  - turn watchdog 的「每事件重置计时器 + 对账而非盲判」模式（`EurekaAgentService.ts:1503-1609`）。
  - 动作资产：`stopGovernanceChild`（`4764-4861`）/ `terminateClusterNode`（`4918-4952`）/ `sendClusterParentMessage`（`4984-5036`）/ `emitChildTerminalFrame`（`4684-4758`）。
- **硬约束（行级）**：
  - turn watchdog **仅根回合**、每回合实例化、回合结束即 `clearWatchdog`（`1482-1509,1619-1626`）⇒ **不是会话级看护，不能复用**，须新建注册表（承 `B0_design §2.1`）。
  - 活动源经 GES ⇒ 经桥（`GlobalEventStream.ts:234-235` `fetch(${bridgeBaseUrl}/api/event)`）⇒ **P-a/P-c 命中**。
  - 主进程内**无**任何 app 级自守护/外部看护；主进程死 = 检测器死（生产态无外部重启）。

**E-B · U0 桥侧看护（桥进程内）**

- **落点**：桥进程内（a）SSE 消费循环 `_stream_events` 同点打活动戳；或（b）独立线程做仲裁。
- **行级依据**：桥为 `ThreadingHTTPServer` + 一个 `asyncio` 全局 loop 线程（`u0_http_bridge.py:225-241`）；核事件消费/转发在 `_stream_events`（`:2284-2428`）；健康自报 `_handle_healthz`（`:2019-2055`，同步、纯进程内）。
- **硬约束**：
  - 桥为**全机共享 1 桥**（`AGENTS.md §4.15`）⇒ 落点 = 共享面变更，须协同（决策点⑧）；且桥本身是 I2 被防故障面。
  - **P-d**：桥内异步检测器随全局 loop 停摆而死，而 healthz 仍绿 → 既有守护**不会**重起。
  - 桥进程死亡 = 检测器死亡；守护（`bridge_guardian`）能重起**桥**，但重起后检测器内存态（last-activity 注册表）**丢失**。

**E-C · 混合（判据进程独立直读核面 + 动作复用主进程链 + 外部守护守检测器存活）**

- **落点**：把**仲裁判据**放进一个**独立于主进程与桥**的进程（直连核 `GET /event` 与 `GET /session/status`），把**动作**优先经主进程既有链（语义/UI 最全），主进程不可达时降级为直连核 abort + 上报；检测器自身由外部代码守护看护。
- **行级支撑**：
  - 核 SSE 直连是**独立通道**（不依赖桥），且核面**保留** `message.part.delta` 与 `server.heartbeat`（`signal.md §1.2/§2.2`；`handlers/event.ts:63-65`）——**唯一能同时判「会话活动」与「通道活性」的面**。
  - 主进程动作链已具「越权闸门 + 三态确认 + 终态帧」语义（`ChildSessionCoordinator.ts:166-223`；`EurekaAgentService.ts:4764-4861`），外部进程经桥 HTTP 只能拿到**会话流**动作面（`u0_http_bridge.py` `/api/session/:sid/interrupt` 路由 / `interrupt_session`）。

### 1.2 存活矩阵（F34-E）

> 每格 = 该故障下检测器「**能否存活并继续按判据行动**」。✓=可；△=存活但能力受限/判据失真（须补第二通道）；✗=同归于尽。

| 落点 | ① 被监控会话冻结 | ② 桥卡死 | ③ 核卡死 | ④ 检测器自身死亡 |
|---|---|---|---|---|
| **E-A 主进程** | ✓ 会话在核进程内；主进程独立 | **△** 主进程存活，但活动源（GES/桥）断；且 `isConnected` 半开仍 true（P-c）⇒「会话静默 vs 桥死」不可分；abort 经桥失败 | **△** 存活；abort/上报不可达 → 仅降级上报（人可见通道） | **✗** 无外部看护；主进程死/挂 = 检测器死 = **假绿**；渲染层同死 |
| **E-B 桥侧（桥内异步）** | ✓ 桥与核分离 | **✗** 桥全局 loop 停 ⇒ 检测器停；且 healthz 仍绿（P-d）⇒ **假绿 + 守护不重起** | ✓ 桥存活；核 SSE 停 + heartbeat 停 → 可判「通道死」而非「会话静默」 | **△** 桥有守护，但守护只探 healthz（`bridge_guardian.py:816-837`）→ **桥绿而检测器死**；重起丢内存态 |
| **E-B' 桥侧（独立线程）** | ✓ | **△** 线程存活（不随 loop 死），但活动源=同一 loop 的 SSE ⇒ **失活**（同 E-A②）；healthz/线程两套判活须自建 | ✓ | **△** 同 E-B（守护不覆盖线程） |
| **E-C 混合** | ✓ | **✓** 第二通道直读核面：可先判「桥死」并给出**可区分**结论（心跳停 = 通道死，不是会话卡死）；动作降级直连核 | **△** 检测器存活；动作不可达 → 上报人类（核重启属共享面，须 §4.15 协同，不得自动） | **△→✓** 外部代码守护可重起**判据进程**；最差亦能亮「守卫失明」红（§3.5） |

### 1.3 小结（E）

- 仅 **E-C** 能同时满足 I2 的「判据独立」与「动作降级可达」；E-A/E-B 均存在「检测器活着但全链失能」或「假绿」的死角。
- 落点**不是**二选一，而是**通道分离**：**判据 = 直读核面（独立进程）**；**动作 = 主进程优先、核直连降级**；**存活 = 外部守护**。

---

## 二、F34-D（本工程侧）落点候选 + 存活矩阵 + 人类可见最小通道

### 2.1 候选定义与行级依据

**D-A · 独立看护进程 + 代码守护（推荐主选）**

- **形态**：独立 launcher（脱离任一 `start_dev` 树）+ 独立仲裁循环（直读核面）+ 代码守护 supervisor（healthz + 跨进程文件锁 + `miss_threshold` + respawn）+ guard pidfile（单实例、精确单 PID 停）。
- **行级模板（现成，复用不重造）**：
  - launcher：`u0_bridge_standalone.py`——docstring（`:1-48`）述「脱离任一 start_dev 树 + 自动重启 + sidecar 登记」；实例偏移族 env 消毒（`:109-129`）；guard pidfile 原子读写（`:135-172`）；`pid_alive`/`stop_pid`（Windows `taskkill /PID` **不带 `/T`，不树杀**）`(178-238)`；`run_guard` 主循环 + 拒绝双看护（`:341-417`，`:362-369` return 3）。
  - 守护：`bridge_guardian.SharedBridgeSupervisor`——`poll_once` 连续 `miss_threshold` 次 healthz 失败才判死（`:816-837`）；`_restart_once` 跨进程锁 + healthz 二次确认（`:672-747`）；`spawn_initial`/`attach`（`:750-791`）；`run`（`:839-851`）。
  - 无窗：`_NO_WINDOW=0x08000000`（`u0_bridge_standalone.py:97`）；spawn stdout/stderr 合流落盘（`bridge_guardian.make_spawn_fn:123`）。
- **判据面须直读核**（见 §1 结论 P-a/P-b），不得只读桥。
- **兜底进程级动作**：仅限**自家树**（所有权谓词 `{project_id, agent, 树根 id}`），禁跨实例误杀（`B0_design §2.3`；`AGENTS.md §4.15` 清场禁忌）。

**D-B · OS 服务（Windows Service / 「开机启动 + 失败重启」计划任务）**

- **形态**：由 OS 托管的常驻进程；进程存活/重启策略由 OS 提供。
- **行级依据**：本工程现有服务化先例缺失（`start_dev.py` 为前台监督器，`:553-769`；桥守护为 Python 线程/独立 launcher 而非 OS 服务）⇒ D-B 属**新建部署形态**。
- **硬约束**：需安装权限；与仓库内参数单点（`u0_capacity_params.py`）与快速迭代节奏耦合差；可见性/排障面弱于 D-A。

**D-C · 调度器单发（OS 定时任务，每次运行一个一次性探针）**

- **形态**：由 OS 调度器按周期拉起**单发**进程，探完即退（天然无驻留、天然满足 §4.16 规则 4 的「无长循环」形式）。
- **硬约束（P-f）**：无法维持常驻 SSE，而 `delta` **不落库**（`signal.md §1.2/§5.2`；`assets.md §三`：`session.time_updated` 流式期不刷新）⇒ **两次运行之间的活动不可观测** ⇒ 「窗口内零活动」判据不成立，**不能承担主检测器**。
- **可用定位**：作「监督者之监督」——审计**驻留检测器**的 freshness（见 §3.5），而非本身做仲裁。

### 2.2 存活矩阵（F34-D）

| 落点 | ① 被监控会话冻结 | ② 桥卡死 | ③ 核卡死 | ④ 检测器自身死亡 |
|---|---|---|---|---|
| **D-A 独立进程 + 代码守护** | ✓ 独立进程，与目标会话分离 | ✓ 若判据面直读核面（不经桥）；若只读桥则退化为 △ | **△** 检测器存活；abort/status 不可达 ⇒ 只报「通道死/不可判定」，**禁**把不可达当 idle（`assets.md §5.3` 红线）；不自动重启共享核（§4.15 协同） | **✓** 代码守护 respawn + freshness 亮红（§3.5）；重起后从核面重播种 |
| **D-B OS 服务** | ✓ | ✓（同上，取决判据面） | **△** 同上 | **✓** OS 重启策略（最强）；但**可见性最差**（排障/参数/版本随仓困难） |
| **D-C 调度器单发** | **✗** 单发无法观测 `delta` 流式活动 ⇒ 判据不成立 | ✓ 单发直读核面，与桥无关 | **△** 可探到核不可达；不能仲裁 | **✓** 无驻留=无「自身死亡」；OS 调度器即守护。但**代价 = 放弃连续仲裁** |

### 2.3 F34-D 人类可见最小通道（供决策点⑬）

> 目标：在**父被阻塞（case C）/桥挂/核挂**下仍能把「疑似卡死 + 处置结果」送达人类。

| 通道 | 受「父被阻塞」影响 | 受「桥/核挂」影响 | 判定 |
|---|---|---|---|
| **[C] 结构化落盘 + 轮询**（guard events / U1 账本 / freshness 文件） | 否（不依赖会话/模型消费） | 部分（文件系统独立于桥/核） | **最小保底（推荐打底）** |
| **[A] 主线程提示**（向根会话注入 `noReply` prompt） | **是**（case C 根可能正是被阻塞者） | 是（经桥） | 增强，不可单用 |
| **[B] UI 通知**（`emitChildTerminalFrame` → f27/渲染层） | 否（不依赖模型消费） | 是（渲染层依赖主进程/桥） | 增强（E 侧首选；D 侧 UI 在场时为佳） |

- **依据**：唯一**不与会话/模型消费耦合**的是落盘 + 轮询（`u0_bridge_standalone.py` events/pidfile、`u1_governance_ledger`）；主线程提示与 UI 通知均在 case C/桥挂时可靠性下降。

---

## 三、检测器生产生命周期（谁启动 / 谁看护 / 崩溃重启 / 资源上限 / 常驻 SSE 合规 / 假绿兜底）

### 3.1 谁启动

| 面 | 启动方式 | 依据 |
|---|---|---|
| **F34-D 检测器** | **独立 launcher**（脱离栈树 + 无窗 + detach + guard pidfile + 单实例）。禁止在工具调用内前台等待长驻进程（**防卡三原则①**，`spec.md` case 0 复盘）。 | `u0_bridge_standalone.py:1-48,495-498` |
| **F34-E 检测器** | 优先**独立进程**（同上）；若留在主进程，须由 `ensureWatchdog` 类**自愈看护**（GES 已具 15s 自愈）拉起并**额外**由外部守护守「检测器存活」。 | `GlobalEventStream.ts:107-114,325-340` |

- **禁**：检测器随任一 `start_dev` 栈生灭（否则「A 关 → 检测器失明」）；检测器前台阻塞父调用（case 0 管道继承根因）。

### 3.2 谁看护 / 崩溃重启

- **看护者 = 代码守护 supervisor**（`SharedBridgeSupervisor` 模式，`bridge_guardian.py:500-549`）：周期探检测器 healthz；连续 `miss_threshold` 次失败 → 跨进程锁 + 二次确认 → respawn（`672-747`）。
- **检测器须暴露自身 healthz / heartbeat**（见 §3.5）——**不得**只依赖进程存活判活。
- **单实例**：guard pidfile 存在且 pid 活 ⇒ 拒绝双看护（`u0_bridge_standalone.py:362-369` return 3），防脑裂双仲裁。
- **崩溃重启语义**：重启后**内存态（last-activity 注册表）丢失** ⇒ 必须从核面**重播种**（`/session/status` busy 集 + 会话树 `parentID` 派生，`EurekaAgentService.ts:5072-5103`），并把「重播种窗口」显式声明为**不可判定窗**（不得当成「无活动」）。
- **精确清理**：按 PID / guard pidfile，**禁树杀、禁按名杀**（`AGENTS.md §4.15` 跨支线清场禁忌；`u0_bridge_standalone.py:209-230`）。

### 3.3 RSS / CPU 上限与资源门

- **spawn 门（硬）**：空闲内存 ≥ **6144MB**（目标 8192MB）；不满足不得 spawn（`AGENTS.md §4.16` 规则 2）。
- **运行期护栏**：单进程 RSS > **1GB** 或系统 avail < **6GB** ⇒ **立即停手上报**；禁无界循环/无界集合；join 全部设超时（`§4.15` 压测护栏 / `§4.16` 规则 7）。
- **检测器预算**：纯计数 + 1 条 SSE 客户端 + 定时探针，量级应为 **MB 级**（参照：单 dev 实例 ≈2.6GB、核 ≈1GB、每 subagent 会话 ≈0.9GB；`u0_capacity_params.py:9-13`），与宿主差距 3 个数量级 ⇒ **不得**把检测器做成重型依赖。
- **参数单点**：一切容量/周期参数落 **单点定义**（`u0_capacity_params.py` 模式），不得就地写常量（`§4.15` 共享核/桥容量纪律）。

### 3.4 常驻 SSE 与 `AGENTS.md §4.16` 规则 4 的合规口径

> 规则 4：**禁无界循环 / 脚本须内建 deadline（或迭代上限）+ 超时即停 + 资源阈值断言**；其**靶点 = 失控脚本循环**（v35 修正：「不设并行度上限」），**被测对象（DUT）长任务不受限**。

- **判定**：常驻检测器属**观测/等待用途**（被测行为在别处）⇒ **受**规则 4 限。
- **合规口径（检测器 = 服务，不是脚本）**，同时满足：
  1. **受限生命周期**：guard pidfile 单实例 + supervisor 看护 + 可 `--status` / `--stop`（`u0_bridge_standalone.py:433-498`）；
  2. **每次循环体内建 deadline**：SSE `read`/探针 HTTP **每次调用带超时**（核 SSE 已 10s 心跳可作空闲上界；HTTP 客户端须显式 timeout——`EurekaAgentService.ts:100,120,125` 为既有口径样本）；
  3. **禁 `sleep N` 长阻塞**：用事件驱动或**短周期单发**（`§4.16` 规则 4 原文）；
  4. **资源阈值断言**：RSS/CPU/队列深度超限即**自我停手 + 上报**（不得 silent）；
  5. **有界集合**：活动注册表按会话树裁剪 + TTL 淘汰（禁无界 map）。
- **与既有先例一致**：GES 的常驻 SSE + 15s 自愈看护、桥的常驻 SSE 转发，均属「服务级常驻」而与规则 4 不冲突；检测器比照登记（谁启动/谁看护/重启/上限，`B0_design §五`）。
- **测试态短窗**：契约默认 15min 超 `§4.16` **单次测试 ≤5min** ⇒ 必须支持 env/实例覆盖到 5~30s（`assets.md §3.2`）。

### 3.5 「检测器自身死亡 = 假绿」的兜底（freshness 协议）

**问题**：无异常报告 ≠ 无异常——若检测器已死，消费者看到的仍是「上次的绿」。

**兜底（三面 liveness，任一缺失即降级呈现）**：

| # | 面 | 内容 | 判据 |
|---|---|---|---|
| 1 | **检测器 heartbeat 文件** | `{schemaVersion,pid,startedAtMs,asOfMs,seq,lastTickAtMs,windowMs,registeredSessions,state}`，原子写（`.tmp`→`os.replace`，`u0_bridge_standalone.py:145-162` 同法） | `now-asOfMs > K×tick` ⇒ **检测器失明（红）**，不是「无异常（绿）」 |
| 2 | **守护探活** | supervisor 按 `miss_threshold` 探检测器 healthz（`bridge_guardian.py:816-837`） | 连续 miss ⇒ 判死 + respawn |
| 3 | **观测端点** | 检测器/桥暴露只读状态（比照 `/healthz`，`u0_http_bridge.py:2019-2055`） | 端点缺失/不可达 ⇒ 消费者标注「守卫不可见」 |

- **红先证**：杀检测器 → 断言 **freshness 过期即亮红**，且「无 hang 报告」**不得**被机判为绿（扩 `assets.md §5.2 V13`）。
- **器械自检**（`AGENTS.md §4.13`）：观测面锚点命中数为 0 时**不得**报产品红/绿，只能判「当前不可判定」。

---

## 四、推荐 + 决策点映射（②③⑬）

### 4.1 ② F34-E 落点 = **推荐 [C] 混合**

- **组成**：判据进程**独立直读核面**（`GET :4096/event` 含 `delta` + `server.heartbeat`；`GET /session/status`）→ 动作**主进程优先**（`stopGovernanceChild`/`terminateClusterNode` + `sendClusterParentMessage` + `emitChildTerminalFrame`）→ 主进程不可达**降级直连核 abort + 上报** → 检测器由**外部代码守护**看护（§3.2）。
- **判据列**（供决策点②填写）：**独立性（I2）**：E-A/B 均不满足（P-a/P-d）；**覆盖**：核面含 delta + heartbeat，唯一能区分「会话静默 vs 通道死」；**动作语义**：主进程链最完整（越权闸门/三态确认/终态帧），故动作面**优先主进程**而非另造。
- **待改核耦合**：单会话终止须 E-1（`eng_terminate.md §二`）；否则复用 = 「级联终止 + human_aborted」。

### 4.2 ③ F34-D 落点 = **推荐 [A] 独立看护进程 + 代码守护**（[B] 作打包态部署变体；[C] 仅作 freshness 审计，不作主检测器）

- **判据列**：**存活**：A/B 均可（独立进程）；**资源**：A 可复用既有单点参数与护栏，B 由 OS 托管但更难纳入本工程预算；**可见**：A 最好（自有 stdout/events/healthz），B 最差；**主检测器能力**：**C 出局**（单发无法观测 `delta`，P-f）。
- **附带项**：核独立化（决策点⑤）仍走 §4.15 协同，不并入检测器自动动作。

### 4.3 ⑬ F34-D 人类可见最小通道 = **推荐 [C] 结构化日志/文件 + 轮询 打底 + [A]/[B] 增强**

| 通道 | 是否受「父被阻塞（case C）」影响 | 是否受「桥/核挂」影响 | 判定 |
|---|---|---|---|
| **[C] 结构化落盘 + 轮询**（guard events / U1 账本 / freshness 文件） | 否（不依赖会话/模型消费） | 部分（文件系统独立于桥/核） | **最小保底（推荐打底）** |
| **[A] 主线程提示**（向根会话注入 `noReply` prompt） | **是**（case C 根可能正是被阻塞者） | 是（经桥） | 增强，不可单用 |
| **[B] UI 通知**（`emitChildTerminalFrame` → f27/渲染层） | 否（不依赖模型消费） | 是（渲染层依赖主进程/桥） | 增强（E 侧首选；D 侧若 UI 在场） |

- **依据**：唯一**不与会话/模型消费耦合**的是落盘 + 轮询（`u0_bridge_standalone.py` events/pidfile、`u1_governance_ledger`）；主线程提示与 UI 通知均在 case C/桥挂时可靠性下降。

### 4.4 与既有判据/资产的接口

- **动作**：F34-E 复用 `stopGovernanceChild`/`terminateClusterNode`（`EurekaAgentService.ts:4764-4861,4918-4952`）+ `ChildSessionCoordinator` 三态（`ChildSessionCoordinator.ts:166-223`）；F34-D 复用 `interrupt_session`（`u0_kernel_adapter.py:793-807`）+ `pollKernelSessionIdle` 口径（`EurekaAgentService.ts:4428-4444`）。
- **状态落账**：`settle_session(...,'failed','timeout')`（`u0_subagent_state.py:500-508`）+ 契约 `running→failed(timeout)` 合法（`assets.md §一-C3`）。
- **上报**：E = `sendClusterParentMessage` / `emitChildTerminalFrame`；D = 桥 `/api/session/:parent/prompt` + 落盘。
- **参数**：`timeouts.hangMs`（s0601 MINOR；`assets.md §三`）；`_load_limits` 自动读取（`u0_subagent_signal.py:102-124`）。
- **协同**：检测器若触核/桥共享面 → `cross-branch-coordination` + 所有权谓词（`B0_design §2.3`）。

### 4.5 未独立验证项（诚实边界）

| 项 | 状态 |
|---|---|
| `abort` 对「工具悬挂 / loop 已退出」两类冻结的**实际生效性** | 未运行期验证（`eng_terminate.md §〇/§六`） |
| 外部进程在**核挂起**时读 sqlite 的稳定性（WAL/锁） | 未验证 |
| 第三方进程**直连核 SSE** 的可达性与连接池配额（多开下） | 未验证（须双通道实测钉定） |
| `GlobalEventStream` 对**子会话全量事件**（各 depth delta）的覆盖完整性 | 未验证（`B0_design §十-3`） |
| 桥在高负载下的 delta 可达性（dropping 队列） | 未验证（`signal.md §2.3`） |
| F34-D 与 F34-E 是否共享同一核（所有权谓词边界） | 须实测确认 |

---

## 五、行级证据索引

| 事实 | 锚点 |
|---|---|
| 核 SSE heartbeat 10s / connected / 帧形状 | `opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/event.ts:40,63-65,70-71` |
| 核会话状态 idle/busy/retry（idle 即从表删） | `opencode/packages/opencode/src/session/status.ts:30-48` |
| GES 常驻 SSE / tap / 连接边沿 / 15s 自愈 | `cherry-studio-v1.9/.../channels/GlobalEventStream.ts:48-64,88-114,140-159,205-268,305-340,349-373` |
| GES 丢弃无 data 帧（`:hb` 不可见） | `GlobalEventStream.ts:24-25,283-284` |
| turn watchdog（回合级，非会话级） | `EurekaAgentService.ts:110-125,1445-1451,1482-1558,1573-1609,1619-1626` |
| kernel busy mirror / probe / coalesced | `EurekaAgentService.ts:3629-3654,3670-3736,3787-3803,3810-3813,3840-3911` |
| `pollKernelSessionIdle` 三态 | `EurekaAgentService.ts:4428-4444` |
| 停止链 / 终态帧 / 集群动作 | `EurekaAgentService.ts:4684-4758,4764-4861,4918-4952,4984-5036,5072-5103,5120-5250` |
| 协调器三态停止确认 | `cherry-studio-v1.9/.../channels/ChildSessionCoordinator.ts:49-65,166-223` |
| 桥 healthz（同步、纯进程内自报） | `modules/模块0_核适配层/u0_http_bridge.py:2019-2055` |
| 桥 SSE 流程 / 重连 / 消费循环 | `u0_http_bridge.py:2106-2125,2127-2242,2244-2282,2284-2428,2430-2440` |
| 桥全局 asyncio loop 独立线程 | `u0_http_bridge.py:225-241` |
| 桥容量/预算单点 | `u0_capacity_params.py:9-15,84,93,97-109,141` |
| 独立看护 launcher / guard pidfile / 精确单 PID 停 | `u0_bridge_standalone.py:1-48,97,109-129,135-172,178-238,341-417,495-498` |
| 共享桥守护 / miss_threshold / respawn / lock | `bridge_guardian.py:123,144,500-549,672-747,750-791,801-851` |
| start_dev 前台监督器 / 共享桥 supervisor / dev.wait | `start_dev.py:553-610,680-704,752-768` |
| 桥侧子会话状态机 / stale 对账（仅投影不终止） | `modules/模块0_核适配层/u0_subagent_state.py:64-65,336-355,462-508` |
| 信号协议 / 参数加载 / blocked 策略（禁静默悬挂） | `modules/模块0_核适配层/u0_subagent_signal.py:70,82,102-124,445-462,522-535` |
| 同批 v3 取证（不重复） | `ledger/v3/{eng_terminate.md,signal.md,assets.md}` |

---

*文件：`.trae/specs/f34-subagent-hang-guard/ledger/v3/placement.md`｜只读取证｜2026-10-19｜服务 B0 v3（定向改核路线）→ GN-004 三审 → 人类批准（C-f34-1）；对接决策点 ②③⑬*
