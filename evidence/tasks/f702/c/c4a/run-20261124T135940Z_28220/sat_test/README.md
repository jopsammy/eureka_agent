# C4a 饱和测试证据索引（桥侧准入，真实生产点）

- 上游判据：`spec.md §十三-10` 四优先级；`checklist.md §二 C4a`
- 执行入口（唯一）：`test_reports/_harness/test_entry_adapter.py`（`--mdlt-gate off` = **通道 A 机械化测试**；本探针未注册 MDLT recipe，**不作 MDLT 正式证据**）
- 探针：`test_reports/f702/c/c4a/_probe/c4a_sat.py`（不写产品文件；只读产品码 + 进程内 loopback）

## 文件

| 路径 | 内容 |
|---|---|
| `baseline/probe_result.json` | **改前（RED）**：wall=8；`P4-NORMAL-16` = 8 admitted / 8 rejected（wall 提前拦截）；`P4-WALL-CLOSE-TO-CAPACITY` false |
| `adapter_baseline/` | 上述 baseline 的 F40 适配器 run（`summary.json` / `case_result.json` / `time_wall.json` / `orphans.json` / `resources.json` / `phases.jsonl` / `stdout.log` / `stderr.log` / `adapter.log`），case 状态 = **FAIL**（红先证的红） |
| `verify/probe_result.json` | **改后（GREEN）**：wall=48；`P4-NORMAL-16` = 16/0；`P4-SATURATION-WALL` = 48/1 + `Retry-After: 1`；四优先级检查全 true |
| `adapter_verify/` | 上述 verify 的 F40 适配器 run，case 状态 = **PASS** |
| `_debug/` | 开发期直接调参跑（**非证据**；正式证据只认 adapter_baseline / adapter_verify） |

## 逐项取证对应（四优先级）

| 优先级 | 判据 | 证据键（probe_result.json） | 改前 | 改后 |
|---|---|---|---|---|
| P1 | 连接复用率 | `P1-KEEPALIVE-REUSE`：6 次 GET 同连接，`accepted_delta=1`、`keepalive_requests_delta=5`、reuse_rate=0.833 | PASS | PASS |
| P1 | 多路/微合流 | `P1-READ-COALESCE`：4 并发 `/api/session/status` → leaders=1, joined=3 | PASS | PASS |
| P1 | 用足容量 / ledger_but_not_live=0 | `P4-NORMAL-16` 的 `sse_client_busy`；`P1-LEDGER-BUT-NOT-LIVE`：`sseClientBusy − 实测活在流 = 0` | PASS(8) | PASS(16) |
| P2 | 无 agent/depth/instance 维度硬上限 | `SP-NO-AGENT-DEPTH-INSTANCE-DIM`（14 参数名单中无该三维） | PASS | PASS |
| P2 | 不限硬件内多实例并行 | `P4-NORMAL-16-PARALLEL`：16 并发 SSE 0 拒（16 ≈ 硬件余量内合法多实例数级） | **FAIL（8/8 拒）** | **PASS（16/0）** |
| P2 | 配置驱动可覆盖 | `P2-ENV-OVERRIDABLE`：env=64 → 解析 64 | PASS | PASS |
| P3 | 空闲 keep-alive 回收 | `P3-KEEPALIVE-IDLE-RECLAIM`：置 0.4s，`keepaliveIdleClosed Δ=1`、`connectionsBusy→0` | PASS | PASS |
| P3 | SSE token 释放 / 无僵尸 | `P3-SSE-RECLAIM`：关闭后 `sseClientBusy→0` | PASS | PASS |
| P3 | 泵缓冲有界 | `P3-BUFFER-BOUNDED`：`SSE_COALESCE_MAX_BUFFER_BYTES` 被 `_CoalescingWriter` 消费 | PASS | PASS |
| P4 | 墙贴近实测容量 | `P4-WALL-CLOSE-TO-CAPACITY`：wall == SSE 上游池 | **FAIL（8 vs 48）** | **PASS（48 vs 48）** |
| P4 | 真饱和才 503+Retry-After | `P4-SATURATION-WALL`：wall+1 并发 → wall admitted / 1 rejected / `retry_after=["1"]` | PASS（8/1） | PASS（48/1） |
| P4 | 测量口径（OS/池容量） | `notes.capacity` + `notes.os_dynamic_port_tcp`（起始端口 1024 / 13977 个）+ `notes.utilization` | 记录 | 记录 |

## 复算

```powershell
# 1) 红先证（改前代码 + 缺失省覆盖）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f702/c/c4a/_probe/c4a_sat.py `
  --script-arg --out --script-arg <run>/sat_test/baseline/probe_result.json `
  --case-id f702_c4a_baseline --evidence-dir <run>/sat_test/adapter_baseline `
  --case-timeout-s 120 --whole-timeout-s 120 --mdlt-gate off
# 2) 绿（改后代码）
python test_reports/_harness/test_entry_adapter.py ... --case-id f702_c4a_verify --evidence-dir <run>/sat_test/adapter_verify
```

> 注意：`--whole-timeout-s 300` 需 `--approved-overrun`（适配器前置门）；本 run 用 120/120（实际 9.9s），无需豁免。
