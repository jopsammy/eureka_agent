# GB2 Wave3 · 产品查询端点接线 · IMPL 叶交付报告（含 L-1 / L-2 返工）

> 角色：实现叶（IMPL，`u0_http_bridge` 唯一写者，串行）。
> 状态：**未宣称全局闭合**；本报告供 VERIFY 叶独立复验。
> 变更档（rules-6）：`.trae/documents/20261116_模块0_GB2端点接线.md`（s302 四章 + 结果段 + §2.9 锁作用域 + §2.10 真实收据路径）。

## 1. 端点交付

| 族 | method + path | 语义 owner | 执行/数据 owner | 实现落点 |
|---|---|---|---|---|
| undo | `POST /api/session/{sid}/undo` | 模块3 `compile_intent` | 模块14 `ControlServer.undo` | `u0_http_bridge.py:5782` → `u0_gb2_endpoints.handle_ursl:329` |
| recovery | `POST /api/session/{sid}/recovery` | 模块3 `compile_recovery` | 模块14 `ControlServer.recovery` | `u0_http_bridge.py:5786`（共用 `:5790`） |
| idempotency | `GET /api/idempotency` + alias `GET /api/capability/ledger` | 模块3 `capability_keys`（键派生说明） | `u0_capability_ledger.active_rows()`（只读） | `u0_http_bridge.py:6600` → `idempotency_snapshot:490` |
| children | `GET /api/session/{sid}/children` | 桥侧归约（不新增内核端点） | 核 `GET /session`（只读） | `u0_http_bridge.py:6099` → `fetch_children:525` |
| HSG anchor | `GET /api/hsg/anchor`（`on_hold_hsg`） | `u0_hsg_signal.anchor_snapshot`（待 HSG 支线补） | 同左 | `u0_http_bridge.py:6619` → `hsg_anchor_probe:587` |

路由落点：**全部**追加 `_BridgeHandler._BP2_NATIVE_ROUTES`（`u0_http_bridge.py:4958-4971`）；
`_ROUTES` 仍 42 条（`test_u0_blackbox.TestRouteFreeze` 2/2 PASS）。

## 2. L-1 返工：CUI 写锁 = 请求作用域

**修法（时序）**

```
handle_ursl(action, sid, body)
  ├─ get_router()                      # 进程级缓存 UrsLBridgeRouter（不持锁）
  ├─ _drop_scope()                     # 防残留
  ├─ try:   router.handle(...)
  │    ├─ view_provider → _ensure_scope()  → create_runtime(acquire lock) + create_control
  │    │     └─ runtime.write_locked=True → close() → UrslWriteLocked → 200 blocked(write_locked)
  │    ├─ compile_intent / compile_recovery（模块3）
  │    ├─ executor → scope.control.undo/recovery（模块14）
  │    │     └─ result.status == "blocked" → _set_blocked + raise → 桥以执行器载荷覆盖
  │    └─ apply_plan_result → 收据
  └─ finally: _drop_scope() → runtime.close() → journal/storage 关闭 + lock.release()（unlink lock.json）
```

- 幂等：`UrsLBridgeRouter`（含 `ReceiptIndex`）进程级、不持锁；跨实例靠
  `ControlServer._load_executions()` 从 journal 回放 `undo_execution`（`_persist_execution` 写 kind+payload）。
  实测：reset router 后同 intent 第二次 → `status=noop`。
- 互斥：他者持锁时本请求 runtime `read_only` → **在 scope 打开时**判 `write_locked` →
  200 `eureka.undo.blocked/1`（不进入编译/执行，不污染 ReceiptIndex）。

**单测（`TestGb2LockScope`）**

- `test_request_scope_releases_lock_and_second_request_works`
- `test_second_request_after_router_reset_replays_from_journal`
- `test_other_writer_lock_yields_honest_blocked_write_locked`

**红先证两跑**（`red_first.py` 组 `l1_lock`，8 项，全 `red=raised / green=pass`）：

| case | actual |
|---|---|
| `l1.first_status` | 200 |
| `l1.lock_held_after_first` | **False** |
| `l1.second_status` | 200 |
| `l1.lock_held_after_second` | **False** |
| `l1.external_writer_read_only` | **False** |
| `l1.contended_status` | 200 |
| `l1.contended_v` | `eureka.undo.blocked/1` |
| `l1.contended_reason` | `write_locked` |

另：`l1_leak_mutation`（禁用 `_drop_scope`）→ `mutation.l1_leak_detected=True`
（证明「不持锁」判据有区分力，非恒真）。

**请求后 lock.json 实际状态证据**（`lock_state_evidence.json`）：

| 阶段 | exists | holder |
|---|---|---|
| before_request | false | — |
| during_request（`ControlServer.undo` 内观测 1 次） | true | pid=40900（= 本进程） |
| after_request | **false** | — |

`external_writer_write_locked=false`；响应 `200 / eureka.undo.receipt/1 / applied / complete`。

## 3. L-2 返工：真实收据全链

**夹具路径（未伪造语义）**

1. tmp workspace + tmp CUI data dir（`backend="fs"`）
2. `create_runtime(...).checkpoint(trigger_id="gb2-fixture", coverage="complete")` → 真实 checkpoint `{seq:1, root:4f289fd8…151e}`
3. `runtime.close()`（释放写锁）
4. `POST /api/session/<sid>/undo`，intent `scope.kind="checkpoint"` + 真实 `{seq, root}`
5. 桥 `__view_provider` 读 `publisher.dag()` → `compile_intent` → `ControlServer.undo` → `apply_plan_result`

**实际响应（`red_first_result.json` / 适配器 stdout）**

| 字段 | undo | recovery |
|---|---|---|
| status_code | 200 | 200 |
| `v` | `eureka.undo.receipt/1` | `eureka.recovery.receipt/1` |
| `status` | `applied` | `applied` |
| `verdict` | `complete` | `complete` |
| `target` | `{seq:1, root:4f289fd8…151e, coverage:complete}` | （head 后的安全点） |
| executor 调用计数 | 1（`ControlServer.undo`） | 1（`ControlServer.recovery`） |
| lock_held_after | False | False |

recovery **不是 blocked**（夹具下 `compile_recovery(target="last_safe")` 选中完整 coverage 的安全点）；
真实前提缺口（渲染层默认 `turn` 作用域需要的 `TurnRecord` / `ChangeRecord` / session 归属）
已在变更档 §2.10 列表登记（owner 建议 f38/CUI）。

单测：`TestGb2RealReceipt.test_undo_checkpoint_scope_returns_real_receipt` /
`test_recovery_returns_real_receipt`。

## 4. 测试证据（F40 唯一入口）

```
python test_reports/_harness/test_entry_adapter.py \
  --script modules/模块0_核适配层/test_u0_gb2_endpoints.py --case-id gb2-endpoints-unittest \
  --script test_reports/f24gb/gb2_20261116/wave3/red_first.py --case-id gb2-red-first \
  --script test_reports/f24gb/gb2_20261116/wave3/lock_state_probe.py --case-id gb2-lock-state \
  --evidence-dir test_reports/f24gb/gb2_20261116/wave3/adapter_runs/w3-gb2-rework \
  --case-timeout-s 120 --whole-timeout-s 120
```

- 证据：`test_reports/f24gb/gb2_20261116/wave3/adapter_runs/w3-gb2-rework/`（run_id `20261118T115354Z_39900`）
- 六值：`PASS=3 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`，`exit_code=0`，`wall_actual_total=25.374s`
- 单案墙值：13.682s / 6.34s / 5.31s（case 墙 120s，整轮 120s）
- 资源：`avail_min=8506.1MB`（floor 6144）；adapter RSS ≤28.6MB；child RSS ≤77.7MB（limit 1024）；`orphans=[]`
- mem-cleaner：**未使用**
- 单测总数：**28**（原 23 + L-1 3 + L-2 2）；红先证：**RED 82 raised / GREEN 82 pass / failure 0 / pair_ok true**

## 5. 需要闸门裁决 / 契约变更

**无**。未改 `public/**`、`u0_hsg_signal.py`、`u0_http_bridge._ROUTES`、`cherry/**`；
未新增内核端点、未建第二存储；未改模块3/14 语义。

## 6. 新残差（逐条）

1. 渲染层默认 `turn` 作用域仍 `blocked(no_previous_turn)`；需 f38/CUI 提供 per-session `TurnRecord`
   + per-path `ChangeRecord` 投影（真实收据现仅在 `checkpoint` 作用域可证）。
2. 模块3 `UrsLBridgeRouter._execute` 把执行器 `status=blocked` 当异常隔离成伪 partial 收据（模块3 缺陷）。
   桥层已用执行器原样 blocked 覆盖返回（`write_locked` 更在 scope 打开时短路），但该情形仍会在
   进程内 `ReceiptIndex` 留一条 partial（同 key 后续可能 noop 到它）。建议 URSL owner 在 router 内
   对 blocked 走 `BlockedOutcome`（与 orchestrator 一致）。
3. `idempotency.count` = 返回行数（非匹配总数）。
4. children 未按 state 过滤；`f34_hang_guard.children()` 仍调核 `/session/:id/children`（未改 f34）。
5. HSG anchor 数据源 on hold。
6. 未验证：真实工程工作区上的真收据（真实工作区无已发布 checkpoint）；并发压测（互斥语义仅单测覆盖）；
   `_forward_kernel` 去重链仅静态阅读。
7. madoka off 为进程内 patch 验证（未拨真实 UI）。

## 7. 子节点

无（未委派；无嵌套 `task_id`）。
