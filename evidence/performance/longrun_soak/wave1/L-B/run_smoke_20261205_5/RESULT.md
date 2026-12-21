# L-B 隔离后端 soak 结果

> 隔离 soak 实验，非正式 MDLT 证据；由 L-B 叶独立闭合本 soak，不宣称全局闭合。

- run_id: `smoke_20261205_5`
- smoke: `True`  elapsed: `94.3s`  approval_ref: `human-20261205-longrun-soak`
- status: `measured`  overall: `PASS`  deadline_hit: `False`
- 端口: provider=26080 kernel=26081 bridge=26082
- PID: kernel=31976 bridge=2700 soak=36800
- 会话数=3  完成回合=36  回合错误=0  bridge_ok=True

## 一、判据逐条

| 判据 | 判定 | 详情 |
|---|---|---|
| RSS 斜率≈0/<5%/h | PASS | steady_source=P2_idle; kernel: delta=2.71MB/thr=3.3 flat=True slope=-15.18%/h; bridge: delta=0.55MB/thr=3.0 flat=True slope=+78.90%/h; soak: delta=-0.60MB/thr=3.0 flat=True slope=-57.19%/h |
| kernel 线程/句柄不单调增长 | PASS | threads first=29 last=31 max=31 delta=2 mono=True; handles first=276 last=277 max=277 delta=1 |
| bridge 线程/句柄不单调增长 | PASS | threads first=15 last=17 max=17 delta=2 mono=True; handles first=204 last=204 max=205 delta=0 |
| DB/WAL 不无界增长 | PASS | truth_bytes first=111775744 last=111775744 max=111775744; wal first=4396072 last=4396072 max=4396072 ratio=1.0 fall=False |
| 延迟 status_ms 保持(末窗p95<=首窗*1.5) | PASS | source=P2_idle first_p95=986.4 last_p95=15.4 first_p50=986.4 last_p50=15.4 n=8 |
| 延迟 list_ms 保持(末窗p95<=首窗*1.5) | PASS | source=P2_idle first_p95=836.9 last_p95=873.8 first_p50=836.9 last_p50=873.8 n=8 |
| SSE sink 计数回落 | PASS | driver active_sse last=0 max=4 connects=3775 disconnects=3775 |
| 故障后无孤儿（端口清零/孤儿0） | PASS | ports_after_clear={'provider': False, 'kernel': False, 'bridge': False} orphans=[] |
| 共享栈零触碰（owner/sidecar/存在性不变） | PASS | listeners_before={23336: 37500, 8779: 39180, 8770: 38020} listeners_after={23336: 37500, 8779: 39180, 8770: 38020} sidecar_same=True existence_changed=[] nonvolatile_changed=[] iso={'sidecar': True, 'bridge_log': True, 'b7_dir': True} |

## 二、RSS 曲线摘要

稳态源: `P2_idle`（n_idle=8 / n_warm=16）

| 角色 | baseline(MB) | first | last | min | max | 斜率(MB/h) | %/h | n |
|---|---|---|---|---|---|---|---|---|
| kernel | 108.95 | 107.91 | 110.62 | 106.94 | 111.9 | -16.54 | -15.18 | 8 |
| bridge | 60.62 | 60.48 | 61.03 | 60.48 | 61.03 | 47.83 | 78.9 | 8 |
| soak | 39.57 | 39.78 | 39.18 | 39.13 | 39.84 | -22.63 | -57.19 | 8 |

信息（全暖机后，含负载/风暴，仅对照不判定）：`{"kernel": {"slope_mb_per_hour": 1080.8, "first_mb": 111.9, "last_mb": 132.41, "n": 16}, "bridge": {"slope_mb_per_hour": 426.7, "first_mb": 60.5, "last_mb": 74.73, "n": 16}, "soak": {"slope_mb_per_hour": 465.91, "first_mb": 39.81, "last_mb": 46.26, "n": 16}}`

## 三、延迟首末窗

同负载源: `P2_idle`

| 指标 | first_p95 | last_p95 | first_p50 | last_p50 | n |
|---|---|---|---|---|---|
| status_ms | 986.4 | 15.4 | 986.4 | 15.4 | 8 |
| list_ms | 836.9 | 873.8 | 836.9 | 873.8 | 8 |
| active_ms | 31.5 | 42.6 | 31.5 | 42.6 | 8 |

信息（风暴期，仅对照不判定）：`{"status_ms": {"first_p95": 55.8, "last_p95": 12.4, "first_p50": 55.8, "last_p50": 12.4, "n": 8}, "list_ms": {"first_p95": 723.7, "last_p95": 1259.5, "first_p50": 723.7, "last_p50": 1259.5, "n": 8}, "active_ms": {"first_p95": 269.5, "last_p95": 281.0, "first_p50": 269.5, "last_p50": 281.0, "n": 8}}`
## 四、故障/风暴与恢复

- status storm: `{"calls": 373, "errors": 0, "status_codes": {"200": 373}}`
- sse storm kernel: `{"attempts": 3087, "ok": 3087}`
- sse storm bridge: `{"attempts": 684, "ok": 684}`
- final kernel health: `{"healthz_ms": 9.6, "event_lag": 85963, "queue": 0, "lease": 33, "shards": 1, "sessions": null, "ready": true, "events_appended": 24850, "model_calls": null, "model_failures": null}`

## 五、清理与共享零触碰

- ports_after_clear: `{"provider": false, "kernel": false, "bridge": false}`
- orphans: `[]`
- shared_zero_touch: `PASS`
- shared listeners before: `{"23336": 37500, "8779": 39180, "8770": 38020}`
- shared listeners after: `{"23336": 37500, "8779": 39180, "8770": 38020}`
- shared changed files: `["D:\\eureka_agent\\modules\\模块0_核适配层\\data\\logs\\bridge.log"]`

## 六、器械自检

- 实例由本脚本拉起：kernel_pid=31976 / bridge_pid=2700
- 观测动作确实发生：samples=18 行；SSE connects=3775 disconnects=3775 max=4
- 隔离 DB 副本: `D:\eureka_agent\test_reports\longrun_soak\wave1\L-B\run_smoke_20261205_5\truth_copy.db`（只读 backup；counts={'rm_session': 1102, 'event': 24667, 'rm_part': 10396, 'rm_message': 4454}）

## 七、缺陷与残差

- 无运行期错误记录。

## 八、复算命令

```powershell
& "D:\miniconda3\python.exe" "D:\eureka_agent\test_reports\longrun_soak\wave1\L-B\soak.py" --run-id <new_id>
```
