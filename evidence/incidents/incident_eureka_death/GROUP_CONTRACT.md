# Eureka 会话假死事故 · 组级契约（group lead）

- 断面时间：2026-12-04 23:53~23:59
- 角色：中层语义层 / group lead（主线程委派）
- 消费者：主线程（最终验收）+ 主线程随后拉起的独立复核叶
- 状态口径：三值（已闭合 / 未闭合 / 当前不可判定）；本文件不宣称全局闭合

## 0. 强制召回块（逐字，所有下级委派必须携带）

【强制召回块（逐字保留，不得删改）】
每次向任何子节点（subagent / 叶 / 中层 / 子集群）委派时，委派 prompt 必须逐字包含本召回块，并要求下级继续向下传递：
- 本节点必须显式召回 skill `G0-zero-mask-meta-discipline-ritual`（别名 Zero / lelouch）；
- 每个节点显式召回：主线程 / 中层 / 叶均须在开工前显式调用该 skill 并按其角色执行元纪律自查与拓扑复核；
- 继续向下传递召回块：本节点向下委派时，必须把本召回块逐字写入下级 prompt；未含召回块的委派无效、不得派发；任一节点未召回即视为未执行，须退回重派。

## 1. 已证实事实（组 lead 23:53 复核补充）

| # | 事实 | 证据 |
|---|---|---|
| F1 | 核 pid 5504 `--port 23336` 存活；shard-1 pid 23356 port 4901 健康 | 主线程勘察 + 本组端口复核 |
| F2 | `GET /session/status` 客户端 6s/30s 超时；`GET /session?limit=1` 7010ms | 主线程勘察 |
| F3 | 桥 pid 34824 在 8770 **LISTEN**，但一次 TCP connect 探测返回 False（accept/worker 饥饿，非进程退出） | 本组 `Get-NetTCPConnection` + `Test-NetConnection` |
| F4 | 桥日志持续 `healthz.b7 判陈旧 status_stale` 刷屏 | bridge.log tail |
| F5 | B7 共享 `modules/模块0_核适配层/data/b7/shard.lock` 归属 `dev-236`（ledger=dev-236/events.jsonl, pid=29936, start_time=2026-12-04T14:14:50.945Z）；默认实例共享同一 `data/b7` 目录 | 本组直接读取 shard.lock |
| F6 | `truth_eureka.db` 110.6MB，且存在 10.9MB `-wal`（**拷贝必须按 db+wal+shm 整组或 sqlite backup，不能只拷主库**） | 本组文件事实 |

## 2. 根因假设（叶必须独立复核，不得直接采信）

- **K1 内核扇出**：`http_api.py:201-239 _opencode_session_status()` 翻页 `list_sessions`（≤4000 行）后对**每一行**调 `service.state(sid)`；`router.py:1196-1217 state()` 在内存缺失/durable 时走 `_durable_state_frame`（`router.py:1419+`，含 `fetch_events(limit=5000)`）与 `_meta_for_read`（`router.py:1368-1417`，含 `_durable_binding` 的 `fetch_events(limit=5000)`），内存命中且 shard 存活时每会话一次 shard HTTP（timeout=5s）。→ 1101 会话 = O(全部历史 × durable/shard 扇出)，拖垮核读面。
- **B1 桥饥饿**：`u0_http_bridge.py:10213-10302 _ReadCoalescer._WAIT_TIMEOUT_S=300`；`_handle_session_status:7099` 与 `_handle_native_active_sessions:8081` 共用 key `session-status`；`u0_kernel_adapter.py:642 KERNEL_READ_TIMEOUT=300`；worker 数 `u0_capacity_params.py:BRIDGE_MAX_WORKERS=24`。→ 一个核慢请求 = 1 leader + N follower 各占 worker 300s → 桥整体不可达。
- **B7 跨实例锁**：`b7_protocol.py:1034-1100 acquire_shard_lock` 对“异分片活锁”直接 `ShardLockConflict`；`b7_worker.py:962-964` 返回 `EXIT_SHARD=4`；`pid_alive`（`b7_protocol.py:967-993`）**不校验 start_time**（Windows PID 复用风险）；多实例共享 `data/b7` → crash-loop + status_stale 刷屏。
- **C1 轮询放大**：调用方高频轮询 `/api/session/status|active`，叠加桥 300s 占用 → 23:41:27 成片 504；「Eureka kernel request timeout」「无法连接服务器」为两条不同代码路径（待 C1 定位）。

## 3. 写面边界（叶）

- 禁止：`public/`、`.eureka/rules|skills|config|anchors`、`opencode/`、`cherry-studio-v1.9/` 参考基底（cherry 集成叶按 §4.2.1 另授权，本事故不涉）。
- 禁止：改共享运行期 DB、重启共享核 23336 / 桥 8770 / HSG 8779 / 用户 electron。
- `u0_http_bridge.py` **单写者 = B1**；B7 不得改该文件，只向 B1 提供 warning 去重行号与建议。
- 所有 live 实验：隔离端口 + DB 副本；按自身 PID 精确清理；禁按名/树杀；无窗（Python `creationflags=0x08000000`，node `windowsHide`）；脚本内代码级 deadline；单测 ≤5min。

## 4. 波次

- **Wave 0（串行）**：V0 隔离基线测量叶（只读/live 实验，不改产品代码）。
- **Wave 1（V0 完成后并行，≤4 叶）**：K1 内核扇出修复 / B1 桥接饥饿修复 / B7 跨实例锁修复 / C1 调用侧轮询风暴分析（只读）。

## 5. 组级验收

1. 每叶有独立闭合判据，产物落 `test_reports/instances/incident_eureka_death/<leaf>/`。
2. 跨叶一致性：`u0_http_bridge.py` 单写者满足；`/session/status` 响应形状 `{sid:{"type":"busy"|"idle"}}` 与 busy 语义不变；`/api/session/active|status` 契约不变；`public/` 与共享 DB 写入 = 0。
3. 实施叶自测不作唯一证据；组 lead 整合复跑；主线程独立复核叶复算。
4. 残差逐条登记（为什么 / 影响面 / 下一步）。

## 6. 资源

- 起测时 avail≈9.16GB（≥6144MB 硬门）。V0 单独先跑（≈0.5–1GB）；V0 清理后并行 4 叶（叶多为逻辑/单元测试，实际增量小）。**同时运行的叶上限 4**；若 avail 逼近 6144MB 立即减宽度并上报。

## 7. 非目标

- 不宣称全局闭合；不把“叶自测通过”写成“已修复上线”；不做 cherry 客户端节流实现（C1 只给建议，跨支线由主线程决定）。
