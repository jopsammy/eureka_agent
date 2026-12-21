# F702 livebackfill L2 · 判定（A5 / C1 / C2 live 腿）—— **待独立复核**

> run：`test_reports/f702/livebackfill/l2/run-20261126T054829Z/`
> **判定 owner ≠ 实现者**：本文件由 live 回填叶起草，**不构成 A5/C1/C2 闭合**；点级三值 = `未闭合`。
> **不写产品代码**：发现真实缺陷 —— A5 live 腿被 **真实核冷启动自死锁** 阻断（`session/router.py`），已停手、给出最小复现与行号，未改产品代码。

## 〇、结论总览（四值）

| 点 | live 腿四值 | 一句话 |
|---|---|---|
| **A5（去扇出）** | **`FAIL`（真实缺陷）** | 全局 `/api/event`（coalesce=1）冷启动自死锁：`_global_refresh_lock`（非重入）在 router.py:1421 持锁后于 1424 调 `_refresh_global_round`，其 1520 再 acquire 同锁 → 自死锁；全局 SSE 永不投递（终端已入 DB 但 0 投递）。 |
| **C1（定向 busy）** | **`PASS`（①②③）+ 语义 4/5（drift `UNDECIDABLE`）** | 真实核 N=103：`/session/{id}/state` query_count=1、373B、keep-alive p50 **1.493ms ≤1.739**；idle/busy/terminal/404 产测通过；drift 真实核不可自然产生（不伪作）。 |
| **C2（catch_up 批事务/热读/回压/router）** | **`PASS`** | 真实 truth DB 快照（真实 128 事件+真 EventStore 播种→729）：catch_up p50 **31.94ms/**单事务、热读 0.017/0.416ms、回压 0/222ms、router 经 readmodel（env 关对照 available=False）、账本行数不变。 |

---

## 一、A5 live —— `FAIL`（真实缺陷，停手返回）

### 1.1 根因（`modules/模块i_EurekaProkaryon/session/router.py`，当前 HEAD）

| 位置 | 代码 | 问题 |
|---|---|---|
| line **253** | `self._global_refresh_lock = threading.Lock()` | **非重入** 锁 |
| line **1421** | `with self._global_refresh_lock:`（冷启动分支） | 冷启动线程持锁 |
| line **1424** | `self._refresh_global_round(session_ids)` | 持锁时调用刷新 |
| line **1520** | `with self._global_refresh_lock:`（`_refresh_global_round` 内） | **同线程二次 acquire 同一非重入锁 → 自死锁** |

**触发（竞态）**：`_global_touch()`（line 1418）起后台 poller 后，紧接着 line 1420 检查 `_global_refresh_rounds==0`。
- 若 poller 的**第一轮刷新尚未完成**即进入冷启动分支 → 冷启动线程 1421 持锁 → 1424 调 `_refresh_global_round` → 1520 自死锁；此后 poller 也永久阻塞在 1520，`_global_refresh_rounds` 恒 0，**之后每条全局连接都卡在 1421**，全局 SSE 永不投递。
- 真实核 poller 每轮需对 M 个会话逐个 `GatewayEventPort.fetch_events`（较慢）⇒ 冷启动几乎必先赢 ⇒ **实测必死锁**。
- 机制级 A5（`a5_probe.py`）用**快速 fake shard**，poller 常在冷启动检查前完成首轮（rounds→1），**竞态侥幸躲过** ⇒ 机制级 GREEN 未暴露此缺陷（见 `minimal_repro_a5.json` B 段：快速 fake port 下 5/5 不 hang）。

### 1.2 live 证据（真实核）

- `live/a5.json` S 档表（每档 accepted 正常，但上游刷新恒 0、投递恒 0）：

| S | accepted | 上游刷新 round/s | 驱动线程数 | 投递(S 路收 terminal) | 断流 |
|---|---|---|---|---|---|
| 10 | 10 | 0.0 | 0 | **0/10** | 0 |
| 20 | 20 | 0.0 | 0 | **0/20** | 0 |
| 50 | 50 | 0.0 | 0 | **0/50** | 0 |
| 100 | 100 | 0.0 | 0 | **0/100** | 0 |

  每档该 run 的 `session.terminal` **确已写入 DB**（`expected_terminal_event_id` 四档各异），但 **S 路全局连接 0 收到** ⇒ 非“事件未产生”，而是**投递链死锁**。

- `live/kernel_obs.jsonl`：全程 `refresh_round_start=2` / `refresh_round_end=0`（冷启动线程 + poller 各 1 次 start，均卡在锁上，永不 end）；`direct_multi=0`。
- `live/kernel_fault.txt`（faulthandler 线程栈）：多条 `router.py:1421 in _fetch_events_multi_coalesced` + `router.py:1520 in _refresh_global_round` 阻塞 —— 与 1.1 根因逐字一致。

### 1.3 最小复现（确定性，纯产品代码）

`minimal_repro_a5.py` → `minimal_repro_a5.json`：
- **A**：coalesce=1，禁用 poller 竞争者以强制走冷启动分支 → `fetch_events_multi` **hang（3s 不返回，rounds=0，lock type=lock）**。
- **C（对照）**：coalesce=0（旧逐连接拉取，无冷启动锁）→ **立即返回**。
- **B（竞态采样）**：coalesce=1 正常路径 + 快速 fake port → 5/5 不 hang（poller 抢先完成首轮）—— 佐证“为何机制级漏检”，非装置 bug。
- `defect_confirmed=true`。

### 1.4 处置（不写产品代码）

- **停手返回**：不在本叶修改 `router.py`。
- **修复方向（交实现/契约 owner，供参考，未实施）**：消除冷启动路径对同一非重入锁的重入，例如：
  1. `_global_refresh_lock` 改 `threading.RLock()`；或
  2. 冷启动分支不持锁调用 `_refresh_global_round`（把 1421 的 `with` 去掉，改由 `_refresh_global_round` 自身锁 + 二次检查 `rounds==0`）；或
  3. 抽 `_refresh_global_round_locked()`（无锁体）供冷启动调用，poller 仍走带锁包装。
- **回退开关**：`EUREKA_ROUTER_GLOBAL_COALESCE=0` 可绕过（旧逐连接拉取，无此锁），但丧失 A5 去扇出。
- **A5 点闭合态**：`FAIL` → 不得写“已闭合”；须先修此缺陷再重跑 live。

---

## 二、C1 live —— ①②③ `PASS` + 语义 4/5（drift `UNDECIDABLE`）

真实核 N=103 会话；见 `live/c1.json`。

| 判据 | 阈值 | live 实测 | 结果 |
|---|---|---|---|
| ① query_count（单次定向读物化帧数） | ==1 | **1**（adapter `fetch_session_busy` 触发 1 次 `state_read`/1 `frame`；路径=`/session/{id}/state`） | `PASS` |
| ② 响应字节 | ≤512 | **373B**（21/21 恒等，单帧 object） | `PASS` |
| ③ p50（核 HTTP keep-alive 边界，n=21） | ≤1.739ms | **1.4928ms**（min 1.10 / p95 1.81 / max 1.87） | `PASS` |
| 语义 busy | busy→True | 真 run 运行期采到 state=busy，adapter=True | `PASS` |
| 语义 idle | idle→False | state=idle，adapter=False | `PASS` |
| 语义 terminal | terminal→False | run 结束 state=terminal，adapter=False | `PASS` |
| 语义 404 | 404→False | `/state` HTTP 404，adapter=False | `PASS` |
| 语义 drift | drift→ShapeError | 真实核 `/state` 恒返 object，**不可自然产生** | `UNDECIDABLE`（不伪作） |

附（informational，非判据）：new-conn p50 **2.236ms**（含每次 TCP 建连，OS 调度毛刺）；adapter（httpx 客户端）p50 **2.547ms**（客户端库开销，非端点本身）。1.739ms 阈值按其定义（端点 HTTP 边界 / 机制探针同口径）以 keep-alive 边界判定为 PASS；若 requirement 改按 adapter 消费者边界计，则需 owner 重定口径（本叶不擅改判据）。

---

## 三、C2 live —— `PASS`（真实 truth DB 快照）

对象 = 本 run 真实核产出的 `truth_eureka.db` 的 sqlite backup 一致性快照；真实 128 事件 + 真 `EventStore.append` 播种 601（会话.created+message.user，真实信封+lease）→ 总 729。见 `c2/c2.json`。

| 判据 | 阈值 | 实测（n=21 / 分布） | 结果 |
|---|---|---|---|
| catch_up p50 | ≤350ms | **31.941ms**（min 29.2 / max 38.6） | `PASS` |
| catch_up 单轮事务数 | ==1 | **21/21 == 1** | `PASS` |
| 热读 state p50 | ≤1ms | **0.0169ms**（max 0.1117） | `PASS` |
| 热读 messages p50 | ≤1ms | **0.4155ms**（max 0.5894） | `PASS` |
| 回压 append 失败 | ==0 | **0**（27 次并发 append） | `PASS` |
| 回压 append max | ≤500ms | **222.042ms**（p50 1.7ms） | `PASS` |
| router 读路径经 readmodel | 成立 | `available=true`/`catchup_rounds=1`/`applied_total=1`；`messages()` 返 50 条 user（经 rm_*）；**env 关对照 `EUREKA_ROUTER_READMODEL=0` → available=false** | `PASS` |
| 账本只读（只写 rm_*） | 行数不变 | 756 → 756 | `PASS` |

`all_ok=true`。

---

## 四、清场 / 隔离证据

- `live/cleanup.json`：`bridge --stop` rc=0（guardKilled+bridgeKilled，guard 1516/bridge 4608）；kernel `taskkill /PID /T /F 24724`；**23455/8795 FREE**；`avail_after≈12.5GB`。
- 共享 23336/8770/8779/4096 + 人类 Cherry 23333 **未触**；他路 `aep.shard_worker`/`server.py` 进程（父 PID 非本 run，含共享核 25976 子进程）**未按名清场、未触**。
- 产品文件未改：`router.py` mtime `2026-11-26T01:39:11`（本次 run 无写入）。

## 五、独立性 / 待独立复核

- 实现者视角采集，结论 **待独立复核**（面-B leader / GN-004 / 人类）。
- 真实缺陷（A5 自死锁）**停手返回**，未在本叶修复；最小复现与行号随附（`minimal_repro_a5.py` / `minimal_repro_a5.json`）。
- A5 点三值 `未闭合`（live FAIL）；C1/C2 点三值 `未闭合`（live PASS 但待复核；C1 drift 子项 UNDECIDABLE）。
