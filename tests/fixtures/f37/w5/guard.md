# f37 W5-02 · B7 worker guard（`u0_bridge_standalone.py`）

> 归属：f37 W5。写面：`modules/模块0_核适配层/u0_bridge_standalone.py`（W5 单写，
> `topology.md §三`）。桥 `u0_http_bridge.py` **不由本工作流修改**。
> 契约：`test_reports/f37/CONTRACT.md §5`、`spec.md §六.3`、`checklist.md B-B3/B-B6/B-B7`。

## 1. 铁律

1. guard **只看** `b7/status.json`（state / lagMs / queueDepth / pid / integrity）、
   worker CPU、队列深度（tick 容量 1）。
2. guard **只重启 worker**：目标 PID 只取 `status.pid` 或本 guard pidfile 的 `b7WorkerPid`；
   **桥 PID / guard 自身 PID 命中即拒绝动作**（只告警）。
3. **绝不杀桥**：桥进程由既有 `SharedBridgeSupervisor` 看护；B7 段任何异常都不得
   影响桥存活（tick 异常被捕获并记日志）。
4. 退避 + 重启预算：指数退避（5 s ×2，封顶 300 s）；900 s 窗口内最多 5 次，
   超限只告警（防重启风暴）。
5. 无可见窗：worker 子进程 `creationflags = CREATE_NO_WINDOW (0x08000000)
   | BELOW_NORMAL_PRIORITY_CLASS (0x4000)`；`tick` 内无循环/睡眠（单拍即返回）。
6. 默认**关闭**（P0 不启 dev）。集成期用 `EUREKA_B7_GUARD=1` 或 `--b7-guard` 开启；
   `--no-b7-guard` / `EUREKA_B7_GUARD=0` 显式关闭。

## 2. 决策矩阵（纯函数 `classify_b7_status` + `tick_b7_guard`）

| 观测 | 判定 | 动作 |
|---|---|---|
| status 缺席且无历史 worker 证据 | `status_absent` | 无（从未启动；不伪造拉起） |
| status 缺席但有历史 worker（记录/曾存在） | `status_missing`（stale） | 达 miss 门槛 → 重启 |
| status 损坏/非 object/超 64 KiB | `status_invalid`（stale） | 达 miss 门槛 → 重启 |
| `pid` 缺失/<=0 | `pid_unknown`（stale） | 达 miss 门槛 → 重启 |
| `pid` 不存活 | `pid_dead`（stale） | 达 miss 门槛 → 重启 |
| `state == "failed"` | `state_failed`（stale） | **立即**重启（免 miss 门槛） |
| `state == "degraded"` | `degraded` | 仅告警（诚实滞后，不重启） |
| `state` 枚举外 | `state_unknown` | 达 miss 门槛 → 重启 |
| `lagMs > 10000` | `lag_high` | 达 miss 门槛 → 重启 |
| `queueDepth > 1` | `queue_over` | 达 miss 门槛 → 重启 |
| `integrity == "failed"` | `integrity_failed` | 仅告警（不把完整性故障当 worker 故障） |
| CPU `>= 90%` | `cpu_runaway` | 达 miss 门槛 → 重启 |
| CPU `>= 50%` 且 `< 90%` | `cpu_high` | 仅告警 |
| `pid == 桥/guard` | `unsafe_pid_bridge_or_guard` | **仅告警，拒绝动作** |

- `miss` 门槛缺省 2（连续两拍），与 `--b7-poll-interval`（缺省 5 s）配合 ≈ 10 s 内收敛。
- 单拍返回 `{action: none|wait|alert|restart, reasons, workerPid, stoppedPid, newPid,
  cpuPct, misses, stale, present, backoffRemainingS, managedPid, state, lagMs, queueDepth}`。

## 3. 重启时序

1. 通过 budget（窗口内次数）与 backoff（`next_restart_at`）检查；
2. 目标 PID 若非桥/guard 且存活 → **精确单 PID** 终止（`taskkill /PID` 不带 `/T`；POSIX SIGTERM），
   等待死亡最多 5 s（有 deadline，不阻塞看护）；
3. 拉起 `python -m 模块0_核适配层.b7_worker`（W3A 落地前默认命令**fail-closed**：
   模块缺席返回 `None`，guard 转 `alert`，**不伪造 PID**）；
4. 拉起成功 → 更新 guard pidfile 的 `b7WorkerPid/b7Restarts/b7LastAction/b7LastReason`；
5. 拉起失败 → 同样消耗退避（防每 tick spawn），只告警。

## 4. 环境与 CLI

| 名称 | 缺省 | 说明 |
|---|---|---|
| `EUREKA_B7_DIR` / `--b7-dir` | `<模块0>/data/b7` | `status.json` 所在目录（W3-0 冻结值优先） |
| `EUREKA_B7_GUARD` / `--b7-guard` / `--no-b7-guard` | 关 | 看护开关 |
| `--b7-poll-interval` | 5 s | 看护周期 |
| `b7/status.json` 读上限 | 64 KiB | 超限按 `status_invalid`（不整读） |

- worker env 构造（`build_b7_worker_env`）：剔除实例偏移族键 → 注入 `extra` →
  强制 `PYTHONPATH=<modules>`、`EUREKA_B7_DIR=<绝对路径>`；`make_b7_spawn_fn` 另注入
  `EUREKA_B7_PARENT_PID=<guard pid>`（guard 消失后 worker 自退，防孤儿；W5-05 接线核验补）。
- worker stdout/stderr → `<log_dir>/b7_worker.log`（经 `u0_log_rotation`，无窗）；
  guard 事件 → `<log_dir>/b7_guard.log`（B7 独立日志，轮转）。

## 5. 收尾

`--stop` / `stop_flow` 在停 guard → 桥之后，按 pidfile 记录的 `b7WorkerPid`
**精确停** B7 worker；若该 PID 等于桥/guard PID 则跳过。全部单 PID、无树杀。

## 6. 证据与测试

- 套件：`modules/模块0_核适配层/test_u0_b7_guard_logic.py`
  （决策矩阵、只杀 worker、桥保护、门槛/退避/预算、CPU、无窗旗标 + 真实进程拉杀、
  tick 有界静态断言、stop_flow B7 收尾、默认关闭/目录解析）。
- 真实进程自检：拉起 `python -c sleep`（无窗）→ `pid_alive` 真 → 精确杀 → 真死。
- 未闭合：真实 worker 生命周期重启（B-B3）需 W3A `b7_worker.py` 落地后于 P1/P2 集成窗口验证；
  本批只证明 guard 逻辑与进程控制成立。
