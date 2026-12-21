# A2 P0 取证（机制级静态 + 结构）
- 14 TX4 标记（`u0_kernel_adapter._TERMINAL_PAYLOAD_MARKERS`, n=14）: ['terminal', 'terminal_seq', 'terminal_id', 'terminal_event_id', 'terminal_reason', 'terminal_confirmed', 'transaction_id', 'idempotency_key', 'scope_kind', 'scope_digest', 'cascade_policy', 'confirmed_at', 'accepted_at', 'fencing_token']
- execution.SessionState.frame() 字段 (15): ['session_id', 'state', 'version', 'seq', 'fencing_token', 'executor_shard_id', 'executor_pid', 'active_message_id', 'terminal_reason', 'terminal_event_id', 'updated_at_ms', 'title', 'parentID', 'metadata', 'run_start_seq']
- router.SessionMeta.frame() 字段 (17): ['session_id', 'state', 'version', 'seq', 'fencing_token', 'executor_shard_id', 'executor_pid', 'active_message_id', 'terminal_reason', 'terminal_event_id', 'terminal_transaction_id', 'terminal_accepted_at', 'updated_at_ms', 'title', 'parentID', 'metadata', 'run_start_seq']
- adapter SessionStateView keys (18): ['schema_version', 'session_id', 'state_seq', 'state', 'active', 'active_executor', 'last_event_seq', 'last_event_id', 'terminal', 'terminal_confirmed', 'accepted_at', 'confirmed_at', 'fencing_token', 'lease_valid', 'unavailable_reason', 'source', 'stale', 'observed_at']
- adapter TerminalView keys (22): ['schema_version', 'session_id', 'status', 'transaction_id', 'terminal_id', 'terminal_event_id', 'reason', 'cause', 'error_code', 'forced', 'accepted_at', 'terminal_at', 'confirmed_at', 'seq', 'fencing_token', 'scope', 'cascade', 'integrity', 'confirmed', 'source', 'stale', 'observed_at']

## 差集（module-i frame vs 14 标记）
- execution frame 命中 14 标记: ['terminal_event_id', 'terminal_reason', 'fencing_token']
- router frame 命中 14 标记: ['terminal_event_id', 'terminal_reason', 'fencing_token']
- 结论: adapter compat->V2 投影 (terminal view + event data)；非 module-i frame

## 写路条数
- request_terminal 触发点: ['execution:1180', 'router:1411']
- sess.state=_TERMINAL 单点: ['execution:1189'] (single=True)
- store.terminal 调用点: ['gateway:367', 'event_port:174', 'terminal_txn:591']

## 503 条件
- http_api 503 行: [383, 462, 587, 647, 651, 661, 667, 679]
- /state 出口: TX_UNAVAILABLE -> 503 (bridge _bp2_map_upstream_error); native /state 无 status>=400 即 200
