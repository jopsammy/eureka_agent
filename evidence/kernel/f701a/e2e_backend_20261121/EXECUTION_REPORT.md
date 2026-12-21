# F701-a 执行报告（Fork-D=A + Fork-C=A 落地；人类已裁决）

> 角色：F701-a 端到端后端修复 lead。纪律：G0（lelouch）→ popper-sword / popper-sword-coding；先布探针后判定、红归因锚三件套、不得把候选写成结论。
> 裁决：Fork-D=A（升级 prokaryon 核产生 V2 终止事件，不改 public/）；Fork-C=A（核重启后 root 读 404 + durable 有账 → 按需 `POST /session/adopt` 复活再读）。
> 范围：仅 prokaryon 核（模块 i）+ U0 桥/适配层（模块 0）+ 相关单测；**未改** `public/**` / UI 渲染层 / 集群树 / `current-note` / 其他支线。

---

## 1. 改动文件（含 sha256）

| 文件 | sha256 | 改动摘要 |
|---|---|---|
| `modules/模块i_EurekaProkaryon/event/store.py` | `d7caf18d…e2fa5f` | `append()` 对 `session.terminal` 追加 V2 生命周期字段（真实值；`_enrich_terminal_v2`）；`terminal()` 增 `accepted_at_ms`（网关受理时刻）；`_iso_ms`/`_terminal_cause`/`_scope_digest_for` 助手 |
| `modules/模块i_EurekaProkaryon/event/gateway.py` | `d1f0a3f9…f083f` | `_op_terminal` 捕获 `accepted_at_ms=self._now_ms()`（真实受理时刻）并透传 `store.terminal` |
| `modules/模块i_EurekaProkaryon/event/test_event.py` | `2385ab45…515b7` | +`test_f701a_terminal_event_has_v2_lifecycle_fields`（V2 字段/顺序/digest/真实 lease shard 断言） |
| `modules/模块i_EurekaProkaryon/session/execution.py` | `30e38b2a…458e0` | `adopt_session` 拒绝空账本（`EUREKA_SESSION_NOT_FOUND`，不造幻影）；`_project_history_nodes` 完整重建 user+assistant+part.text |
| `modules/模块i_EurekaProkaryon/session/router.py` | `4b539d92…9cfc61` | +`RouterService.adopt_session`（幂等；durable `session.created` 检查；重建 meta→目标 shard `POST /session/adopt`） |
| `modules/模块i_EurekaProkaryon/session/test_run_revival.py` | `bc12220a…736140` | 终止形状测试改 V2 超集；+空账本 adopt 拒绝（RED）；+历史重建（GREEN） |
| `modules/模块0_核适配层/u0_kernel_adapter.py` | `7c07447e…eab87` | +`async def adopt_session(session_id)`（`POST /session/adopt`；404→TX_NOT_FOUND；不吞异常） |
| `modules/模块0_核适配层/u0_http_bridge.py` | `6a18cb9b…c08834` | `/message` 404→按需 adopt→重读；unknown→404（不再无脑 502）；`_run_messages_with_adopt` + `[F701a-adopt]` 审计日志 |
| `modules/模块0_核适配层/test_u0_bridge_errors.py` | `131b2e56…f1584` | `test_g2_unknown_session_maps_502`→`_404`；+adopt-on-404 恢复 200；mock 核 `/session/adopt` 可配 |

> 未改 `public/**`（V2 字段来自真实生命周期，非契约放宽）。

---

## 2. V2 终止字段的值来源（反伪造对照）

| 字段 | 来源（真实） |
|---|---|
| `transaction_id` / `idempotency_key` | 本次终止生成的真实稳定标识（`txn_`/`idem_` + uuid） |
| `terminal_id` | 本次终止生成（`term_` + uuid）；`TerminalTxnStore.commit` 已提供时保留 |
| `cause` | 由真实 `reason`+`interrupt_id`+`error_code` 推导：`run_completed` / `user_interrupt`\|`interrupt` / `<error_code>` |
| `forced` | `reason=="interrupted"` 为真（外部强制停止）；否则 false |
| `scope_kind`/`cascade_policy`/`cascade_ordering` | 单节点终止真实语义：`node` / `none` / `independent` |
| `scope_digest` | `sha256(canonical([session_id]))`（与适配层 compat 投影同口径，可复算） |
| `accepted_at` | 网关**收到终止写请求**的真实时刻（`gateway._op_terminal`；clamp ≤ append） |
| `terminal_at` / `committed_at` / `confirmed_at` | 本次 durable 写入的真实 `appended_at_ms`（同步单事务，四相单调 `≤`） |
| `lease_id` | 真实 active lease 世代标识 `lease_<session>_<fencing_token>` |
| `executor_shard_id` | 真实 active lease 行的 `shard_id`（无 lease 行则 null，不猜） |
| `payload` | null（契约允许） |
| `reason`/`error_code`/`terminal_seq`/`fencing_token`/`interrupt_id`/`final_message_id`/`failed_shard_id` | 既有真实值原样保留（超集） |

**legacy 兼容（显式设计，不假绿）**：内核**新增**终止事件为 V2；**历史遗留**终止事件保持原形状，适配层对遗留事件继续 fail-closed（`TX_UNAVAILABLE` → 桥 503），不投影成 confirmed、不伪造字段。实测见 §4 `bridge_old_legacy_state=503`。

---

## 3. adopt 触发 / 幂等 / 审计

- **触发**：仅用户读取历史路径（桥 `GET /api/session/:id/message`，即主进程 GetHistory）；核返回 **404** 时。
- **durable 检查**：核 `RouterService.adopt_session` 先查账本 `session.created`；无 → `EUREKA_SESSION_NOT_FOUND`（404），**不创建幻影空会话**（`ExecutionService.adopt_session` 同样拒绝空账本）。
- **幂等**：会话已在 runtime → 直接返回当前帧（不重复写）；账本有则从账本重建（不重写历史）；重复调用安全。
- **失败语义**：adopt 明确 not-found → 桥 **404**；adopt 上游失败/原 404 → 桥 **502/503**（不伪装 200 空）。
- **审计**：桥日志 `[F701a-adopt] session=<sid> trigger=message outcome=adopted|not_found|error`（`bridge_logs/bridge.log`）；核侧 adopt 走既有 `/session/adopt` HTTP 语义。

---

## 4. 活体验证（dev-77；重启后新代码）

栈：kernel `23349`、bridge `8788`；重启记录见 §6。证据文件：`live_evidence.json`（本目录）。

| 验证 | 结果 |
|---|---|
| 核 `POST /session/adopt`（ghost，账本无） | **404** `EUREKA_SESSION_NOT_FOUND`（"账本中不存在…拒绝凭空创建"） |
| 桥 `/api/session/<ghost>/message` | **404** `EUREKA_SESSION_NOT_FOUND`（不再无脑 502） |
| 桥 `/api/session/<旧 durable>/message`（核重启后运行态无） | **200**，`n=2`，roles=`[assistant 'ok', user 'reply with the single wo…']`（adopt 复活 + 完整重建历史） |
| 核 `/api/event` 原始 `session.terminal`（新会话） | `data` 含全部 V2 字段（transaction_id/terminal_id/idempotency_key/cause=run_completed/forced=false/scope_kind=node/scope_digest/cascade_*/accepted_at/terminal_at/committed_at/confirmed_at/lease_id/executor_shard_id=shard-1/payload=null），`durable=true`、`schema_version=1`、`fencing_token=2` |
| 桥 `/api/session/<新终止>/state` | **200**，`state=terminal`，`terminal_confirmed=true`，`terminal.status=confirmed`、`integrity=verified`、`transaction_id/terminal_id/terminal_event_id/seq/fencing_token/accepted_at/confirmed_at` 齐全，`scope.targets[0].status=confirmed`、`cascade.complete=true`，`run_start_seq=0` |
| 桥 `/api/session/<历史遗留终止>/state` | **503** `EUREKA_NOT_READY/TX_UNAVAILABLE`（遗留事件显式 fail-closed，不假绿） |

---

## 5. 单测 / 回归

| 套件 | 结果 |
|---|---|
| `event/test_event.py + test_gateway.py` | 36 passed |
| `event/test_outbox.py + test_terminal_txn.py` | 42 passed |
| `session/test_execution/run_revival/r15_e12/cancel/terminal_route` | 46 passed |
| `session/test_compat_opencode/a1_model` | 43 passed |
| `session/test_tx4_terminal_exec/r15_run_contract/tx6_fencing/r15_authority_layers` | 10 passed |
| `test_u0_bridge_errors`（含新 adopt/404 用例） | 8/8 OK |
| `test_u0_http_bridge` | 79/79 OK |
| `test_u0_terminal_adapter.py`（自建 red/green harness） | PASS（RED 31/31，GREEN 34/34） |

**已知基线失败（非本次引入，已归因）**：
- `test_u0_bridge_terminal_routes::test_green_no_bridge_aggregation_or_aep`：单跑复现 (`request_count("/session")=1≠0`)，与 state/message 链路无关，本次无代码改动涉及该断言。
- `test_u0_terminal_consumer_contract::test_tx7_consumer_contract` GREEN 4/5：唯一差异 = 公共 `terminal_view`/`session_state_view` schema 有 optional `run_start_seq`，适配层视图无（本次未修改 `_tx_terminal_view_from_event`/`_tx_empty_terminal_view`，属已登记 W17 run_start_seq 口径漂移）。

---

## 6. 重启记录（精确 PID）

| 组件 | 原 PID | 操作 | 新 PID |
|---|---|---|---|
| bridge 8788 (`u0_http_bridge`) | 36628 | 精确 `Stop-Process -Id 36628`，standalone 15024 自动重生 | 11452 |
| kernel 23349 (`server.py`，guardian 28520 子进程) | 42772 | 精确 `Stop-Process -Id 42772`，guardian 自动重生（加载新代码） | 36936 → 25940 → 12868 → **39184**（guardian 自身有重启churn，最终以 `/api/health.pid` 实时为准） |

- 未触碰：人类 Cherry 23333、共享 23336/8770/8779、vite/electron、其他支线。仅按精确 PID 停止，未按名/端口模糊杀。
- bridge 最终 pid 11452（`/healthz.kernelBaseUrl=http://127.0.0.1:23349`）。

---

## 7. 复算命令

```powershell
# V2 终止 + adopt 活体证据
& "D:\miniconda3\python.exe" "C:\Users\jopsa\AppData\Local\Temp\opencode\f701a_evidence_capture.py"
# 单测
cd "D:\eureka_agent\modules\模块i_EurekaProkaryon"
& "D:\miniconda3\python.exe" -m pytest event/test_event.py event/test_gateway.py event/test_outbox.py event/test_terminal_txn.py -q
cd "D:\eureka_agent\modules\模块0_核适配层"
& "D:\miniconda3\python.exe" -m unittest test_u0_bridge_errors -v
& "D:\miniconda3\python.exe" test_u0_terminal_adapter.py --out <dir>
```

---

## 8. 剩余风险 / 设计注记

1. **时间四相等值**：prokaryon 终止是单个同步 durable 事务，`terminal_at/committed_at/confirmed_at` 常落在同一毫秒（`accepted_at` 为网关受理时刻，clamp ≤ append）。契约只要求单调 `≤`，等号合法；若未来需要真实异步 accept→commit→confirm 多相，需另立 accept/commit 控制面（非本次范围）。
2. **历史遗留终止**：本次前产生的 `session.terminal` 仍为遗留形状，桥 `/state` 对其 503（显式 fail-closed）。若需让旧会话 `/state` 也可读，需要 s0601 兼容投影或核侧回填（**闸门**，本次不做）。
3. **kernel guardian churn**：dev-77 的 guardian 自身反复重启 server（本次观察多次 pid 变化），durable 账本不受影响；adopt 正是为这一条件设计。
4. **adopt 触发面**：仅 `/message`（GetHistory）；未对 `/state` 做 adopt（避免非历史读触发复活副作用）。如需 `/state` 侧也复活，属扩展。
5. 基线失败两项（§5）需后续支线确认/修复，不由本次引入。
```
