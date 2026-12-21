# W3-G5 · f34_hang_guard_live 隔离 e2e 复跑（offset 301，terminate requester 修复后）

- 角色：f34-product-wiring / G5 叶
- 性质：**开发核验**（正式证据由 G6 经适配器复跑）
- 召回：G0-zero-mask-meta-discipline-ritual（Zero/lelouch）逐节点显式加载
- 结论：**仲裁真正落地**——`/session/status=busy`、守卫 ~8s 窗口触发 terminate、核终态 `interrupted`、terminate `confirmed=true/state=idle`、命令树 PID 消失且 `orphans=[]`、父根 delta=0。**严格四值仍为 FAIL**，剩余均为**证据/健全性缺口**（kernel-terminate 路径塌失 cancelReason、WP-C kill_method 缺失、confirm 期 heartbeat 短暂 stale），非仲裁未发生。不假绿。

## 1. 起栈

- start1 22:39:04 → **FAIL-LOUD** `spawned_detached_not_ready`（G2 生效；guard 后起 ~晚 78s）。
- **retry（1 次）22:41:16 → ready**（kernel 复用 25108 / bridge 37772 / hsg 9080 / dev+renderer up）；guard `already_running` 37224。
- guard：supervisor `--supervise` + `--hold-run`；heartbeat fresh 于注入前；`kernelBaseUrl=23637`；`stream.readyAtMs` 置位。

## 2. P0 回归（关键）

- `session_status_pre.json`：**child_status = "busy"**；`/session/{id}/state` busy（active_message）。内核修复生效。
- 守卫不再 "no eligible candidate"，实际触发仲裁。

## 3. probe 四值（strict）

| 臂 | 值 |
|---|---|
| preflight | **PASS** |
| grant | **PASS** |
| guard_restart | rerun5 **PASS** / rerun6 **BLOCKED**（supervisor 重启偶发 >55s） |
| e2e | **FAIL**（strict） |
| overall | **FAIL** |

> e2e `arbitration_verdict` 跨两跑 = **PASS**；strict FAIL 由证据/健全性缺口触发（见 §5）。

## 4. 关键实测值（两跑对照）

| 项 | rerun5（22:41） | rerun6（22:45） |
|---|---|---|
| silenceMs | **8512ms（≈8s）** | **8518ms（≈8s）** |
| terminate | 202/confirmed, state=idle | 同 |
| terminal | `interrupted` (rm_terminal + kernel state) | 同 |
| cancelReason source | **arbiter**（`terminatedBy=cherry_main_action`） | **null**（`terminatedBy=f34d_hang_guard`，kernel 路径未附） |
| bash part interrupted | 推断 true（终态 interrupted + 在飞 bash tool_call；readmodel 无 part state） | 同 |
| PIDs | gone（本 run cmd/python） | gone（36356/7768） |
| orphans | **[]** | **[]** |
| kill_method | unknown（WP-C 缺口） | unknown |
| parent/root delta | 0 / 0 | 0 / 0 |
| heartbeat_fresh | true（rerun5 e2e 样本） | **false**（freshness 7833ms，confirm 期 tick 延迟） |

- 守卫事件（rerun5，authoritative）：`arbitration terminated notify_parent silence=8512 cancelReason={reason:hung,source:arbiter,silenceMs:8512} result={confirmed:true,state:idle,terminatedBy:cherry_main_action}`。
- rerun6 同环：`terminated confirmed:true state:idle`，但 `cancelReason=null`（kernel V2 路径）。

## 5. 根因 / 残余（产品侧，均非仲裁未发生）

1. **kernel-terminate 路径缺 cancelReason**（WP-B）：经 `f34d_hang_guard` V2 路径终止时事件未附 `cancelReason{source:arbiter}`（main_action 路径有）。需统一 enrichment。
2. **WP-C kill_method 缺失**：bash tool_result 未投影（rm_part/messages/event 均无 `tree_kill/kill_method/orphan_count`）；PIDs 已消失但方法不可证 → 按任务口径记 WP-C 缺口，不假 PASS。
3. **confirm 期 heartbeat stale**：`confirmWindowMs=5000` 确认期间 tick 延迟致 e2e 采样 freshness 7833ms>3000ms；需确认 heartbeat 独立性。
4. **G2 ensure 就绪竞态**：start1 `spawned_detached_not_ready`；retry 成功。建议 ensure wait/supervisor 首启对齐。
5. **guard_restart 偶发超 55s**（rerun6 BLOCKED）。

## 6. 收口 / 清理

- `start_dev --stop --json`：`stopped, ports_released=true`；killed 19012/25084/19264；**guard_stops kernel/bridge/f34 全 rc0**。
- 本实例 7 口 5474/9634/23634/23635/23637/9071/9080 **全 FREE**。
- 共享 **23336(25248)/8770(26840) owner 未变**；8779/23333 FREE。
- 无 `sleep(600)` / f34 / dev-301 残留。

## 7. 证据目录

- `test_reports/f34_product_wiring/runs/w3_rerun5_20261202_224152/`（main_action 路径：arbiter cancelReason；含 `arbiter_recheck_rerun5.json`）
- `test_reports/f34_product_wiring/runs/w3_rerun6_20261202_224532/`（kernel 路径：terminate confirmed、pids gone；`arbiter_crossrun.json`）
- probe 改前快照：`snapshots/20261202_224429/`

## 8. 阻塞项

- WP-B kernel-path cancelReason；WP-C kill_method；confirm 期 heartbeat 独立性；G2 ensure 竞态；guard_restart 超时偶发。
- 未决：strict 四值需上述证据补齐后方可 PASS；仲裁本身已跨跑证实落地（silence≈8.5s / interrupted / confirmed / pids 清零 / delta=0）。
