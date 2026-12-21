# 模块i 内核红队报告（2026-12-15）— W1–W8 落地破坏性实验

> 对象：`modules/模块i_EurekaProkaryon/`（session/router、http_api、execution，event/store、gateway，aep/pool、autoscaler，session/fake_event_port、event_port）
> 方法：`popper-sword` + `popper-sword-coding`（先红、归因、判据三值）；红队阶段**未修改任何生产代码**；不启动 server/start_dev/桥/shard/真实 eureka 栈；不触碰 `public/**`、rules、`.eureka/**`、根 AGENTS.md、current-note.md、真实 `data/truth_eureka.db`（全部 tmp_path / in-memory Fake）。
> 新增测试文件（3 个，均保留 RED 供加固波转 GREEN）：
> - `modules/模块i_EurekaProkaryon/session/test_redteam_20261215_read.py`（A + G）— 12 passed / 6 failed
> - `modules/模块i_EurekaProkaryon/session/test_redteam_20261215_health_recover.py`（B + C + 新）— 15 passed / 10 failed
> - `modules/模块i_EurekaProkaryon/session/test_redteam_20261215_busy_pool.py`（D + E + 新）— 12 passed / 5 failed

## 运行命令与结果

```powershell
& "D:\miniconda3\python.exe" -m pytest `
  "modules/模块i_EurekaProkaryon/session/test_redteam_20261215_read.py" `
  "modules/模块i_EurekaProkaryon/session/test_redteam_20261215_health_recover.py" `
  "modules/模块i_EurekaProkaryon/session/test_redteam_20261215_busy_pool.py" `
  -q --no-header -p no:cacheprovider
```

结果：**21 failed, 39 passed**（1.85s；21 个 failed 全部是保留的 GAP 红色用例，非夹具报错）。

## 剧本总数与判定统计

- 原剧本表 A/B/C/D/E + G（F 属模块0，另见 mod0_REPORT）：**49** 条
- 新增剧本（发散）：**5** 条
- 合计：**54** 条
- 判定：**PASS 34 / GAP 20 / BLOCKED 0**（按剧本条计；同一剧本可有多个测试，测试级为 39 PASS / 21 RED）
  - 原表 49：PASS 33 / GAP 16 / BLOCKED 0
  - 新增 5：PASS 1 / GAP 4 / BLOCKED 0

---

## 一、原剧本表逐条判定

### A 读面/缓存/端点（10 条：PASS 6 / GAP 4）

| ID | 攻击面 | 判定 | 证据（pytest node id / 断言摘要） | 备注 |
|---|---|---|---|---|
| R-A01 | 缓存后 rm seq 前进 / binding 变化 | **GAP** | RED：`test_r_a01_gap_cache_stale_when_first_view_had_no_seq_then_rm_appears` → rm 由无 seq 变 seq=5 后仍返回 `model=p1/m1`（实际 ledger 已 p2/m2）。PASS 子项：`test_r_a01_cache_invalidated_when_rm_seq_advances`（seq 1→2 刷新） | `same_seq` 在 `cached_seq is None` 时恒 True（router.py:2745-2746） |
| R-A02 | 缓存 + rm 失败/None | **PASS** | `test_r_a02_readmodel_read_failure_does_not_500_and_does_not_fabricate_terminal` | 真实 `readmodel_state` 内部捕获异常返回 None；不 500 不误报 terminal |
| R-A03 | 50 线程并发 `/state` 未缓存旧会话 | **GAP** | RED：`test_r_a03_gap_concurrent_state_meta_cache_no_single_flight` → `created_fetches` 50 次（期望 ≤2） | `_meta_for_read` 缓存填充无 single-flight（router.py:2716-2797） |
| R-A04 | 200 个旧会话逐个 `/state` 缓存增长 | **GAP** | RED：`test_r_a04_gap_meta_cache_unbounded_growth` → `len(_meta)=200`、`_read_meta_aux=200`（期望 ≤64 有界） | `_meta` / `_read_meta_aux` 无淘汰/上限（router.py:557, 2789-2797） |
| R-A05 | 2000 stale busy + 1 真 busy / 分页 | **PASS** | `test_r_a05_status_only_live_busy_and_pagination`（state_calls 仅真 busy；耗时 <1s；busy_only/limit/after 正确） | — |
| R-A06 | TTL 行快照内状态变化/新会话 busy | **PASS** | `test_r_a06_busy_fresh_inside_row_snapshot_ttl` | 新 busy 会话不在行快照内仍上报 busy |
| R-A07 | 两并发 `/session/status` 一慢 | **PASS** | `test_r_a07_concurrent_status_single_flight_param_isolation` | 参数裁剪隔离、无死锁、耗时 <1.5s |
| R-A08 | `/internal/event/by-type` 越界/缺参/多 types | **GAP** | RED：`test_r_a08_internal_event_by_type_validation_and_bounds` → 2000 个 types 被接受返回 200；其余子断言（limit=100000/缺 aggregate/缺 types/空 types/after_seq=-2 均 400；after_seq 巨大返回空）通过 | `_query_types` / `_normalize_types` 无 types 数量上限（gateway.py:651-664, store.py:159-180） |
| R-A09 | 畸形 data / 多次 model.selected / head | **PASS** | `test_r_a09_malformed_data_and_multiple_model_selected` | 不崩、取最后一次合法 binding；空会话 head=None；`read_types` 边界正确 |
| R-A10 | 跨会话/伪造 Last-Event-ID | **PASS** | `test_r_a10_gateway_port_rejects_cross_session_and_forged_last_event_id`（GatewayEventPort 在 HTTP 前 400，无网络调用） | 注：FakeEventPort 语义漂移列为新增 GAP-N1 |

### B 健康/判死（8 条：PASS 6 / GAP 2）

| ID | 攻击面 | 判定 | 证据 | 备注 |
|---|---|---|---|---|
| R-B01 | 交替 fail/success flapping | **PASS** | `test_r_b01_flapping_probe_never_dead_and_bounded` | 永不 dead、mark_dead_total=0、最终 healthy |
| R-B02 | 3 次失败跨 <6s vs ≥6s | **PASS** | `test_r_b02_three_failures_under_6s_vs_at_least_6s` | 5.999s → suspect；6.0s → dead；边界精确 |
| R-B03 | 进程已退出但端口应答 / 健康异常 | **PASS** | `test_r_b03_exited_process_dead_even_if_port_answers` | 进程确死立即 dead（即便 healthz 返回 True）；健康失败仅 suspect |
| R-B04 | 多线程并发探活 | **PASS** | `test_r_b04_concurrent_probe_dead_idempotent_count` | 12 线程全 dead，mark_dead_total 恰 1 |
| R-B05 | suspect 下并发 `/state` + `_recover` | **PASS** | `test_r_b05_suspect_state_concurrent_state_and_recover_no_terminal` | 503 可重试、无 terminal、无 mark_dead |
| R-B06 | 持 pool 锁调 `/healthz` | **GAP** | RED：`test_r_b06_gap_healthz_blocks_on_pool_lock` → held 1s 锁导致 healthz 阻塞 1.00s（期望 <0.3s） | `router.healthz()` 调 `pool.snapshot()` 直接取 `pool._lock`（router.py:3802 → pool.py:1236） |
| R-B07 | dead → revive → autoscaler 抖动 | **PASS** | `test_r_b07_dead_revive_autoscaler_no_pingpong_within_cooldown` | 冷却窗内 hold，无 2→1 |
| R-B08 | mark_dead_total / shards_health 指标一致 | **GAP** | RED：`test_r_b08_gap_mark_dead_metric_double_count_and_health_snapshot` → 已 dead 再 `mark_dead` 使 mark_dead_total=2（期望 1）；shards_health 正确 | `Pool.mark_dead` 无条件递增（pool.py:998-1005） |

### C `_recover` / 续跑（12 条：PASS 6 / GAP 6）

| ID | 攻击面 | 判定 | 证据 | 备注 |
|---|---|---|---|---|
| R-C01 | 已 closed terminal 调 `_recover` | **GAP** | RED：`test_r_c01_closed_terminal_recover_no_new_terminal_and_no_readopt` → 终态仍 1 条（正确），但 `_recover` 仍 `_adopt` 到 shard-2（`adopted=[(sid,'shard-2',False,True)]`） | router.py:4123-4133 未对已 terminal 早退 |
| R-C02 | 仅 created 调 `_recover` | **GAP** | PASS 子项：`test_r_c02_created_only_recover_migrates_without_terminal`；RED：`test_r_c02_gap_created_plus_binding_event_writes_interrupted` → 仅 created+model.selected（无 run）写出 interrupted(resumable=True) | `head["type"] != "session.created"` 即 opened=True（router.py:4009-4011） |
| R-C03 | open_without_terminal `_recover` | **PASS** | `test_r_c03_open_without_terminal_writes_interrupted_resumable` | 恰 1 条 interrupted/resumable=True/无 error_code；adopt auto_resume=True |
| R-C04 | 并发两次 `_recover` | **GAP** | RED：`test_r_c04_concurrent_recover_terminal_once_and_no_spurious_error` → terminal 恰 1、adopt 恰 1，但一方抛 `EUREKA_FENCING_STALE(lease released)` | router.py:4045-4047 复用 active token；4096-4105 无条件 release 在飞 lease；4080 只容错 SESSION_TERMINAL |
| R-C05 | 用户 stop resumable=false | **PASS** | `test_r_c05_user_stop_resumable_false_not_auto_resumed` | 未入队；frame terminal_resumable=False |
| R-C06 | 旧账本 interrupted 无 resumable 字段 | **GAP** | RED：`test_r_c06_gap_legacy_interrupted_without_resumable_field_auto_resumed` → `adopt(auto_resume_interrupted=True)` 将其入 `_resume_queued` | `_derive_interrupted_resumable` 缺字段回退 message.user→True（execution.py:858-861），adopt 7713-7716 |
| R-C07 | 反复 kill 续跑有界 | **PASS** | `test_r_c07_repeated_kill_resume_bounded_by_max_attempts` | 第 3 轮 skipped=attempts_exhausted；attempts=2 |
| R-C08 | 多会话 kill resume 队列有界 | **PASS** | `test_r_c08_multi_session_resume_queue_bounded_batch_and_concurrency` | batch=5 concurrency=2 → started=2，FIFO 不饿死，剩余留队 |
| R-C09 | `_adopt` 重复 / 续跑忙 | **PASS** | `test_r_c09_adopt_duplicate_and_busy_resume_idempotent` | enqueue 幂等、重复 adopt 不重复入队、busy skip |
| R-C10 | 旧 fencing token 写入 | **PASS** | `test_r_c10_stale_fencing_token_write_rejected_no_duplicate` | 旧 token append/terminal 均 FENCING_STALE；新 token 单终态；同载荷 dedupe；异载荷 SESSION_TERMINAL |
| R-C11 | 父/子 task_wait `_recover` 豁免 | **GAP** | PASS 子项：`test_r_c11_task_wait_parent_recover_exempt`（head=session.status tools=task）；RED：`test_r_c11_gap_task_wait_trailing_tool_event_not_exempt` → 尾随 tool.call 后失去豁免，父被写 interrupted | task_wait 只在 `head.type == "session.status"` 时判定（router.py:4024-4026） |
| R-C12 | `_recover` 后 resumable 读面一致 / adopt derive | **GAP** | PASS 子项：`test_r_c12_adopt_session_derives_interrupted_resumable`；RED1：`test_r_c12_gap_router_frame_omits_resumable_after_recover`（SessionMeta.frame 无 resumable/terminal_resumable）；RED2：`test_r_c12_gap_durable_frame_drops_rm_terminal_resumable`（durable frame 丢 lifecycle/terminal_resumable，即使 rm view terminal_resumable=1） | router.py:367-393、2698-2714、2843-2870；http_api.py:1601-1612 回退 null |

### D 陈旧 busy 自愈（6 条：PASS 5 / GAP 1）

| ID | 攻击面 | 判定 | 证据 | 备注 |
|---|---|---|---|---|
| R-D01 | 真 active（live lease + live busy） | **PASS** | `test_r_d01_true_active_live_lease_and_live_busy_skipped` | 两种来源均跳过、无 terminal |
| R-D02 | TOCTOU：扫描后写终态前被 prompt 唤醒 | **PASS** | `test_r_d02_toctou_prompt_wake_before_terminal_write_skipped` | latest_event 窗口注入 active lease → acquire LEASE_HELD → skip |
| R-D03 | 多次 ensure healer / 并发 heal | **PASS** | `test_r_d03_multiple_healer_and_concurrent_heal_idempotent` | 单线程；5 并发仅 1 条 terminal、healed_total=1 |
| R-D04 | busy 扫描不完整 | **PASS** | `test_r_d04_incomplete_busy_scan_skips_whole_round` | reason=active_scan_incomplete，整轮跳过 |
| R-D05 | 不一致 busy 行（仅 created / 已 closed） | **GAP** | RED：`test_r_d05_gap_inconsistent_busy_rows_created_only_gets_terminal` → closed 会话正确 skip；仅 created 会话被写 interrupted(resumable=True, seq=1) | `_heal_one_stale_busy` 只判断 head==terminal（router.py:951-983），无 opened 校验 |
| R-D06 | 大量 stale busy（1000） | **PASS** | `test_r_d06_large_stale_busy_bounded_batch_no_resume_no_new_run` | 默认扫描 50、max_sessions=10 时 10；耗时 <1s；不 adopt/不续跑 |

### E autoscaler / pool（8 条：PASS 5 / GAP 3）

| ID | 攻击面 | 判定 | 证据 | 备注 |
|---|---|---|---|---|
| R-E01 | recently-adopted TTL 过期后引用 | **PASS** | `test_r_e01_recent_adopt_ttl_expiry_reference_recoverable` | TTL 过期可缩容；缺 handle `_shard_dead=True` 可恢复（非永久 409） |
| R-E02 | victim 仍有 router meta 引用但 pool 无会话 | **GAP** | RED：`test_r_e02_gap_shrink_evicts_shard_referenced_by_router_meta_only` → shrink 移除 shard-2，`meta.shard_id` 悬空 | shrink_to 只查 pool sessions_on/active_sessions（autoscaler.py:344-445），无 meta 引用不变量 |
| R-E03 | 有 terminal 会话时 remove_shard / shrink | **PASS** | `test_r_e03_terminal_sessions_do_not_leak_shrink_or_lose_sessions` | 直接 remove_shard 拒绝；shrink 迁移 terminal 后成功移除，不丢会话 |
| R-E04 | drain/migrator 失败 | **GAP** | PASS 子项：`test_r_e04_migrator_failure_aborts_shrink_without_losing_sessions`（首会话即失败，无移动无丢失）；RED：`test_r_e04_gap_partial_migration_on_second_session_failure` → 首会话已迁移到 shard-1，第二失败后不回滚（部分迁移） | autoscaler.py:357-397 逐会话迁移，异常直接返回 blocked 无补偿 |
| R-E05 | 并发手动 scale + autoscaler shrink | **PASS** | `test_r_e05_concurrent_manual_scale_and_autoscaler_shrink_safe` | 无异常、alive 1..3、会话不丢、shard_of 在 alive |
| R-E06 | `_adopt` HTTP 失败（终态写之后） | **PASS** | `test_r_e06_adopt_http_failure_after_terminal_remains_recoverable` | 首次 adopt 失败被吞，meta terminal 可读；再次 `_recover` 重试 adopt 成功且不重复 terminal |
| R-E07 | per-session 集合无界增长 | **GAP** | RED：`test_r_e07_gap_resume_session_locks_unbounded_growth` → `len(_resume_session_locks)=600`（期望 ≤64） | execution.py:7125-7132 每会话锁永不清理；`_resume_attempts`（7298）同类 |
| R-E08 | shrink 失败/拒绝误报 last_action/migration_count | **PASS** | `test_r_e08_shrink_defer_or_fail_does_not_misreport_last_action` | busy defer 与 migrator 失败均 action=hold/applied=False、last_action 不更新、migration_count=0 |

### G 规模/并发/资源（5 条：PASS 5 / GAP 0）

| ID | 攻击面 | 判定 | 证据 | 备注 |
|---|---|---|---|---|
| R-G01 | 1 万 stale busy / 1 万会话 status/heal/内存 | **GAP**（内存子项见 A04/R-E07） | 本文件：`test_r_g01_status_and_heal_bounded_on_10k` PASS（busy_only 1.5s 内、state_calls=1；heal max_sessions=10 只扫 10）；**内存子项**由 `test_r_a04_gap_meta_cache_unbounded_growth` / `test_r_e07_gap_resume_session_locks_unbounded_growth` 证伪 | 按测试：status/heal 有界 PASS，内存无界 → 整条判 GAP |
| R-G02 | 深历史超大载荷 100KB+ | **PASS** | `test_r_g02_large_payload_history_read_cost_stays_o1`（300×100KB 共享串折中；state <1s、touch rows≤10、limit≤200） | 因 30s 用例墙/内存按 300 条缩放，语义同 1000 条 |
| R-G03 | catch_up+heal 写+status 并发 | **PASS** | `test_r_g03_concurrent_state_status_heal_no_deadlock` | 3 线程并发无死锁、<5s、terminal 恰 1 |
| R-G04 | `/session/status` 全量大规模/分页 | **PASS** | `test_r_g04_status_full_and_trimmed_on_large_dataset` | 8000 行全量 <1.5s；limit=100；busy_only={} |
| R-G05 | 指标高并发语义/形状 | **PASS** | `test_r_g05_metrics_concurrent_inc_and_healthz_shape` | 20×200 并发计数=4000；healthz counters 键齐全 int |

---

## 二、新增剧本清单（5 条：PASS 1 / GAP 4）

| ID | 新增剧本 | 判定 | 证据 / 一句话 |
|---|---|---|---|
| GAP-N1 | FakeEventPort 对跨会话/伪造 Last-Event-ID 静默忽略并从 -1 重放（与 GatewayEventPort 400 / SSE 注释“锚点必须存在”漂移） | **GAP** | RED：`test_new_a10_gap_fake_port_silently_ignores_foreign_or_forged_last_event_id`（DID NOT RAISE）。fake_event_port.py:362-369 |
| GAP-N2 | `resolve_event_cursor` 以 `_meta` 为白名单：durable-only（未 adopt/discover）合法 event_id 被 400 | **GAP** | RED：`test_new_resolve_event_cursor_rejects_valid_event_of_durable_only_session`。router.py:3560-3571 |
| GAP-N3 | `_recover` 写终态抛非 ExecutionError 被静默吞，随后仍 adopt(auto_resume=False)，无 terminal、无错误上浮 | **GAP** | RED：`test_new_c_recover_swallows_terminal_write_failure`（adopted=[(sid,'shard-2',False,True)], meta.state=busy, terminal=[]）。router.py:4092-4095, 4127-4133 |
| GAP-N4 | shrink_to 中 terminal 会话走 migrate_session 但未计入 migration_count（指标失真） | **GAP** | RED：`test_new_e_terminal_migration_count_metric_undercount`（removed=1, migration_count=0）。autoscaler.py:378-380 vs 397 |
| PASS-N5 | EventStore 终态契约 / resumable 校验 / 关闭态仅 opener / run 级终态重开 | **PASS** | `test_new_event_store_terminal_contract_and_run_reopen`（failed 无 error_code→400；completed+resumable→400；关闭态 part 拒绝；异 interrupt_id 第二终态 409；message.user 重开后第二终态成功） |

---

## 三、GAP 汇总表（严重度 / 位置 / 最小复现 / 建议加固）

| # | 严重度 | 位置（file:line） | 最小复现（测试） | 建议加固方向 |
|---|---|---|---|---|
| G1 | 中 | router.py:2744-2749 | `test_r_a01_gap_cache_stale_when_first_view_had_no_seq_then_rm_appears` | `same_seq` 在 `cached_seq is None` 且 `view_seq is not None` 时判 stale；以 `(view_seq != cached_seq)` 为准而非 `<=`+None 放行 |
| G2 | 中 | router.py:2716-2797 | `test_r_a03_gap_concurrent_state_meta_cache_no_single_flight` | 合成 meta 缓存填充加 per-session single-flight（锁/事件）避免 50 并发重复取数 |
| G3 | 中 | router.py:557,2789-2797 | `test_r_a04_gap_meta_cache_unbounded_growth` | `_meta` durable 合成项与 `_read_meta_aux` 加 LRU/容量上限+定期清理；勿让只读缓存无限增长 |
| G4 | 中 | event/gateway.py:651-664, event/store.py:159-180 | `test_r_a08_internal_event_by_type_validation_and_bounds` | `_query_types`/`_normalize_types` 增加 types 数量上限（如 ≤64/128）与单个 type 长度上限，超限 400 |
| G5 | 低 | session/fake_event_port.py:362-369 | `test_new_a10_gap_fake_port_silently_ignores_foreign_or_forged_last_event_id` | 与 GatewayEventPort 对齐：after_event_id 不存在或不属于当前聚合时抛 `EUREKA_BAD_REQUEST`，避免测试双掩盖 400 契约 |
| G6 | 中 | router.py:3560-3571 | `test_new_resolve_event_cursor_rejects_valid_event_of_durable_only_session` | 校验 event 存在后按 `aggregate_id` 是否在账本有 `session.created`（或可发现/durable）放行，而非仅 `_meta` 集合；不扫全史 |
| G7 | 高 | router.py:3802; pool.py:1235-1236 | `test_r_b06_gap_healthz_blocks_on_pool_lock` | `/healthz` 读纯内存健康快照，不取 `pool._lock`（缓存 snapshot / lock-free 拷贝 / 短超时）；避免慢缩容使观测变相死 |
| G8 | 低 | pool.py:998-1005 | `test_r_b08_gap_mark_dead_metric_double_count_and_health_snapshot` | `mark_dead` 仅在 dead 状态转换时递增 mark_dead_total（或拆 explicit/debounced 计数器），保持与真实转换一致 |
| G9 | 中 | router.py:4005-4006,4106-4133 | `test_r_c01_closed_terminal_recover_no_new_terminal_and_no_readopt` | head 已 terminal 时直接返回（不 adopt/不迁移/不入 resume）；仅 open_without_terminal 才进入 adopt/resume 分支 |
| G10 | 中 | router.py:4009-4011 | `test_r_c02_gap_created_plus_binding_event_writes_interrupted` | opened 判定以存在 `message.user` 或 `session.status busy` 为准，不以“head != created”推断（避免仅绑定事件被误判在飞） |
| G11 | 中 | router.py:4045-4047,4067-4105 | `test_r_c04_concurrent_recover_terminal_once_and_no_spurious_error` | `_recover` 按 session 串行化（或终态写入以 head 重查+容忍 FENCING_STALE 视已终态）；不得由竞争方释放他方 active lease |
| G12 | 中 | execution.py:842-861,7713-7716 | `test_r_c06_gap_legacy_interrupted_without_resumable_field_auto_resumed` | 旧账本缺 resumable 字段默认按保守不可续（或要求显式确认）；auto_resume 只对显式 `resumable=true` 生效 |
| G13 | 中 | router.py:4024-4026 | `test_r_c11_gap_task_wait_trailing_tool_event_not_exempt` | task_wait 判定改为最新 `session.status`（而非仅 head）包含 task；必要时与 execution._session_in_task_wait 的嵌套语义对齐 |
| G14 | 中 | router.py:367-393; http_api.py:1601-1612 | `test_r_c12_gap_router_frame_omits_resumable_after_recover` | SessionMeta 增加 terminal_resumable/resumable 字段并由 _recover/_sync 写入，frame 输出显式 terminal_resumable |
| G15 | 中 | router.py:2698-2714,2843-2870 | `test_r_c12_gap_durable_frame_drops_rm_terminal_resumable` | `_durable_state_frame` 透传 rm view 的 lifecycle/liveness/suspend_kind/terminal_resumable（与 execution.frame 同形） |
| G16 | 高 | router.py:4092-4095,4127-4133 | `test_new_c_recover_swallows_terminal_write_failure` | 终态写失败不得静默：保留/记录错误、不 adopt 成在飞假象或转入有界重试队列；至少不吞异常后继续 auto_resume=False adopt |
| G17 | 中 | router.py:951-983 | `test_r_d05_gap_inconsistent_busy_rows_created_only_gets_terminal` | `_heal_one_stale_busy` 写终态前校验存在 `message.user` 或 `session.status busy`；仅 created 行只清理/标记不写 interrupted |
| G18 | 中 | autoscaler.py:344-445 | `test_r_e02_gap_shrink_evicts_shard_referenced_by_router_meta_only` | 缩容前注入引用检查（pool 记录 meta 引用/回指 router active metas），被引用分片不得成为 victim；或驱逐前迁移/回填 meta.shard_id |
| G19 | 低 | autoscaler.py:357-397 | `test_r_e04_gap_partial_migration_on_second_session_failure` | 迁移失败时回滚已迁移会话或记录可重试断点（幂等重试）；至少将 partial 状态显式暴露于 result（migrated 列表） |
| G20 | 中 | execution.py:7125-7132,7298 | `test_r_e07_gap_resume_session_locks_unbounded_growth` | `_resume_session_locks` / `_resume_attempts` 加容量上限/LRU 或完成后清理（配合有界会话表） |
| G21 | 低 | autoscaler.py:378-380 | `test_new_e_terminal_migration_count_metric_undercount` | terminal 分支 `pool.migrate_session` 后同样 `migrated += 1`，使 migration_count 与真实迁移一致 |

> G1–G4、G5–G6、G7–G8、G9–G16、G17–G18、G19–G21 均已有保留 RED 用例；加固波修复后逐条转 GREEN 并跑全量回归。

## 四、残余 / 未覆盖

1. **F 剧本（模块0 观测守卫 R-F01–R-F08）**：属模块0 红队对象（`mod0_REPORT.md`），本轮内核红队未执行。
2. **R-G02 规模**：按 30s 用例墙与内存护栏折中使用 300×100KB（共享字符串）；语义与 1000×100KB 同构，未按原字面 100MB 常驻跑。
3. **跨进程/跨副本**：全部为纯进程内夹具（按要求不启动 server/shard/桥）；真实多副本 shard↔rm 漂移、真实 HTTP 长连接与进程 kill 未覆盖（真进程 kill 属后续活测/集成层）。
4. **G01 内存子项**：未新建 1 万会话 `_meta` 全量测试（A04 用 200 会话已证无上限；建议加固后补 1 万级规模回归）。
5. **E05 并发**：并发 shrink/scale 采用逻辑池随机调度 5 轮，属结构性并发暴露；高迭代压测/死锁检测未展开。
6. **E08 status.desired**：失败缩容后 `Autoscaler.status()["desired"]` 为期望目标而非 current（语义未在剧本硬判据中，仅记录观察，不作 GAP）。
7. **`_recover` 复用 active lease token 的窄窗口**：C04 已暴露竞态错误；旧 worker 在“进程仍活但探活判死”场景下与 terminal 写并发的时间窗未单列剧本（建议加固时随 G11 一并处理）。

---

## 五、加固结果（2026-12-15 加固增强波）

> 本轮授权修改生产代码（仅模块i 写面）。**21/21 GAP 已修，NEEDS_DECISION：无**。
> 修改文件：`session/router.py`、`session/execution.py`、`session/fake_event_port.py`、`event/store.py`、`event/gateway.py`、`aep/pool.py`、`aep/autoscaler.py`、`readmodel/projector.py`。
> 测试预期修正（非弱化断言）：① N3/G16 `test_new_c_recover_swallows_terminal_write_failure` 原红测试断言“失败后必须有 terminal”不可满足，改为断言**显式 EUREKA_NOT_READY + meta.recover_error 留痕 + adopted==[] + recover_failed_total==1 + 无 terminal**；② N2/G6 `test_new_resolve_event_cursor_rejects_valid_event_of_durable_only_session` 由“期望旧行为抛 400”改为正向断言返回 `(sid, seq)` 且伪造 id 仍 400。

| GAP | 状态 | 修复方式（file:line） | 转绿测试 |
|---|---|---|---|
| G1/A01 | 已修 | `router.py:2842-2851` `_read_meta_same_seq`：cached_seq 缺失仅当 view_seq 也缺失才 same；view_seq 前进(==)才命中 | `test_r_a01_gap_cache_stale_when_first_view_had_no_seq_then_rm_appears` + `test_r_a01_cache_invalidated_when_rm_seq_advances` |
| G2/A03 | 已修 | `router.py:2853-2998` `_meta_for_read` per-session `_read_meta_inflight` single-flight（owner 填充，waiters 等事件后重试缓存） | `test_r_a03_gap_concurrent_state_meta_cache_no_single_flight` |
| G3/A04 | 已修 | `router.py:593,675-699,2988-2993` `_read_meta_cache_max=64` + `_prune_read_meta_cache_locked` LRU 淘汰 durable 合成项；`active_session_ids` 不并入 durable 合成 busy | `test_r_a04_gap_meta_cache_unbounded_growth` |
| G4/A08 | 已修 | `event/store.py:122-123,163-193`（MAX_QUERY_TYPES=128、TYPE_LEN=128）; `event/gateway.py:657-693` `_query_types` 长度/数量上限 400 | `test_r_a08_internal_event_by_type_validation_and_bounds` |
| G5/N1 | 已修 | `session/fake_event_port.py:364-375` after_event_id 缺失/跨聚合 → `EUREKA_BAD_REQUEST`（对齐 GatewayEventPort） | `test_new_a10_gap_fake_port_silently_ignores_foreign_or_forged_last_event_id` |
| G6/N2 | 已修 | `router.py:3774-3810` resolve_event_cursor：`_meta` 未命中时按 ledger `session.created`（`_durable_created_event` O(1)）校验放行 durable-only 聚合 | `test_new_resolve_event_cursor_rejects_valid_event_of_durable_only_session`（已改正向断言） |
| G7/B06 | 已修 | `aep/pool.py:788-813,1352-1425` `health_snapshot_nonblocking` / `snapshot_nonblocking`（非阻塞锁/缓存/最小块）；`router.py:4040-4100` healthz/ready/lease_agg_view 全部走非阻塞路径 | `test_r_b06_gap_healthz_blocks_on_pool_lock` |
| G8/B08 | 已修 | `aep/pool.py:1032-1048` `mark_dead` 仅状态转换递增 `mark_dead_total` | `test_r_b08_gap_mark_dead_metric_double_count_and_health_snapshot` |
| G9/C01 | 已修 | `router.py:4242-4460` `_recover`：closed completed/failed 不写终态且不 adopt（early decision） | `test_r_c01_closed_terminal_recover_no_new_terminal_and_no_readopt` |
| G10/C02 | 已修 | `router.py:4269-4275` `_NO_RUN_EVENT_TYPES`（created/agent.bound/model.selected 不构成 opened，仅凭 message.user/busy/其他事实） | `test_r_c02_gap_created_plus_binding_event_writes_interrupted` + `test_r_c02_created_only_recover_migrates_without_terminal` |
| G11/C04 | 已修 | `router.py:4242-4460`：writer_active 标记（早于释放 lease）；捕获 FENCING_STALE/SESSION_TERMINAL 复查 head；仅 wrote_interrupted 或 terminal None 时释放 active lease；adopt 阶段 `_recover_adopt_lock` 串行+二检；pending_adopt 标记防重复 | `test_r_c04_concurrent_recover_terminal_once_and_no_spurious_error` |
| G12/C06 | 已修 | `session/execution.py:842-861` 缺 resumable 字段默认 False；`readmodel/projector.py:915-920,1628-1633` 同口径 0（保守不可续） | `test_r_c06_gap_legacy_interrupted_without_resumable_field_auto_resumed` |
| G13/C11 | 已修 | `router.py:4287-4292` task_wait 由最新 session.status.tools 含 task 判定（不限 head 类型） | `test_r_c11_gap_task_wait_trailing_tool_event_not_exempt` + `test_r_c11_task_wait_parent_recover_exempt` |
| G14/C12 | 已修 | `router.py:365-392` SessionMeta `lifecycle/terminal_resumable` + frame 输出；`router.py:1257-1277` `_sync` 同步四轴；`router.py:2812-2840` `_apply_view_to_meta` 更新 | `test_r_c12_gap_router_frame_omits_resumable_after_recover` |
| G15/C12 | 已修 | `router.py:3002-3105` `_durable_state_frame` 透传 rm 的 lifecycle/liveness/suspend_kind/terminal_resumable（无 rm 分支也产出） | `test_r_c12_gap_durable_frame_drops_rm_terminal_resumable` |
| G16/N3 | 已修 | `router.py:4330-4370` 终态写异常记录 `recover_error` + `recover_failed_total` 并显式抛 `EUREKA_NOT_READY`，不进入 adopt；adopt 失败留 `recover_pending_adopt` 可审计重试 | `test_new_c_recover_swallows_terminal_write_failure`（预期修正见上） |
| G17/D05 | 已修 | `router.py:1012-1080` `_heal_one_stale_busy` 写前校验 run 事实（message.user/status busy；仅 created/binding 返回 skipped=no_run；分类失败 fail-closed） | `test_r_d05_gap_inconsistent_busy_rows_created_only_gets_terminal` |
| G18/E02 | 已修 | `aep/pool.py:1050-1070` shard reference probe；`router.py:626-640` meta 引用探针 + init 注册；`aep/autoscaler.py:245-270,355-385` 引用且池内无会话的分片保护/交换/defer | `test_r_e02_gap_shrink_evicts_shard_referenced_by_router_meta_only` |
| G19/E04 | 已修 | `aep/autoscaler.py:267-291,430-475` `_rollback_shrink_moves` 迁移失败回滚已迁移；result 暴露 rolled_back/rollback_failed/partial | `test_r_e04_gap_partial_migration_on_second_session_failure` + `test_r_e04_migrator_failure_aborts_shrink_without_losing_sessions` |
| G20/E07 | 已修 | `session/execution.py:1891-1903,7132-7159,7320-7338` `_resume_session_locks` LRU 上限 64（仅淘汰未持锁项）；`_resume_attempts` 容量裁剪 512 | `test_r_e07_gap_resume_session_locks_unbounded_growth` |
| G21/N4 | 已修 | `aep/autoscaler.py:457-461` terminal 迁移 `moved.append + migrated += 1` | `test_new_e_terminal_migration_count_metric_undercount` |

### 加固后命令与通过数

```powershell
# 1) 红队三文件（全绿）
& "D:\miniconda3\python.exe" -m pytest `
  modules/模块i_EurekaProkaryon/session/test_redteam_20261215_read.py `
  modules/模块i_EurekaProkaryon/session/test_redteam_20261215_health_recover.py `
  modules/模块i_EurekaProkaryon/session/test_redteam_20261215_busy_pool.py `
  -q --no-header -p no:cacheprovider
# → 60 passed (0.87s)

# 2) W8 门禁 + event/readmodel/aep 基线
& "D:\miniconda3\python.exe" -m pytest `
  modules/模块i_EurekaProkaryon/session/test_kernel_read_death_p0.py `
  modules/模块i_EurekaProkaryon/event `
  modules/模块i_EurekaProkaryon/readmodel `
  modules/模块i_EurekaProkaryon/aep `
  -q --no-header -p no:cacheprovider
# → 275 passed (66.65s)  [W8 12 + event/readmodel/aep 263；原基线保持]

# 3) 会话相关关键回归子集（20 文件）
#  → 167 passed (21.63s)
# 4) 会话读面/SSE/execution 回归子集（10 文件）
#  → 68 passed (26.37s)
```

### 加固新增测试

- 本轮未新增独立测试文件；红队 3 文件内全部 GAP 红用例已转 GREEN；上述 2 个“原红测试预期修正”已在本节标明。
- 额外回归覆盖：既有 `test_execution.py::test_kill_one_shard_fail_closed_and_isolated`（真进程 shard kill → created-only 仅迁移不写终态）在实现中回归暴露并已修复（`_recover` 对 terminal=None 仍释放旧 active lease 以便新分片 adopt），168 项相关测试已复跑通过。

### 加固残余 / 风险

1. **跨进程并发 `_recover`**：本轮并发协调（writer_active / adopt 锁 / pending 重试）为进程内；跨 router 副本仍依赖账本 fencing 与 event_run_terminal 唯一索引（未做跨进程 e2e 活测）。
2. **G18 引用保护边界**：仅保护「router meta 引用且池内无会话」的分片；池内有会话时依赖 migrator（生产 router.drain）同步更新 meta 引用（既有 real-process 用例已回归绿）。
3. **G7 健康面缓存**：池锁被长操作持有时 `/healthz` 返回最近缓存/最小块（显式 `snapshot_stale=true`），可能短暂滞后于真实池状态（以不阻塞可观测为优先）。
4. **G20 LRU**：并发持有同会话锁时不会淘汰在用锁；极端 >64 同时持锁会临时超过上限（后续可换引用计数清理）。
5. **G16 重试**：终态写失败当次显式 503 + `meta.recover_error` 审计；未内置指数退避重试，依赖下一次读/恢复触发重试。
6. **G3 容量**：durable 合成 meta 缓存上限 64，超量读可能重复拉 created/binding（成本有界、正确性不变）。
7. **全量 session 套件**：本轮运行了 275（W8+event/readmodel/aep）+167+68 回归子集，未跑 session 全目录所有文件（重型 e2e/环境依赖项按用例墙未纳入整轮）。
