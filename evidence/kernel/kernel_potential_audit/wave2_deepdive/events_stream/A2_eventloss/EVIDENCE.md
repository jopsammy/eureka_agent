# A2 事件丢失定位（压力下事件丢失）· 证据档

- 责任节点：叶 A2（事件与流式面）｜中层 A
- 时间窗：2026-11-18 20:00 – 21:00（本地）
- 只读纪律：未改 `modules/**`、`public/**`、`cherry-studio-v1.9/**`；所有写入均在本目录
- 三值状态：**已闭合（定位与取证）**，其中 2 项 `UNDECIDABLE`（见 §9）

---

## 0. 一句话机制

`_serve_sse` 每 0.05s 调一次 `service.fetch_events(...)`，`GatewayEventPort._get` 每次用
`urllib.request.urlopen` **新建一条 TCP 连接**（urllib 固定 `Connection: close`，不复用）。
每条 SSE 连接因此稳定烧 **16.2 个本地 ephemeral 端口/秒**；Windows 动态端口池
（13,977 个、实测 TIME_WAIT 120.1s）被填满后，**下一次 `connect()` 直接返回 `WinError 10048`**
（WSAEADDRINUSE，本地源端口不可分配）→ SSE 循环异常退出 → **事件已写入 DB 但送不到客户端**。

---

## 1. 过程（按序，可复算）

| # | 动作 | 产物 / 证据 |
|---|---|---|
| 1 | 读 wave1 `new-kernel.err.log`（UTF-8，1753 行）定位 10048 栈 | `logs/_log_scan.txt`；36 处 10048、12 处 `EUREKA_SHARD_DOWN`、11 处 10053 |
| 2 | 复核代码栈（event_port / http_api / router） | `event_port.py:355`、`:331`、`:360`；`http_api.py:473/477/758`；`router.py:1055` |
| 3 | 只读打开 wave1 truth.db（`file:...?mode=ro`）做全量计数 | `logs/_db_counts.txt`、`logs/_db_agg.txt` |
| 4 | B3 逐会话对账（`extra.session_id` × DB 三件套） | `logs/_b3_recon.txt`、`logs/_b3_detail.json` |
| 5 | B8 时序对齐对账（行 ts × `session.created.appended_at_ms`，窗口 −20.5s…−15.5s） | `logs/_b8_alignment2.txt`、`logs/_b8_alignment2.json` |
| 6 | 读系统端口参数（netsh / 注册表 / 排除段） | `ports.json`、`logs/run_baseline/ports.json` |
| 7 | 只读观测**生产共享实例**（pid 9712 @23336，gateway 8108）的端口燃烧 | `logs/prod_shared_snapshot.json` |
| 8 | 器械证明：5 次 `urlopen` = 5 个不同客户端端口 + `Connection: close` | `logs/_urllib_conn_proof.txt` |
| 9 | 实测 TIME_WAIT 时长（本地一对 socket，只读轮询 TCP 表） | `logs/_timewait_measure.json`（120.1s） |
| 10 | live case-1 基线（1 条 per-session SSE，20s；经 F40） | `logs/run_baseline2/`、`logs/adapter_baseline_diag/` |
| 11 | live case-2 饱和（12 条 per-session SSE；经 F40） | `logs/run_saturate/`、`logs/adapter_saturate/` |
| 12 | live case-3 全局扇出（50 空会话 + 1 条全局 SSE；经 F40） | `logs/run_globalfan50/`、`logs/adapter_globalfan/` |

F40 统一参数：`--whole-timeout-s 295 --case-timeout-s 120 --approved-overrun
--approval-ref wave2-deepdive-events-stream --stall-s 30`；三次 natural exit rc=0，
状态 `PASS / PASS_WITH_ENV_SATURATION / PASS`。探针内建：单步 30s / 案 110s /
stall 30s / `finally` 精确 PID 树 `taskkill /T /F`（见各 `cleanup.json`）。

---

## 2. Q1 · 10048 的确切发生点（复核中层结论：**成立**）

`logs/new-kernel.err.log`（wave1，UTF-8）：

| 行 | 内容 |
|---|---|
| 31–34 | `socket.py:849 create_connection` → `sock.connect(sa)` → `OSError: [WinError 10048] 通常每个套接字地址…只允许使用一次` |
| 39–40 | `event_port.py:355` `with urllib.request.urlopen(request, timeout=self.timeout)` |
| 55–57 | `urllib/request.py:1322 do_open → raise URLError(err)` |
| 62–63 | `http_api.py:473 _dispatch → self._serve_sse(query)` |
| 65–67 | `http_api.py:758 _serve_sse → service.fetch_events(...)` |
| 68–70 | `router.py:1055 fetch_events → self.port.fetch_events(...)` |
| 71–73 | `event_port.py:331 fetch_events → self._get("/internal/event/query", ...)` |
| 74–76 | `event_port.py:360 _get → raise ExecutionError("EUREKA_SHARD_DOWN", "写通道不可达…")` |
| 112 | `ConnectionAbortedError: [WinError 10053]`（`_send_json` 往已死 SSE 流回写） |

**判定**：10048 发生在 **客户端 `connect()`**（`socket.create_connection` 内 `sock.connect`），
不是 shard worker bind、不是 gateway bind、不是 SSE 客户端侧。

为何 `connect()` 上的 10048 = 「无可用本地源端口」：Windows 在隐式 bind（选出站源端口）失败时
并不总是返回 `WSAEADDRNOTAVAIL(10049)`；当动态范围内**所有候选源端口都处于 TIME_WAIT/已绑定**，
内核以 `WSAEADDRINUSE(10048)` 报出，语义即「该 (协议,本地地址,端口) 元组无法分配」。
本案三重佐证：① 栈帧在 `sock.connect(sa)` 而非任何 `bind()`；② 同刻 gateway 监听健康
（我的 live 运行 `healthz` 200、gateway 端口仍在 listen，且 12 条连接中有 1 条始终存活继续拉取）；
③ 失败是**全池性、可复现、随负载出现/消失**，并与「已用端口数逼近池上限」严格同步（§5）。
若为 bind 冲突，会持续失败且只在固定端口上。

> 推翻/修正：无。中层结论与我的独立观测一致。**补充**：日志中 `/event`（compat）与
> `/api/event`（native）两条路径都会落到同一 `fetch_events`（`http_api.py:758`），
> 因此该缺陷与订阅端走哪条路径无关。

---

## 3. Q2 · 每条 SSE 的 gateway 连接速率（实测，非读码断言）

**器械证明（不复用）**：同一进程内起一个本地 HTTP 服务，连续 5 次
`urllib.request.urlopen(GET)`（与 `event_port._get` 完全同构）→ **5 个不同客户端端口**，
每次请求头均为 `Connection: close`（`logs/_urllib_conn_proof.txt`）。

**live 实测**（1 条 per-session SSE，20s 窗）：

| 指标 | 值 |
|---|---|
| SSE 帧（`session` 游标模式，`X-Eureka-Sse-Cursor-Mode=session`） | 200 OK，存活 7.42s |
| 新建本地端口（去重，全部来自我方 kernel→gateway） | **123 个 / 7.58s = 16.22 个/秒** |
| 同时刻 gateway 上 ESTABLISHED | 峰值 3（瞬时在飞），无长驻复用连接 |
| 设计速率（`http_api.py:790 time.sleep(0.05)` + RTT） | 16–20 /秒 |

**结论**：**一次 `fetch_events` = 一条新 TCP 连接，从不复用**；单条 SSE 的 gateway QPS ≈ **16.2/s**。
（生产共享实例的旁证见 §8：约 10–14 条 SSE 时，其 gateway 侧 TIME_WAIT 稳态 ≈ 8,000–11,200 →
≈ 67–93 条/秒，与 16.2 × 条数 同量级。）

---

## 4. Q3 · 端口 × 连接生命周期定量（公式与代入）

**参数（实测/只读读取，落 `ports.json`）**

| 参数 | 值 | 来源 |
|---|---|---|
| 动态端口范围 | 1024–15000，**N = 13,977** | `netsh int ipv4 show dynamicport tcp` |
| 范围内排除段 | 8 段共 **602** 个（3650-3749, 3850-3949, 4139-4238, 4258-4357, 4381-4480, 5357, 7184-7283, 13508） | `netsh … show excludedportrange` |
| 可用上限 N_usable | **13,375** | N − 602 |
| TIME_WAIT 秒 T | **120.1s（实测）**；注册表 `TcpTimedWaitDelay` **未设置** → Vista+ 默认 120s | `logs/_timewait_measure.json`；`MaxUserPort=15000` |
| 经验有效上限 N_eff | **≈12,330**（首次 10048 时的已用去重端口数 12,325–12,353） | live 三次运行 |
| 单条 per-session SSE 消耗率 r | **16.22 /秒** | live |
| 单条全局 SSE（S=50 会话）消耗率 r_S | **≈16.22 × S**（实测 221/s，见 §7） | live |

**公式**

```
可持续连接率上限     C = N_eff / T        = 12,330 / 120.1 ≈ 102.7 条/秒
单流需求             r = 16.22 条/秒
可持续 SSE 流数      M* = N_eff / (T · r) = 12,330 / (120.1 × 16.22) ≈ 6.33  →  第 7 条即越界
耗尽时间（清空起步） t* = N_free / (M · r)
   M=1 → 760s ；M=6 → 127s ；M=7 → 108s ；M=12 → 63s
全局订阅（S 会话）   M*_S = N_eff / (T · 16.22 · S) ；S=50 → 0.46 → 连 1 条都撑不住
```

**代入已饱和现实（本次机器真值）**：起测时已用去重端口 12,246–12,273，
`N_free = 12,330 − 12,246 ≈ 84` ⇒ 预测 1 条流 **5.2s** 触界，**实测 7.42s 出现 10048**；
12 条流（起测 N_free≈57）预测 **0.29s**，**实测首条 1.29s 出现 10048**。模型与实测同量级
（差 1.5–4×，源于共享实例同时波动与端口回收顺序非线性）。

---

## 5. Q4 · live 最小复现

### 5.1 red-first（两跑制）

| 判据 | RED（反事实，必须 `AssertionError`） | GREEN（正向） | 结果 |
|---|---|---|---|
| 指定 RED：1 连接基线出现 10048 | `saw_10048 == True` | — | **`raised=false`（10048 确实出现）** → 见下「前提失效」 |
| 器械区分力·端口燃烧 | `新端口/s < 1.0` → **AssertionError** | `≥ 5.0` | RED raised ✔ / GREEN 16.22 ✔ |
| 器械区分力·累积 | `tw_to_gw 增量 < 20` → **AssertionError** | `≥ 100` | RED raised ✔ / GREEN 120 ✔ |
| 饱和复现（case-2） | `n10048 == 0` → **AssertionError** | `n10048 > 0` | RED raised ✔ / GREEN 11 ✔ |
| 全局扇出（case-3） | `≤ 25/s（同 per-session）` → **AssertionError** | `≥ 100/s` | RED raised ✔ / GREEN 220.92 ✔ |

**指定 RED 前提失效（如实登记，不粉饰）**：本机在生产共享实例（pid 9712）持续燃烧下，
池起测即已用 91.6%（12,246/13,375）。因此「1 连接基线不出现 10048」这一**安静基线前提不成立**，
该 RED 未成立；我改用上表 4 条**可区分**判据完成红先证（均先红后绿）。
这不是器械缺陷：同一器械在两次运行中给出 0 与 11 两个相反读数（有区分力）。

### 5.2 器械自检（观测动作确实发生）

| 观测类型 | 自检项 | 实测 |
|---|---|---|
| 注入类 | SSE 是否真的建立（200 + 游标模式头） | `sse_opened=12/12`、`mode=session`；case-3 `mode=full` |
| 计数类 | gateway 请求是否真的被计数 | 新端口去重 123 / 683 / 329，非恒 0 |
| 进程类 | kernel PID 与监听口归属 | `listener_ports=[14064,23345]`（gateway 14064 归属本 kernel pid） |
| 端口类 | netstat/TCP 表读到 TIME_WAIT 行 | `tw_total` 19,916–23,400 行（非 0） |
| 环境类 | 未碰共享面 | 全程仅读 pid 9712 的 TCP 表；未连 23336/8770/23333/4098 |

### 5.3 live 实测表

**case-1 基线（1 条 per-session SSE，`run_baseline2`）**

| t(s) | 我方 gateway TIME_WAIT | 去重新端口 | SSE 存活 | 收到 10048 帧 |
|---|---|---|---|---|
| 0.00 | 3 | 3 | 1 | 0 |
| 1.07 | 19 | 19 | 1 | 0 |
| 3.26 | 57 | 57 | 1 | 0 |
| 6.50 | 108 | 108 | 1 | 0 |
| **7.58** | **123（停增）** | 123 | **0（EOF）** | **1** |
| 19.75 | 123 | 123 | 0 | 1 |

最后一条 `data:` 帧（客户端原样收到）：
`{"code":"EUREKA_SHARD_DOWN","message":"写通道不可达（不得静默降级）: <urlopen error [WinError 10048] …>","session_id":null,"details":{"path":"/internal/event/query"}}`
→ 随后服务端 EOF。**即：读路径把「本地端口耗尽」写成了「写通道不可达」。**

**case-2 饱和（12 条 per-session SSE，`run_saturate`）**

| t(s) | 我方 gateway TIME_WAIT | 去重新端口 | SSE 存活 | 累计 10048 帧 |
|---|---|---|---|---|
| 0.19 | 31 | 31 | 12 | 0 |
| 1.38 | 235 | 235 | 12 | 1 |
| 2.45 | 365 | 365 | 9 | 3 |
| 4.60 | 573 | 573 | 4 | 8 |
| 5.67 | 627 | 627 | 1 | 11 |
| 11.06 | 714 | 714 | 1（继续 16.1/s） | 11 |

11/12 条在 **1.29–5.45s** 内收到 10048 后 EOF；最后 1 条存活并继续以 16.1/s 拉取
（尾段 627→714 / 5.39s）。**10048 复现成功**。

**case-3 全局扇出（50 空会话 + 1 条全局 `/api/event`，`run_globalfan50`）**

| t(s) | 我方 gateway TIME_WAIT | 去重新端口 | 存活 | 10048 |
|---|---|---|---|---|
| 0.00 | 15 | 15 | 1 | 0 |
| 0.37 | 113 | 113 | 1 | 0 |
| 0.74 | 210 | 210 | 1 | 0 |
| 1.11 | 290 | 290 | 1 | 0 |
| **1.49** | **329** | 329 | **0** | **1** |

= **220.9 条/秒**（≈13.6× 单流），50 个 `session.created` 帧送达后即被 10048 打断。

---

## 6. Q5 · 判定归属（三方贡献）

| 面 | 结论 | 依据 | 贡献（对 wave1 现象的负荷份额） |
|---|---|---|---|
| **产品缺陷（设计）** | **必要因 + 主因**：SSE 用 50ms 轮询 + 每轮新连接（`Connection: close`），单位事件流固定燃烧 16.2 端口/秒；无 keep-alive、无 push/长轮询通知、无端口预算 | `http_api.py:749-790`、`event_port.py:348-361`、`router.py:1052-1058`；live 16.22/s | **机制上 100%**（去掉新连接即不燃） |
| **容量参数** | **结构性放大器**：并发 SSE 数没有预算上限（共享实例 10–14 条 ⇒ 162–227/s，容量仅 102.7/s ⇒ **1.6–2.2× 超载**，永久饱和）；轮询间隔 `0.05` 硬编码不可配；心跳 15s 与写超时 35s 本身无害 | live `M*=6.33`；`logs/prod_shared_snapshot.json`（10–14 ESTAB） | 使系统**长期贴顶**：shared 实例占池 ≈59–84%（7,100–11,200/12,330） |
| **采样器械** | **非根因、次要放大**：wave1 探针 per-session 路径下每次采样只开 1 条主 SSE（16.2/s）；`--num-shards 3` **不**放大连接数（`router.fetch_events` 单会话只调一次 port）；但它与共享实例叠加时是「最后一根稻草」 | `logs/_b3_recon.txt`；`router.py:1055`；live 基线 16.2/s | ≈16.2/(16.2+162…227) ≈ **7%–9%** |

**可复现最小条件（一句话）**：
`M 条 per-session SSE 空闲订阅 × 每 0.05s 一次 fetch_events（各新建 1 条 TCP）× Windows
动态端口 13,977 / TIME_WAIT 120s ⇒ M ≥ 7 时在 t* = 12,330/(16.22·M) 秒内（M=7 → 108s、
M=12 → 63s）触发 `WinError 10048` 并使 SSE 断流`；若池已被他流占用，t* 按剩余端口同比例缩短。

---

## 7. Q6 · 修复面（只给判定与风险，不改码）

| # | 最小修复点 | 做法 | 风险 |
|---|---|---|---|
| 1 | `event_port.GatewayEventPort._get`（`event_port.py:348`） | 复用长连接：`http.client.HTTPConnection` 持久连接（keep-alive）+ 连接池；或改为本地直读（同进程 gateway 可走内存/直连 store 读口） | 中：gateway 是 `ThreadingHTTPServer`，keep-alive 会占线程；需限池大小与超时，避免新泄漏 |
| 2 | `http_api._serve_sse`（`http_api.py:749-790`） | 订阅式通知替代 50ms 忙轮询：`threading.Condition`/队列唤醒（写入时 notify），或长轮询（`wait(timeout=heartbeat)`）；把轮询间隔做成配置且默认 ≥0.5s | 低-中：改语义面，需契约测试钉「不丢帧 + 顺序 + 游标」；须保留 heartbeat |
| 3 | `http_api._serve_sse` 全局分支 | 全局订阅**不要**每 tick 逐会话 fetch（`router.fetch_events_multi:1086-1096`）；改为「一次查询 + 服务端游标合并」，或按会话增量推送 | 中：`fetch_events_multi` 语义面广，需对账测试 |
| 4 | 读路径错误码（`event_port._get:360`） | 读路径失败不得复用 `EUREKA_SHARD_DOWN/写通道不可达`；新增 `EUREKA_EVENT_READ_UNAVAILABLE`（或 `EUREKA_CLIENT_PORT_EXHAUSTED`）并在 SSE 流内以**显式错误帧**告知（当前是把 JSON 错误体塞进 SSE `data:` 再 EOF） | 低：错误码是闭集契约，需 s0601 MINOR + 前后端适配 |
| 5 | 容量护栏（新增） | 进程级 SSE 流数上限 = `floor(N_eff/(T·r))`−安全余量（本机 6→保守 4）；超限以 503 + `Retry-After` 拒绝（参照 bridge 的 `EUREKA_BRIDGE_SSE_CLIENT_MAX` 既有范式） | 低：仅拒绝新增订阅，不影响已建流 |
| 6 | 观测面（add-only） | gateway `/internal/counters` 增 `event_query_total` / `client_connect_errors_total`（当前无查询计数，只能靠 OS 端口表旁证） | 低：add-only 向后兼容 |

> 顺序建议：先 4（错误语义，低风险、立刻止血诊断）→ 5（护栏，立刻把系统拉回容量内）→ 2/1（真修复）。

---

## 8. Q7 · 与「N=50 空会话 + 45 次模型 run」的关系

| 问题 | 结论 | 证据 |
|---|---|---|
| 空会话本身是否产生端口？ | **几乎不**：每建 1 个会话 = 1 次一次性 HTTP POST（1 条短连接）。50 个会话 ≈ 50 条连接 ≈ 3s 的池占用 | case-3 起测前建 50 会话，`session.created` 50 条写入，端口表未出现显著增长 |
| 空会话会不会放大？ | **只在「全局订阅」下放大**：`/api/event`（无 session_id）→ `fetch_events_multi` **逐会话**各发一次 query（`router.py:1086-1096`）→ 每 tick = S 条连接。实测 S=50 → **220.9/s ≈ 13.6×** 单流，1.34s 即 10048 | case-3；`router.py:1073-1100` |
| 模型 run 是否放大连接数？ | **不放大连接率**（仍是 16.2/s/流）；但它①把流寿命拉长 → 总端口消耗线性增加；②产出的事件正是「写进了但送不到」的那批 | 基线 16.2/s 与带模型 run 的 wave1 单流同量级；B3/B8 的 DB 三件套齐全 |
| wave1 现场是否走了全局扇出？ | **没有**：wave1 的 23 次 SSE 栈全部是 `fetch_events(session_id=…)`（`router.py:1055`），即 per-session 路径；`fetch_events_multi` 在 wave1 err log 中出现 **0** 次 | `logs/_log_scan.txt`（`fetch_events_multi` count = 0） |
| 那 wave1 为何这么快失败？ | 因为**机器级共享池**已被生产实例（10–14 条 SSE）占用 ≈59–91%，探针再 +16.2/s 即越界 | `logs/prod_shared_snapshot.json`：TW-to-8108 = 7,109→8,006（+179/s 重连风暴）、estab 10–14 |

**生产实例旁证（只读）**：pid 9712（`server.py --port 23336`，gateway `8108`）在观测窗内
持续持有 **10–14 条 ESTABLISHED** 来自桥（pid 28480）；其 gateway 侧 TIME_WAIT 在
**7,109–11,198** 间振荡（= 59%–91% 的有效池），并在 5s 内跳变 +897（重连/回放风暴）。
即：**同一缺陷正以生产规模实时发生**。

---

## 9. B3 / B8 对账（「没写」vs「没送达」）

### 9.1 DB 真值（wave1 `rig/new-kernel/truth.db`，只读）

| 类型 | 行数 | 去重聚合数 |
|---|---|---|
| `session.created` | 231 | 231 |
| `message.user` | 180 | **160** |
| `session.terminal` | 180 | **160** |
| `message.assistant` | 169 | 126 |
| `part.text` | 160 | 126 |
| `tool.call` / `tool.result` | 64 / 64 | 26 / 26 |
| `event_run_terminal` | 180（180 个 terminal 全覆盖） | — |
| `event` 合计 | **1,228** | 231 |

- **user : terminal = 160 : 160（去重聚合）= 100%**，逐聚合 `terminal_no_user=0`、`user_no_terminal=0`。
- 唯一多 run 聚合 `ses_hfl5bwk3wiboyaywc46hp3g7`（21 user / 21 terminal，19:21:44–19:21:52，
  早于 B3/B8）为早期批量 steer 会话，**不是** B8 的会话族；B8 的每次尝试各自新建一个会话
  （26 个工具意图聚合分散在 19:30–19:43，每个 1 或 3 次 tool.call）。
- `seq` 空洞 0、重复 `(aggregate,seq)` 0。
- **与中层冻结基线的差异**：基线写「`message.user` 160 / `terminal` 160」——这是**去重聚合数**；
  按**行数**是 180/180（含 21-run 会话的 21 次）。两口径均 1:1，结论不变。

### 9.2 B3（53 次尝试，21 valid / 32 invalid）—— 逐会话（有 session_id）

| 分类 | 计数 |
|---|---|
| invalid 且 DB 有 `message.assistant + part.text + session.terminal`（三件齐全） | **31** |
| invalid 且 DB 仅 `session.terminal`（无 assistant/text） | 1（`ses_lqcknhjpe2c5ld2ww3bbrqsg`，terminal `error_code=model_network_error`，latency 11ms —— 真实模型失败，非投递缺陷） |
| invalid 且 DB 无记录 | 0 |
| valid（探针收到 token+terminal，与 DB 一致） | 21 / 21 |

**判定：B3 = 事件没送达（不是没写）**。31/32 = 96.9%；余 1 例为真实模型网络错误
（该会话 terminal 已在 +37ms 落账，但无 assistant/正文，探针拿不到 token 属正常，
不计入投递缺陷）。

### 9.3 B8（53 次尝试，9 valid / 44 `no_terminal`）—— 时序对齐（无 session_id）

对齐模型：探针 `_sse_sample` 先建会话、0.4s 后 prompt、`fail_fast_s=16s` 后 abort，行 `ts` 写在
abort 之后 ⇒ `ts ≈ session.created + 17.5–19.8s`。以 **[ts−20.5s, ts−15.5s]** 唯一命中
`session.created` 配对（偏移实测落在 −17.47…−19.78s，分布紧凑即为对齐有效性自检）。

| 44 个 `no_terminal` 的对账结果 | 计数 | 含义 |
|---|---|---|
| DB 中 `assistant + part.text + session.terminal` 齐全 | **35** | **写入了但没送达**（terminal 均在 +3.7…+8.6s 落账，远早于探针 16s 放弃） |
| DB 仅 `session.terminal`（无 assistant/text，TOOL_ROUND_LIMIT 类） | 3 | 终端已写、无正文；仍属「探针未收到终态」 |
| 对不上（在紧窗口内无 `session.created`） | 6 | **`UNDECIDABLE`**（不得猜） |

**判定：B8 ≥35/44（79.5%）可确证为「没送达」；3 例为「终态已写但无正文」；6 例 `UNDECIDABLE`。**
另：26 个工具意图聚合 **26/26** 都有 terminal（与基线「51 个聚合、51/51」口径不同：我按
`tool.call` 聚合计 26 个、64 行；基线口径未在交付物中给出 SQL，我按可复算的
`type='tool.call'` 分组复算）。

### 9.4 一致性自检

- B3 的 21 个 valid 与 B8 的 9 个 valid：全部在 DB 中有 terminal（必要条成立，0 反例）。
- 对齐偏移的分布是**单峰窄带**（−17.5…−18.5s 占 43/53），随机配对不会产生此形态。

---

## 10. 未判定项（明确登记，不冒充结论）

1. **安静基线下的 10048 阈值**：本机池被生产实例占 59–91%，无法取得「空池」基线；
   指定 RED 前提因此失效。`M*` 的定量值基于 N_eff 估计（12,330±50），非干净实测。
2. **B8 的 6 条 `UNDECIDABLE`**：紧窗口内无 `session.created` 可配对（探针可能在该次触发了
   20s `max_wait` 分支，偏移越界）。不猜。
3. **wave1 当时共享实例的 SSE 条数**：我只能测到**现在**的 10–14 条；wave1（19:22–19:43）
   当时的真实条数无法回溯，故「贡献占比」中容量项以现值为代。
4. **`fetch_events_multi` 在 wave1 是否被任何订阅者触发**：err log 中 0 次，但无法证明
   「当时不存在全局订阅者」。该分支的放大能力已由 case-3 独立实证。

---

## 11. 关键 file:line 速查

| 位置 | 作用 |
|---|---|
| `modules/模块i_EurekaProkaryon/session/event_port.py:348-361` | `_get` 每次 `urlopen` 新建连接；`_wrap` 把读失败标为「写通道不可达」 |
| `modules/模块i_EurekaProkaryon/session/http_api.py:749-790` | SSE 忙轮询：50ms 一轮、每轮一次 fetch；无 push |
| `modules/模块i_EurekaProkaryon/session/router.py:1052-1058` | per-session fetch 直通 port（1 次 = 1 连接） |
| `modules/模块i_EurekaProkaryon/session/router.py:1073-1100` | 全局订阅逐会话 fan-out（N 倍连接） |
| `modules/模块i_EurekaProkaryon/event/gateway.py:514-556` | gateway 侧无 query 计数（观测缺口） |
