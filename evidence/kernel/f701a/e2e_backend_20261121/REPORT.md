# F701-a 端到端后端修复 — 实证报告（核→桥→主进程 root 读取链）

> 角色：F701-a 端到端后端修复 lead（general，中层/叶混合）。栈 dev-77：kernel 23349 / bridge 8788 / vite 5250 / CDP 9410。人类 Cherry 23333 未碰；共享 23336/8770/8779 未碰。
> 纪律：G0-zero-mask-meta-discipline-ritual（lelouch）→ popper-sword → popper-sword-coding（先布探针后判定、红归因锚三件套、不得把探测候选写成结论）。
> 状态：**未做代码改动**。两条根因均为**设计/契约分叉**（kernel 侧数据面缺口 + 冻结契约不变量），按任务第 7 条返回**闸门包**，不自行放宽契约/不伪造字段/不重启 kernel。
> 证据目录：`test_reports/f701a/e2e_backend_20261121/`（本文件 + `evidence.json` + `evidence_contrast.json` + `unittest_terminal_adapter/`）。

---

## 0. 直接回答

1. **桥 `/api/session/:id/state` 503 的根因不是 shape 小 bug，而是核↔冻结契约的数据面缺口**：运行中的 prokaryon 核把 `session.terminal` 事件写成**遗留形状**（211/211 全为遗留、0 条含 `transaction_id`），而 `u0_kernel_adapter._tx_state_from_compat` 为 `state=terminal` 重建 V2 `TerminalView` 时**要求 V2 必需字段**（`transaction_id/terminal_id/idempotency_key/cause/forced/scope_*/cascade_*/accepted_at/terminal_at/committed_at/confirmed_at/lease_id`）。字段不存在 → 适配层 `TX_UNAVAILABLE` → 桥映射 503 `EUREKA_NOT_READY`。这是**有意的 fail-closed**，已被 `test_u0_terminal_adapter.py::green_compat_raw`（断言 `TX_UNAVAILABLE`）钉死。
   - 结论：**不能在桥/适配层把它“修成 200 confirmed”**——那需要伪造 V2 字段或放宽 `public/schema/terminal/*` 冻结契约（违反“不得放宽契约到假绿”）。→ **设计分叉，闸门**。
2. **`state=terminal` 在冻结契约下不是“可选”**：`public/schema/terminal/session_state_view.schema.json` 的 `allOf` 规定 `state=terminal ⟹ terminal.status=confirmed ∧ integrity=verified ∧ terminal_confirmed=true`；而 `source=bridge_compat ⟹ terminal_confirmed=false`。二者互斥 ⇒ 遗留终止**无法**合法表达为 `state=terminal`。
3. **root 读取链 502 的根因分两层**：(a) 核**重启后**运行态会话丢失（durable 事件仍在 truth DB，核 `_sessions` 无该会话→ `/session/:id`、`/state`、`/message` 全 404）；(b) 桥 `/message` 路由把**上游 404 映射成 502**（`_handle_fetch_session_messages` 只捕获 `KernelShapeError`，其余异常落到 `_dispatch→error_status(KernelConnectionError)=502`），而主进程 `fetchKernelSessionMessages` 对**任何**非 2xx 都归 `fetch-error` → UI「读取失败」。桥 502-on-404 亦被 `test_u0_bridge_errors.py::test_g2_unknown_session_maps_502` 钉死为**有意行为**。
4. **可持久化/恢复能力其实存在但未接线**：prokaryon 核提供 `POST /session/adopt`（`session/execution.py:1374 adopt_session`，从 durable 账本重建会话）；桥/适配层/cherry 主进程**均未调用**。是否“读路径自动 adopt 复活会话”是**架构/通道决策**（读是否带写副作用、lease 重新获取），按 AGENTS §4.11 属奠基性权衡 → **闸门**。
5. **不属于桥可修范围的部分**：UI「fetch-error → 真实可判状态」需要主进程 `EurekaAgentService.ts`（cherry 受控写面，F701-a 未获授权）+ 渲染层（任务禁改）。→ **闸门**。

---

## 1. 复现（活会话，真实核/桥）

复现脚本：`C:\Users\jopsa\AppData\Local\Temp\opencode\f701a_capture.py`（本次已运行并落 `evidence.json`）。

### 1.1 终止会话 `/state`：核 200 → 桥 503

```
POST http://127.0.0.1:8788/api/session            {"agent":"eureka"}            -> 200
POST http://127.0.0.1:8788/api/session/<sid>/prompt {"prompt":{"text":"reply with the single word: ok"}} -> 200
GET  http://127.0.0.1:23349/session/<sid>/state                                 -> 200
       {"state":"terminal","version":2,"seq":5,"terminal_reason":"completed",
        "terminal_event_id":"evt_...","terminal_transaction_id":null,
        "terminal_accepted_at":null,"run_start_seq":0,...}
GET  http://127.0.0.1:8788/api/session/<sid>/state                              -> 503
       {"error":{"name":"BridgeNativeError","code":"EUREKA_NOT_READY",
                 "message":"TX_UNAVAILABLE: terminal event 缺少 V2 必需字段:
                   ['transaction_id','terminal_id','idempotency_key','cause','forced',
                    'scope_kind','scope_digest','cascade_policy','cascade_ordering',
                    'accepted_at','terminal_at','committed_at','confirmed_at','lease_id']",
                 "retryable":true,"tx_code":"TX_UNAVAILABLE"}}
```

**注意**：R17 记录里“桥 body 空”是**手法假象**——`r17_ui_falsify/_harness/r17f_lib.py:http_json` 在 `HTTPError` 分支只回 `{"code":"ERR",...}`，从不设 `body`，故 `body` 恒为 `""`。桥实际返回**有结构化 JSON body**（上面原文）。

### 1.2 对照：idle 会话 `/state`：核 200 → 桥 200

```
kernel /session/<sid>/state -> 200 {"state":"idle",...,"run_start_seq":0}
bridge /api/session/<sid>/state -> 200 {"state":"idle","terminal":{"status":"none"},...,"run_start_seq":null}
```

⇒ 失败是**终止态专属**（V2 终止数据缺口），不是 `/state` 路由整体故障、不是 idle/running 形状问题。

### 1.3 root 读取链：核重启前 200，重启后 404/502

| 会话状态 | 核 `/session/<id>` | 核 `/state` | 核 `/message` | 桥 `/message` | 桥 `/state` |
|---|---|---|---|---|---|
| **活会话（终止，核未重启）** | 200 | 200 | 200 | **200** | **503** |
| **durable-only（核已重启）** | 404 | 404 | 404 | **502** | 404 |

⇒ (a) 活会话 `/message` 可读（root 详情只在“核重启后”坏）；(b) 桥把核 404 的 `/message` 抬成 **502**（掩盖了“会话不在运行态”这一可判事实）。

---

## 2. 核数据面实证（关键判据）

扫描 truth DB `test_reports/r17/arms/clean/kernel-data-77/truth_eureka.db`：

```
total session.terminal events      = 212
enriched (含 transaction_id)        = 0
legacy_shape                       = 212
sample legacy event.data:
  {"error_code":null,"error_details":null,"failed_shard_id":null,"fencing_token":2,
   "final_message_id":"msg_...","interrupt_id":null,"reason":"completed",
   "session_id":"ses_...","terminal_id":null,"terminal_seq":8}
V2 必需但样例外缺失:
  accepted_at, cascade_ordering, cascade_policy, cause, committed_at, confirmed_at,
  forced, idempotency_key, lease_id, scope_digest, scope_kind, terminal_at, transaction_id
```

核的**产生端**（prokaryon 模块，非本次可改面）：
- `modules/模块i_EurekaProkaryon/session/event_port.py:242-265` `request_terminal()` 只写 `{reason, interrupt_id, final_message_id, failed_shard_id, error_code, error_details}`（+ 网关补 `terminal_id/terminal_seq/fencing_token`）。
- `session/execution.py:1420-1458` `SessionState(...)` 只还原 `terminal_reason/terminal_event_id/run_start_seq/...`；`/state`（`router.py:106-135`）只有 `terminal_transaction_id/terminal_accepted_at`（本核均为 null）。
- 结论：**核当前根本不产生 V2 终止事务生命周期数据**（transaction/accept/commit/confirm 四时相、scope/cascade、lease_id 等）。适配层若要 `confirmed` 视图，只能伪造。

---

## 3. 适配层/桥/契约的判据落点（红归因锚）

```yaml
red_attribution_anchor:
  defect_stack:
    - "u0_kernel_adapter.py:3669 _tx_terminal_event_from_raw -> line 3744-3746 raise TX_UNAVAILABLE('terminal event 缺少 V2 必需字段: ...')"
    - "u0_kernel_adapter.py:4297 _tx_state_from_compat -> line 4332 _tx_find_terminal_event -> 4333 _tx_terminal_view_from_event -> 3873 _tx_terminal_event_from_raw"
    - "u0_http_bridge.py:4020 _bp2_map_upstream_error: TerminationError(TX_UNAVAILABLE) -> 503 EUREKA_NOT_READY (line 4042-4043)"
  log_line:
    - "bridge_logs/bridge.log 17:13:49,290 kernel GET /session/ses_llp7.../state -> 200; 17:13:49,826 bridge GET /api/session/ses_llp7.../state -> 503 (同一请求内核 200、桥 503)"
  state_snapshot:
    - "真值: 核 /state=terminal completed, terminal_event_id=evt_..., run_start_seq=0"
    - "缺: 212/212 terminal 事件无 transaction_id 等 V2 字段"
  attribution_argument:
    - "红来自『核只产生遗留终止事件』与『适配层要求 V2 终止事件』的契约缺口（event_port.py:242-265 产 vs u0_kernel_adapter.py:3727-3746 求），非桥路由缺陷、非请求形状、非网络异常。"
```

归因二次验证（独立视角自问）：
- 是否可能是桥“临时不可用/超时”？否——同一请求内核子请求确为 200，且错误文本逐字指向字段缺失。
- 是否可能是 `/api/event` replay 取错帧/信封错位？否——缺失字段集合与 durable 事件 `data` 的遗留形状逐项吻合；且 `_tx_terminal_event_from_raw` 已把 `data`+顶层字段合并仍缺。
- 是否可能是“核新会话尚未 flush”？否——212/212 历史终止事件均遗留形状，非时序竞态。

---

## 4. 冻结契约（`public/schema/terminal/`，只读引用，未改）

- `session_state_view.schema.json`（1.1.0 已落盘）`allOf`：
  - `state=terminal ⟹ active=false ∧ terminal_confirmed=true ∧ terminal.status=confirmed ∧ terminal.integrity=verified ∧ terminal.confirmed=true`
  - `source=bridge_compat ⟹ terminal_confirmed=false`
  - ⇒ 遗留终止**不能**合法表示成 `state=terminal`（confirmed 与 bridge_compat 互斥）。
- `terminal_event.schema.json`（草案 V2 待批）：`required` 含全部 V2 字段；present 核事件仅满足 `event_id/aggregate_id/seq/type/reason/error_code/fencing_token`。
- `terminal_view.schema.json`：`status=confirmed` 时 `transaction_id/terminal_id/terminal_event_id/reason/accepted_at/terminal_at/confirmed_at/seq/fencing_token` 均不得为 null（适配层 `_tx_validate_terminal_view:4078-4097` 同源）。

---

## 5. 为什么“没有安全 GREEN”（是否可改桥/适配层）

| 候选修法 | 是否可接受 | 结论 |
|---|---|---|
| 把遗留事件投影成 `status=confirmed/integrity=verified` | ❌ | 需伪造 `transaction_id/terminal_id/cause/scope_*/四时相/lease_id`；违反“不得伪造/不得放宽契约到假绿”；且违反 `session_state_view` 的 confirmed 不变量 |
| 把终止态降级为 `state=unavailable`（200 + reason） | ⚠️ 语义变更 | 虽 fail-closed、契约合法，但：① 改变 `/state` 终止语义（消费侧失去终止信息）；② 打破 `green_compat_raw`（钉 `TX_UNAVAILABLE`）；③ 属语义分叉，需人类裁决，不宜自行 |
| 桥对 `legacy terminal` 直接 200 `state=terminal` 但字段 null | ❌ | 不符合冻结 schema（required 非 null），等同假绿 |
| 桥 `/message` 404 改判 404（不再 502） | ⚠️ | 更“真”，但被 `test_u0_bridge_errors.py::test_g2_unknown_session_maps_502` 明确钉为**有意 502**；且主进程对任意非 2xx 仍归 `fetch-error`，**不改变 UI 结果**；改测试=放宽既有契约，需裁决 |

⇒ 结论：D 组（桥 state 终止 503）与 C 组 UI 侧（fetch-error→可判状态）均**不是**可在桥/适配层安全闭环的缺陷，属于**设计/契约分叉**。

---

## 6. 基线测试（不可当修复证据，仅证明“当前 lafail-closed 是有意设计”）

```
modules/模块0_核适配层$ python test_u0_terminal_adapter.py --out test_reports/f701a/e2e_backend_20261121/unittest_terminal_adapter
  -> {"verdict":"PASS","red":"31/31","green":"34/34"}   # 含 green_compat_raw（缺 V2 字段必须 TX_UNAVAILABLE）
modules/模块0_核适配层$ python -m unittest test_u0_bridge_errors -v
  -> Ran 7 tests ... OK                                 # 含 test_g2_unknown_session_maps_502（钉 404->502）
modules/模块0_核适配层$ python -m unittest test_u0_bridge_terminal_routes -v
  -> Ran 31 tests ... FAILED (failures=1)
     失败: test_green_no_bridge_aggregation_or_aep (assertEqual(0, request_count("/session")) got 1)
     该失败单测独跑亦复现 => **基线既存**，与本次任务无关（bridge 对 /session 的额外调用来源待查，非 state/message 链路）
```

---

## 7. 剩余风险

1. 核 guardian 频繁重启（本次观察 pid 24184→33968→21416→31420），会话运行态随重启丢失；durable 事件在 truth DB 存活。这是 C 组失败的**持续触发条件**。
2. `run_start_seq`：idle 会话桥返回 `null` 而核 `/state.run_start_seq=0`（桥只用内存 `_bp4` map，不回读核值）。契约诚实（null=unknown），但与核真值不一致；属 W17 次要投影缺口。
3. 桥 `/message` 404→502 与 `test_g2_unknown_session_maps_502` 强绑定；任何“让 404 可判”的修法需同步改该测试（须论证非放宽）。
4. `test_green_no_bridge_aggregation_or_aep` 基线失败——需在后续支线确认是否新回归（本次无代码改动，非本次引入）。

---

## 8. 复算命令

```powershell
# 1) 终止态 503 复现（活会话）
& "D:\miniconda3\python.exe" "C:\Users\jopsa\AppData\Local\Temp\opencode\f701a_capture.py"
# 2) truth DB 终止事件形状扫描
& "D:\miniconda3\python.exe" "C:\Users\jopsa\AppData\Local\Temp\opencode\f701a_scan.py"
# 3) 基线单测
cd "D:\eureka_agent\modules\模块0_核适配层"
& "D:\miniconda3\python.exe" test_u0_terminal_adapter.py --out <dir>
& "D:\miniconda3\python.exe" -m unittest test_u0_bridge_errors -v
```
