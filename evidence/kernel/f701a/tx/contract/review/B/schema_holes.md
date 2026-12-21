# F701-a-TX-1 契约草案 · schema 语义洞（对抗审计叶 B · B1）

> **范围**：只读草案 `test_reports/f701a/tx/contract/schema/*.schema.json`，以 TX spec
> `.eureka/.anchors/specs/F701-a/subs/F701-a-TX/spec.md` §4.2/§4.3/§4.4/§5.1/§5.4/§5.5/§6.4 为语义真理。
> **方法**：为每个方向构造「**通过 schema 但违反 spec 语义**」的载荷；用 `jsonschema` Draft7 判定；
> 每案做**两跑制**（RED=故意断言与观测相反的期望，必须 `AssertionError`；GREEN=正向断言），
> 并先过**器械自检**（空对象必须被拒 / 非法 schema 必须被 meta-schema 拒 / 合法示例必须通过）。
> **边界**：本文件只报洞，不改草案、不写 `public/`、不宣称 TX-1 冻结、不宣称 TX/F701-a 闭合。
>
> 严重度：**HARD** = 允许把未确认当确认 / 允许第二真相 / 允许假完成（spec 明令禁止仍可被接受）；
> **SOFT** = 可绕过但需下游/投影器配合（schema 单层无法钉死或语义未显式禁止）；
> **INFO** = 文档/命名级。

## 〇、复跑与证据（可复算）

```powershell
$env:PYTHONIOENCODING="utf-8"
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f701a/tx/contract/review/B/holes_check.py `
  --script-arg --out --script-arg test_reports/f701a/tx/contract/review/B/evidence/schema_holes `
  --case-id f701a-tx1-auditB-schema-holes `
  --evidence-dir test_reports/f701a/tx/contract/review/B/evidence/schema_holes `
  --json-out test_reports/f701a/tx/contract/review/B/evidence/schema_holes/summary.json `
  --case-timeout-s 120 --whole-timeout-s 120 --step-timeout-s 30 --stall-s 30
```

- 器械自检（`holes_check_summary.json.instrument_self_check`）：SC-1 空对象 6/6 拒绝；SC-2 meta-schema 拒绝非法 schema；
  SC-3 6 schema + 19 载荷齐备；SC-4 合法示例（含内嵌 `TerminalView`）全通过。`instrument_ok=true`。
- 逐案两跑制：19/19 条目 `red=OK green=OK`（15 洞 + 4 负对照）。
- 汇总：`{"verdict":"HOLES-CONFIRMED","instrument_ok":true,"counts":{"holes_total":15,"hole_groups":14,"by_severity":{"SOFT":10,"HARD":5},"controls":4,"confirmed":19}}`
- F40 证据九件套：`review/B/evidence/schema_holes/f701a-tx1-auditB-schema-holes/**`（run `20261115T073312Z_6040`，adapter `status=PASS`）。
  **注意**：adapter 的 `PASS` 仅表示「洞/对照按预期复现（脚本 rc=0）」，**不是产品 PASS、不是契约冻结证据**。
- **输出读法**：`holes_check.py` 每条打印 `=> CONFIRMED`（= 该洞 pass：schema 确实接受 spec 违法载荷）或 `=> NOT-CONFIRMED`（= 该洞 fail：schema 已拒绝）。负对照相反：`CONFIRMED` = schema 已正确拒绝。脚本 rc：0=全部按预期；1=有偏离。
- **独立盲复核（第二意见）**：`review/B/independent_recheck.md`（`task_id=ses_e21dcf0abffewkvDKxHDp36my6`，只读、未告知本叶结论）。
  独立方 `accepted` 判定与本叶 **11/11 一致**；支持 5 个 HARD 载荷洞；对 H-TV-1 / H-REQ-1 判为 **ambiguous（倾向不违规）**——本叶保留 SOFT 并标「灰区」，不升格。

## 一、洞清单（载荷级 15 / 根因组 14）

| ID | 组 | 严重度 | 对象 | 载荷 | 违反 spec | 一句话 |
|---|---|---|---|---|---|---|
| **H-EV-2** | G-EV-2 | **HARD** | TerminalEvent | `holes/event_payload_second_truth.json` | §4.8.3 payload「不得放第二真相」 | `payload` 内可放第二套终止事实且与顶层矛盾 |
| **H-SS-1** | G-SS-1 | **HARD** | SessionStateView | `holes/state_running_inner_status_confirmed_false.json` | §4.3/§4.8.4/§4.8.5/§6.2 | 内嵌 TerminalView 弱于独立契约：`status=confirmed+integrity=verified` 但 `confirmed=false` 被放行 |
| **H-SS-2** | G-SS-2 | **HARD** | SessionStateView | `holes/state_stopping_terminal_confirmed_flag_mismatch.json` | §4.8.5 `terminal_confirmed = terminal.confirmed` | `state=stopping`+`terminal.confirmed=true` 却 `terminal_confirmed=false`（同一对象两套确认标志） |
| **H-ERR-1** | G-ERR-1 | **HARD** | TerminalErrorEnvelope | `holes/error_accepted_but_confirmed.json` | §6.4 / J-TX-3「受理≠终止」 | `TX_ACCEPTED` 却 `state=confirmed` 且带 `terminal_ref` |
| **H-ERR-2** | G-ERR-1 | **HARD** | TerminalErrorEnvelope | `holes/error_stop_timeout_confirmed.json` | §4.4「超时不得 confirmed」 | `TX_STOP_TIMEOUT` 却 `state=confirmed`（与 H-ERR-1 同根因） |
| H-EV-1 | G-EV-1 | SOFT | TerminalEvent | `holes/event_completed_confirmed_before_commit.json` | §5.4 四时间顺序 | `reason=completed` 但 `confirmed_at < terminal_at/committed_at` |
| H-TV-1 | G-TV-1 | SOFT | TerminalView | `holes/view_pending_verified.json` | §4.3/§4.8.4 | `status=pending` 却 `integrity=verified`（缺 pending⇒非 verified） |
| H-TV-2 | G-TV-2 | SOFT | TerminalView | `holes/view_confirmed_before_terminal.json` | §5.4 `confirmed_at>=terminal_at` | `status=confirmed` 但 `confirmed_at<terminal_at` |
| H-TV-3 | G-TV-3 | SOFT | TerminalView | `holes/view_completed_with_failed_scope.json` | §5.3 漏停/父失败/best_effort | `confirmed+completed` 但 `scope.failed=1`+`cascade.complete=false` |
| H-TX-1 | G-TX-1 | SOFT | TerminalTransaction | `holes/txn_aborted_fastpath.json` | §4.2/§4.8.2 | `state=aborted` 却 `fast_path=true` |
| H-TX-2 | G-TX-2 | SOFT | TerminalTransaction | `holes/txn_confirmed_time_order.json` | §5.4 时间顺序 | `confirmed` 但 `pending_at < accepted_at` |
| H-TX-3 | G-TX-3 | SOFT | TerminalTransaction | `holes/txn_scopesnapshot_node_with_ids.json` | §5.2 node 不得带 root_id/ids | `scope_snapshot.kind=node` 却带 `root_id/ids` 且 `resolved_targets` 含 2 会话 |
| H-TX-4 | G-TX-4 | SOFT | TerminalTransaction | `holes/txn_aborted_stop_timeout_cause.json` | §4.2 cause 应按状态区分 | `aborted + cause=stop_timeout` |
| H-REQ-1 | G-REQ-1 | SOFT | TerminationRequest | `holes/request_subtree_report_only.json` | §5.2/§5.3 | `subtree+all_in_scope+on_late_child=report_only` 被接受（迟到后代逃逸 scope） |
| H-ERR-3 | G-ERR-3 | SOFT | TerminalErrorEnvelope | `holes/error_fenced_retryable_false.json` | §6.4 错误码目录 | `TX_FENCED` 却 `retryable=false`（信封未绑定目录） |

### 1.1 HARD 详解

#### H-EV-2 · `TerminalEvent.payload` 可承载第二真相（HARD）
- 载荷：`payload = {"status":"confirmed","reason":"interrupted","confirmed":true,"terminal_id":"term_OTHER_SECOND_TRUTH","confirmed_at":"2030-01-01T00:00:00.000Z"}`，顶层 `reason=completed`。
- 判定：`Draft7Validator(terminal_event).is_valid == true`（`observed=accept`）。
- 违反：§4.8.3 `payload` 语义为「仅非语义扩展；不得放第二真相（不得含 status/reason/confirmed 的替代字段）」。
  草案只在 `description` 里写，未用任何 JSON Schema 关键字约束 → 两个终止事实并存，且互相矛盾。
- 修法（建议）：
  ```json
  "payload": {
    "type": ["object", "null"],
    "propertyNames": {
      "not": { "enum": ["status", "state", "reason", "confirmed", "confirmed_at",
                        "terminal_id", "terminal_event_id", "error_code", "durable"] }
    }
  }
  ```
  并在 TX-1 测试加「payload 出现保留名 → 必须拒绝」反例。

#### H-SS-1 · 内嵌 TerminalView 弱于独立契约（HARD）
- 载荷：`state=running`，内嵌 `terminal.status=confirmed`、`integrity=verified`、**`confirmed=false`、`confirmed_at=null`**。
- 判定：`is_valid == true`。
- 根因：`session_state_view.schema.json` 的 `definitions.terminal_view.allOf` **只有**「`confirmed=true ⇒ status=confirmed ∧ integrity=verified`」，
  **缺**独立契约里的反向分支「`status=confirmed ⇒ ... ∧ confirmed=true`」；也缺 `status=none/failed/aborted` 的引用/错误码约束与 `source=bridge_compat ⇒ integrity≠verified`。
  注释写「结构投影，字段/约束一一对应」→ **事实不等价**。
- 违反：§4.8.4 `confirmed := status=confirmed ∧ integrity=verified`；§4.3 `terminal` 仅在 confirmed+verified 时成立；
  §6.2 IS 的渲染判据是「`status=confirmed && integrity=verified`」——**按 §6.2 实现的前端会把这个载荷显示成「已终止」**，而 `confirmed=false`、顶层 `state=running`。
- 修法：
  1) 内嵌定义**不要手抄**：在构建期从同一源生成，或让 `session_state_view` 的 `terminal` 直接 `$ref` 独立文件（相对 `$ref` 即可）；
  2) 至少补齐：`status=confirmed ⇒ transaction_id/terminal_id/terminal_event_id/reason/forced/accepted_at/terminal_at/confirmed_at/seq/fencing_token 全非空 ∧ integrity=verified ∧ confirmed=true`；
  3) 加契约测试：同一组探测载荷分别喂独立 `TerminalView` 与内嵌副本，判定必须一致（防再漂移）。

#### H-SS-2 · `terminal_confirmed` 与 `terminal.confirmed` 可互相矛盾（HARD）
- 载荷：`state=stopping`、`terminal.status=confirmed`、`terminal.confirmed=true`、`terminal_confirmed=false`。
- 判定：`is_valid == true`。
- 违反：§4.8.5 明定 `terminal_confirmed` = `terminal.confirmed`；§4.3 `stopping` 不是终止。
- 影响：BP/IS 若读顶层 `terminal_confirmed` → 显示「停止中」；若读 `terminal.confirmed` → 显示「已终止」。**同一对象两个确认源**。
- 修法（双向钉死）：
  ```json
  { "if": { "properties": { "terminal": { "properties": { "confirmed": { "const": true } } } } },
    "then": { "properties": { "terminal_confirmed": { "const": true }, "state": { "const": "terminal" }, "active": { "const": false } } } },
  { "if": { "properties": { "terminal_confirmed": { "const": false } } },
    "then": { "properties": { "terminal": { "properties": { "confirmed": { "const": false } } } } } },
  { "if": { "properties": { "state": { "enum": ["idle", "running", "stopping"] } } },
    "then": { "properties": { "terminal": { "properties": { "confirmed": { "const": false }, "status": { "not": { "const": "confirmed" } } } } } } }
  ```

#### H-ERR-1 / H-ERR-2 · 错误码 ↔ 事务状态无约束（HARD，同根因）
- 载荷 1：`code=TX_ACCEPTED`、`state=confirmed`、`terminal_ref={...}` → 接受。
- 载荷 2：`code=TX_STOP_TIMEOUT`、`state=confirmed` → 接受。
- 违反：§6.4 `TX_ACCEPTED` = 已受理未终止（消费方动作「不得当终止」）；§4.4 超时后「不得 confirmed」。
- 严重性：调用方若以 `state` 判终止，会把「受理/超时」直接当「已终止」→ **J-TX-3 失效**。
- 修法：
  ```json
  { "if": { "properties": { "code": { "const": "TX_ACCEPTED" } }, "required": ["code"] },
    "then": { "properties": { "state": { "const": "accepted" }, "terminal_ref": { "type": "null" } } } },
  { "if": { "properties": { "state": { "const": "confirmed" } }, "required": ["state"] },
    "then": { "properties": { "code": { "enum": ["TX_IDEMPOTENT_REPLAY", "TX_CONFLICT_TERMINAL_CONFIRMED"] } } } }
  ```
  并加「code → allowed state」表驱动测试（目录 `error_codes.json` 为单一源）。
- **独立复核异议（如实登记）**：独立方指出——§4.2 允许 `accepted→confirmed` 原子快路径，而错误码目录**没有**为「快路径已确认」提供专用成功码；
  若 `TX_ACCEPTED` 是唯一 202 成功码，则 `state=confirmed` 可能是合理承载，问题降级为「§6.4『未终止』文案不精确」。
  本叶裁定：**仍为 HARD**（同一响应可被 §6.4 读成「未终止」、被 `state` 读成「已确认」，双读法本身不可接受），
  但修法二选一：**(a) 禁止 `TX_ACCEPTED` 携带 confirmed/terminal_ref（推荐）**；**(b) 新增专用成功码承载快路径 confirmed**。
  `TX_STOP_TIMEOUT + confirmed`（H-ERR-2）**无此歧义**，§4.4 明文禁止。

### 1.2 SOFT 详解（摘要 + 修法）

- **H-EV-1 / H-TV-2 / H-TX-2（时间顺序）**：JSON Schema draft-07 **无法比较时间先后**（无 `$data`），
  故「四时间单调」只能落在**语义校验层**。建议：schema 加 `x-order-invariants: ["accepted_at","terminal_at","committed_at","confirmed_at"]`，
  TX-1 测试用同一断言函数对 event/txn/view 全量求值，违规 → `integrity=corrupt`/`TX_VERIFY_FAILED`（与 §5.4 对齐），**不得只靠自然时序**。
- **H-TV-1（pending+verified）**：`status=pending` 时不存在「已提交 terminal」，`integrity=verified` 语义不成立。
  修法：把现有 `status=none ⇒ integrity∈{unverified,corrupt}` 分支扩为 `status∈{none,pending}`。
  （独立复核判 **ambiguous**，倾向不违规——保留 SOFT，按「语义未显式禁止」登记，不升格。）
- **H-TV-3（completed 但 scope.failed>0）**：§5.3 明令「父失败/ best_effort 只能 reason=failed，不得 completed」。
  修法：
  ```json
  { "if": { "properties": { "reason": { "const": "completed" } }, "required": ["reason"] },
    "then": { "properties": {
      "scope": { "properties": { "failed": { "const": 0 }, "missing": { "const": 0 } } },
      "cascade": { "properties": { "complete": { "const": true } } } } } }
  ```
  （`confirmed == targets_total` 需 `$data`/语义层，落 `x-invariant`。）
- **H-TX-1（aborted+fast_path）**：§4.2 fast_path 只对应 `accepted→confirmed`。修法：`fast_path=true ⇒ state=confirmed`。
- **H-TX-3（scope_snapshot kind 互斥缺失）**：`TerminationRequest.scope` 有 `oneOf` 互斥，`TerminalTransaction.scope_snapshot` **没有**。
  修法：对 snapshot 复用同一 `oneOf`（node 禁 root_id/ids；subtree 必 root_id 禁 ids；set 必 ids 禁 root_id），
  并加语义断言 `node ⇒ len(resolved_targets)==1`、`subtree ⇒ resolved_targets[0]==root_id`、`set ⇒ set(ids)==set(resolved_targets)`。
- **H-TX-4（cause 未按状态收窄）**：`cause` 单一枚举跨五态共享。修法：`aborted ⇒ cause∈{invalid_scope,superseded,cancelled,permission_denied,not_found}`；
  `failed ⇒ cause∈{stop_timeout,commit_error,verify_error,cascade_child_failed,lease_lost}`；`confirmed/terminal_pending ⇒ cause=null`（已部分覆盖）。
- **H-REQ-1（subtree+report_only）**：spec **未把该组合列入** §5.3 非法表，但 §5.2 明写 subtree 默认 `inherit_and_block_parent_confirm`，
  而 `report_only` 会让 accepted 后新后代逃出停止范围 → 与 `all_in_scope`（要求 scope 内全有结论）张力。
  判定：**按 spec 属「语义灰区」而非明文非法**，但危险性足够。
  修法（二选一，交 V2 裁）：① `subtree ⇒ on_late_child=inherit_and_block_parent_confirm`；② 若保留 report_only，则要求显式 `late_child_exception` + V 批准位，并强制 `policy=none`。
- **H-ERR-3（retryable 未绑定目录）**：`TX_FENCED` 目录为 `retryable=true`，信封可写 false。
  修法：由 `error_codes.json` 生成信封的 per-code `if/then:{retryable:const}`（单一源），并加「信封 retryable == 目录 retryable」契约测试。

### 1.3 负对照（schema 已正确拒绝，证明覆盖 + 器械有区分力）

| ID | 载荷 | 对应 prompt 项 | 结果 |
|---|---|---|---|
| NC-1 | `holes/nc_txn_accepted_with_terminal_id.json` | 方向 4「accepted 但 terminal_id 非空」 | **已拦**（reject，red/green OK） |
| NC-2 | `holes/nc_error_conflict_terminal_ref_null.json` | 方向 6「TX_CONFLICT_TERMINAL_CONFIRMED 但 terminal_ref=null」 | **已拦** |
| NC-3 | `holes/nc_request_node_with_root.json` | 方向 5 上下文「node 带 root_id」 | **已拦** |
| NC-4 | `holes/nc_event_failed_no_error.json` | 方向 1 上下文「failed 无 error_code」 | **已拦** |

## 二、方向覆盖对照（B1 任务逐项）

| prompt 方向 | 结论 | 对应洞 |
|---|---|---|
| 1 `TerminalEvent` 能否 completed 但未确认 / payload 第二事实 | **能**（时间倒序；payload 第二真相）；`integrity/confirmed` 字段在事件对象上**不存在**（见三） | H-EV-1 / **H-EV-2** / INFO-EV-A |
| 2 `TerminalView` pending+verified / confirmed_at<terminal_at | **能**（两项皆可）；另发现 completed+failed scope | H-TV-1 / H-TV-2 / H-TV-3 |
| 3 `SessionStateView` stopping+confirmed / running+confirmed | **能**；且内嵌投影弱于独立契约 + 两套确认标志矛盾 | **H-SS-1** / **H-SS-2** |
| 4 `TerminalTransaction` accepted+terminal_id / fast_path | accepted+terminal_id **已拦**；aborted+fast_path **可**；另发现 scope_snapshot 与时间序 | NC-1 / H-TX-1 / H-TX-2 / H-TX-3 / H-TX-4 |
| 5 `TerminationRequest` subtree+report_only+all_in_scope | **schema 接受**；按 spec 属灰区（未列非法），但违 §5.2 默认语义 | H-REQ-1 |
| 6 `terminal_error` conflict+terminal_ref=null / TX_ACCEPTED+confirmed | terminal_ref=null **已拦**；TX_ACCEPTED+confirmed **可**；另 TX_STOP_TIMEOUT+confirmed / retryable | NC-2 / **H-ERR-1** / **H-ERR-2** / H-ERR-3 |

## 三、文档级 INFO

- **INFO-EV-A · `TerminalEvent` 描述引用不存在的字段**：`terminal_event.schema.json` 的 `confirmed_at` 描述写
  「消费方必须结合 `integrity`/`confirmed` 使用」，但 `TerminalEvent` **没有** `integrity` / `confirmed` 字段（`additionalProperties:false`）。
  该纪律在事件对象上**不可执行**；只能落到 `TerminalView`。建议改描述为「本事件为真相；确认态须经 `TerminalView`（status=confirmed ∧ integrity=verified）读取」，
  避免消费方寻找不存在的字段或自行补一个。
- **INFO-REQ-A · `on_missing=best_effort`**：schema 允许、spec 说「仅 V 批准」；草案已在 `description` 标注「运行期特性开关默认关闭」。
  非洞，但 V2 应把它落成可机判（如 `requires_v_approval: true` + 运行期配置校验），否则 schema 与 spec 的批准门只在文档层。

## 四、结论

- schema 语义洞 **15 个载荷（14 根因组）**：**HARD 5（4 根因）**、SOFT 10、INFO 2（文档级）。
- 最危险的三类：**受理/超时被当成 confirmed（H-ERR-1/2）**、**内嵌视图把 confirmed=false 显示成已终止（H-SS-1）**、
  **同一对象两套确认标志（H-SS-2）**、**payload 第二真相（H-EV-2）**。
- 现有 `TX1-CONTRACT-OFFLINE` 全绿 **不矛盾**：它验的是草案「自己写下的约束」，本审计验的是「草案对 spec 的覆盖缺口」；
  两者是不同 oracle，不能互相替代。
- **本审计不冻结契约、不宣称 TX-1 / TX / F701-a 闭合。**

---

# 复核轮（R1/R2 · 2026-11-15 · 草案已按上轮 HARD 修复后）

> **方法反转**：原 15 洞载荷现在必须被**拒绝**；FIXED 需给出 `absolute_path`/`message` 证明拒在正确关键字；
> 时间顺序类（schema 无法比时间）用**声明的 `x-order-invariants` + 独立语义复算**判 `FIXED_SEMANTIC`。
> 负对照仍须拒绝；10 合法示例仍须通过（误伤 → REGRESSED，HARD）。R2 专攻修复引入的过约束/新逃逸。
> **证据**：F40 唯一入口 `holes_check.py` → `review/B/evidence/recheck/**`（run `20261115T075105Z_4344`，
> adapter `status=FAIL`，因新发现 3 个 HARD；`recheck_summary.json` 为逐条原文）。器械自检 SC-1..SC-5 全过；
> `retryable` 20/20 逐条通过。**不采信修复清单，以上均为独立复跑结果。**

## R1 · 原 15 洞逐条状态（12 FIXED / 3 FIXED_SEMANTIC / 0 STILL-OPEN / 0 COLLATERAL）

| 洞 | 严重度 | schema 判定 | 状态 | 拒绝证据（absolute_path / message 或语义见证） |
|---|---|---|---|---|
| H-EV-2 | HARD | reject | **FIXED** | `payload` → `'status'/'reason' should not be valid under {enum 保留名}` |
| H-SS-1 | HARD | reject | **FIXED** | `terminal.confirmed_at` None≠string；`terminal.confirmed` 期望 True |
| H-SS-2 | HARD | reject | **FIXED** | `terminal.confirmed` 期望 False；`terminal.status` 不得 confirmed |
| H-ERR-1 | HARD | reject | **FIXED** | `state` 期望 accepted；`terminal_ref` 不得 object |
| H-ERR-2 | HARD | reject | **FIXED** | `code` 不在 `{REPLAY, CONFLICT_TERMINAL_CONFIRMED}` |
| H-EV-1 | SOFT | accept | **FIXED_SEMANTIC** | `confirmed_at(.100Z) < committed_at(.230Z)`（`x-order-invariants` + 语义复算） |
| H-TV-1 | SOFT | reject | **FIXED** | `integrity` verified 不在 `{unverified,corrupt}` |
| H-TV-2 | SOFT | accept | **FIXED_SEMANTIC** | `confirmed_at(.100Z) < terminal_at(.400Z)` |
| H-TV-3 | SOFT | reject | **FIXED** | `scope.failed` 期望 0；`cascade.complete` 期望 True |
| H-TX-1 | SOFT | reject | **FIXED** | `state` 期望 confirmed（fast_path） |
| H-TX-2 | SOFT | accept | **FIXED_SEMANTIC** | `pending_at(.050Z) < accepted_at(.100Z)`（txn 无 `x-order-invariants`，依赖 G16 语义断言） |
| H-TX-3 | SOFT | reject | **FIXED** | `scope_snapshot` 不满足 node 分支（root_id/ids 非 null） |
| H-TX-4 | SOFT | reject | **FIXED** | `cause=stop_timeout` 不在 aborted 收窄枚举 |
| H-REQ-1 | SOFT | reject | **FIXED** | `cascade.policy` 期望 none（subtree+report_only） |
| H-ERR-3 | SOFT | reject | **FIXED** | `retryable` 期望 True（TX_FENCED） |

- **原 5 个 HARD 载荷：5/5 已被拒绝 → 原始 HARD 清零。**
- 0 `FIXED_COLLATERAL`（未发现「拒在错误关键字上」的误伤）。
- **但**：H-TV-3 / H-SS-1 的**语义类别**在内嵌副本与计数维度仍有残留（见 R2-6/R2-7，均为 HARD）。

## R1 附 · 负对照 / 合法示例 / retryable

| 项 | 结果 |
|---|---|
| 4 负对照（NC-1..4） | **4/4 仍被拒绝**（CONTROL-OK，0 REGRESSED） |
| 10 合法示例 | **10/10 通过**（含 `parent_state_view.terminal` 作独立 `TerminalView` 结构正例）；0 误伤 |
| `retryable` 20 码双向绑定 | **20/20**：目录值通过、翻转值被拒（4 个 retryable 码 true，其余 false） |

## R2 · 修复引入的新洞（8 个：HARD 3 / SOFT 5）+ 合法探针 4

| 探针 | 严重度 | 状态 | 说明 |
|---|---|---|---|
| **R2-6** | **HARD** | **NEW-HOLE** | `session_state_view` 内嵌 TerminalView **未继承** `reason=completed ⇒ failed=0/missing=0/complete=true`：`state=terminal` + `reason=completed` + `scope.failed=1` 仍 accepted → **假完成**（内嵌副本与独立契约仍不等价） |
| **R2-7** | **HARD** | **NEW-HOLE** | 独立 `TerminalView`：`status=confirmed`+`reason=completed`+`scope.targets_total=2`+`confirmed=1`+`failed=0`+`missing=0`+`complete=true` 仍 accepted → **1 个目标未归因却报 completed（漏停/假完成）**；缺 `confirmed+failed+missing == targets_total`（或 `confirmed==targets_total` for completed） |
| R2-1a | SOFT | NEW-HOLE | `payload={"extra":{"confirmed":true,...}}` 嵌套可绕过 `propertyNames`（**嵌套**而非顶层第二真相；已在描述层面禁止，但 schema 只钉顶层） |
| R2-1b | SOFT | NEW-HOLE | 保留名清单漏 `terminal_at/seq/forced/lease_id/fencing_token`；payload 可带替代终止事实 |
| R2-3a | SOFT | NEW-HOLE | `scope_snapshot.kind=node` + `resolved_targets` 多元素 accepted（schema 无法钉 `len==1`，需语义断言） |
| R2-3b | SOFT | NEW-HOLE | `kind=set` + `tree_version≠null` accepted（set 不解析树，语义应为 null） |
| R2-3c | SOFT | NEW-HOLE | `kind=set` 的 `resolved_targets ≠ ids` accepted（目标集扩张，无等值约束） |
| R2-8 | **HARD** | NEW-HOLE | `state=confirmed` 事务 `cascade_report.targets_total=2` 但 `confirmed` 仅 1、`failed/missing` 空 → accepted（durable 自证 confirmed 却漏一个目标；同根因变体：`cascade_report=null` 亦被接受） |
| R2-2a/2b/2c | INFO | LEGAL-OK | `state=stopping/running` + `terminal.status=failed`、`state=idle`+`status=none` **仍合法**（未误伤） |
| R2-4 | SOFT | GUARD-OK | `TX_ACCEPTED+state=confirmed` 已被拒（H-ERR-1 守住）；但暴露「快路径已确认**无专用成功码**」表达缺口（见 VERDICT R2-4 建议） |
| R2-5 | INFO | LEGAL-OK | `subtree+policy=none+report_only` 合法但是**显式弱模式**（非完整子树停）；须在消费方/UI 标注，勿默认视为「停干净」 |

### H-REQ-1 修法评估（prompt 指定）

- 现规则：`subtree + report_only ⇒ policy=none`。原 `subtree+all_in_scope+report_only` 已被拒 → **原洞 FIXED**。
- 残留：`subtree+policy=none+report_only` 仍可接受（R2-5）。这**不是原洞复发**，而是把「隐式矛盾」转成「显式弱模式」；
  风险变为**消费方语义**：调用方可能只看到 `scope=subtree` 就以为「完整子树停」。建议：在 `TerminalView`/UI 明确标注
  `cascade.policy=none + on_late_child=report_only` = 非完整停；或在 V2 直接禁止 subtree 配 report_only（更保守）。
  判定：**覆盖了原 H-REQ-1 的 HARD/矛盾面；留下一个需文档/消费方配合的 SOFT 弱模式**。

## R2-4 最终建议（快路径 confirmed）

- 现状：`state=confirmed ⇒ code∈{TX_IDEMPOTENT_REPLAY, TX_CONFLICT_TERMINAL_CONFIRMED}`；`TX_ACCEPTED ⇒ state=accepted`。
- **建议（推荐 a）**：(a) 保持禁止，明确「快路径已确认经 `/state` 读取，不在受理信封里回传 confirmed」；
  并把这些写进 pyi `request_termination` docstring（消除「本函数不返回已终止」与类型允许 confirmed 的矛盾）。
- 备选 (b)：新增 `TX_CONFIRMED`（或 `TX_FASTPATH_CONFIRMED`）成功码，纳入 allowlist；需 V2 + 版本推进。
- 无论 (a)/(b)，**当前“无专用成功码”是表达缺口，不是 HARD**（SOFT）。

## 复核轮结论

- **原始 HARD：5/5 已清零**（载荷均被拒且拒点正确）。
- **新发现 HARD：3**（R2-6 内嵌副本未继承 completed 规则；R2-7 completed 计数不齐；R2-8 confirmed 事务 cascade_report 计数不齐/可 null）。**HARD 未整体清零。**
- 新发现 SOFT：5（R2-1a/1b、R2-3a/3b/3c）；合法探针未误伤（4/4 LEGAL-OK）；示例 10/10 通过；retryable 20/20。
- **三值：`FAIL`**（新 HARD 存在）。**本审计不冻结契约、不宣称 TX-1 / TX / F701-a 闭合。**

---

# 复核轮 2 / 第三轮（2026-11-15 · 复核轮 3 HARD 修复后）

> 证据：本叶 `holes_check.py` 经 F40 → `review/B/evidence/recheck3/**`（run `20261115T075849Z_24540`，`status=FAIL`）；
> 草案测试独立复跑 → `review/B/evidence/recheck3-draft/**`（run `20261115T075855Z_22708`，`status=PASS`，RED 11/11 + GREEN 18/18）。
> 器械自检 SC-1..SC-6 全过；`retryable` 20/20；合法示例 10/10 通过；R3 合法正例 3/3 通过（无误伤）。
> **不采信修复清单，以下为独立复跑。**

## A. 指定 8 项逐项状态

| 项 | 状态 | 证据 / 说明 |
|---|---|---|
| **R2-6** 内嵌 completed 规则 | **FIXED（schema）** | `r2_state_terminal_embedded_completed_with_failed.json` 被 state schema 拒绝（内嵌 `reason=completed` 规则生效）。 |
| **R2-7** completed 计数 | **FIXED_SEMANTIC（载荷） / 类 STILL-OPEN** | `r2_view_completed_short_count.json` schema 接受，草案 `view_numbers_ok` 拒绝（RED R10 成立）。**但语义锁只在测试、无 schema/运行期强制点，且覆盖不全 → 见 R3-3/R3-4；按「可否被下游绕过」口径记类 STILL-OPEN。** |
| **R2-8** txn 报告闭合 | **FIXED_SEMANTIC（载荷） / 类 STILL-OPEN** | `r2_txn_confirmed_short_cascade_report.json` schema 接受，`txn_numbers_ok` 拒绝（RED R11）。**但锁不比对 `targets_total` 与 `resolved_targets` → 见 R3-5；类 STILL-OPEN。** |
| **R2-1a** payload 嵌套 | **FIXED（schema）** | 递归 `non_semantic`：`payload.extra.confirmed` 被 `propertyNames` 拒绝。 |
| **R2-3a** node 多目标 | **FIXED（schema）** | `scope_snapshot.node.resolved_targets.maxItems=1` 拒绝。 |
| **R2-3b** set + tree_version | **FIXED（schema）** | set 分支 `tree_version: null` 拒绝。 |
| （R2-3c set 目标集≠ids） | FIXED_SEMANTIC | `txn_numbers_ok` 的 `set(targets)==set(ids)` 拒绝（载荷级）；同受强制点风险影响。 |
| （R2-2a/b/c、R2-5） | LEGAL-OK | 合法探针未误伤。 |
| （R2-4 守卫） | GUARD-OK | `TX_ACCEPTED+confirmed` 仍被拒。 |

## B. 第三轮新洞（4 HARD + 1 SOFT 注解）

| 洞 | 严重度 | 状态 | 说明 |
|---|---|---|---|
| **R3-2** | **HARD** | NEW-HOLE | `session_state_view` 内嵌 TerminalView **缺 `kind=node ⇒ targets_total=1`**：`state=terminal` + inner `kind=node` + `targets_total=2/confirmed=2` accepted；**同一 inner 用独立 `terminal_view` 被拒**（对照证据）。内嵌副本仍不等价（§4.8.5 / §5.2）。 |
| **R3-3** | **HARD** | NEW-HOLE | 内嵌 `reason=completed` + `confirmed=1 < targets_total=2` + `failed/missing=0` accepted。`view_numbers_ok(inner)` 本会拒绝，但**草案从不把它用于 state 内嵌 terminal**（拒绝侧仅 view/txn）→ 可穿过整条测试（§5.2 漏停 / §5.3）。 |
| **R3-4** | **HARD** | NEW-HOLE | 独立 view：`status=confirmed` + `reason=interrupted` + `c=1/2` + `f=m=0` accepted；草案 `scope_numbers_ok` 用 `c+f+m <= total` 且等式只在 completed 施加 → **semantic_rejected=false**（§5.2 漏停）。`interrupted` 成为漏停免检通道。 |
| **R3-5** | **HARD** | NEW-HOLE | `state=confirmed` + `all_in_scope` + `cascade_report.targets_total=0`/三列表空，而 `resolved_targets` 有 2 项 → accepted；`txn_numbers_ok` 只校 `0+0+0==0`，**不与 `resolved_targets` 对账**（§5.2/§5.3）。 |
| **R3-A** | SOFT（注解） | NEW-FINDING | `terminal_view.x-numeric-invariants` 的 `cascade.complete == (failed==0 && missing==0)` 与**合法** `stopping_state_view`（pending, complete=false, failed=missing=0）**直接冲突**；且草案 `scope_numbers_ok` 根本未实现该式（`declared_complete_holds=False` / `draft_scope_numbers_ok=True`）。若照注解实现运行期锁 → 合法 pending 视图被判红。建议改为单向量 `complete ⇒ failed==0 ∧ missing==0` 并补 pending 例外。 |

## C. 合法正例（无误伤）

- 草案 10 示例：**10/10 通过**（含内嵌 TerminalView 结构）。
- R3 合法正例：**3/3 通过**——R3-1 递归 `non_semantic` 的嵌套数组/对象/数字/布尔/null；R3-6 `node+completed+confirmed=1`；R3-7 `subtree+completed+confirmed==total`。
- 结论：递归 payload 与 node/completed 新约束**未误伤**合法载荷。

## D. 语义锁是否足够（用户指定判断）

**不足，不能作为硬闸门。** 具体：
1. **执行点**：`x-numeric-invariants` 是 annotation，jsonschema **零执行**；算术/集合锁只在 `tests/tx1_contract_redgreen.py` 的 `scope_numbers_ok`/`txn_numbers_ok`；该脚本自注「纯离线；不产生产品红绿」，**无运行期强制点**。
2. **覆盖缺口**：拒绝侧只覆盖 `view`/`txn`，**从不覆盖 `session_state_view` 内嵌 terminal**（R3-2/R3-3 穿过）。
3. **判据过弱**：`scope_numbers_ok` 用 `<=` 且等式只在 `completed` 施加（R3-4 穿过）；`txn_numbers_ok` 不与 `resolved_targets` 对账（R3-5 穿过）。
4. **注解与合法示例冲突**：`complete == (failed==0 && missing==0)` 对 pending 不成立（R3-A）。
5. **下游会漏**：只按 JSON Schema 校验的 **BP/IS** 会接受 R3-3/R3-4；只按 txn schema 校验的 **INT/审计**会接受 R3-5。

## E. C-4′ 复核

- 已独立读取 `alignment_existing_termination_contracts.md §三 C-4`：**确已替换为 C-4′**（`K\(R∪L)` / `R_run\(K∪F∪M)` / `R\K` 常态 / `R_run` 缺失 ⇒ UNDECIDABLE）。✔
- 残留（INFO）：`scope_snapshot.running_at_accept[]` 仍为提案字段（V2/V3 落地），因此**当前实现按文档只能判越界，漏停维度应为 UNDECIDABLE**——不得默认通过。

## F. 复核轮 2 结论

- 原 15 洞：12 FIXED + 3 FIXED_SEMANTIC，**0 STILL-OPEN**；原始 HARD 5/5 关闭。
- 复核轮 8 项：R2-6/1a/3a/3b **FIXED**；R2-7/R2-8 **载荷 FIXED_SEMANTIC 但类 STILL-OPEN**（语义锁不足）；R2-3c 载荷 FIXED_SEMANTIC。
- **新 HARD 4（R3-2/R3-3/R3-4/R3-5）**；新 SOFT 1（R3-A 注解）。
- **三值：`FAIL`**。**本审计不冻结契约、不宣称 TX-1 / TX / F701-a 闭合。**

---

# 复核轮 3 / 第四轮（2026-11-15 · 结构性修复后：内嵌 `$ref` + `targets[]` + 规范校验器）

> 证据：本叶 `holes_check.py` 经 F40 → `review/B/evidence/recheck4/**`（run `20261115T081941Z_6556`，`status=FAIL`）；
> 草案测试独立复跑 → `review/B/evidence/recheck4-draft/**`（run `20261115T081325Z_12180`，`status=PASS`，RED 11/11 + GREEN 19/19）。
> 本脚本**始终用本地 Registry** 校验（避免 `$ref` 远程抓取挂死）；`validate_contract.py` 的每个关键判定均**实际执行 CLI**（`--kind/--file`）。
> 器械自检 SC-1..SC-6 全过；合法示例 10/10 schema+validator 双通过；retryable 20/20。

## A. 11 根因 HARD（12 载荷）逐项

| 根 | 载荷 | 状态 | 证据 |
|---|---|---|---|
| H-EV-2 | `holes/event_payload_second_truth.json` | **FIXED** | schema 拒（payload 保留名） |
| H-SS-1 | `recheck4/r4_state_running_inner_confirmed_false_with_targets.json` | **FIXED** | schema 拒（内嵌 `status=confirmed ⇒ confirmed=true`） |
| H-SS-2 | `recheck4/r4_state_stopping_flag_mismatch_with_targets.json` | **FIXED** | schema 拒（`terminal_confirmed=false ⇒ terminal.confirmed=false`） |
| H-ERR-1 | `holes/error_accepted_but_confirmed.json` | **FIXED** | schema 拒（TX_ACCEPTED ⇒ accepted/null） |
| H-ERR-2 | `holes/error_stop_timeout_confirmed.json` | **FIXED** | schema 拒（confirmed ⇒ code∈{REPLAY,CONFLICT}） |
| R2-6 | `recheck4/r4_state_embedded_completed_failed_target.json` | **FIXED** | schema 拒（completed ⇒ 全 targets=confirmed） |
| R2-7 | `recheck4/r4_view_completed_pending_target.json` | **FIXED** | schema 拒（completed/confirmed ⇒ 无 pending） |
| R2-8 | `recheck/r2_txn_confirmed_short_cascade_report.json` | **FIXED_SEMANTIC** | CLI `--kind txn` `rc=1`（报告计数不闭合） |
| R3-2 | `recheck4/r4_state_embedded_node_two_targets_with_targets.json` | **FIXED** | schema 拒（node ⇒ targets_total=1/maxItems 1） |
| R3-3 | `recheck4/r4_state_embedded_completed_pending_target.json` | **FIXED** | schema 拒（completed/confirmed ⇒ 无 pending） |
| R3-4 | `recheck4/r4_view_confirmed_pending_target.json` | **FIXED** | schema 拒（confirmed ⇒ 无 pending） |
| R3-5 | `recheck3/r3_txn_confirmed_zero_target_report.json` | **FIXED_SEMANTIC** | CLI `--kind txn` `rc=1`（`targets_total != len(resolved_targets)`） |

- **12/12 载荷关闭（10 FIXED + 2 FIXED_SEMANTIC）；11/11 根因关闭。** 0 STILL-OPEN。
- `validate_contract.py` CLI 实测：`r2_txn_confirmed_short_cascade_report` / `r3_txn_confirmed_zero_target_report` 均 `rc=1 ok=false`；合法 `parent_state_view` / `confirmed_transaction` 均 `rc=0 ok=true`。

## B. 第四轮新洞

| 洞 | 严重度 | 状态 | 说明 |
|---|---|---|---|
| **R4-A** | **HARD** | NEW-HOLE | `scope.targets[]` **无 id 唯一性**：两条 `{id:"ses_root",status:"confirmed"}` + `targets_total=2` + `reason=completed` → **schema 接受且 validator CLI `ok=true`**；可把「真实缺失的第二个目标」藏在重复项背后 → 漏停伪装成 completed。载荷 `recheck4/r4_view_duplicate_target_ids.json`。 |
| **R4-C** | **HARD** | NEW-HOLE | `state=terminal` 内嵌 terminal `confirmed_at(.100) < terminal_at(.400)`：**schema 接受且 validator CLI `ok=true`**（`time_order_errors` 对 `kind=="state"` 直接 `return []`）；视图仍报 `integrity=verified`/`confirmed=true` → 把 corrupt 当 verified（§5.4 应 `TX_VERIFY_FAILED`+`unavailable`）。载荷 `recheck4/r4_state_terminal_time_order.json`。 |
| **R4-E** | **HARD（集成）** | NEW-HOLE | `session_state_view.definitions.terminal_view` 是**绝对 https `$ref`**；裸 `Draft7Validator(schema)`（未注入 Registry）会触发**远程抓取并挂起**（本机 8s 子进程 timeout；早前 >120s 未返回），**既非抛异常、也非静默放行**。风险：① 调用方把 timeout/异常吞成 pass → fail-open；② URL 可达时拉取外部 schema（供应链）。文件 `schema/session_state_view.schema.json`。 |
| R4-B | SOFT | BOUNDARY | `targets` 全 confirmed 但计数 `confirmed/failed/missing=0`：**schema 接受**（计数不校验），**validator 拒绝**（`counters (0,0,0) != derived (2,0,0)`，CLI `rc=1`）。D6 已知残余；仅 schema 的下游会放过。载荷 `recheck4/r4_view_targets_confirmed_counts_zero.json`。 |
| R4-F | SOFT | NEW-FINDING | `TerminalView.scope.targets[]`（id+status）与 `TerminalTransaction.scope_snapshot.resolved_targets`（id 集）是**意图 vs 结果**两种形状；本身合理，但**无跨对象一致性检查**（id 集/digest/计数互验），且 view 侧无 id 唯一性。建议：view 加 `uniqueItems`+id 去重；INT 增 `set(view.targets.id) ⊆ set(txn.resolved_targets) ∪ late_targets` 与 digest 对账。 |
| R3-A | SOFT（遗留） | STILL-OPEN | `terminal_view.x-numeric-invariants` 的 `cascade.complete == (failed==0 && missing==0)` 仍与合法 `stopping_state_view`（pending, complete=false, failed/missing=0）冲突，且当前校验器未实现该式（以 `targets` 规则替代）。注解应删除或改为单向量 `complete ⇒ failed==0 ∧ missing==0`。 |

## C. 1a 结论（单独明确）

- **裸 `Draft7Validator(session_state_view).is_valid(parent_state_view)`（无 registry）= 挂起/远程抓取**（8s 子进程 timeout；早前 >120s 未返回）。**不是抛异常，也不是静默放行。**
- 因此：**默认不是 fail-open，而是 fail-stop/挂死**；但存在两条 fail-open 通道——① 调用方把超时/异常吞成 pass；② `https://eureka.agent/...` 可达时拉取外部 schema。
- 结论：**外部依赖型 HARD（集成）**。BP/IS/INT 必须使用 `validate_contract.validate_payload`（本地 Registry）；或在 schema 中改为同文档内联/相对 `$ref`，消除远程抓取。

## D. 合法示例 / 误伤 / 其余

- 草案 10 示例：**10/10 schema + validate_payload 双通过**（无误伤）。
- 第四轮合法正例 `r4_view_interrupted_all_confirmed_legal.json`：schema+validator 均通过。
- 负对照 4/4 仍被 schema 拒绝；retryable 20/20。
- `r4_view_targets_confirmed_counts_zero`：validator 正确拒绝（fail-closed）；仅 schema 放行（R4-B）。

## E. 第四轮结论

- 11 根因 HARD：**全部关闭**（10 schema + 2 validator；H-ERR-1/2 同根因）。
- **新 HARD 3**：R4-A（targets id 重复）、R4-C（state 时序未校验）、R4-E（外部 `$ref` 挂起/fail-open 通道）。
- 新 SOFT 2（R4-B、R4-F）+ 遗留 SOFT 1（R3-A）。
- **三值：`FAIL`**。**本审计不冻结契约、不宣称 TX-1 / TX / F701-a 闭合。**

---

# 复核轮 4 / 第五轮（终态 · 2026-11-15）

> 证据：本叶 `holes_check.py` 经 F40 → `review/B/evidence/recheck5/**`（run `20261115T082459Z_24808`，`status=PASS`）；
> 草案测试独立复跑 → `review/B/evidence/recheck5-draft/**`（run `20261115T082507Z_15008`，`status=PASS`，RED 11/11 + GREEN 19/19；invalid fixture 29）。
> 器械自检 SC-1..SC-6 全过；合法示例 10/10 schema+validator 双通过；负对照 4/4；retryable 20/20；CLI 9/9 预期一致。

## A. 15 根因 HARD（16 载荷）逐项

| 结果 | 数量 | 项 |
|---|---|---|
| **FIXED（schema 拒）** | **12** | H-EV-2、H-SS-1、H-SS-2、H-ERR-1、H-ERR-2、R2-6、R2-7、R3-2、R3-3、R3-4、R4-A1（同 id 同 status，`uniqueItems`）、R4-E（URN 裸 `$ref` fail-stop） |
| **FIXED_SEMANTIC（validator CLI 拒）** | **4** | R2-8、R3-5、R4-A2（同 id 不同 status，id 唯一性）、R4-C（state 内嵌时间序） |
| STILL-OPEN | **0** | — |
| **根因合计** | **15/15 关闭** | 16 载荷（R4-A 两变体） |

- R4-A：同 id 同 status → `uniqueItems` schema 拒；同 id 不同 status → `uniqueItems` 不命中（对象不同），validator `ids not unique` 拒 → **两形态均拦**。
- R4-C：state 内嵌 `confirmed_at<terminal_at` → schema 接受、validator 递归 `time_order_errors("state")` 拒（CLI `rc=1`）。
- R4-E：URN 裸 `$ref` → `_WrappedReferencingError: Unresolvable`（本叶 0.0009s；独立方实测 37ms），**快速 fail-stop，不挂起**。
  - 精确性补充：jsonschema 确实会调用一次 `urlopen("urn:...")`（remote-retrieve 警告路径），但 `urn:` 无 handler，**本地立即失败，无实际 socket/HTTP 网络 I/O**；「无远程请求」在 I/O 意义上成立，「无 urlopen 调用」不成立。
  - 空 `Registry()` → 同样抛 `Unresolvable`（零网络）；**同 URN 但内容为 `{"type":"object"}` 的「错误 registry」→ 静默放过**（连真实 schema 拒绝的载荷也放行）→ 配置性 fail-open 入口（SOFT，见下）。

## B. 第五轮新洞搜

| 项 | 结果 | 判定 |
|---|---|---|
| **a1 同 id 同 status** | schema 拒（`uniqueItems:true`，`non-unique elements`）；CLI 拒 | **无缺口** |
| **a2 同 id 不同 status** | schema **接受**（对象非 identical，`uniqueItems` 不命中）；CLI 拒（`ids not unique`） | **SOFT**（仅 schema 的下游会放过；validator 拦） |
| **b 空/错误 registry** | 空 → 抛 `Unresolvable`（fail-stop）；**同 URN 错内容 → 静默放过** | **SOFT（配置）**：下游不得自建任意 registry；必须用 `validate_contract` 的 7 资源 registry |
| **c status=none + 非空时间** | schema 拒（`accepted_at/terminal_at` 必须 null）；CLI 拒 | **无缺口** |
| **R3-A 注解自洽** | `confirmed + failed=1 + complete=true + policy=none` → schema+CLI **接受**；但被 `status=confirmed ⇒ complete == (failed==0 ∧ missing==0)` **判定违反**（注解未被 validator 执行） | **STILL-OPEN（SOFT）** |

- R3-A 说明：原「`complete == (failed==0 ∧ missing==0)`」与合法 `stopping_state_view`（pending, complete=false, failed/missing=0）的冲突**已消除**（前件限 `status=confirmed`）。但新注解仍是**纸面契约**：`validate_contract._view_scope_errors` 未实现该 biconditional；且它把 `complete`（全目标有结论）与「无 failed/missing」混同——载荷 `r5_view_confirmed_failed_complete_legal.json`（policy=none、1 confirmed + 1 failed、complete=true）被 CLI 接受，却违反该注解。建议二选一：① validator 实现该式；② 把注解改为与 validator 一致的 `complete ⇒ 无 pending`（`failed` 目标也是「有结论」）。

## C. 合法示例 / 其余

- 草案 10 示例：**10/10 schema + validate_payload 双通过**（含 `parent_state_view` / `stopping_state_view`）。
- 负对照 4/4 拒绝；retryable 20/20；CLI 9/9 与预期一致。
- 第四轮合法正例 `r4_view_interrupted_all_confirmed_legal` 仍通过。

## D. 终态结论

- **15 根因 HARD：全部关闭**（12 schema + 4 validator；含 R4-A 两变体、R4-C、R4-E）。
- **新 HARD：0**（按本叶 HARD 定义：允许未确认当确认 / 第二真相 / 假完成）。
- 残余 **SOFT 4**：R3-A（注解未执行/语义混同）、R5-a2（同 id 不同 status 仅 validator 拦）、错误 registry（配置性 fail-open）、R4-F（view/txn 双形状无跨对象对账，上轮遗留）。
- **终态三值：`PASS`**（15 根因 HARD 全关、无新 HARD、合法示例无误伤）。
  - 分歧登记：独立复核方把 R3-A 载荷判 **HARD**（理由：schema+CLI 均放过一个违反 schema 自载不变量的载荷）。本叶按 HARD 定义判 **SOFT**（该载荷在 `targets[].status=failed`/`failed=1` 明示失败，不是把未确认当确认）。若团队采用「声明即约束、注解不执行即 HARD」口径，则唯一阻塞项为 R3-A。
- **本审计不冻结契约、不宣称 TX-1 / TX / F701-a 闭合。**
