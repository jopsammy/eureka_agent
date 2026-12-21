# R17-RERUN-V4 / leaf RUNTIME — V16 结果摘要

> 新 run：`R17_ROOT_N21V16`（不拼旧样本）。**verdict = PASS，valid_n = 21/21 目标。**
> 证据路径见文末。**不宣称产品闭合**（产品闭合归人类 + GN-004，不由本叶宣称）。

## 1. 10048 根因（file:line，已实证）

`test_reports/r17/arms/clean/kernel-data-70/logs/kernel_r155f_70.log`（10048×18 / SHARD_DOWN×6）：

```
socket.py:56 create_connection → sock.connect(sa)
OSError [WinError 10048]（建连时本地临时端口耗尽）
event_port.py:355 _get → urllib.request.urlopen(...)      # 每次调用新建 TCP
event_port.py:360 _get → raise ExecutionError("EUREKA_SHARD_DOWN", ...)
event_port.py:331 fetch_events ← router.py:1115 ← http_api.py:758 _serve_sse
http_api.py:790 _serve_sse while … time.sleep(0.05)       # 每 SSE 连接 50ms 轮询
```
定性：**event_port 读面不复用连接**（专为此写的 `HttpKeepAlivePool` 只接在 `router._http`），
SSE 50ms 轮询把临时端口打满 → 10048 → 归一为 `EUREKA_SHARD_DOWN`。

## 2. 孤儿 shard / TIME_WAIT

- 取证时：`aep.shard_worker` **246 个，父进程全死**（kerneldied 泄漏），RSS≈447MB；TIME_WAIT≈55–78。
- 处置：批量启动/段间/reap 全局 parent-dead 孤儿 → **reap 246，剩 0**（`orphan_reap_manual.json`）。

## 3. 改动清单 + 红先证（离屏）

| 文件 | 改动 | sha256 前→后 |
|---|---|---|
| `modules/模块i_EurekaProkaryon/session/event_port.py` | `_get` 复用 `HttpKeepAlivePool`（+`_get_pool`/`close`/`_map_status`；`import threading`） | `c69d1abf…`→`7cf240e6…` |
| `test_reports/r17_rerun_v4_20261122/_harness/run_r17_root_n21_v4.py` | `R17_TREE_CHILDREN=3` 默认+留档；`plan_orphan_reap`/`reap_orphan_shards`/`assess_shard_ownership`；readiness 增 `kernel_shard_owner`；SUMMARY 增孤儿/kernel掉线计数 | `dde2ac7b…`→`43d1bc3a…` |
| `.trae/documents/20261123_模块0_kernel_10048_稳定化.md` | rules-6 变更档 | — |

红先证 `_runtime/redfirst_runtime_v4.json`（overall=PASS，ast.parse OK）：
- ① 10048 复用：RED raw urlopen ×2 → **2 accepts**（断言=1 必炸）；GREEN pool ×2 → **1 accept**；静态 `_get` 无 urlopen。
- ② 孤儿 reap：RED 空 plan 漏孤儿；GREEN `plan_orphan_reap` 选 101、保活父/带连。
- ③ readiness：RED healthz-only 对孤儿误报 ok；GREEN `assess_shard_ownership` 判 orphaned 为 not-ok。
- ④ valid/completed 不变：natural(completed) 不 valid；real stop valid。

## 4. 冒烟 + n21 V16

**Smoke `R17_RUNTIME_SMOKE8`（max 8/2）：valid 7/8 ≥ 6/8 门 → PASS。**
- 失败类：`invalid(dom_flip_missing)`×1（no_terminal_dom_flip_observed）。
- D_total p50=1068ms；identity=0；max_node=10；tree_short=0；natural=0；kernel_dropout=0。
- 核日志 10048 仍 =18、SHARD_DOWN=6（**smoke 期间 0 新增** → 修复生效）。

**n21 `R17_ROOT_N21V16`（max 60/8，3600s 预算）：`PASS`，valid_n=21（attempts 23，segments 4，wall 1482.9s/3600s）。**
- 失败类：`invalid(dom_flip_missing)`×2（`no_terminal_dom_flip_observed`，S1-06/S3-04；非产品异常）。
- D_total（valid n=21）p50=1179.6 / p95=1357.7 / mean=1175.2 / min 841.6 / max 1358.4。
- identity_ms=0（scope `instrument_consistency(t_ui-t_stop)`）；max_node=10（全部）；
  tree_short=0；natural_completion=0（单列）；kernel_dropout=0；orphan_reaped=0。
- resources：avail_start 11542MB / **avail_min 8131.5MB**（>6144 case 门、>7200 重启门）；rss_peak 55.3MB。
- 段：seg1 5/6、seg2 6/6、seg3 5/6、seg4 5/5（target_met）。
- **10048/SHARD_DOWN 本 run 0 新增**（核日志仍为历史 18/6）→ 修复在真实 21 采样链上成立。
- 注：首跑在外部负载高峰时曾 `BLOCKED(resource_pressure)`（valid 10，已归档
  `runs/_ARCHIVED_N21V16_blocked_resourcepressure_*`）；外部负载回落后（avail 5.5→15GB）以
  **全新干净 run 重跑**（非拼样本、非降门）达成 21。中间段的 `dom_flip_missing` 为既有形态，不计产品异常。

## 5. 清理（E，精确 PID）

`dev-70` 自有栈已停：vite/cdp/api/api+1/kernel 端口空；bridge worker/standalone guard 按精确 PID 清理；
`python -m aep.shard_worker` 实测剩 **0**；清理后 `avail≈11.1GB`。未触共享核 23336/共享桥 8770/Cherry 23333/他支线 8778。
证据：`_runtime/cleanup_runtime_v4.json`。

## 6. 观察（非本任务、非 KPI）

- 内核尾部有 `COLD_TERMINAL_DUPLICATE` 重试循环（cold store 重复终态，5s backoff）——与读面复用无关，
  不影响本 run 的 valid 样本；建议另立支线核查。
- 核日志本 run 新增的 `WinError` 均为连接层 10053/10054（客户端断连）；**10048 计数不变（18）**，修复成立。

## 7. 证据路径

- 诊断：`_runtime/RUNTIME_DIAG.md`、`_runtime/runtime_diag.json`、`_runtime/orphan_reap_manual.json`
- 红先证：`_runtime/redfirst_runtime_v4.json`（脚本 `_harness/redfirst_runtime_v4.py`）
- 变更档：`.trae/documents/20261123_模块0_kernel_10048_稳定化.md`
- smoke：`runs/R17_RUNTIME_SMOKE8/{SUMMARY.json,samples.jsonl,segments.jsonl}`
- n21（PASS）：`runs/R17_ROOT_N21V16/{SUMMARY.json,samples.jsonl,segments.jsonl,REPORT.md,resource-V13.jsonl}`
- 首跑（BLOCKED，归档）：`runs/_ARCHIVED_N21V16_blocked_resourcepressure_20261123T143549/**`
- 清理：`_runtime/cleanup_runtime_v4.json`
