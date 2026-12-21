# R-4-b 冷首调分解（叶 laneE）

对象：`/api/session/{id}/state` **冷首调 ~1.9s** 残差（laneC R-4 after 实测 `cold_ms=1915.792`，
`test_reports/f702/residual/laneC/run-20261126T090739Z/r4-stop-on-after/summary.json`）。
目标：定位 1.9s 的组成，判定不可压缩占比，给出最小改法建议（**不改产品**）。

## 手法与边界（诚实声明）

- **真实 adapter 冷路径 + 本地隔离 fake kernel**：`r4b_probe.py` 在**独立进程**中 import 真实
  `u0_kernel_adapter`，对本地 `ThreadingHTTPServer` 替身核（`/api/health`、兼容 `/session/{id}/state`、
  SSE `/api/event` 单帧 `session.terminal`）执行**生产同款调用序**（真实 `httpx.AsyncClient` +
  真实 localhost TCP/SSE）。仅替身核、不含真核计算与桥 HTTP 跳。
- **桥全栈 live 腿 = BLOCKED**：BLOCK-1 仍在（`submission_events.jsonl` 重复 `sequence=6`，
  `SubmissionStore` 载入即抛 `事件序列不连续` → 桥/治理消费启动失败，见 `block1_verify.json`）。
  按任务规**不绕改账本**，故未复现端到端 1915.8ms；以其为参考总量，用 adapter 冷路径做结构分解。
- 资源/隔离：fake 核用 **ephemeral 127.0.0.1:0**，**未启** 真核/桥/dev/electron，**未占 offset**、
  未触共享核桥/人类 Cherry/他支线；进程短命自退，无残留。

## 实测数据

| 探针 | 关键结果（本机当前） |
|---|---|
| `modeA.json`（纯构造，独立进程） | `import httpx=135ms`；连续 4 次 `httpx.AsyncClient()` 构造 = **468.9 / 414.1 / 394.7 / 392.2 ms**（中位 ≈ **404ms**，**每次构造都耗时 → 非一次性**） |
| `modeB1.json`（生产同款：先 prewarm） | `prewarm=850.6ms`（health 构造 458.4 + default 构造 383.0）；`state_cold=3.0ms`(client 已预热) ；`replay_cold=400.7ms`（= `TERMINAL_REPLAY_TIMEOUT` 构造 **396.5** + SSE RTT ≈ 4.2）；`state_warm=1.8ms`；`replay_warm=3.1ms`（**stop_on R-4 生效，无 0.5s 空等**） |
| `modeB2.json`（无 prewarm，请求早于预热=竞态） | `replay_cold=843.9ms`（= health 构造 450.3 + replay 构造 380.3 + RTT ≈ 13）；`replay_warm=3.2ms` |
| `block1_verify.json` | `load_ok=false, error_type=SubmissionStoreError, verdict=BLOCKED(shared_ledger_corrupt)`；目标 submission 存在两条 `sequence=6`（line 4123 `recovery_required` / 4125 `execution_succeeded`） |

## 分解表（1.9s 的构成）

| 阶段 | 含义 | 本机实测 | 真实参考（laneC） | 属性 |
|---|---|---|---|---|
| ① TCP/状态读取 | `_tx_http_json GET /session/{id}/state`（默认 profile，生产由 prewarm 预热） | `state_cold≈3.0ms` | ≈ steady 量级，~25–30ms | **不可压缩**（真实核 RTT，占比极小） |
| ② 首次 replay 到 terminal | `_tx_replay_raw_events(stop_on_type=terminal)`（**独立** `_TERMINAL_REPLAY_TIMEOUT` profile） | `replay_cold≈400.7ms` = 客户端构造 **396.5** + RTT ≈ **4.2** | **主导项**（环境相关，构造开销更大） | **可压缩**（客户端构造，应离请求路径） |
| ③ 后续 steady | 同 profile 复用 | `replay_warm≈3.1ms` | p50 29.7 / p95 32.9ms | **不可压缩**（真实核 RTT） |
| prewarm（启动，离路径） | `prewarm()`：health 探测 profile + default profile | `850.6ms`（458.4+383.0） | — | 已离请求路径；**但缺 replay/SSE profile** |

**不可压缩占比判定**：真实网络/kernel RTT 地板 ≈ steady ≈ ~30ms；`30 / 1915.8 ≈ **1.5%–2%**`。
其余 **≈98%** 为 **HTTP 客户端实例构造开销 + 启动预热竞态**（可压缩）。本机 B1 冷分解
（`state_cold 3.0 + replay_cold 400.7 ≈ 403.7ms`）中构造占 **≈98.3%**、RTT 占 ≈1.0%，独立复现该结构。

## 与 1915.8ms 的对账（为何本机单次实测 ~400ms）

`1915.8 ÷ ~404ms/构造 ≈ 4.7 构造当量`。laneC 运行时（同机但负载/时序不同）的合理解释：
① 构造单价随负载上升（本机 Mode A 已见 392–469ms 波动）；② 请求路径可能同时付
**health 探测 + default + replay** 多个 profile 构造（本机 B2 两构造已 ≈844ms）；
③ 启动 `_prewarm_shared_client` 后台线程与请求 **GIL 争用**；④ 真核 `/session/{id}/state`
与 `/api/event` 背压的少量真实延迟。四者叠加达 ~1.9s 与本机 ~400–844ms 区间自洽。
**结论结构不变**：构造主导（可压缩 ≈98%）、真实 RTT 地板 ≈steady ≈1.5–2%（不可压缩）。
（端到端 1915.8ms 的**真核+桥**复现因 BLOCK-1 未执行，此为基于 adapter 冷路径 + 纯构造基准的结构归因。）

## 明显可压缩项（最小改法建议；**未擅自改**）

**根因**（`u0_kernel_adapter.py` / `u0_http_bridge.py` 现状）：
1. `prewarm()`（`:1102-1116`）只 `_get_shared_client()` = 预热 **default** profile（`REQUEST_TIMEOUT`）；
   而 `_tx_replay_raw_events`（`:3686`）用 `_get_shared_client(_TERMINAL_REPLAY_TIMEOUT)` —— **不同 timeout 对象 →
   不同缓存键 → 另一个 `httpx.AsyncClient`**，冷首调在请求路径上现构造（本机 ~400ms，Windows 实为已知
   重开销；`prewarm` docstring 记「构造约 1.85s」为历史机器值）。
2. 桥启动 `_prewarm_shared_client()` 是**后台线程**（`u0_http_bridge.py:9716`），`/healthz` 不等待其完成 →
   请求可能与预热竞态，额外承担 health+replay 构造（本机 B2 ≈844ms）。

**建议（择一/组合，成本低、无契约变更）**：
- **A（首选）**：在 `_prewarm_shared_client()`/`prewarm()` 内，在**同一全局 loop** 上追加预热热路径 profile：
  `_get_shared_client(_TERMINAL_REPLAY_TIMEOUT)`（若 SSE 订阅热路径另有 `SSE_TIMEOUT/KERNEL_SSE_LIMITS`，一并预热）。
- **B**：桥就绪闸门等待预热完成（或预热在 serving 前同步完成），消除启动竞态。
- 预期：冷 `/state` ~1.9s → ≈ steady（~30ms）；把 ~N×~400ms 的构造成本挪到启动（启动本已付 health+default ~850ms），**不消除工作量、只消除用户可见冷启动**。

> 说明：R-4 主窗（`_tx_find_terminal_event` 传 `stop_on_type`）本次实测**仍有效**——warm replay ~3ms，
> 无 0.5s idle 空等；`replay_session_events` 语义不变（未传 stop_on）。R-4-b 残差非 R-4 回归，纯属冷启动客户端构造。

## 证据索引（run-scoped）

`test_reports/f702/residual/laneE/run-20261126T101114Z/`
- `r4b/modeA.json`、`r4b/modeB1.json`、`r4b/modeB2.json`：三模式原始计时
- `r4b/r4b_probe.py`：探针（可复算）
- `r4b/block1_verify.py`、`r4b/block1_verify.json`：BLOCK-1 取证（账本载入即抛）
