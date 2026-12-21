# W3-G5 · f34_hang_guard_live 隔离 e2e 复跑（offset 301，G1/G2 修复后）

- 角色：f34-product-wiring / G5 叶
- 性质：**开发核验**（非正式证据；正式证据由 G6 经适配器复跑）
- 召回：G0-zero-mask-meta-discipline-ritual（Zero/lelouch）逐节点显式加载
- 结论：**G1/G2 修复均生效**（stream ready、start_dev ensure 拉起 supervisor+guard、require 链路、f34 stop）；但 **e2e 仍 FAIL**，根因收窄为 **prokaryon `GET /session/status` 与权威 `/session/{id}/state` 不一致**（status 全 idle，state 实为 busy）→ 守卫无 busy 候选 → 不仲裁。**不假绿**。

## 1. 起栈（offset 301）

```
EUREKA_SPECTRUM_OFFSET=301 EUREKA_ISOLATION=full EUREKA_F34_WINDOW_MS=8000 EUREKA_F34_TICK_MS=1000 \
python start_dev.py --require-f34-guard --no-cui --json
```
- ready，39.7s；provider present（Cherry-deepseek）。
- 端口：vite 5474 / cdp 9634 / api 23634(+23635) / kernel 23637(30596) / bridge 9071(27984) / hsg 9080(13624)。

### G1/G2 修复验证
- **G2 ensure**：`reason=ready`；进程树 = supervisor `--supervise` pid 2208 → guard `--hold-run` pid 25568（不再 `spawned_detached_not_ready`）。
- **G2 `--require-f34-guard`**：本次未出现“无 pidfile 却 ok”的假 ok（guard 真实拉起）。
- **G1 SSE**：heartbeat `stream.readyAtMs` 已置（200 即 ready）；`_stream_blind` 不再把帧静默当盲（仅断连/线程死才盲）。
- **guard `--status --json`**（显式本实例 pidfile/heartbeat）：`running=true, pid=25568, freshness=fresh (953ms<=3000), kernelBaseUrl=http://127.0.0.1:23637, bridgePort=9071, supervisorPid=2208, supervisorAlive=true`。
- **guard_restart**：kill 25568 → supervisor 2208 重启 guard（现 pid 33600），heartbeat 恢复；核/桥 owner 不变。

## 2. 两次 e2e（装置路径修正留痕）

| run | 装置路径 | 结果 | 说明 |
|---|---|---|---|
| `w3_rerun_20261202_221147` | **直接** `POST /session` 建 child(parentID=root) | e2e FAIL | `/session/{child}/state=busy` 但 `/session/status=idle` → 守卫无候选 |
| `w3_rerun2_20261202_221537` | **真实 task 委派**（root eureka 提示 task general 跑 sleep600） | e2e FAIL | child 为真实 `(@general subagent)`、state busy、但 `/session/status` 仍全 idle → 同一根因确认 |

> 第二次为**装置路径修正**（对齐 manifest「真实 task 路径」语义），非盲目重试；两次后停止（≤1 重试预算）。

## 3. probe 四值（rerun2）

| 臂 | 值 |
|---|---|
| preflight | **PASS**（九项全 true；provider=deepseek-flash） |
| grant | **PASS**（approve timeout600 单次消费/二次 miss/自填绕过拦；deny→clamp300） |
| guard_restart | **PASS**（kill→supervisor 重启→heartbeat 恢复；owners 不变；预算 55s） |
| e2e | **FAIL** |
| overall | **FAIL**（exit 1，84.97s） |

## 4. e2e 关键实测值

- 形态：root eureka `ses_nmpk5…` + task 子代理 `ses_7pjto…`（title `f34hgl-hgl1796220937461 (@general subagent)`）。
- `bash_parts=1`（真实发起 `python -c "import time; time.sleep(600)"`）。
- `bash_part_interrupted=false`；`terminal_arbitrated=false`；`cancel_reason_arbiter=false`；`terminal_cause=null`；`rm_terminal_reason=null`。
- `silenceMs`：**未产生**——守卫 `decision={kind:none, reason:"no eligible candidate"}`（因 status 无 busy，未进入静默判定）。
- 进程树（实测存活，随后精确清理）：`cmd.exe pid=22236 (ppid=18768)` → `python.exe pid=38804`（sleep600）。
- `kill_method=unknown`（无 bash typed error 证据；WP-C 证据缺口）。
- `parent_delta=0 / root_delta=0`；`heartbeat_fresh=true`；`process_tree_cleared=false`。

## 5. 根因（产品侧，超出 G5 写面）

实测：
- `GET /session/{child}/state` → `state=busy, active_message_id=msg_…, executor_pid=18768`。
- `GET /session/{root}/state` → `state=busy`。
- `GET /session/status` → **所有会话均 `{"type":"idle"}`**（含 root/child）。

代码佐证：`modules/模块i_EurekaProkaryon/session/http_api.py::_opencode_session_status` 由 `service.list_sessions()` 的 `row.state` 派生；即读模型 `rm_session.state` 未反映权威执行态（`state()` 为 busy）。f34 守卫以 `/session/status` 的 busy 集选候选 → 空集 → `no eligible candidate` → 不仲裁。

⇒ 需内核/读模型（WP-B/投影）修复：`list_sessions/state` 与权威 `state()` 对齐（busy 传播），或 f34 改用权威 `state()` 作为 busy 源。这是 e2e 的直接阻断，不在 G5 可写面。

## 6. 收口 / 清理

- 先精确停运行中 `sleep(600)` 命令树（cmd 22236 / python 38804，`taskkill /PID /T` 本实例命令树）。
- `start_dev.py --stop --json`：`status=stopped, ports_released=true`；killed 23332/25328/13624；**guard_stops kernel/bridge/f34 全 rc0**（G2 supervisor 正常停机）。
- 本实例 7 口 5474/9634/23634/23635/23637/9071/9080 **全 FREE**。
- 共享 **23336(25248)/8770(26840) owner 未变**；8779/23333 FREE。
- 无 `sleep(600)` / f34 / dev-301 进程残留；supervisor 2208 已退出。

## 7. 证据目录

- `test_reports/f34_product_wiring/runs/w3_rerun2_20261202_221537/`（delegation 终版；含 `result.json`、`kernel_status_vs_state.json`、`guard_events.jsonl`、`guard_heartbeat_after.json`、`kernel_instance.json`、`bridge_instance.json`、pids/orphans/kill_method 等）
- `test_reports/f34_product_wiring/runs/w3_rerun_20261202_221147/`（direct-child 对照）
- probe 改前快照：`snapshots/20261202_221432/`

## 8. 阻塞项 / 残余

1. **`/session/status` vs `/state` 不一致（主阻断，产品侧）**：读模型 busy 未传播。
2. WP-C 进程树 typed error 缺失（kill_method unknown）——独立证据缺口。
3. `silenceMs` 无法取得（守卫未进入候选）；需先修 1。
4. 已确认非阻塞且已修：G1 SSE ready（readyAtMs 置位）、G2 ensure supervisor+require、G2 f34 精确 stop。
