# R-4-b 冷首调修复 · laneF 叶 RETURN

> run: `test_reports/f702/residual/laneF/run-20261126T102430Z/` · 2026-11-26
> 对象：**R-4-b（`/api/session/{id}/state` 冷首调 ~1.9s）**；持 `T-adapter`（`u0_kernel_adapter.py`
> 预热/共享客户端区段）唯一写权。
> 召回块：已加载 `G0-zero-mask-meta-discipline-ritual`（别名 Zero/lelouch），每个节点显式召回；
> 本叶未再向下委派（单文件闭合，无独立子闭合）。

## 0) 改动范围（adapter-only）
- **仅改** `modules/模块0_核适配层/u0_kernel_adapter.py` 预热/共享客户端区段
  （`u0_kernel_adapter.py:1102-1312` 区段，旧 `prewarm()` 函数 → 多 profile 预热 + 就绪闸门助手）。
- **未改**（按任务禁令）：`u0_http_bridge.py`（bridge）、`stop_on_type`（R-4）、
  `replay_session_events`（R15）、A1、EAS、`public/**`。
- 证据：`meta/adapter_change.diff`（旧→新 unified diff）、
  `meta/sha256_before.txt`（adapter `C3792030…C7B6`）→ `meta/sha256_after.txt`（adapter `0A8B6BB5…DD3`）；
  `meta/untouched_sha256.txt`（bridge / __init__ / execution / router / http_api / public schema 未变，mtime 均早于 run 起点）。

## 1) 改动 diff + 回退开关
- **prewarm 多 profile**：`prewarm()` 现同 loop 预热
  `default(REQUEST_TIMEOUT)` + `terminal_replay(_TERMINAL_REPLAY_TIMEOUT)`（必需，`/state` 冷路径）；
  `sse(SSE_TIMEOUT+KERNEL_SSE_LIMITS)` **可选**（`EUREKA_PREWARM_SSE=1`，默认关，避免把预热推近等待上限）。
  strict backend 仍先 `_ensure_strict_ready()`（fail-closed 不绕健康门），失败置 `incomplete` 而非静默。
  幂等：warming/complete 时直接返回。
- **有界就绪闸门**：新增 `wait_prewarm_ready(timeout_ms=None)`（sync，供 sync healthz handler）与
  `await_prewarm_ready()`（async）；`ready` 恒 True（超时不阻塞启动），`prewarm_incomplete` 可观测。
  观测面：`prewarm_state()` / `prewarm_healthz_block()`（add-only 块）。
- **回退开关**：
  - `EUREKA_PREWARM_WAIT_MS=0` → 闸门不等待（立即返回，未完成则 `prewarm_incomplete=true`）。
  - `EUREKA_PREWARM_DISABLE=1` → `prewarm()` 立即 no-op，状态 `disabled`（退回多 profile 预热前语义）。
  - 默认 `EUREKA_PREWARM_WAIT_MS=1800`（≤2000 上限，留 HTTP/调度余量，保证 ready 增量 ≤2s）。
- 回退验证：`rollback_disable.json` **PASS**（status=disabled，prewarm 1.5ms）；
  `rollback_wait0.json` **PASS**（预热在途时闸门 0.022ms 立即返回 `prewarm_incomplete=true`，之后 `complete`）。

## 2) 冷首调前后对比（目标 ≤150ms）
| 读数 | before（旧 prewarm 语义复刻） | after（新多 profile prewarm） |
|---|---|---|
| `_tx_find_terminal_event` **冷首调** | **427.862 ms**（= `TERMINAL_REPLAY_TIMEOUT` 构造 423.9ms + RTT） | **4.725 ms**（profile 已预热，仅真实 RTT） |
| 冷 `GET /state` | —（default 已由旧 prewarm 预热） | 3.392 ms |
| 构造落点 | 请求路径 | 启动（离路径） |
- **降幅 98.9%**，`cold_find_terminal_le_150=true`。与 laneE 分解一致：旧冷首调≈单次构造成本（本机 392–469ms/构造；laneC 负载下 composite ≈1.9s）。真核端到端 1915.8ms 未复现（BLOCK-1，见 §7），以 adapter 冷路径结构归因。
- 证据：`p0_before/before.json`、`p1_after/after.json`、`p1_after/summary.json`。

## 3) steady 不回归
- fake 核 warm（纯 RTT 地板）：`warm_replay` p50 **3.31 / p95 3.99 ms**；`warm_find_terminal` p50 **3.40 / p95 4.11 ms**。
- 与 before 侧暖态（`before.json:cold_replay_ms=3.617`，即 replay profile 预热后）同量级 ⇒ **无新增开销**（warm 路径本就复用已缓存 client，改动不触碰）。
- 真核 steady 基线（laneC R-4 after）**p50 29.7 / p95 32.9 ms 不回归**：本改动只把构造成本前移，warm 路径 append 为零。
- R-4 `stop_on_type` 语义未改：`test_r4_replay_early_stop.py` **5 passed**。

## 4) healthz 增量 + `prewarm_incomplete` 可观测
- `gate_timeout0`（回退/不等待，预热在途）：**0.021 ms** 返回，`prewarm_incomplete=true`（**可观测**）。
- 有界等待（默认上限）：`gate_wait` **1216.326 ms** → `complete=true`，`gate_wait_le_2000=true`。
- 真实 HTTP `/healthz` 形态（fake gate server 读 adapter 块）：**1223.369 ms** 200，body `complete=true`，`healthz_http_le_2000=true`。
- 观测面字段：`prewarm_healthz_block()` → `{status, complete, incomplete, prewarm_incomplete, elapsed_ms, profiles, errors}`。
- **边界诚实声明**：`/healthz` 属 `u0_http_bridge.py`（本任务禁改）。本叶交付 **adapter 侧就绪契约**
  （`wait_prewarm_ready()` 有界等待 + `prewarm_healthz_block()` add-only 块），由桥 owner 在 healthz handler
  一行接入即可；本叶用 fake gate server（同形状）验证了契约行为与 ≤2s 界。
- 证据：`p1_after/healthz.json`。

## 5) 回归
| 套件 | 结果 |
|---|---|
| adapter 核心（test_u0 / r4 early-stop / connection_pool / terminal_consumer / timing） | **108 passed + 14 subtests, 1 failed**（见下，pre-existing 非本改动） |
| `test_u0_kernel_backend_r13_5.py`（backend/healthz） | **22 passed** |
| `test_a1_model.py`（A1 机制） | **41 passed** |
| `test_r4_replay_early_stop.py`（稳态语义） | **5 passed** |
| C1 busy probe（laneD `r12fix_probe.py`） | **PASS**（drift fail-closed 6/6、benign 6/6、canonical 6/6、fallback ok） |
- 记录：`regression/` 下各 `pytest_*.txt`、`c1_busy_probe.json`、`regression/SUMMARY.txt`。
- **1 个失败 = pre-existing（非本改动）**：`test_u0_terminal_consumer_contract.py::test_tx7_consumer_contract`
  的 `schema_projection_consistent` 断言 `_TERMINAL_VIEW_KEYS == terminal_view.schema.json properties`；
  实测 `schema_only=['run_start_seq']`（schema 23 props vs adapter 22 必需键，`run_start_seq` 在
  `_TERMINAL_VIEW_OPTIONAL_KEYS`）。此为 public schema 与 adapter 视图键的既有漂移（C3-FIX 2026-11-26 遗留），
  与 prewarm 区段无交集、本叶未触碰。证据：`regression/tx7_schema_diff.txt`、`regression/tx7_green_isolate.txt`。

## 6) 未触碰证据
- `meta/untouched_sha256.txt`：`u0_http_bridge.py` sha=`A42C0A89…E54FC`（= before）、mtime `04:33:35Z`（早于 run）；
  `execution.py` / `router.py` / `http_api.py` / `__init__.py` / `public/.../terminal_view.schema.json` mtime 均早于 run 起点。
- 未写 `public/**`、未触 EAS / A1 / R15 / bridge；未占 offset、未启真核/桥/dev/electron；未触共享核桥/人类 Cherry/他支线；探针进程短命自退，fake 核 ephemeral `127.0.0.1:0`。

## 7) BLOCK-1
- **未启 bridge**（任务要求）。本叶全腿（before/after/healthz/rollback/回归/C1）均真 adapter + fake 核，
  **不加载治理账本** ⇒ 未受 BLOCK-1 影响，**未绕改账本**。
- 未复现端到端 1915.8ms（其桥全栈 live 腿仍 `BLOCKED(shared_ledger_corrupt)`，`submission_events.jsonl` 重复 seq 属他域，非本叶范围）。

## 资源门（诚实标注）
- 运行期系统 `avail` 在 3964–5790MB（并行多支线 9×opencode 在场），**低于 §4.16 硬门 6144MB**。
- 本装置为**单进程轻量探针**（真 adapter + fake 核，RSS<1GB，无 dev/electron/浏览器，无重型 spawn），
  按「轻量装置」档处置：仅 `avail≤1024MB` 才 BLOCKED。各 JSON 内 `resource_gate` 已记录 `avail_mb` 与
  `decision=proceed_documented_deviation`。此为对 §4.16「硬门面向重型实例 spawn」的口径判断，显式留痕待复核。

## 点级三值（不越级宣称闭合）
- **R-4-b = 已交付（adapter 侧）**：冷首调 427.9ms→4.7ms（≤150 ✓）、steady 不回归、回退开关就绪；待独立复核。
- **healthz 就绪闸门 = adapter 契约已交付；桥侧 `/healthz` 接线 = 未做（bridge 禁改，归桥 owner）**。
- **TX-7 schema 漂移 = pre-existing 未闭合（非本叶，归 C3-FIX/public schema owner）**。
