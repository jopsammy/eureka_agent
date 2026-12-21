# F701-a TX-4A · durable V2 终止路由 + adapter 接线（叶报告）

> 叶：TX-4A（F701-a W8 / M2 组契约）。日期：2026-11-16。
> 边界：**不跑 live / 不重启共享核桥 / 不 spawn dev / 不写 `public/**` / 不写 `u0_http_bridge.py`**。
> 结论：**TX-4A 已打通**（durable node 受理 + 适配层真实 `TX_ACCEPTED`）；**TX-4（scope/cascade）仍为「部分」**，不越级宣称闭合。

## 一、新增/修改文件（file:line）

| 文件 | 变更 | 关键位置 |
|---|---|---|
| `modules/模块i_EurekaProkaryon/event/terminal_txn.py` | 抽出共享校验纯函数；新增 router 侧 durable 控制面存储（独立 sqlite 单写者、可注入 terminal 探测） | `validate_request_fields:121`；`_open_control_db:809`；`TerminalTxnControlStore:825`（`request:884`）；`TerminalTxnStore._validate_request` 改为委托（口径单一） |
| `modules/模块i_EurekaProkaryon/session/router.py` | 新增 `terminate`（durable 受理 / 幂等回放 / 冲突）；`/state` additive 受理字段；teardown 关闭控制面 DB | import 兼容链 `:38`；`SessionMeta.terminal_txn_id/terminal_accepted_at:102`；`frame():117`；`_txn_store:434`；`_probe_terminal:442`；`terminate:475`（受理写入 `:609`）；`shutdown` 关闭 store |
| `modules/模块i_EurekaProkaryon/session/http_api.py` | 新增 `POST /session/{id}/terminate` 路由；服务缺能力 → 501 fail-closed | `_RE_TERMINATE:22`；dispatch `:375-383` |
| `modules/模块0_核适配层/u0_kernel_adapter.py` | `request_termination` 改接 durable `/terminate`；404 区分「会话不存在 / 路由不存在」；dedupe 改由核 durable 幂等；`deadline_ms` 转为可消费 | `_TERMINAL_UNSUPPORTED_REQUEST_FIELDS:3603`（仅 expected_*）；`request_termination:3659` |
| `modules/模块i_EurekaProkaryon/session/test_terminal_route.py`（新） | 8 用例：durable/幂等/冲突/显式拒绝/HTTP 透传/501 | — |
| `modules/模块0_核适配层/test_u0_terminal_adapter.py` | 路由 `/interrupt`→`/terminate`；新增 `route_missing`、`deadline` 场景；删除进程内去重状态 | RED 30 / GREEN 33 |
| `test_reports/f701a/tx/tx4a_20261116/red_first_probe.py`（新） | 红先证两跑制探针（旧核无路由 RED + 新路由 GREEN + 器械自检） | — |

## 二、路由 / 字段 / 错误码

- **路由**：`POST /session/{id}/terminate`（V2 `TerminationRequest` 语义；body 校验 `schema_version` major=1、`session_id` 与路径一致、scope/cascade 组合、`deadline_ms` 1..600000）。
- **成功**：
  - `202` `{code:"TX_ACCEPTED", state:"accepted", transaction_id, accepted_at, deadline_at, durable:true, terminal_ref:null}`（写 `terminal_txn`，durable）；
  - `200` 同 `(session_id, request_id)` + 同载荷 → `{code:"TX_IDEMPOTENT_REPLAY", replayed:true}`。
- **显式失败**：`TX_INVALID_SCOPE`(400，非 node / `expected_fencing_token`/`expected_state_seq` / 非法组合) · `TX_SCHEMA_UNSUPPORTED`(415) · `TX_IDEMPOTENCY_MISMATCH`(409) · `TX_CONFLICT_TERMINAL_CONFIRMED`(409，带只读 `terminal_ref`) · `TX_NOT_FOUND`(404，经 `EUREKA_SESSION_NOT_FOUND`) · `TX_UNAVAILABLE`(503，控制面 DB/探测失败)。
- **`/state` additive（仅加字段）**：`terminal_transaction_id`、`terminal_accepted_at`（不新增 `terminal` 对象，避免把 compat 帧误判为原生 V2 视图）。`state` 在受理后仍为 `idle/running`（受理 ≠ 终止）。
- **适配层**：`/terminate` 404 时再探 `GET /state`——会话不存在 → `TX_NOT_FOUND`；会话存在 → `TX_UNAVAILABLE`（旧核无 durable 路由，不得误报 NOT_FOUND）。成功响应必须 durable `transaction_id` 且 `state=accepted`；`durable=false`/缺证据 → `TX_UNAVAILABLE`。

## 三、TX-4A 是否打通

**是（node 路径）**：真实模块i 路由写 durable 控制记录并返回 `transaction_id`；U0 `request_termination` 由「实际 `TX_UNAVAILABLE`」变为真实 `TX_ACCEPTED`。受理不推进 `confirmed`（`/state` 仍非 terminal），`terminal` 提交仍归真相热面（TX-2/TX-3 既有实现）。

**TX-4 scope/cascade 状态 = 部分**：
- 已有（TX-4 纯函数批）：`resolve_scope` / `validate_cascade` / `build_cascade_report` / 越界漏停 / `children_first` 屏障（`terminal_txn.py` TX-4 段）。
- 本批**未**接线子树解析与级联执行：路由对 `subtree`/`set` **显式** `TX_INVALID_SCOPE`（不静默窄化、不伪造已停）。→ 不宣称 TX-4 闭合。

## 四、测试（F40 唯一入口）

| 项 | 值 |
|---|---|
| run_id | `20261116T110011Z_12068` |
| counts | `PASS=4 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`；exit_code=0；wall 5.31s |
| 用例 | `TX4A-REDFIRST-01`（RED 2/2 + GREEN 4/4）· `TX4A-ROUTE-01`（8 passed）· `TX4A-ADAPTER-01`（RED 30/30 + GREEN 33/33）· `TX4A-U0-REGRESSION-01`（`test_u0.py` 77 OK） |
| 模块i 全量回归 | F40 `20261116T105812Z_28844` PASS：**345 passed / 49.34s**（基线 337 + 本批 8），orphans=[] |
| 证据 | `test_reports/f701a/tx/tx4a_20261116/run_final/**`（九件套 + `assertions/red_green/fixture`）；全量回归 `run_final_modulei/**` |
| 审批 | `--approved-overrun --approval-ref TX4A-W8-20261116-whole300`（whole=300s） |

## 五、红先证 / 器械自检

- **RED（反事实，期望 `AssertionError`，均命中）**：
  1. 旧核无 durable 路由（`_RE_TERMINATE` 置永不匹配 → 真实 404）仍断言「应 202 `TX_ACCEPTED`」→ `AssertionError`；
  2. 旧 `/interrupt` 形态 202（无 `transaction_id`）时断言适配层「应 `TX_ACCEPTED`」→ `AssertionError`（实际 `TX_UNAVAILABLE`）。
- **GREEN**：202 `TX_ACCEPTED` + transaction_id；同 key 回放 200 `TX_IDEMPOTENT_REPLAY`；`/state` additive 字段一致且 `state != terminal`；器械自检（探针实际发生 + 假核调用 + RED 期真实 404）。
- 适配层测试内置 RED/GREEN（30/30 + 33/33），两跑数字化留证于 `TX4A-ADAPTER-01/{red_green,assertions}.json`。

## 六、残余（显式）

1. **控制面 DB 与真相面 DB 分置**：router 进程不持有 `EventStore`（单写连接在 gateway），故 `TerminalTxnControlStore` 用独立 sqlite（默认 `%TEMP%/eureka_terminal_txn.db`，`EUREKA_TERMINAL_TXN_DB` 可覆盖）。受理 durable，但 **terminal 提交/adopt 仍归真相热面**；两库一致性需后续 TX-2/3 接线或统一 DB。
2. **并发同键**：唯一索引兜底，并发冲突当前映射为 503 `TX_UNAVAILABLE`（未做「输者回放」优化），未压测。
3. **subtree/set**：显式拒绝；级联执行、scope_snapshot/digest 落库、cascade_report 未接线（TX-4 剩余）。
4. **/state 未产出原生 V2 `SessionStateView`**：仍为 compat 帧 + additive 字段；U0 走 compat 投影。
5. **`expected_fencing_token` / `expected_state_seq`**：路由与适配层均显式拒绝（未消费）。
6. **认证/授权**：路由未做 `requester` 治理权限校验（沿用模块i 现状无鉴权），属安全边界残余。
7. **未跑 live / 真实核**：按叶边界禁止；通道 B 留 BP/INT。
8. **rules-6 变更档**：本叶写面不含 `.trae/documents/`，由组级文档 `20261116_模块0_F701a_W8组级接口与写面清单.md` 承接。

## 七、写面合规

- 修改/新增：`event/terminal_txn.py`、`session/router.py`、`session/http_api.py`、`u0_kernel_adapter.py`（仅 `request_termination` 相关段 + 私有常量）、`session/test_terminal_route.py`、`test_u0_terminal_adapter.py`、`test_reports/f701a/tx/tx4a_20261116/**`。
- **未触碰**：`public/**`、`u0_http_bridge.py`、`u0_bridge_standalone.py`、`execution.py`、`store.py`、`gateway.py`、dev/live/共享核/桥。
- 是否触碰禁止写面：**否**。
