# 面-E · F5 桥内排队 — VERDICT（additive queueProfile 后重跑）

> run-scoped: `test_reports/f702/f/run-20261127T054145Z_faceE-instr/f5/`
> 实例：dev-25 bridge **8795**（own，EUREKA_ISOLATION=full）。
> 闸门：loopLagP95≤50 / executorWaitP95≤50 / admissionWaitP95≤100 / dropped=0。
> 通道：§4.13 唯一入口 `test_entry_adapter.py`（`--mdlt-gate hard --manifest f702_f5.md`）。

## 一、四值：`PASS`

| 指标 | 阈值 | 实测 |
|---|---|---|
| loopLagP95Ms | ≤50 | **14.974** |
| executorWaitP95Ms | ≤50 | **0.007** |
| admissionWaitP95Ms | ≤100 | **0.018** |
| dropped | ==0 | **0** |

- 先验：先前 F5 为 `UNDECIDABLE(no_profile)`（bridge 无 loop-lag/executor/admission 分位）。本次经 additive 插桩后 `/healthz.bridgeCounters.queueProfile` **可读**，四闸门实测全过 → `PASS`。
- 探针：bounded 并发 load（48 并发 × ~280 请求：`GET /healthz` + `GET /api/session/<x>/state`），READ-ONLY，无写产品。
- 证据：`adapter_run/f5_bridge_queue_v2/`（`case_result.json` case_verdict=PASS；`manifest_validation.json` ok=true gate=hard recipe=f702_f5 v1.0.0）；`f5_probe_v2.py`；`result.json` queueProfile。

## 二、additive 插桩（`modules/模块0_核适配层/u0_http_bridge.py`；不改准入/调度语义）

- `_BridgeServerMetrics`：增 `loop_lag/executor_wait/admission_wait` 有界 deque(1024) + `dropped` + `record_*` + `mark_dropped`；`snapshot()` 增 `queueProfile{...P50/P95Ms, *Count, dropped}`；模块级 `_pctl` 最近秩分位。
- 计时挂点：`_acquire_worker_slot`/`_acquire_conn_slot`（executor 取槽等待）、`process_request` enter_queue→leave_queue（admission 等待）、全局 loop-lag 采样器（`_register_loop_lag_sink` / `_loop_lag_tick`，env `EUREKA_BRIDGE_LOOP_LAG_PROFILE=0` 可关）。
- `mark_rejected`/`mark_sse_rejected` 并入 `dropped`（add-only 计数语义）。

## 三、红先证（两跑制）

- 逻辑级：`f5_profile_redfirst.py` — RED 2 条（反事实断言期望 AssertionError）全 pass；GREEN 6 条（executor p95=10 / admission p95=50 / loop p95=4 / dropped=4 / counts / 空样本=0）全 pass。
- live 级：`f5_probe_v2.py` `red_first.json` — RED（`executorWaitP95Ms==999` 反事实→AssertionError）+ GREEN（queueProfile present）both_ok。

## 四、三段交接
- **(1) 过程**：bridge additive queueProfile → 逻辑红先证 → boot dev-25 → live 采样 + 判四闸门 → adapter hard 正式复跑 PASS。
- **(2) 交接状态**：F5 = **PASS**（真实数值，非 UNDECIDABLE）。
- **(3) 结果**：见上表；证据 `adapter_run/f5_bridge_queue_v2/`。
