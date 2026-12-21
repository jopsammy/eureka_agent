# R15 W1-E10 证据：原生 terminal 泵独立重连 + 持久 cursor

- 任务：R15 W1-E10（叶；R-B 桥侧；R15 中层派发）
- 变更档：`.trae/documents/20261118_模块0_原生泵重连与游标.md`（issue_id `模块0-20261118-13`）
- 写面：`modules/模块0_核适配层/u0_http_bridge.py`、`u0_kernel_adapter.py`（E6 原生通道区段）、
  `test_r15_native_terminal.py`、新增 `test_r15_native_pump_reconnect.py`
- 未触碰：`public/**`、`modules/模块i/**`（只读）、`modules/模块12/**`、`.trae/specs/**`、`current-note`
- 未起 dev / live；未重启共享核/桥；未 kill 任何外部进程；未改 1200/500/120；未删缓存

---

## 一、结论（三值）

**已闭合（本叶交付面）**：原生 terminal 泵由桥内**单例守护循环**驱动，上游 `/api/event`
建连数与下游订阅者数量解耦（N 订阅者 → 1 上游）；断流按指数退避独立重连（有硬上限 + 冷却）；
重连携带 `Last-Event-ID=<最近已处理行>`（E9 全局 native 游标），断窗补偿另用**单会话**
`after_seq=<cursor>` 续读；canonical 形状/exactly-once 不变。红先证 3 红 + 9 绿 + 全量回归无损。

> 叶不越级宣称集群闭环；E9 卡/合并与 GN-004 观察由上/后续节点承接。

---

## 二、假设 → 证据（file:line）→ 判定

| # | 假设 | 证据 | 判定 |
|---|---|---|---|
| H1 | 旧泵 per-client，上游建连随订阅者线性增长 | `u0_http_bridge.py`（修复前 `_stream_events` 每连接 `asyncio.create_task(self._native_terminal_pump(...))`）；红证：20 订阅者 → 20 连接 | **成立**（红证 `red_old_per_client_storm` 20） |
| H2 | 旧泵无独立重连，断流只由客户端 SSE 重连驱动 | E6 `_native_terminal_pump`「单次连接」；`test_reports/r15/w1/e6/README.md` §七-1 | **成立**（已由本叶修复） |
| H3 | 旧连接无 cursor → 每次 `after_seq=-1` 全量回放（96.1%） | E5R `README.md` §3.3（28013/26911）；E6 `connect_native_event_stream` 无参数 | **成立**（红证 `red_old_no_cursor`：query 无 `after_seq`） |
| H4 | 旧「重连新建 canonicalizer（baseline=now）」把断窗 terminal 当历史丢弃 | `_Bp3NativeTerminalCanonicalizer.observe` 历史抑制分支；红证：gap row appended<new baseline → 0 帧 | **成立**（红证 `red_old_gap_replay_dropped`） |
| H5 | E9 已为全局 native `/api/event` 提供真实游标（`tail`/`Last-Event-ID`） | `session/http_api.py:640-728`（`X-Eureka-Sse-Cursor-Mode`）+ `:200-220`（`sse_live_cursors_snapshot` / `sse_live_cursor_advance`）+ `session/router.py:1113`（`resolve_event_cursor`）；`.trae/documents/20261118_模块i_SSE全局cursor.md` | **成立**（桥消费响应头/header，不写核） |
| H6 | 单会话 `after_seq` 为核真实支持，可做断窗补偿 | `http_api.py:656-663`（`_assert_replay_window`）；`u0_kernel_adapter._tx_replay_raw_events:3359-3438` | **成立**（绿证 `backfill_after_seqs=[1,...,2]`） |

---

## 三、改动清单 + 泵/cursor 规则 + 计数语义

| 文件 | 改动 |
|---|---|
| `u0_kernel_adapter.py` | `connect_native_event_stream(*, session_id=None, after_seq=None, last_event_id=None)`：透传 `?session_id` / `?after_seq` / `Last-Event-ID`；参数校验；非 2xx fail-closed 语义不变 |
| `u0_http_bridge.py` | 新增 `_NativeTerminalPump`（单例守护、退避、每会话 cursor、断窗续读、订阅广播、最近 terminal 缓存、有界）；`_BoundedThreadingHTTPServer` 持有泵 + `server_close` 停泵；`_stream_events` 改为订阅共享泵（删 per-client 泵）；metrics add-only 8 计数；`_r15_reset_native_pump_for_tests` 隔离 |
| `test_r15_native_terminal.py` | setUp 换新泵实例；16 用例与断言强度不变 |
| `test_r15_native_pump_reconnect.py`（新增） | 9 用例 + `--red-before`（3 红）+ 器械自检 |

### 泵规则

1. **单例**：一条上游 `/api/event` 服务全部下游 `/api/event` 订阅者；订阅者 attach 时
   同步重放有界「最近 terminal」缓存（每订阅者恰一次；重连拿得到当前 canonical）。
2. **独立重连**：EOF/异常 → 指数退避（base 1s、×2、cap 30s）；连续失败 > 8 → `gaveUp`
   + 冷却 60s 后重试；订阅者 attach 唤醒立即重试。
   「健康」判据 = 有帧且（存活 ≥30s **或** E9 cursor mode ∈ {tail, last-event-id, after-seq}），
   防「accept 后立即 EOF」热重连风暴。
3. **持久 cursor**：`session -> last_processed_seq`（有界 4096，OrderedDict LRU）；
   每条 raw 行推进；`seq <= cursor` 在 canonicalizer 前跳过（`terminalCursorSkipped`）；
   最近 terminal 的同 seq 重放仍交 canonicalizer 出 duplicate 诊断（E6 观测面）。
4. **重连 cursor**：`Last-Event-ID=<最近已处理 event_id>`（E9）；响应头
   `X-Eureka-Sse-Cursor-Mode` 计数；400 锚点失效 → 清锚点、下一轮回落 `tail`。
5. **断窗补偿**：重连前对最近 ≤8 会话以 `after_seq=<cursor>`（单会话，核真实支持）
   有界续读；gap terminal 补发一次（canonicalizer event_id/run 去重）。
6. **有界**：cursor 4096 / 缓存 256 / 订阅者 64 / 续读 8/轮 / 去重集 10000（既有）/ 无无界缓冲。

### 计数语义（`/healthz.bridgeCounters`，add-only）

| 计数 | 语义 |
|---|---|
| `terminalPumpConnects` | 成功建立上游原生流（首次 + 重连） |
| `terminalPumpReconnects` | 进入退避重连次数 |
| `terminalPumpGaveUp` | 连续失败超硬上限 → 冷却次数 |
| `terminalPumpBackfills` | 断窗续读轮次（携带真实 `after_seq`） |
| `terminalCursorSkipped` | cursor 过滤跳过的行（历史回放不进入 canonicalizer） |
| `terminalPumpSubscribers` | 当前订阅者数（gauge） |
| `terminalPumpCursorModes` | E9 响应头模式计数（full/tail/last-event-id/…） |
| `terminalPumpCursorFallback` | `Last-Event-ID` 不可解析（400）→ 丢弃锚点回落 tail |

---

## 四、红先证（F40 唯一入口；两跑制）

`red/red_before.json`（`--red-before`，PASS）：

| 用例 | 反事实断言 | 结果 |
|---|---|---|
| `red_old_no_cursor` | 旧连接必须携带 `after_seq` | **AssertionError**（query=`{}`） |
| `red_old_per_client_storm` | 旧 per-client 泵建连数应为 1 | **AssertionError**（实际 20） |
| `red_old_gap_replay_dropped` | 旧重连基线应送达断窗 terminal | **AssertionError**（0 帧） |

`red_non_tautological=true`；观测动作发生（`global_connect_count=21`）。

GREEN（`green/green_summary.json`）：`tests_run=9, failures=[], errors=[], green_ok=true`。

---

## 五、回归数字（F40 唯一入口；全 PASS）

| 套件 | 数字 |
|---|---|
| `test_r15_native_terminal.py` | 16 tests OK |
| `test_u0_terminal_mapping.py` | 13 tests OK |
| `test_u0_bridge_terminal_projection.py` | 24 tests OK |
| `test_u0_bridge_compat_reconcile.py` | 39 tests OK |
| `test_u0_http_bridge.py` | 79 tests OK |
| cherry `r15NativeTerminal` | 4 passed |
| cherry `w2BusyPush` | 8 passed |
| cherry `r15MirrorTerminal` | 10 passed |
| cherry `r15StopFresh` | 7 passed |

> cherry 首跑未带 `--pool=threads` → adapter `BLOCKED(resource_rss_high)`（fork workers >1GB）；
> 按 E6 同参 `--pool=threads --reporter=verbose` 复跑（peak RSS ≈ 610–660MB）PASS。
> 该次未报产品红/绿，属器械参数（登记于 `f40/regress_cherry_*`）。

---

## 六、器械自检（`green/green_summary.json.instrument`）

```json
{
  "global_connect_count": 1,
  "subscribers_peak": 20,
  "canonical_emitted_seen": 2,
  "cursor_skipped_seen": 59,
  "cursor_modes_seen": {"full": 10, "last-event-id": 77},
  "last_event_ids_seen": ["evt_e10_ses_r15_e10_00002", "...", "..."],
  "backfill_after_seqs": [1, "...", 2],
  "observation_occurred": true
}
```

- N=1/5/20 订阅者 → 上游建连 = **1**（结构断言）✔
- 重连 cursor：`cursor_modes_seen` 含 `full`（首连）与 `last-event-id`（重连）✔
- 断窗续读：`backfill_after_seqs` 含 `1` 与后续 `2`（非 -1）✔
- 观测动作发生（connect > 0 / subscribers > 0）✔

---

## 七、未闭合 / 裁决

1. **E9 部署依赖（非阻塞）**：E9 已落地本工作树；若部署核未含 E9，重连退化为 `full`
   回放——桥侧 per-session cursor 过滤仍生效（canonical/延迟面不回归，仅残余 wire 成本）。
2. **wire 级回放（旧核）**：桥侧不伪造；由 `X-Eureka-Sse-Cursor-Mode` 显式区分。
3. **E9 共享 live cursor 假设**：E9 的 `tail`/`last-event-id` 使用**服务端全局 live 游标**
   （`sse_live_cursor_advance` 由任一全局 native 消费者推进）。本设计假设**桥是核全局
   `/api/event` 的唯一消费者**（chatbox/cherry 经桥、per-session replay 不推进全局游标）；
   若新增第二个全局 native 消费者，其消费会推进共享游标 → 泵可能漏帧（断窗补偿仅覆盖
   最近 ≤8 会话）。此时需 E9 提供 per-connection 游标（新增并行任务），不属本叶。
4. 本叶不宣称集群闭环；GN-004 观察由上/后续节点承接。

---

## 八、time_wall 与越墙

- 单案 ≤ **10.5s**（<120s）；整轮回归 < **50s**（<300s）；无越墙。
- 资源：avail ≥ **10.0GB**；child RSS ≤ **71MB**（E10）/ ≈660MB（cherry main）；
  `orphans=[]`；未起 dev/live、未重启共享核/桥、未 kill 外部进程。
- 证据目录：`f40/<case>/`（F40 九件套），`_superseded/` 为早期（同语义、非最终代码）跑。
