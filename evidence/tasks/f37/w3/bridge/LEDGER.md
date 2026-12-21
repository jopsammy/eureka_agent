# f37 W3B · 桥宿主 / 单写提交器（叶证据台账）

> 性质：W3B 叶执行证据索引；**不宣称 B7 闭合**。
> 写面：`u0_governance_consumer.py` / `u0_http_bridge.py` / `test_b7_bridge_integration.py` / `test_reports/f37/w3/bridge/**`。

## 1. 子项与落点

| 子项 | 实现落点 | 证据 |
|---|---|---|
| W3B-01 `b7_kick`（O(1) 内存 + 200 ms 节流 + 容量 1） | `u0_governance_consumer.py`（`b7_kick` / `_b7_buffer` / flusher / `b7_active_ledger`） | `red_green.jsonl#W3B-T4` |
| W3B-02 worker 宿主（spawn/watchdog/退避/只杀自有 PID/无窗） | `u0_http_bridge.py`（`b7_start_worker_host` / `_b7_host_tick` / `b7_stop_worker_host`） | `red_green.jsonl#W3B-T7/T7b` |
| W3B-03 outbox 轻提交器（唯一 U1 写者） | `u0_http_bridge.py`（`_B7OutboxCommitter`） | `red_green.jsonl#W3B-T1/T2/T3` |
| W3B-04 `/api/governance/reconcile` 快照 + `X-B7-Lag` | `u0_http_bridge.py`（`b7_reconcile_snapshot` / `_handle_reconcile`） | `red_green.jsonl#W3B-T5` |
| W3B-05 healthz `b7` add-only（11 字段 + failed 块） | `u0_http_bridge.py`（`b7_healthz_block` / `normalize_b7_status`） | `red_green.jsonl#W3B-T5` |
| W3B-06 日志轮转接线（writer 线程 + archive 不删） | `u0_http_bridge.py`（`_AsyncLogWriter`） | `red_green.jsonl#W3B-T8` |
| W3B-07 热路径静态断言 | `u0_governance_consumer.py` step.ended 分支 | `red_green.jsonl#W3B-T6` |

## 2. 测试命令与结果

```text
python -m pytest modules/模块0_核适配层/test_b7_bridge_integration.py \
  modules/模块0_核适配层/test_u0_governance_consumer.py \
  modules/模块0_核适配层/test_u0_http_bridge.py -q
→ 111 passed / 36.63s   (pytest_required_regression.log)

python -m pytest modules/模块0_核适配层/test_b7_bridge_integration.py -q --junitxml=.../junit_w3b.xml
→ 12 passed / 4.90s（pytest_w3b.log / junit_w3b.xml）      (pytest_w3b.log / pytest_w3b_junit.log / junit_w3b.xml)

邻域回归：test_u0_bridge_{backlog,slot_decouple,overload,errors,sse_pool}.py → 47 passed / 52.75s
          test_u0_b7_guard_healthz.py + test_u0_log_rotation.py → 18 passed + 10 subtests
```

单文件/单案均远低于 5 min；无 dev、无共享桥/核、无可见窗。

## 3. 红先证 / 器械自检

- `red_green.jsonl`：每案 RED=反事实断言（实测 `AssertionError`）+ GREEN=正向断言；
- `selfcheck.jsonl`：每案观测动作发生性（文件存在/行数/PID/HTTP 200/窗口枚举/测量值）；
- 摘要：

| 案 | 关键实测 |
|---|---|
| T1 outbox→U1 | before=2 → committed=2 → ledger=2 行、outbox=0 |
| T2 幂等 | 账本回读重放 committed=0；崩溃重放 ledger Δ=0 |
| T3 失败重发 | pass1 failed=1 且行保留；pass2 committed=1 |
| T4 kick | 100 kick → 落盘 1 次；ldr reconcile_all 调用 0；legacy submit=1 |
| T5 healthz/reconcile | 11 字段 + pid=4321 透传；缺失/坏 JSON/超限 → 200 + failed；`X-B7-Lag=321` |
| T6 静态 | 桥 `reconcile_anchors`=0；ldr 分支有 `b7_kick`，legacy submit 仅在其 else 分支 |
| T7 宿主 | worker pid 2932 ≠ bridge pid 18944；可见窗 0；stop 后精确死亡 |
| T8 日志轮转 | archive=5，活动文件 495 B（归档不删） |

## 4. 未闭合项（不宣称闭合）

1. `test_u0_blackbox.py::TestN1Healthz::test_healthz_returns_contract_fields` 以**精确键集**断言
   healthz `data`（8 键），新增 add-only `b7` 键后该案红。该文件不在 W3B 写面（未修改）——
   需测试 owner 改为子集断言，或按 add-only 契约登记（W5-01 / CONTRACT §5 已定义 add-only）。
2. worker 求值仍为 W3A 占位、outbox 生产端尚未发射（W3A-03 并行），端到端「worker 生成 outbox →
   桥提交」当前以注入行验证；W7 再跑真实链路。
3. 未启 dev / SI / 共享面验收（W6/W7 职责）。


## 5. 续接：W5 核验差异 D1 / D2（2026-10-29）

- **D1 严格 ISO**：新增 `_normalize_started_at`——`status.startedAt` 必须含 `T`，可解析则输出
  `datetime.isoformat()`（naive 按 UTC 补 `+00:00`，输出恒含时区）；空格分隔/不可解析 → `failed` 块，
  **不再原样透传**。证据 `red_green.jsonl#W3B-T5b`（space→failed、Z→`+00:00`、naive→`+00:00`）。
- **D2 未启用语义**：`b7_healthz_block()` 返回 `Optional`——`legacy` 且无 status → `None`，
  `_handle_healthz` **省略 `b7` 键**（旧 8 键形状，HTTP 恒 200）；`ldr` 且无 status → 仍 `failed`
  （worker 缺失是真实故障）。正常 status 11 字段 + add-only 两项不变。
  证据 `red_green.jsonl#W3B-T5c`、`test_u0_http_bridge.py::TestHealthzB7Contract`。
- 回归：`test_b7_bridge_integration.py + test_u0_http_bridge.py + test_u0_b7_guard_healthz.py`
  → **101 passed / 34 subtests / 37.4s**（`pytest_d1_d2.log`）；
  `+ test_u0_governance_consumer.py` → **111 passed / 36.63s**（`pytest_required_regression.log`）。
- 并发观察：W3A 同期在 `u0_http_bridge.py` 增补 `EUREKA_B7_PARENT_PID`，并在本测试文件追加
  parent-pid / 端到端两案（绿），非本叶 D1/D2 改动。
