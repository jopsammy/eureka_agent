---
timestamp: "2026-11-18 15:10:00"
issue_id: "模块i-20261118-03"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/http_api.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/config.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/router.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_r15_e9_sse_longconn.py"
affected_modules: ["模块i"]
---

# R15 W1-E9 · 核侧 SSE 长连 / 心跳 / 游标修复

> 叶：`R15 W1-E9`（R15 中层派发，写面 `modules/模块i_EurekaProkaryon/session/**`、`event/**`）。
> 上游证据：`test_reports/r15/w1/e5r/README.md` §3.3（45.7min / 546 次 `/api/event` 建连；96.1% 帧是历史回放；
> canonical 送达 ≈7.8s）。**不宣称 R15 闭合**：本档只记录叶内修复与证据。

## 第一章：问题分析

### 1.1 问题现象（证据）

| 观测 | 值 | 来源 |
|---|---|---|
| `/api/event` 建连数 / 时长 | **546 次 / 45.7min ≈ 每 5.02s 一次** | `e5r/README.md` §3.3；`e5r/instrument/bridge_8771.log` L230/L231、L234/L235… |
| 原生帧构成 | `terminalNativeFrames 28013` = `historicalSuppressed 26911` + `duplicateSuppressed 979` + `canonical 123` | `e5r/bridge_health_final.json` |
| 历史回放占比 | **96.1%** | 同上 |
| 核 → 桥 canonical 送达 | **≈7.8s** | `e5r/README.md` §3.3（c01） |

### 1.2 影响范围

- 核侧 `/api/event`（跨聚合 store-tail SSE）与 `/event`（compat）的传输层；
- 下游：U0 桥原生 terminal 通道（`u0_kernel_adapter.connect_native_event_stream` 无游标连 `/api/event`）、
  任何按 SSE 长连取 durable 行的消费者；
- 不影响：账本 / 读模型 / 终态语义（行形状与 `seq` 语义不变）。

### 1.3 根因分析（假设 → 证据 → 判定）

| # | 假设 | 证据（file:line） | 判定 |
|---|---|---|---|
| H1 | SSE 连接写超时被写死 5s **小于** 心跳间隔 15s，长连在写阻塞/空闲等待下被误判断连（`socket.timeout` → `note_sse_drop` → 客户端重连） | `session/http_api.py:630` `self.connection.settimeout(5.0)`；`session/config.py:48` `sse_heartbeat_ms: int = 15000`；`http_api.py:689-691` `except socket.timeout: app.note_sse_drop(); close_connection=True` | **成立（缺陷）**：超时与心跳是两个互不知情的常量；5s 只覆盖"单次写阻塞"，而心跳周期 15s 的语义要求上线必须 > 心跳 + 余量。任何 >5s 的写阻塞（大回放批次 + 客户端慢读）即掉流。 |
| H2 | 跨聚合（无 `session_id`）SSE **没有游标**：每次新连接 `multi_cursors={}` → 每 aggregate 从 `-1` 起全量回放 | `http_api.py:640-643`（`multi_cursors = {}`）；`router.py:1087-1092`（`cursors.get(sid, -1)`）；`u0_kernel_adapter.py:2068`（桥建原生通道不带游标） | **成立（缺陷）**：重连即全量回放，回放压制 live（7.8s 延迟 + 96.1% 回放帧）——**自我放大**：回放越长 → 写更容易阻塞 → 越容易掉流 → 重连再全量回放。 |
| H3 | 单会话 SSE 的 `after_seq` / `Last-Event-ID` 已排他、无重复 | `http_api.py:602-617`、`event_port.py:313-334`；`test_tx5_replay.py` G-`after_seq_exclusive` / `last_event_id_exclusive` | **不成立（已正确）**：保持不动，仅补跨聚合等价能力。 |
| H4 | 跨聚合 SSE 对 `after_seq` **静默忽略**（传了等于没传） | `http_api.py:602` 读入 `after_seq`，但 `:640-643` 分支不消费它 | **成立（fail-open 缺陷）**：调用方显式表达"我要接续"，服务端静默从 -1 开始——属"未知结论默认成功"型静默错误。 |

**结论**：长连掉流与历史回放是**同一个自反馈环**的两端；修 H1（超时服从心跳）只提高单次存活率，必须同时修 H2/H4（跨聚合游标接续）才能切断环。

## 第二章：修复方案

### 2.1 方案描述

1. **超时服从心跳（H1）**：`session/config.py` 增加纯函数 `sse_write_timeout_s(heartbeat_ms, configured_ms)`：
   `max(30.0, heartbeat_s * 2 + 5.0)`；显式配置值也强制夹到 `> heartbeat_s + 5.0`。
   `http_api._serve_sse` 以该值 `settimeout`，并在响应头透出 `X-Eureka-Sse-Heartbeat-Ms` /
   `X-Eureka-Sse-Write-Timeout-Ms`（additive，便于桥侧/探针观测"配置确实生效"）。
2. **跨聚合游标（H2/H4）**：
   - `router.fetch_events_multi(cursors, limit, *, default_after=-1)`：新出现的 aggregate 用 `default_after` 起读；
   - `ExecutionApp` 持进程内 **live 游标表** `_sse_live_cursors`（per aggregate，锁保护，随行发出推进）；
   - `/api/event` 无 `session_id` 时的取游标规则：
     | 入参 | 起读位置 | 响应头 mode |
     |---|---|---|
     | `Last-Event-ID` | 锚点 aggregate 从锚点 seq 起；其余 aggregate 从 live 游标表 | `last-event-id` |
     | `after_seq`（显式，含 `-1`） | 全部 aggregate 从该值起（**显式 -1 = 全量**） | `after-seq` |
     | 都缺、live 表非空 | 从 live 游标表起（= 上次已发位置） | `tail` |
     | 都缺、live 表为空（首次） | `-1` 全量（**保留首次全量**） | `full` |
   - 每发出一行 durable 行即推进 live 游标（"最后已发 seq"语义）→ 断连重连天然续读、不重复。
   - `router.resolve_event_cursor(event_id)`：跨聚合 `Last-Event-ID` 锚点解析（逐会话查锚点）；
     不存在 → 400（与单会话同口径），不静默从 0 重放。
3. **兼容（D）**：`/event`（compat）与单会话 `/api/event?session_id=` 的既有语义不变；`session.terminal`
   行形状不变；新增仅响应头 + 跨聚合起读策略。

### 2.2 替代方案与否决理由

| 方案 | 否决理由 |
|---|---|
| 只把 `settimeout(5.0)` 改大（如 60s） | 治不了 96.1% 回放；且新常量仍与心跳脱钩，下次改心跳又会不一致 |
| 桥侧（模块0）改为持久游标重连 | 不在本叶写面（`modules/模块0/**` 禁写）；且核侧无游标能力时桥侧无从取游标 |
| 让核记住"每个连接"的游标 | HTTP 无状态；连接身份不稳定（重连是新连接）；按 aggregate 记 live 游标才是可复算的最小状态 |
| 无 `session_id` 一律禁止 `after_seq` | 会把"调用方显式要接续"变成硬失败，违背 additive 兼容；且跨聚合 floor 语义可解释 |

### 2.3 风险评估与缓解

- **live 游标是进程内状态**：进程重启后退化为"首次全量"（可接受，且响应头 `full` 显式标记）。
- **多客户端并发**：live 表只用于**起读种子**，各连接持有自己的本地游标，互不改写。
- **尾部丢帧风险**：live 游标只推进到**确实写出**的行；写失败即断连，不推进。
- **回滚**：本次改动集中在 3 处（config 纯函数 / http_api 取游标与超时 / router 参数与锚点解析），
  回滚 = 还原三文件并删除新测试文件，无契约/账本迁移。

## 第三章：实现步骤

- [ ] 1. `session/config.py`：新增 `sse_write_timeout_ms` 字段 + env `EUREKA_SSE_WRITE_TIMEOUT_MS`；
      新增 `SSE_WRITE_TIMEOUT_MARGIN_S` / `SSE_WRITE_TIMEOUT_MIN_S` / `sse_write_timeout_s()`。
- [ ] 2. `session/http_api.py::ExecutionApp`：新增 live 游标表 + 快照/推进/重置。
- [ ] 3. `session/http_api.py::_serve_sse`：超时改派生值；新增游标模式判定 + 三类响应头；
      跨聚合按规则取种子；逐行推进 live 游标。
- [ ] 4. `session/router.py`：`fetch_events_multi(..., default_after=-1)`；新增 `resolve_event_cursor`。
- [ ] 5. 新增 `session/test_r15_e9_sse_longconn.py`（RED/GREEN + 器械自检 + 证据落盘）。
- [ ] 6. 回归：`session/`（pytest -q）、`event/`、`test_compat_opencode.py`、`test_tx5_replay.py`、
      `test_healthz_counters.py`、`test_terminal_route.py`，记录数字。

## 第四章：预期效果

### 4.1 验证方式

- **A 不 premature EOF**：写超时 > 心跳 + 余量；心跳按配置发出；模拟"无数据等待"与"5.05s 写阻塞"
  （= E5R 观测到的重连节奏量级）不掉流、`sse_drops=0`。
- **B 游标接入**：跨聚合无游标首连 = `full`，其后 = `tail`（只发新行）；显式 `after_seq` 只发 `>N`。
- **C 重连语义**：`Last-Event-ID` / live 游标续读，锚点行不重复发送。
- **D 兼容**：compat `/event` 与单会话语义回归全绿。

### 4.2 回滚方案

见 §2.3。回滚后 `/api/event` 回到"每次从 -1 全量"，不引入数据不一致（只影响传输效率）。

## 第五章：实际修改与结果

### 5.1 实际修改（与 §三 一致，含两处方案微调）

| 文件 | 实际改动 |
|---|---|
| `session/config.py` | `sse_write_timeout_ms: int = 0`（env `EUREKA_SSE_WRITE_TIMEOUT_MS`，0=派生）；`SSE_WRITE_TIMEOUT_MARGIN_S=5.0` / `SSE_WRITE_TIMEOUT_MIN_S=30.0` + 标定注释；`sse_heartbeat_s()` / `sse_write_timeout_s()`。 |
| `session/http_api.py` | `import select`；`ExecutionApp` 增 live 游标表（`sse_live_cursors_snapshot/advance/reset`）+ `sse_active_streams` 计数；`_serve_sse`：①写超时=派生值 ②`X-Eureka-Sse-Cursor-Mode` / `-Heartbeat-Ms` / `-Write-Timeout-Ms` 三头 ③跨聚合四态取游标 ④逐行推进 live 游标 ⑤`_connection_gone`（select+MSG_PEEK，先判再取）⑥`finally` 释放计数。 |
| `session/router.py` | `fetch_events_multi(..., *, default_after=-1)`；`resolve_event_cursor(event_id)`（只消费既有读接口，不新增接口契约）。 |
| `session/test_r15_e9_sse_longconn.py`（新增） | 10 RED / 15 GREEN；假时钟 + 假 socket（模型化 `settimeout` 语义）；in-process server 桩；**两条消融对照**。 |

**方案微调（相对 §2.1，均因证据驱动）**：

1. **显式锚点权威**：原设计 `multi_cursors[anchor] = max(anchor_seq, live)`；实测（`regress_session3`）发现 live 游标较高时会**跳过客户端未见的行**（静默丢帧）→ 改为 `multi_cursors[anchor] = anchor_seq`，live 只兜底**其余** aggregate。
2. **live 游标只服务 `/api/event`**：compat `/event` 保持 `compat-full`（第二次连接仍全量回放），否则会改变 compat 的"断线后靠全量回放找回"语义（违背 D）。
3. **新增 `_connection_gone`**：客户端断开后若仍继续取行，会替死连接推进 live 游标（重连静默跳过）→ 先判再取。

### 5.2 验证结果

| 项 | 结果 |
|---|---|
| RED | **10/10** 反事实断言全部 `AssertionError` |
| GREEN | **15/15**（含两条消融：旧 5.0s ⇒ `sse_drops=1`；清 live 游标 ⇒ 第二连接全量回放） |
| A | 5.05s 写阻塞下 `sse_drops=0`、阻塞后仍 11 次心跳；默认对 15s→35s 满足 `> heartbeat+5s` |
| B/C | 首连 `full`(5 行) → 二连 `tail`(2 行、无交集) → 三连 0 帧；`after_seq` floor、`Last-Event-ID` 续读、未知锚点 400 |
| D | compat `/event` 两次连接均 `compat-full`；帧形状未动 |
| E | `session/` **211 passed**；`event/` **77 passed**；指定四文件 **30 passed**（F40，墙内） |
| 证据 | `test_reports/r15/w1/e9/**`（README / red / green / regress / f40 / cleanup.json） |

### 5.3 经验教训

- **两个互不知情的常量**（心跳 15s / 写超时 5s）就能构成自反馈：掉流 → 重放 → 更易掉流。修"某个超时"时必须先问它和谁成对。
- **"只推进确实写出的行"不够**：死连接上的写可能成功（内核缓冲），需**先判连接再取行**才能保证游标不替死连接前进。
- **消融（改回旧值）是判断修复是否承重的最短路径**：本次两条消融各自独立复现旧行为，比长篇论证更有力。
- **环境即缺陷源（D-T3）**：本机动态端口范围仅 13977 且 `TIME_WAIT` 常驻 2 万+，全量 pytest 会以 `WinError 10048` 随机红——隔离单跑全绿；已在证据中标注为环境事实，不写成产品红。

