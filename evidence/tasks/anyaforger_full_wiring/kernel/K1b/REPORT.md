# K1b · 读模型投影/回滚契约对齐 报告

> 叶：K1b（anyaforger-full-wiring 内核分支）｜叶自评，不宣称组级/全局闭合（最终验收归 group lead / V1 / 人类）。
> 变更档：`.trae/documents/20261215_模块i_K1b读模型投影契约对齐.md`（status: 已完成）。
> 冻结核对：四锚 `.eureka/.anchors/specs/anyaforger-full-wiring/{spec,topology,tasks,checklist}.md` 已读；组级契约 `test_reports/anyaforger_full_wiring/kernel/GROUP_PACK.md` 已读；M1 `REPORT.md` 已读；audit C/D 相关段已读。

## 一、改动文件与 hash 前后

| 文件 | 类型 | sha256 前 | sha256 后 |
|---|---|---|---|
| `modules/模块i_EurekaProkaryon/readmodel/projector.py` | 改 | `05bbdf3fb59d89bd85f62bc76e7727f99a87e8a80e3793c6a171f8b320f95ec6` | `a55e08a6733e768a3eae7023af6ea044b46df9b7691a13c249ceefceadd66a71` |
| `modules/模块i_EurekaProkaryon/readmodel/query.py` | 改 | `142ca7a629aeb55d07198378ff2a43564a668f37ff2552dd2a76de498d9a2d7c` | `76bce7a1840eb2f453a0be9f033c3f21acd292f83cbdd0f6751c3e48a0d515fc` |
| `modules/模块i_EurekaProkaryon/event/rewind.py` | 改 | `5a517e43e71ca7faabcfe63f1cd0652e494f0396173e9fc02bebb9c028fab26e` | `0e8648833139283b6670ec06b8419d8ae6f131bba5455d9d3001941d3cc3becf` |
| `modules/模块i_EurekaProkaryon/event/store.py` | 改 | `ff499a1784cfcd3af1b8d88392fe0ce5ba3851d1b598509b2782b104d99d1441` | `89cdcf0dcc45323973badcbf13c0a97278d4d4212f37df9390634e62a8ec8d4c` |
| `modules/模块i_EurekaProkaryon/event/port.py` | 改（追加批） | `ef873ef50e827ec3cbf7e79619bcf3784f6c8f482573a80b2e49a2f20a66a82f` | `018227c5b60348786f1f19fc44ac688aca5f27031368f496974c4175a230c2b2` |
| `modules/模块i_EurekaProkaryon/event/gateway.py` | 改（追加批） | `cce3e5e2eb89b54722c53a4f3bdabf12c8505ec47357a6faa455b65cd2744757` | `36058a59cb70d5c60401ca44efb5b642002ceb2e04879b8aa23b11e1c5d493d9` |
| `modules/模块i_EurekaProkaryon/readmodel/test_k1b_contract_alignment.py` | 新 | — | `8b244e0badc0a1a44da5cc62f36a5cf357f2b186eb77a5a7c765f9f17cab1176` |
| `modules/模块i_EurekaProkaryon/event/test_k1b_envelope_contract.py` | 新 | — | `24a453f1938d6beac82abda836e8c0f4f6fecd7769f59726c0e6c988987ab370` |
| `.trae/documents/20261215_模块i_K1b读模型投影契约对齐.md` | 新 | — | `9651ea9f55c96200aecf80c8a25f62a3f9acf1556ec72a0e7bdff4959e8e373c`（最终结果追加后以当前文件为准） |

写面核对：仅改 K1b 写面（`readmodel/{projector,query}.py` + `readmodel/test_*`；`event/{rewind,store}.py` + `event/test_*`）与变更档/报告；未触碰 `session/execution.py`、`session/router.py`、`session/http_api.py`、`session/state_axes_shadow.py`、`session/activation.py`、`public/**`、cherry、`.eureka/**`、`.opencode/**`、`.trae/rules/**`、根 `AGENTS.md`、活栈。

## 二、验收自检（逐项 + file:line + 测试）

### 1. 四轴 reducer/投影对齐（session_lifecycle 2.0.0 / rm_session_columns 1.2.0 / session_state_view 1.4.0）
- `projector.py`
  - `RM_SESSION_AXES_COLUMNS` / `RM_DDL`：`run_start_seq INTEGER NOT NULL DEFAULT 0`、`terminal_locked`/`terminal_resumable` CHECK 0/1（`projector.py:151-159`、`:174-181`）。
  - `_on_session_status`：`busy|running → state=busy/lifecycle=running`，`idle → starting/idle`；idle 禁 liveness、suspend_kind 仅 suspended、terminal_locked 单调守卫（`projector.py:1387-1500`）。
  - `_on_state_changed` / `_on_terminal` 终态锁存 + `_terminal_resumable_cell` 三态（`projector.py:1310-1385`、`:2064-2139`、`:2355-2377`）。
  - `_open_new_run_for_user_message`：新 run `run_id+1`/解锁/清终态轴；`run_start_seq` 取当前 run `rm_terminal.terminal_seq`（回退 `rm_session.seq`）= 上一终态事件 seq（`projector.py:1619-1657`）。
  - 旧 run 迟到 terminal：显式 `run_id != current` → `rm_terminal_quarantine`，不改 `rm_session`（`projector.py:2087-2116`、`:2142-2158`）。
- `query.py`：`list_sessions`/`get_state` additive 输出 `run_id`/`run_start_seq`；旧库缺列/NULL → `0`（`query.py:170-213`、`:260-268`、`:390-393`）。
- `session_state_view 1.4.0` 一致性：读模型 `get_state` → view 载荷（含 `run_id=rs<run_start_seq>`、top-level 轴 + `axes`）经 Draft-07 + terminal_view 1.2.0 校验通过（测试 `test_readmodel_state_maps_to_valid_session_state_view_1_4_0`）。
- 测试：`readmodel/test_k1b_contract_alignment.py`（`test_rm_session_columns_validator_accepts_projected_rows`、`test_readmodel_state_maps_to_valid_session_state_view_1_4_0` 等）。

### 2. `rm_session.run_start_seq`（DDL/迁移/INSERT/UPDATE/读取）
- DDL/INSERT：`projector.py:157,178,1294-1307`；新 run UPDATE：`projector.py:1641-1650`；migration `_ensure_session_axes_columns` + `run_start_seq NULL→0`（`projector.py:2413-2416`、`:2511-2513`）。
- 读取：`query.py:175,210,265,390-393`（缺列/NULL 按 0 解释）。
- 边界语义与 `event/store.py` `event_run_terminal.run_start_seq`（`store.py:798-813`）同源（上一 session.terminal seq；run 1=0）；载荷 `run_opener_seq` 为开 run 的 `message.user` seq（`session/event_port.py` 发射，schema 1.4.0 `x-run-start-seq-mapping`），二者区分并在 projector 以 `rm_terminal.terminal_seq` 落边界。
- 测试：`test_rm_session_run_start_seq_ddl_contract`、`test_run_start_seq_new_run_boundary_and_query_read`、`test_run_start_seq_boundary_uses_terminal_event_not_late_locked_status`、`test_migration_adds_run_start_seq_default_zero_and_is_idempotent`、`test_query_reads_missing_run_start_seq_as_zero_on_legacy_db`。

### 3. `rm_terminal` 实际 7 列 + `rm_terminal_quarantine` 6 列契约测试
- `rm_terminal` 2.0.0：DDL `projector.py:206-215` / `_RM_TERMINAL_DDL:250-261`，INSERT `projector.py:2100-2113`；7 列 `session_id/run_id/reason/terminal_seq/terminal_event_id/interrupt_id/final_message_id`；PK `(session_id, run_id)`；不含 `resumable/error_code/fencing_token`。
- `rm_terminal_quarantine` 1.0.0：DDL `projector.py:237-245`，INSERT `_quarantine_terminal` `projector.py:2142-2158`；6 列 + PK `(session_id, terminal_event_id)` + `ON CONFLICT DO NOTHING` 幂等。
- 测试：`test_rm_terminal_ddl_and_insert_contract_7_columns`（列集/PK/值/同 run 首义胜幂等/新 run 第二行）、`test_rm_terminal_quarantine_ddl_and_insert_contract_6_columns`（列集/PK/值/当前 run 不被误锁/重复插入幂等）。

### 4. `terminal_resumable` legacy null 不压扁 + 与现有测试协调
- 修正：`projector._terminal_resumable_cell`（`projector.py:2355-2377`）——interrupted 显式 bool→0/1；缺省/None→NULL（不再 G12 默认 0）；非 interrupted→NULL；显式非 bool→`PROJECTION_BAD_PAYLOAD`。`_on_state_changed`/`_on_terminal` 共用（`:1362`、`:2082`）。
- 迁移：`_classify_terminal_resumable` 显式 bool 优先（`projector.py:2683-2695`），legacy 无显式值仍按 cause 回填（现有 `test_mod17_axes_reducer` 用例保持通过），无法判定保持 NULL。
- rewind 同步：`_derive_session_axes` 缺 resumable → None（不再默认 1，`rewind.py:306-332`）。
- 现有测试协调：检索确认无现有断言要求「缺 resumable→0/1」；`test_mod17_session_status_projection` 的 legacy interrupted（缺 resumable）现投影 NULL 仍通过；原有迁移矛盾行 NULL/ cause 回填用例全绿。新增 `test_terminal_resumable_tristate_and_legacy_null_not_flattened`（true/false/missing/None + completed/failed 携带 resumable 仍 NULL）、`test_interrupted_non_bool_resumable_rejected`。
- 新 run/resume/迁移规则检查：`_open_new_run_for_user_message` 清 `terminal_resumable=NULL`（`projector.py:1644-1645`）；migration 矛盾行保持 NULL（`:2463-2475,2490-2493`）；status 终态守卫不回退（`:1472-1478`）。

### 5. `event_envelope` 1.4.0 消费/契约测试
- Schema 契约测试：`event/test_k1b_envelope_contract.py::test_event_envelope_1_4_0_session_status_contract`（busy/idle 合法；idle+liveness、suspended 缺 suspend_kind、active+suspend_kind、缺 status/非法 status 拒；`running` event_envelope 兼容读但 session_lifecycle 写者 payload 拒）、`test_event_envelope_1_4_0_session_terminal_data_contract`（run_id/resumable/run_opener_seq 合法/非法；lifecycle payload interrupted 缺 resumable 拒）。
- `event/store.py` 写前校验：
  - `session.status`：`_assert_session_status_contract`（`store.py:250-291`），append 调用（`:730`）；`busy|idle` 才可写、`running` 写者拒、liveness/suspend_kind 枚举与联动约束。
  - `session.terminal` optional 字段：`_assert_terminal_optional_fields`（`store.py:293-303`），append 调用（`:737`）；`run_id`/`terminal_seq`/`run_opener_seq` 非 bool 整数 ≥0。
  - `EventStore.terminal(run_opener_seq=...)` 落账形参（`store.py:862,883-886,905-906`）。
  - legacy 兼容：`interrupted` 缺 `resumable` 仍允许落账（不落键；读模型保真 NULL，`store.py:231-247` 注释 + `test_store_terminal_persists_run_opener_seq_and_resumable` 覆盖）。
- 测试：`test_store_appends_valid_session_status_roundtrip`、`test_store_rejects_invalid_session_status_payload[9 例]`、`test_store_terminal_persists_run_opener_seq_and_resumable`、`test_store_rejects_bad_session_terminal_optional_fields[9 例]`、`test_store_terminal_rejects_bad_run_opener_seq_argument`。

### 6. rewind ↔ projector 对拍
- 同源对齐：`rewind.py:244-348` `_derive_session_axes`（compaction opener 跳过、run_start_seq 边界、resumable 缺省 NULL、terminal_seq 载荷优先）；`_recompute_rm_session` 更新/补插 `run_start_seq`（`:350-485`，旧库无该列保持兼容）；`_recompute_rm_terminal` terminal_seq 载荷优先（`:174-247`）。
- 对拍测试：
  - `test_rewind_derive_axes_matches_projector[5 场景]`：interrupted_true / interrupted_legacy_missing / compaction_opener_ignored / resume_with_late_locked_status / old_run_terminal_quarantined（比较 `state/lifecycle/liveness/suspend_kind/run_id/terminal_locked/terminal_resumable/terminal_reason` + `run_start_seq`）。
  - `test_rewind_recomputes_run_start_seq_and_terminal_resumable_parity`（真实 EventStore.rewind → 重算后 rm_session 与新 projector 重放剩余事件逐字段一致）。

### 7. 红先证两跑 + 回归
- RED（改码前同套新测试）：`test_reports/anyaforger_full_wiring/kernel/K1b/red_before_green/RED_pre_fix.log` → **34 failed, 6 passed**（证据：改码前缺 run_start_seq 读取、缺省 resumable 被压 0/1、rewind 漂移、store 不校验等）。
- GREEN（改码后新测试）：`.../red_before_green/GREEN_post_fix.log` → **40 passed, 2 warnings**。
- 全量回归：`.../red_before_green/GREEN_post_fix_full_readmodel_event.log` → **250 passed, 2 warnings**（基线 210 passed + 新 40；无新增失败，既有失败基线 = 0）。
- 追加批（V1 SOFT-1 `run_opener_seq` 透传）：
  - RED（改码前）：`.../red_before_green/RED_run_opener_seq_pre_fix.log` → **2 failed, 2 passed**。
  - GREEN（改码后）：`.../red_before_green/GREEN_run_opener_seq_post_fix.log` → **26 passed**；全量回归 `.../GREEN_post_fix_full_readmodel_event_run_opener.log` → **252 passed, 2 warnings**（原 250 + 新增 2，无新增失败）。
  - 修改：`event/port.py:223-247`（LocalEventStorePort.terminal 透传 `run_opener_seq`）、`event/gateway.py:390-431`（_op_terminal 透传 `data.run_opener_seq`）；测试 `event/test_k1b_envelope_contract.py:336-363`。
- 命令：`python -m pytest modules/模块i_EurekaProkaryon/readmodel modules/模块i_EurekaProkaryon/event -q`。
- 隔离：全部 `tempfile.mkdtemp` 临时 DB；单次运行 ~37s ≤5min；未触碰真实 DB / 活栈；无起停共享核桥/按名杀进程。

## 三、残差 / 待 lead 决定项（闸门包，不越界写）

1. ~~**`run_opener_seq` 生产透传缺口（跨写面）**~~ **已在本分支追加批修复**：`event/port.py::LocalEventStorePort.terminal`（现已透传 `payload.get("run_opener_seq")`，L223-247）与 `event/gateway.py::_op_terminal`（现已透传 `data.get("run_opener_seq")`，L390-431）均已补齐；`HttpEventWritePort.terminal` 原样转发 `dict(data)` 无缺口；红先证两跑日志见 `RED_run_opener_seq_pre_fix.log` / `GREEN_run_opener_seq_post_fix.log`；测试 `test_local_port_terminal_forwards_run_opener_seq`、`test_http_port_gateway_terminal_forwards_run_opener_seq`。未触碰 router/http_api/public/cherry/活栈。
2. **契约文本口径提示（不改 public）**：`event_envelope` `session_terminal_data.x-run-id-compat` 写「legacy 缺失 run_id 按 run=0」，而现有读模型 B′ 语义（`test_l1_terminal_run_identity.py`）是「缺失 run 身份归当前 run」；K1b 维持既有实现与测试（显式 `run_id` 不匹配才隔离）。若需统一口径请 lead 走 s0601/人类裁决；K1b 不越界改 `public/**`。
3. **既有测试基线**：readmodel+event 基线 210 passed（改前/改后一致，无既有失败）。未跑 session 套件（K1a 并行写面隔离，避免读到在飞改动；相关 `session/test_mod17_leaf4_schema_contract.py` 改前已 17 passed）。

## 四、复算命令（封存）

```powershell
$env:PYTHONIOENCODING='utf-8'
python -m pytest modules/模块i_EurekaProkaryon/readmodel/test_k1b_contract_alignment.py modules/模块i_EurekaProkaryon/event/test_k1b_envelope_contract.py -q
python -m pytest modules/模块i_EurekaProkaryon/readmodel modules/模块i_EurekaProkaryon/event -q
```
