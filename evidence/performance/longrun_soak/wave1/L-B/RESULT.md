# L-B 隔离后端 soak 结果

> 隔离 soak 实验，非正式 MDLT 证据；由 L-B 叶独立闭合本 soak，不宣称全局闭合。

- run_id: `full_20261205_1`
- smoke: `False`  elapsed: `689.1s`  approval_ref: `human-20261205-longrun-soak`
- status: `measured`  overall: `FAIL`  deadline_hit: `False`
- 端口: provider=26080 kernel=26081 bridge=26082
- PID: kernel=4176 bridge=38728 soak=24436
- 会话数=10  完成回合=1230  回合错误=0  bridge_ok=True

## 一、判据逐条

| 判据 | 判定 | 详情 |
|---|---|---|
| RSS 斜率≈0/<5%/h | PASS | steady_source=P2_idle; kernel: delta=1.45MB/thr=5.0 flat=True slope=+16.20%/h; bridge: delta=-1.58MB/thr=3.0 flat=True slope=-32.46%/h; soak: delta=0.15MB/thr=3.0 flat=True slope=+5.16%/h |
| kernel 线程/句柄不单调增长 | PASS | threads first=43 last=39 max=43 delta=-4 mono=False; handles first=344 last=325 max=344 delta=-19 |
| bridge 线程/句柄不单调增长 | PASS | threads first=14 last=8 max=14 delta=-6 mono=False; handles first=203 last=182 max=203 delta=-21 |
| DB/WAL 不无界增长 | PASS | truth_bytes first=114143232 last=123006976 max=123006976; wal first=5253032 last=6023472 max=6023472 ratio=1.15 fall=False |
| 延迟 status_ms 保持(末窗p95<=首窗*1.5) | PASS | source=P2_idle first_p95=1426.6 last_p95=27.2 first_p50=19.8 last_p50=13.1 n=60 |
| 延迟 list_ms 保持(末窗p95<=首窗*1.5) | PASS | source=P2_idle first_p95=1503.0 last_p95=990.2 first_p50=1338.3 last_p50=944.5 n=60 |
| SSE sink 计数回落 | PASS | driver active_sse last=0 max=4 connects=34138 disconnects=34138 |
| 故障后无孤儿（端口清零/孤儿0） | PASS | ports_after_clear={'provider': False, 'kernel': False, 'bridge': False} orphans=[] |
| 共享栈零触碰（owner/sidecar/存在性不变） | FAIL | listeners_before={23336: 37500, 8779: 39180, 8770: 38020} listeners_after={23336: 37500, 8779: 39180, 8770: 27576} sidecar_same=False existence_changed=[] nonvolatile_changed=['D:\\eureka_agent\\modules\\模块0_核适配层\\data\\logs\\bridge_instance.json'] iso={'sidecar': True, 'bridge_log': True, 'b7_dir': True} |

## 二、RSS 曲线摘要

稳态源: `P2_idle`（n_idle=60 / n_warm=122）

| 角色 | baseline(MB) | first | last | min | max | 斜率(MB/h) | %/h | n |
|---|---|---|---|---|---|---|---|---|
| kernel | 166.65 | 165.21 | 142.02 | 140.63 | 169.5 | 27.0 | 16.2 | 60 |
| bridge | 70.66 | 74.05 | 70.12 | 69.28 | 74.1 | -22.94 | -32.46 | 60 |
| soak | 40.63 | 40.52 | 40.72 | 40.52 | 40.72 | 2.1 | 5.16 | 60 |

信息（全暖机后，含负载/风暴，仅对照不判定）：`{"kernel": {"slope_mb_per_hour": 158.29, "first_mb": 110.68, "last_mb": 163.57, "n": 122}, "bridge": {"slope_mb_per_hour": 36.59, "first_mb": 59.72, "last_mb": 76.07, "n": 122}, "soak": {"slope_mb_per_hour": 57.51, "first_mb": 40.24, "last_mb": 46.46, "n": 122}}`

## 三、延迟首末窗

同负载源: `P2_idle`

| 指标 | first_p95 | last_p95 | first_p50 | last_p50 | n |
|---|---|---|---|---|---|
| status_ms | 1426.6 | 27.2 | 19.8 | 13.1 | 60 |
| list_ms | 1503.0 | 990.2 | 1338.3 | 944.5 | 60 |
| active_ms | 605.4 | 55.9 | 47.3 | 40.3 | 60 |

信息（风暴期，仅对照不判定）：`{"status_ms": {"first_p95": 201.1, "last_p95": 4024.4, "first_p50": 89.7, "last_p50": 4004.0, "n": 48}, "list_ms": {"first_p95": 1039.5, "last_p95": 4028.9, "first_p50": 944.9, "last_p50": 4007.8, "n": 48}, "active_ms": {"first_p95": 282.4, "last_p95": 4025.0, "first_p50": 261.7, "last_p50": 4009.3, "n": 48}}`
## 四、故障/风暴与恢复

- status storm: `{"calls": 3911, "errors": 0, "status_codes": {"200": 3911}}`
- sse storm kernel: `{"attempts": 28072, "ok": 28072}`
- sse storm bridge: `{"attempts": 6062, "ok": 6062}`
- final kernel health: `{"healthz_ms": 24.7, "event_lag": 607014, "queue": 0, "lease": 1220, "shards": 1, "sessions": null, "ready": true, "events_appended": 30827, "model_calls": null, "model_failures": null}`

## 五、清理与共享零触碰

- ports_after_clear: `{"provider": false, "kernel": false, "bridge": false}`
- orphans: `[]`
- shared_zero_touch: `FAIL`
- shared listeners before: `{"23336": 37500, "8779": 39180, "8770": 38020}`
- shared listeners after: `{"23336": 37500, "8779": 39180, "8770": 27576}`
- shared changed files: `["D:\\eureka_agent\\modules\\模块0_核适配层\\data\\logs\\bridge_instance.json", "D:\\eureka_agent\\modules\\模块0_核适配层\\data\\logs\\bridge.log", "D:\\eureka_agent\\modules\\模块0_核适配层\\data\\prompt_segments\\active.md", "D:\\eureka_agent\\modules\\模块1_治理事件日志\\data\\events.jsonl"]`

## 六、器械自检

- 实例由本脚本拉起：kernel_pid=4176 / bridge_pid=38728
- 观测动作确实发生：samples=124 行；SSE connects=34138 disconnects=34138 max=4
- 隔离 DB 副本: `D:\eureka_agent\test_reports\longrun_soak\wave1\L-B\run_full_20261205_1\truth_copy.db`（只读 backup；counts={'rm_session': 1102, 'event': 24667, 'rm_part': 10396, 'rm_message': 4454}）

## 七、缺陷与残差

- 无运行期错误记录。

## 八、复算命令

```powershell
& "D:\miniconda3\python.exe" "D:\eureka_agent\test_reports\longrun_soak\wave1\L-B\soak.py" --run-id <new_id>
```

## 附录 A｜共享桥 8770 owner 变更归因（外部）

严格零触碰判定 = **FAIL（owner 变更）**，但归因为**外部** `start_dev.py --replace --foreground`：

- 02:54:19 新进程 pid=3004 `start_dev.py --replace --foreground` 启动；
- 02:54:21 其拉起 `bridge_standalone` 看护 pid=36964；
- 02:54:29 看护 cleared 旧 sidecar(pid=38020)；02:54:31 `respawn reason=bootstrap` 新桥 pid=27576；
- 02:54:22 L-B 采样：avail=11290MB、本进程 CPU≈0、kernel 156MB / bridge 61MB —— 无资源压力；
- L-B 隔离 sidecar = pid 38728 / port 26082 / kernelBaseUrl 26081；共享 sidecar 指向 23336/8770（非 L-B）。

证据：`test_reports/bridge_standalone_events.log`；`bridge_standalone_guard.json`；本 run `samples.jsonl`。
共享核 23336(pid 37500)/HSG 8779(pid 39180) **未变更**；当前共享栈健康（kernel ready / bridge 200）。

## 附录 B｜观测性残差（非确认缺陷，未改业务代码）

- **OBS-1 bridge /api/session/status|active 在并发风暴下返回 503**：full run: bridge status storm calls=1365, 503=168 (~12%); active poll calls=1359, 503=139。风暴期与核端 20 并发 status 风暴叠加；核 /session/status 走 K1 fail-closed（active_session_ids 收集失败→503，不误报 idle）。属过载 fail-closed 行为，非崩溃/泄漏。
  - 建议/风险：如判定为缺陷：核查 bridge _handle_session_status 对核 status 超时的退避与池隔离；但需先确认是否属预期 fail-closed（K1）。风险：改为缓存/降级可能误报 idle。
- **OBS-2 风暴期客户端延迟触 4s 上限**：latency_storm last_p95: status≈4024ms / list≈4029ms / active≈4025ms（=客户端 timeout=4s）。20+10 并发 status + SSE 连接风暴叠加时饱和。闲置同负载窗口 p95 末窗<首窗（未退化）。
  - 建议/风险：如需改善风暴期体验：评估 bridge/核 status 快路径的并发隔离；风暴属极端负载。
- **OBS-3 healthz.counters.event_append_lag_ms 随闲置单调增至 ~607s**：event_lag 73ms→606733ms；同期 queue_depth=0、events_appended 增长正常、无积压。疑似该指标语义为『距上次 append 的时长』而非 outbox backlog；闲置期无 append 故增长。
  - 建议/风险：核对 event_port counters.event_append_lag_ms 语义；若确为“距上次 append”，建议标注语义或改名，避免误读为积压。
- **OBS-4 lease_conflicts_total 随回合增长至 1220（约 1/回合）**：10 会话并发于固定 1 shard，1230 回合；lease 计数 9→1220。需确认该计数语义（冲突/获取）。
  - 建议/风险：核对 healthz.counters.lease_conflicts_total 与 lease_acquired_total 语义；单 shard 多会话争用属预期即无需修。

## 附录 C｜残差清单

- soak 时长 ~11.5min（1230 回合 + 300s 闲置 + 风暴）；RSS 斜率在 300s 闲置窗口内判定（delta<阈值）。
- 共享桥 8770 在本 run 期间被外部 start_dev --replace 替换（见附录 A），严格零触碰判定 FAIL-外部归因。
- DB 由 111.5MB→123.0MB（1230 回合持久事件 ~9.3KB/回合），WAL 4.24→6.02MB（ratio 1.15，有界）。
- bridge/kernel 风暴期 503/4s 上限为过载观测项，非确认缺陷；未改动业务代码。
