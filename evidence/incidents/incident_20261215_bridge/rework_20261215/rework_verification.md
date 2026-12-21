# 返修轮验证记录（桥/核 P0 修复叶，2026-12-15）

基线（开工登记，均与任务给定 sha 前12一致；本轮编辑后无 anyaforger 覆盖）：
- bridge `E6C9AD17DAAD` / adapter `7D4CEBE4E152` / http_api `C8CFDD23E33F` / router `99DE67C8311D`

## 1. 红先证（改前）
命令：`python -m pytest modules/模块0_核适配层/test_bridge_global_sse_tail.py -q --tb=short`
结果：**8 failed, 5 passed**（新增 8 项返修用例在旧实现下全红：kernel 输入校验、session tail、bridge 400 回落、warm coalescer、共享 live 游标跨会话断窗、桥下游全局 Last-Event-ID、R2 legacy /event、桥非法游标 400）。

## 2. 绿（改后）
命令：`python -m pytest modules/模块0_核适配层/test_bridge_global_sse_tail.py -q`
结果：**13 passed**（完整日志：`test_bridge_global_sse_tail.log`）。

独立复核脚本适配版（`leaf_va_verify_adapted.py`；case2 适配收集重连后全部帧以区分 gap/history，因为桥现在即时补发 gap 而原脚本会把重连首帧一律当作 history_frame）：
- 结果 JSON：`leaf_va_verify_adapted_result.json`
- `1_kernel_tail_cold`: status=200, mode=tail, history=None, live=0.002s, new_agg_seq=[0,1,2] ✅
- `2_bridge_global`: status=200, cold_history=None, live=0.036s, reconnect=200, reconnect_history=False, gap_event_delivered=True, reconnect_live_delivered=True ✅
- `3_kernel_reconnect_single_session_combos`: c1 mode=tail/history=null; c2 mode=last-event-id, texts=[during-gap, session.created], history_leak=false; unknown_anchor=400; legacy /event still compat-full; session replay seq=[0..4]; tail=banana/after_seq=-2/after_seq=abc -> 400; tail=1+after_seq=0 -> after-seq/first seq=1; session_id+tail=1 -> session-tail; tail=0 cold -> full ✅
- `4_upstream_400_fallback`: texts=[first, after-fallback]; requests 3 (tail -> leid 400 -> tail) ✅
- `5_warm_coalescer_high_cursor`: new_event_delivered=true, delay=0.047s (<1s), no history ✅
- `6_shared_live_cursor_cross_session_gap`: c3_got_B1_gap=true, c3_got_B2_live=true, c3_got_history=false ✅
- 原版脚本（`leaf_va_verify_original_result.json`）：case1/3/4/5/6 绿；case2 因脚本把重连首帧（即时补发的 gap）记入 `reconnect_history_frame` 导致 `gap_event_delivered_on_downstream_reconnect=false`（测量口径限制，非产品丢帧；适配版收集全部重连帧后为 true）。

## 3. 关键回归（最终轮）
- `test_bridge_global_sse_tail.py test_u0_bridge_sse_pool.py test_u0_bridge_slot_decouple.py test_u0_timing.py test_r15_native_terminal.py test_r15_native_pump_reconnect.py` → **75 passed**
- `test_u0_bridge_compat_reconcile.py test_u0_bridge_terminal_projection.py test_u0_bridge_terminal_routes.py test_u0_terminal_mapping.py test_reasoning_frames.py test_search_tool_frames.py` → **139 passed, 1 failed**（`test_green_no_bridge_aggregation_or_aep` 基线 `/api/session` 并发代理旧 404 断言）
- 内核：`test_r15_e9_sse_longconn.py test_compat_opencode.py test_tx5_replay.py test_execution.py compat/test_compat.py wire/test_wire.py event/test_event.py` → **102 passed**
- `NO_PROXY=127.0.0.1,localhost` + `test_u0_http_bridge.py` → **79 passed**（无 NO_PROXY 时 5 项 TestHealthzB7Contract 受本机代理环境影响，属环境项）
- `test_u0.py test_u0_blackbox.py test_u0_bridge_errors.py test_u0_bridge_rewind.py test_u0_bridge_run_start_seq.py test_r15_stop_fresh_read.py test_u0_bridge_f26_f28_routes.py test_activation_handshake_bridge.py` → **138 passed, 1 failed**（`test_u0_blackbox` `os.stat(` 静态基线项，非本轮改动）
- `test_u0_bridge_status_starvation.py test_bridge_files.py test_f28_capability_semantics_consumer.py test_u0_bridge_queue_profile_backpressure.py` → **60 passed**
- 组合复跑（new + terminal_routes + native_terminal + pump）→ **70 passed, 1 failed**（同上 `/api/session` 基线旧断言）
- 组合复跑（内核 7 文件）→ **102 passed**

## 4. 残余
- 基线既有失败项（非本轮引入）：`test_u0_bridge_terminal_routes::test_green_no_bridge_aggregation_or_aep`、`test_u0_blackbox::TestRouteFreeze::test_no_stat_mtime_anywhere_in_bridge_source`；`TestHealthzB7Contract` 需 `NO_PROXY`/trust_env=False。
- 核重启窗口：桥侧同进程显式 Last-Event-ID 锚点失效时回落 tail；若恰在核重启窗口内新建会话且锚点不可解析，其早期事件可能跳过（极窄窗口）。
- 桥侧隐性续接记忆（`_global_sse_last_event_id` / `_global_sse_cursors`）为进程内存，桥重启即失效；Cherry 携带 `Last-Event-ID` 才是跨桥重启可靠契约。
- 桥侧 prelude 补偿有界（≤32 会话、并发 ≤8、预算 2.5s）；超出/失败不阻断 live。
- `/api/event` 全局每下游连接仍各建一条上游原生流（未做全局单例扇出合并）。
