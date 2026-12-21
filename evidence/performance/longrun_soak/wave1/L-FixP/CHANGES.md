# L-FixP —— 低风险性能缺陷修复（D2 / D3）

> 角色：Eureka soak 战役 Wave 1b 叶 L-FixP ｜ 日期：2026-12-05
> 输入：`wave1/L-P`（RESULT.md / proposed_fixes.patch / RED_GREEN_design.md）
> 性质：**独立复核 + 修复**。D1（projector 全扫/全量物化，设计级）**不做**。
> 判定：`D2 = applied`、`D3 = applied`（各自 RED→GREEN 两跑成立）。**不是全局闭合**。

## 0. 状态总览

| 缺陷 | 结论 | 根因 file:line | RED | GREEN | 回退 |
|---|---|---|---|---|---|
| **D3** | **applied** | `session/router.py:1457` `_readmodel_catch_up` 无账本签名门 | 账本不变 6 次调用 → `catch_up` spy = **6** | 账本不变 → **1**；新增/截断/切库 → +1 | 恢复 `orig/router.py.orig` |
| **D2** | **applied** | `event/gateway.py:287/291` → `event/store.py:858` 每次 healthz 全表 COUNT×2 | 10 次 healthz → `count_events` spy = **20** | **0** 次；缓存==真实 COUNT | 恢复 `orig/{gateway,store}.py.orig` |

> 精确 diff：`applied.diff`（`git diff --no-index orig/当前`）。原文件备份：`orig/*.orig`；修复版快照：`fixed/*.fixed`。

## 1. D3 —— `_readmodel_catch_up` 账本签名门

### 根因

`RouterService._readmodel_catch_up()`（`session/router.py:1457`）仅做 50ms 时间节流，
**无「账本无新增则跳过」门控**；`ReadModelProjector.catch_up()` 对全部历史事件全扫
（`readmodel/projector.py:534/542`，D1 未修）。`/session?limit=1`、`/session/{id}`、
`/session/{id}/message` 全部经它 ⇒ 每次越过节流就全量扫，随事件数线性（L-P：180ms@11k→2.3s@99k）。

### 修复（`session/router.py`）

- `__init__` 新增 `_rm_last_sig` / `_rm_last_sig_db` / `_rm_sig_conn` / `_rm_sig_db`。
- 新增 `_readmodel_ledger_sig()`：独立只读连接读
  `SELECT COALESCE(MAX(rowid),0) FROM event`（O(1) 量级；**不与** `_status_sig_conn` 共用）。
- `_readmodel_catch_up()` 在**节流之前**加门：`sig == last_sig 且 db_path 未变` → 跳过。
- `last_sig` 记录 catch_up **之前**读到的 sig，catch_up 成功后才落账（保守：期间新事件
  下轮 MAX 前进会再 catch_up，最坏多扫一次，**不漏投影**）。
- db 路径变化（轮转/切库）→ `_rm_last_sig_db != db_path` 强制失效。
- 信号读取失败 → None → 退回原正常 catch_up（fail-open）。
- `shutdown()` 关闭 `_rm_sig_conn`（与 `_status_sig_conn` 同法）。

语义正确性依据：H13 已验证生产对 `event` 仅 INSERT（append-only），故 MAX(rowid) 是
「无新行」的可靠充分信号；删除峰值行/路径变化均会使信号不同而触发。

### RED / GREEN（`RED.log` / `GREEN.log`，测试 `readmodel/test_lfixp_d3_sig_gate.py`）

- RED（原代码，最终测试文件）：`assert spy.calls == 1` → 实际 **6**（FAILED）。
- GREEN（修复后）：4 passed（账本不变 1 次；新增行→2；截断峰值→2；切库→2）。

## 2. D2 —— `/healthz` 计数缓存（消除每探针全表 COUNT）

### 根因

`RouterService.healthz()` → `port.counters()` → gateway `counters()`：
`events_appended_total = store.count_events()`（`gateway.py:287`）与
`terminal_total = store.count_events(type=TERMINAL_TYPE)`（`:291`），
两者都是 `SELECT COUNT(*) FROM event ...`（`store.py:858`，且 `event(type)` 无独立索引）。
每次健康探针 **2 次全表扫描**，O(N)。

### 修复（`event/store.py` + `event/gateway.py`）

- `EventStore.__init__`（`_assert_ready` 后）seed 一次：`_event_count`、`_terminal_count`。
- `append()` 在 `commit()` 成功后维护：`_event_count += 1`；type==theme terminal → `_terminal_count += 1`
  （dedupe 早退不增；`terminal()` 经 `append()` 单一落账路径，不双计）。
- 新增 `count_events_cached()` / `count_terminals_cached()`；保留 `count_events()` 作权威兜底。
- `gateway.counters()` 改用两个 cached getter（`gateway.py:287/291`）。

失效条件：外部直写 event 表（正常路径不存在）；冷面只消费 hot（append-only，不删不改），
truth 计数不受冷迁移/轮转影响；进程重启 init 重新 seed。生产单写者 = gateway 唯一写连接。

### RED / GREEN（`RED.log` / `GREEN.log`，测试 `event/test_lfixp_d2_healthz_cached_count.py`）

- RED（原代码）：连调 10 次 `counters()` → `count_events` spy = **20**（FAILED）。
- GREEN（修复后）：spy = **0**；`events_appended_total==6`、`terminal_total==2`；
  append+terminal 后 ==8/==3，且 == 真实 `COUNT(*)`（4 passed）。

## 3. pytest（`pytest.log`，全绿）

| 套件 | 结果 |
|---|---|
| `session/test_session_status_scale.py` | 17 passed |
| `session/test_healthz_counters.py` | 2 passed |
| `session/test_router_lease_healthz.py` | 5 passed |
| `readmodel/test_readmodel.py` + `readmodel/test_lfixp_d3_sig_gate.py` | 25 passed |
| `event/test_gateway.py` + `test_event.py` + `test_outbox.py` + `test_terminal_txn.py` + `test_lfixp_d2...` | 81 passed |
| `cold/test_cold.py` + `cold/test_rotation.py`（排除既有 static-scan 用例） | 21 passed, 1 deselected |
| `session/test_execution.py -k sqlite_write`（执行面写句柄守卫） | 1 passed |

> **说明（非本次回归）**：`cold/test_cold.py::test_cold_static_scan_zero_execution_dependency`
> 在扫描 `session/test_f702_kernel_f2_sse_entry.py` 时因该文件带 UTF-8 BOM 导致 `ast.parse`
> 失败。该文件非本叶改动，属**既有环境/测试问题**，未在本次范围内修改（写面仅限
> gateway/store/router + 新增测试）。

## 4. 隔离核复算（`bench_before_after.json`；端口 26220–26239；EUREKA_COLD_CONSUMER=0）

同装置「原代码（before）→ 修复（after）」两跑，DB = 复用 L-P 的 event-only 副本，
隔离核 `session/server.py` 单 shard。**非正式 MDLT 证据；数字须独立盲复算。**

### `/session?limit=1`（D3 目标；warm = 排除首轮冷启动，第 2 轮起）

| 档 | before warm p50 / p95 | after warm p50 / p95 | 变化 |
|---|---|---|---|
| 11k | 163.2 / 176.6 ms | 3.1 / 13.9 ms | ≈ **−98%** |
| 99k | 2035.9 / 2099.9 ms | 2.5 / 17.4 ms | ≈ **−99%** |

> `list` 的 p95 < 100ms GREEN 目标达成（11k 与 99k 均满足）；首轮仍一次全量 catch_up（暖机）。

### `/healthz`（D2 目标；COUNT 分项）

| 档 | before cold p50/p95 | after cold p50/p95 | before warm p50/p95 | after warm p50/p95 |
|---|---|---|---|---|
| 11k | 25.8 / 27.1 ms | 3.4 / 13.7 ms | 4.2 / 13.7 ms | 21.6 / 27.8 ms（噪声） |
| 99k | 36.6 / 42.9 ms | **2.4 / 2.6 ms** | 27.4 / 40.2 ms | 13.2 / 24.6 ms |

> 99k cold healthz 明显下降（COUNT 分项消除）；warm 波动由 pool/lease 快照等其余开销与
> 本机负载主导（L-P §5 已标「~175ms@1M 可疑未归因」，**不得据此判红**）。D2 的 O(1) 证据
> 以单元 spy（0 次 COUNT）为准。

### `/session/status`（非本叶目标，受 D1 支配）

| 档 | before cold(首轮) | after cold(首轮) | before warm p50/p95 | after warm p50/p95 |
|---|---|---|---|---|
| 11k | 452.7 ms | 467.8 ms | 10.2 / 30.6 ms | 10.2 / 11.9 ms |
| 99k | 4889.5 ms | 4907.1 ms | 19.3 / 32.9 ms | 11.4 / 24.0 ms |

> **首轮冷态仍 ~4.9s@99k = D1（全量 catch_up/物化）未修**，符合预期；本叶不宣称解决 1M/冷态。

- 资源：单进程 RSS 峰值 ≈56MB@11k / 166MB@99k（<1GB 门）；end avail ≈7.4GB（>6144MB）。
- 清理：两次 bench 均 `port_still_listening=false`；26220–26239 全部 free。
- DB 副本已在取证后删除（`bench/` 已清，省 ~161MB）；可由
  `python bench_http.py <scale> <before|after>` 从 `L-P/db` 重新生成；JSON/日志保留。

## 5. 回退开关

1. **精确回退**：`copy L-FixP/orig/{store,gateway,router}.py.orig → 对应模块路径`（完整复原）。
2. **D3 运行期**：`EUREKA_ROUTER_READMODEL=0` 整体关闭读模型（降级内存路径）。
3. **D2 权威值**：`store.count_events()` 保留（运维/测试可按需求真实 COUNT）。

## 6. 器械自检

- **RED 真红**：切换回 `orig/*` 后跑**最终测试文件** → D3 `calls=6`、D2 `COUNT×20` 断言失败
  （`RED.log`）；切回 `fixed/*` → 4 passed（`GREEN.log`）。非恒真（同一断言两态不同）。
- **测试实际执行**：`pytest.log` 含各套件 `N passed` 行；py_compile 五文件 OK。
- **未触碰共享栈**：修复前后 `23336=pid37500 / 8770=pid27576 / 8779=pid39180` owner 不变；
  外部 dev `electron pid23732` / `start_dev pid3004` 始终 alive；26220–26239 无残留监听。
- **未触碰**：`public/**`、`readmodel/projector.py`（D1）、共享核/桥/HSG/Cherry、外部 dev 栈。

## 7. 未闭合 / 残差（不越级宣称闭合）

- **D1 未修**（设计级，归架构支线）：99k 冷态 status 首轮仍 ≈4.9s；1M 冷态 readmodel 仍不可用。
- healthz warm 残余（pool/lease 快照等）未归因（L-P 已标可疑，非 D2 COUNT 分项）。
- D3 首次调用仍全量 catch_up（暖机丢弃）；`list` 首轮 p95 含一次冷扫。
- 冷套件 static-scan 用例因**既有** `test_f702_kernel_f2_sse_entry.py` BOM 失败（非本叶引入）。
- 本报告数字为叶自算，**须中层 / 独立 verifier 盲复算**后方可作验收输入；本叶不宣称全局闭合。
