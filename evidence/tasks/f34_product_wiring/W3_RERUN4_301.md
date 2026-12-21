# W3-G5 · f34_hang_guard_live 隔离 e2e 复跑（offset 301，/session/status 修复后）

- 角色：f34-product-wiring / G5 叶
- 性质：**开发核验**（非正式证据；正式证据由 G6 经适配器复跑）
- 召回：G0-zero-mask-meta-discipline-ritual（Zero/lelouch）逐节点显式加载
- 结论：**关键修复链已打通**——`/session/status` busy 正确传播、G1 SSE ready、G2 supervisor/ensure 生效；守卫**已能看到 busy 并在 ~8s 窗口发起仲裁**（silenceMs=8437）。但 **e2e 仍 FAIL**：terminate 请求被核 **400 TX_INVALID_SCOPE** 拒绝，根因 = `f34_prokaryon_adapter.build_terminate_request` **缺 `requester`**（V2 契约必填）。不假绿。

## 1. 起栈（offset 301；含 1 次 fail-loud 与 1 次 retry）

- 第 1 次（22:23:37）：`--require-f34-guard --no-cui --json` → **FAIL-LOUD** `f34 guard ensure failed: spawned_detached_not_ready`（G2 fail-loud 生效）；kernel/bridge/guard 于 ~10s 后自行就绪但无 renderer。用作 rerun3（partial）。
- 第 2 次（22:29:01，retry，允许的 1 次）：**ready** 41.7s；完整栈 vite5474/cdp9634/api23634(+35)/**kernel23637**/**bridge9071**/hsg9080；provider present。
- guard：supervisor `--supervise` 37940 → guard `--hold-run` 32972；heartbeat fresh；`kernelBaseUrl=23637`；`stream.readyAtMs` 置位；`main_action` sidecar 新鲜（22:29:30，renderer main-action 在线）。

> G2 残余：`spawned_detached_not_ready` 为**就绪竞态**（guard 约 10s 后 ready，ensure 等待窗/ supervisor 首启间隔偏短），非 require 假 ok；建议 ensure wait/supervisor 首启对齐。已记录。

## 2. P0 回归（本次核心）：`/session/status` busy

- probe 在 bash 在飞时抓 `session_status_pre.json`：**`child_status = "busy"`**（`ses_…` child）。
- 对照 `/session/{id}/state`：`state=busy, active_message_id, executor_pid`。
- ⇒ 内核修复**生效**，busy 正确传播；不再 "no eligible candidate"。

## 3. probe 四值

| 臂 | 值 |
|---|---|
| preflight | **PASS** |
| grant | **PASS**（approve 600 单次/二次 miss/自填拦；deny→clamp300） |
| guard_restart | **PASS**（kill guard → supervisor 重启 → heartbeat 恢复；核/桥 owner 不变） |
| e2e | **FAIL** |
| overall | **FAIL**（exit 1，53.08s） |

## 4. e2e 关键实测值

- `session_status_pre.child_status = busy`（P0 回归 PASS）。
- **silenceMs = 8437ms（≈8s window）**；守卫连续 `arbitration status=arbitrating action=terminate`。
- `bash_part_interrupted=false`；`terminal_arbitrated=false`；`cancel_reason_arbiter=false`；`terminal_cause=null`；`rm_terminal_reason=null`。
- `kill_method=unknown`（无 bash typed error 证据；WP-C 缺口）。
- PIDs（实测存活，随后精确清理）：`cmd.exe 33644 (ppid33360) → python.exe 31536`（sleep600）。
- `parent_delta=0 / root_delta=0`；`process_tree_cleared=false`；`heartbeat_fresh=false`（终止重试循环期间 heartbeat 读数过期）。
- 守卫决策链：`main_action_attempt → main_action_fallback → arbitration result={state:"terminate_call_failed", confirmed:false} → suspected/escalate`；guard.log `arbitration publish failed cause=timeout`。

## 5. 根因（产品侧，WP-B 适配）

用守卫**逐字** `f34_prokaryon_adapter.build_terminate_request(sid, rid)` 载荷直打核：

```
{"schema_version":"1.0.0","request_id":...,"scope":{"kind":"subtree","root_id":sid},
 "cascade":{"policy":"all_in_scope",...},"reason":"system"}
→ HTTP 400 TX_INVALID_SCOPE: "requester 缺失（契约要求）；请改用 legacy 全量…"
```

对照契约（`router._actor_scope`）：`requester` **必填对象**，`{kind ∈ user|system|governance|subagent, actor_id: non-empty}`；缺失/非法 → `TX_INVALID_SCOPE`。守卫 payload **完全未带 `requester`** ⇒ 内核 400 ⇒ `terminate_call_failed` ⇒ 无 terminal/terminal.interrupted。

另：schema_version 必须 `x.y.z`（`2.0`/`2.0.0`→415；守卫用 `1.0.0` 正常）。`main_action`（Electron）路径亦 `publish cause=timeout`（旁路），主因仍是内核 400。

**建议修复（WP-B / G1 owner）**：`build_terminate_request` 增 `"requester": {"kind": "system", "actor_id": "f34e"}`（或 `governance`），并补 fake 红先证。

## 6. 收口 / 清理

- 先精确清 `sleep(600)` 命令树（cmd 33644 / python 31536，本实例命令树 `taskkill /PID /T`）。
- `start_dev --stop --json`：`stopped, ports_released=true`；killed 32620/22024/1048；kernel/bridge guard_stops rc0。
- 本实例 7 口 5474/9634/23634/23635/23637/9071/9080 **全 FREE**。
- 共享 **23336(25248)/8770(26840) owner 未变**；23333 FREE；**8779(29820) 为外来 Homura UI（模块13 serve.py --port 8779），非本实例，未触碰**。
- 无 `sleep(600)` / f34 / dev-301 进程残留。

## 7. 证据目录

- `test_reports/f34_product_wiring/runs/w3_rerun4_20261202_222958/`（full stack；含 `session_status_pre.json`、`result.json`、`guard_events.jsonl`、`guard.log`、`guard_heartbeat_after.json`、kernel/bridge instance、pids/orphans/kill_method）。
- `test_reports/f34_product_wiring/runs/w3_rerun3_20261202_222607/`（partial 对照：main_action_mapping_missing，silenceMs=8390）。
- probe 改前快照：`snapshots/20261202_222540/`。

## 8. 阻塞项 / 残余

1. **WP-B terminate 缺 `requester`**（主阻断）→ 核 400 TX_INVALID_SCOPE。
2. `main_action` publish `cause=timeout`（renderer 旁路，需查 main-action server 映射/超时）。
3. WP-C typed error 缺失（kill_method unknown）——独立证据缺口。
4. G2 ensure 就绪竞态（`spawned_detached_not_ready` 后 guard 才 ready）。
5. 已确认修好：`/session/status` busy 传播（P0 回归 PASS）、G1 SSE ready、G2 supervisor/require/f34 stop、guard 8s 窗口仲裁触发（silenceMs=8437）。
