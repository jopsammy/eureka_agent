# L-B 共享桥重启归因与观测残差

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
