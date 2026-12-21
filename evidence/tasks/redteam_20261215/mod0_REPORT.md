# 模块0 观测/守护侧红队报告（F34 守卫 · 2026-12-15）

- 对象：`modules/模块0_核适配层/` `f34_hang_guard.py` / `f34_eureka_guard.py` / `f34_eureka_guard_standalone.py` / `f34_guard_supervisor.py` + `test_f34_guard_resilience.py`（上一批四条交付）
- 剧本来源：`.trae/documents/20261215_模块i_红队剧本与破坏性实验批.md` F 节 R-F01..R-F08（I10）+ 发散新增 R-F09..R-F16
- 方法：popper-sword（骨架）+ popper-sword-coding（红先证 / 归因锚 / 三值）+ G0 元纪律（本节点为红队执行叶；未向下委派）
- 约束遵守：**未改生产代码**；只新增测试文件 `modules/模块0_核适配层/test_redteam_20261215_f34.py`（隔离 tmp_path 夹具，autouse 禁用真实 `time_wall_grant`，不写真实证据根）；未碰 `modules/模块i_EurekaProkaryon/**`、`public/**`、rules、`.eureka/**`、根 `AGENTS.md`、`current-note.md`；未启停 eureka 栈。

## 一、汇总

| 项 | 数 |
|---|---|
| 剧本总数（原 F 节 8 + 新增 8） | **16** |
| 脚本判定 PASS | **4**（R-F01 / R-F06 / R-F14 / R-F15） |
| 脚本判定 GAP | **12**（R-F02 / R-F03 / R-F04 / R-F05 / R-F07 / R-F08 / R-F09 / R-F10 / R-F11 / R-F12 / R-F13 / R-F16） |
| 脚本判定 BLOCKED | **0** |
| 测试用例总数 | **30**（14 PASS / 16 GAP-RED） |
| 回归（既有 `test_f34_guard_resilience.py` + `test_f34_guard_supervisor.py`） | **32 passed**（未弱化/未修改既有测试） |

命令与结果：

```
& "D:\miniconda3\python.exe" -m pytest modules/模块0_核适配层/test_redteam_20261215_f34.py -q --no-header -p no:cacheprovider
→ 16 failed, 14 passed in 3.10s   （16 failed = GAP RED，保留仓库留给加固波转 GREEN）

& "D:\miniconda3\python.exe" -m pytest modules/模块0_核适配层/test_f34_guard_resilience.py modules/模块0_核适配层/test_f34_guard_supervisor.py -q --no-header -p no:cacheprovider
→ 32 passed in 2.40s
```

## 二、剧本表（原 F 节 R-F01..R-F08）

| ID | 破坏实验 | 判定 | 证据 / 备注 |
|---|---|---|---|
| R-F01 | `guard_state.json` 截断/损坏/版本错/kind 错/guardKind 错/中途坏条目/空文件/非 dict → 干净启动不崩；失败后新状态仍可落盘恢复 | **PASS** | `test_rf01_corrupt_matrix_clean_start_and_fresh_persist_recovers`。校验 `f34_hang_guard.py:1646-1652`（schema/kind/guardKind）、`1707-1710`（构建期异常整体拒绝、半截 registry 不落）；空文件/截断/`[]`/`null` 全部 restore False，`state_restore_failed` 计数；重新 persist→restore True。 |
| R-F02 | 双 guard 同状态路径（pidfile 竞争）→ 不互相覆写损坏 | **GAP** | 2 个 GAP：① `test_gap_rf02_pidfile_owner_with_different_pid_heartbeat_allows_takeover`：live pidfile owner(pid=本进程) + 旧进程遗留的不同 pid heartbeat → `_acquire_pidfile()` 返回 True 直接接管（`f34_hang_guard.py:3369-3378` 不同 pid 心跳一律判 stale）。② `test_gap_rf02_shared_state_path_cross_guard_kind_clobbers_state`：同 state_path 下 f34e 写入覆盖 f34d（`state_file_path` `f34_hang_guard.py:391-398` 不带 guardKind；restore 在 `1646-1652` 因 guardKind 不匹配整份丢弃），f34d 重启静默丢状态。另 PASS 用例 `test_rf02_pidfile_live_owner_blocks_and_stale_allows_takeover` 覆盖同 pid 新鲜心跳阻挡/过期接管/release 只删自身 pidfile。 |
| R-F03 | 状态文件不可写/巨大 → 不崩、可降级 | **GAP** | ① PASS `test_rf03_unwritable_state_path_degrades_without_crash`：state_path 指向目录或 parent 为文件 → `_persist_state` False + `state_write_failures` 递增 + 无 `.tmp` 残留 + tick 不崩（`f34_hang_guard.py:596-628`、`1628-1631`）。② **GAP** `test_gap_rf03_state_restore_has_no_size_or_entry_bound`：`max_sessions=5` 时 state 含 200 registry 条目 + 500 terminated + 1MB padding，restore 全盘接受（registry=200 > 5）。`_restore_state` `f34_hang_guard.py:1674-1718` 无条目/尺寸上限，`read_json:569-575` 整文件加载。 |
| R-F04 | 快速崩溃循环 + 短暂恢复 → 退避计数不误清零；健康窗边界/时钟注入 | **GAP** | 2 个 GAP：① `test_gap_rf04_supervisor_brief_fresh_resets_backoff`：一次 alive+fresh 短暂样本触发 `_reset_backoff()`（`f34_guard_supervisor.py:226-232`、`196-201`），随后再次崩溃在 1025 立即拉起（launches=[1000,1015,1025]，`consecutiveFailures=0`、`backoffS=5.0`），无退避。② `test_gap_rf04_watch_brief_healthy_resets_crash_backoff`：status 序列 crash/短暂 healthy 交替 → `f34_eureka_guard_standalone.py:801-805` 每次 healthy 即把 `crash_backoff_s` 重置 base，backoffs=[2.0,2.0,2.0,2.0]（应递增）。PASS 用例 `test_rf04_supervisor_stale_boundary_uses_wall_clock_and_grace` 验证 wall 时钟 stale 边界 `>=4000`、supervisorAlive 仍在时等待、不在时 stop+force launch（`f34_guard_supervisor.py:260-275`）。 |
| R-F05 | 每 tick 都 IncompleteRead → 不崩、有界成本、degrade 事件限频 | **GAP** | ① PASS `test_rf05_get_retry_bounded_and_window_degrade_rate_limited`：默认 GET IncompleteRead 重试 1+1=2 次即抛 `KernelUnavailable`；`/message` retries=0（1 次）；`window_resolve_degraded` 每会话 60s 限频（`f34_hang_guard.py:793-885`、`950-957`、`2374-2390`）。② **GAP** `test_gap_rf05_source_unavailable_undecidable_event_not_rate_limited`：持续 status IncompleteRead 下 10 tick 写 10 条 `undecidable` 事件（`_emit_undecidable` `f34_hang_guard.py:3094-3104` + `3156-3158` 无去重/限频；`run()` 的 `tick_error` 也是每 tick 一条 `3309-3319`），事件日志随 tick 线性无界增长。 |
| R-F06 | `/message` 超大响应（>8MB）/慢读 → 被截断/超时、不 OOM、不重试放大 | **PASS** | `test_rf06_content_length_and_body_over_8mb_rejected_without_retry`：默认 8MB 上限下 Content-Length 超限在 read 前拒（read_calls=0，calls=1）；无 Content-Length 流式超限 `read(limit+1)` 检测拒（`f34_hang_guard.py:833-849`）。`test_rf06_slow_read_timeout_no_retry_and_guard_degrades`：`socket.timeout` 直接 `KernelUnavailable` 不重试（calls=1，`873-874`）；guard tick 降级 `undecidable` 不崩。 |
| R-F07 | `/healthz` 404/500/垃圾 JSON → 回退/降级正确 | **GAP** | ① PASS `test_rf07_probe_404_falls_back_and_500_degrades_and_client_invalid_json`：404 回落 `/session/status`；500 显式降级 False 且不再探；client.healthz 对非 JSON 返回 False、合法 JSON True（`f34_hang_guard.py:719-738`、`887-893`）。② **GAP** `test_gap_rf07_probe_accepts_200_non_json_garbage_without_fallback`：`default_canonical_probe` 对 200 非 JSON（`<html>not-eureka</html>`）直接判 True 且不回落 `/session/status`（只判 2xx，不读 body/不校验 JSON，`f34_hang_guard.py:727-730`）= 假就绪 fail-open。③ **GAP** `test_gap_rf07_client_healthz_accepts_null_json_payload`：client.healthz 对 `200 null` 判 True（`881-885`+`887-893` 不校验响应体形状）。 |
| R-F08 | 恢复旧 state 中 terminatedSessions 会话复活/增长 → 不错误抑制、有界 | **GAP** | ① PASS `test_rf08_restored_terminated_sessions_do_not_falsely_suppress`：restore 含历史 terminatedSessions 不影响其他合法候选（实际 `_terminated_sessions` 全代码从未被读取，仅写/持久化/清理，`f34_hang_guard.py:1524/1623/1701-1718/2984`）。② **GAP** `test_gap_rf08_terminated_sessions_unbounded_restore_and_growth`：max_sessions=5 时 restore 500 个 terminatedSessions 全收（`1701-1706` 无上限），且 `_prune_scope:1891-1895` 不裁剪；每 tick 全量持久化（`1623`）→ 无界增长。 |

## 三、新增剧本（发散追加 R-F09..R-F16）

| ID | 破坏实验 | 判定 | 证据 |
|---|---|---|---|
| R-F09 | 持久化窗口/windowCache 被篡改导致错误判决 | **GAP** | ① `test_gap_rf09_tampered_restored_window_negative_premature_terminate`：state 中 `windowMs=-1, windowResolved=True`（`SessionEntry.from_state_dict` `f34_hang_guard.py:1434` 对负值原样保留），刚活跃会话（seeded/lastActivity=now）在 `_candidate:2530-2537` 绕过 warm-up/静默判定 → `Decision(kind='terminate', target='ses_child', silence_ms=0, windowMs=-1)` 立即误杀。② `test_gap_rf09_tampered_window_cache_negative_accepted`：restore 的 `windowCache.windowMs=-7` 经 `_resolve_window` 缓存分支（`2279-2283`）直接采用，未像 found 分支（`2333` MIN/MAX 校验）那样校验；restore 路径 `1689-1693` 也无范围校验。 |
| R-F10 | 状态实例绑定（events/scope/lease）与跨实例混用 | **GAP** | ① PASS `test_rf10_state_instance_events_scope_lease_mismatch_rejected`：eventsPath 不同 / scope 不同 / 当前 leaseId 不同均 restore False，相同 leaseId True（`f34_hang_guard.py:1653-1673`）。② **GAP** `test_gap_rf10_lease_guard_bypassed_when_current_lease_missing`：state 保存 `leaseId="lease-old"`，当前 lease 文件缺失/不可读时 `current_id=None` 跳过校验（`1667-1673` 条件 `if current_id and current_id != saved_lease`），旧实例 rootAttempts=7 被混入恢复。 |
| R-F11 | 裁剪泄漏：侧表随 session churn 无界 | **GAP** | `test_gap_rf11_prune_scope_leaks_guard_side_tables`：`ingest_inventory([])` 后 registry 已裁剪，但 `_terminated_sessions` / `_root_attempts` / `_window_resolve_alert_ms` / 孤儿 `_window_cache` 键全部泄漏（leaks 四项）。`_prune_scope` `f34_hang_guard.py:1891-1895` 只清 registry+对应 windowCache；侧表声明 `1513-1524`，每 tick 随状态持久化 `1622-1623`。 |
| R-F12 | 恢复瞬时抑制标志 questionPending → 永久错误抑制 | **GAP** | `test_gap_rf12_restored_question_pending_blocks_arbitration_forever`：state 恢复 `questionPending=True`（`SessionEntry.from_state_dict:1442`），重启后 stream frontier 重置、无 `question.replied` 可回放，`ingest_status(busy)` 不清理该标记（仅 idle/question 事件清 `2027-2029/2248-2254`），`_entry_awaiting:2445-2447` + `_candidate:2506` 永久视同 awaiting human；静默 10 窗口仍 `Decision(kind='none', diagnostics={'ses_child': 'awaiting human'})`。 |
| R-F13 | 清单失败绕过节流并跳过廉价 status | **GAP** | `test_gap_rf13_inventory_failure_retried_every_tick_and_skips_status`：`list_sessions` 失败时 `_last_inventory_at_ms` 不更新（`refresh_sources` `f34_hang_guard.py:2053-2059` 仅在成功后赋值），5 tick 内 `list_sessions_calls=5`（每 tick 重拉全量 inventory）；且失败即 raise 使同 tick 的 `status` 廉价观测完全跳过（`status_calls=0`，`2085-2088` 在 inventory 之后）。 |
| R-F14 | 廉价观测：inventory 节流边界 / busy_only / 旧核回退语义 | **PASS** | `test_rf14_inventory_throttle_boundaries_and_zero_interval`：t+29999 不刷、t+30000 恰边界刷、时钟回退触发刷新且新基准生效、interval=0 每 tick 刷（`f34_hang_guard.py:2045-2051`）；5 tick status 全观测。`test_rf14_busy_only_query_and_old_kernel_status_shape`：status 携带 `query={"busy_only":"1"}`（`895-902`）；旧核返回全量/字符串 status 时 ingest_status 正确 busy/idle 并清 idle question（`2016-2029`）；非对象 `/session/status` 抛 `SourceUnavailable`。 |
| R-F15 | guard tick 异常吞掉行为 / 状态写失败隔离 | **PASS** | `test_rf15_run_loop_swallows_tick_exceptions_and_keeps_state`：tick 抛 `ValueError` 3 轮 → rc=0、tick_errors=3、3 条 tick_error 事件、stopped 事件、pidfile 释放（`f34_hang_guard.py:3305-3329/3336-3351`）。`test_rf15_persist_state_exception_is_isolated_from_tick`：state_file_path 抛异常被 `_persist_state` 捕获（`1628-1631`），tick 正常返回。 |
| R-F16 | 无 instance 元数据的 state 可混入任意实例 | **GAP** | `test_gap_rf16_state_without_instance_metadata_restores_into_any_guard`：state 文档缺 `instance` → `instance={}`，eventsPath/scope/lease 三项校验全跳过（`saved_events` None、`saved_scope` None == 当前 None、`saved_lease` None，`f34_hang_guard.py:1653-1673`），restore True 且 rootAttempts={'ses_x': 9} 生效；应 fail-closed 要求 instance 元数据存在且匹配。 |

## 四、GAP 汇总（加固方向）

| # | 剧本 | 现象（最小复现） | 证据 file:line | 建议加固方向 |
|---|---|---|---|---|
| G1 | R-F02 | 活 pidfile owner + 不同 pid 旧 heartbeat → 第二 guard 接管 pidfile | `f34_hang_guard.py:3369-3378` | 不同 pid 心跳不得直接判 stale 放行；pidfile 写入后立即落自身心跳/或在 acquire 前以心跳 pid 与 pidfile pid 交叉核验（缺失/不同且 pidfile 新则拒绝） |
| G2 | R-F02 | 同 state_path 下 f34d/f34e 互覆写，重启静默丢状态 | `f34_hang_guard.py:391-398,1646-1652` | state 文件名纳入 guardKind（或实例 hash）；同路径跨 guardKind 检测并拒绝/隔离 |
| G3 | R-F03 | restore 绕过 max_sessions 与文件体量上限（200 条目/max=5 接受） | `f34_hang_guard.py:569-575,1674-1718` | restore 前限文件尺寸 + 条目数上限（超限降级拒绝/截断并计数告警） |
| G4 | R-F04 | supervisor 单次短暂 fresh 重置退避；watch 单次 healthy 重置 crash 退避 | `f34_guard_supervisor.py:196-201,226-232`；`f34_eureka_guard_standalone.py:801-805` | 引入稳定期（连续 healthy ≥ crash_stable_s / 多次采样）才清退避；短暂恢复只重置 misses 不重置 backoff |
| G5 | R-F05 | 持续源故障每 tick 追加 undecidable（10 tick=10 条） | `f34_hang_guard.py:3094-3104,3156-3158,3309-3319` | 对同 reason 的 undecidable/tick_error 做窗口限频/聚合（首条+间隔+恢复事件），保留计数与心跳状态 |
| G6 | R-F07 | probe 对 200 非 JSON 直接判健康；healthz 接受 `null` | `f34_hang_guard.py:719-738,881-893` | probe 读有界 body 校验 JSON 形状（非 JSON/非对象回退 `/session/status`）；healthz 校验 JSON 对象及（若存在）ok/status 字段 |
| G7 | R-F08 | terminatedSessions restore 无上限、不裁剪、只写不读 | `f34_hang_guard.py:1623,1701-1706,1891-1895,2984` | 明确用途；加容量上限/TTL/按 scope 裁剪；restore 截断并计数 |
| G8 | R-F09 | 篡改负 windowMs / 负 windowCache 被接受并立即误判 terminate | `f34_hang_guard.py:1434,1689-1693,2279-2283,2530-2537` | 所有入口（restore/from_state_dict/cache）统一 clamp 到 `[MIN_HANG_WINDOW_MS, MAX_HANG_WINDOW_MS]`；越界拒绝并统计；负值视为状态损坏 |
| G9 | R-F10 | saved leaseId 存在但当前 lease 缺失时校验被跳过 | `f34_hang_guard.py:1667-1673` | saved_lease 非空时要求 current_id 精确相等（None 也判不匹配），fail-closed |
| G10 | R-F11 | scope 裁剪后 root_attempts/terminated/alert/cache 孤儿泄漏 | `f34_hang_guard.py:1513-1524,1891-1895` | `_prune_scope` 同步裁剪所有 per-session 侧表，并清理 registry 外的孤儿 cache 键 |
| G11 | R-F12 | 恢复的 questionPending 永久 block 仲裁（无事件回放可清） | `f34_hang_guard.py:1442,2027-2029,2445-2447,2506` | 不持久化瞬时抑制标志，或启动/stream 重连建立 frontier 时重置并记录；等待态应从当前源重新推导 |
| G12 | R-F13 | list_sessions 失败每 tick 重试全量 inventory 且跳过 status | `f34_hang_guard.py:2042-2059,2085-2088` | 失败也推进/指数退避 inventory 尝试时刻；inventory 失败时仍尝试廉价 status（或显式标注观测降级） |
| G13 | R-F16 | 缺 instance 元数据的 state 被任意实例恢复 | `f34_hang_guard.py:1653-1673` | 要求 instance 为 Mapping 且 eventsPath 非空且匹配；scope 字段按「缺失≠None」严格比较；不满足 fail-closed |

## 五、回归与残余

- 既有 `test_f34_guard_resilience.py`（14 passed）+ `test_f34_guard_supervisor.py`（18 passed）合计 **32 passed**，未修改/未弱化。
- 新测试文件：`modules/模块0_核适配层/test_redteam_20261215_f34.py`（30 用例；14 PASS 守住，16 GAP RED 保留）。
- GAP 测试均以 `test_gap_...` 命名，失败输出即最小复现；加固波逐条转 GREEN。
- 残余 / 未实证（诚实边界）：
  1. 未做真实 socket 慢读/真实子进程 kill（红队阶段不启停真实栈；慢读以 `socket.timeout` 注入等价异常路径验证）。
  2. 未做真实跨进程并发写同一 state 文件的竞态压力（仅验证了 pidfile 归属缺口与跨 guardKind 覆写；`atomic_write_json` tmp 命名仅含 pid，同进程双实例并发写仍是理论风险，未标定/未判 GAP）。
  3. `_persist_state` 每 tick 全量序列化+fsync（含 4096 会话时体量）无脏检查；无标定依据阈值，未判 GAP，仅登记观察。
  4. 只跑了 2 个 f34 既有回归文件；其余 `test_f34_*`（集成/逻辑等）未在本轮重跑（未改生产代码，风险低）。
  5. `time_wall_grant` 真实 grant 路径在测试中以 fixture 禁用，未覆盖 active grant 与守卫交互。

---

## 六、加固增强波结果（2026-12-15 加固执行叶）

- **已修 GAP**：**13 / 13**（G1–G13 全部转绿）；**仍开清单**：无；**NEEDS_DECISION**：无。
- **修改文件**：
  - `modules/模块0_核适配层/f34_hang_guard.py`
  - `modules/模块0_核适配层/f34_guard_supervisor.py`
  - `modules/模块0_核适配层/f34_eureka_guard_standalone.py`
  - `modules/模块0_核适配层/test_redteam_20261215_f34.py`（红队 30 用例转绿 + 追加 6 条加固回归）
  - `test_reports/redteam_20261215/mod0_REPORT.md`
- **未改**：`modules/模块i_EurekaProkaryon/**`、`public/**`、rules、`.eureka/**`、根 `AGENTS.md`、`current-note.md`、真实证据根文件；未启停 eureka 栈。

### 加固结果表

| GAP | 修复方式 | 对应转绿测试 | 状态 |
|---|---|---|---|
| G1 R-F02 pidfile 接管 | `_pidfile_owner_is_live_guard` 交叉核验 pidfile 身份（`heartbeatPath` 属当前守卫）与 pid/启动时延；不同 pid 心跳仅在「自己的近期 pidfile」启动窗口内阻挡；无/外来最小 pidfile 保持 E-04 旧语义（判 stale 允许接管） | `test_gap_rf02_pidfile_owner_with_different_pid_heartbeat_allows_takeover`、`test_rf02_pidfile_live_owner_blocks_and_stale_allows_takeover`、既有 `test_e04_pidfile_stale_reused_pid_is_taken_over` | ✅ 已修复 |
| G2 R-F02 同路径互覆写 | `_persist_state` 检测已存在不同 `guardKind` 时路由到 per-kind sidecar `<state_path>.<guardKind>.json`；`_restore_state` 在主文件 kind 冲突时回退读本 kind sidecar；主路径无冲突保持原路径兼容 | `test_gap_rf02_shared_state_path_cross_guard_kind_clobbers_state`、`test_hardening_rf02_sidecar_preserves_both_guard_kinds` | ✅ 已修复 |
| G3 R-F03 restore 无上限 | `_restore_state` 先检文件尺寸（`max_state_bytes` 默认 32MB，超限拒绝记 `state_restore_oversize`）；registry/windowCache/rootAttempts 按 `max_sessions` 截断并记 `state_restore_truncated`；终止会话按 cap 截断 | `test_gap_rf03_state_restore_has_no_size_or_entry_bound`、`test_hardening_rf03_state_oversize_and_missing_instance_fields`、`test_rf03_unwritable_state_path_degrades_without_crash` | ✅ 已修复 |
| G4 R-F04 退避误清零 | supervisor：新增 `_healthy_since`，连续健康 ≥ `crash_stable_s` 才 `_reset_backoff`，短暂 fresh 只置 RUNNING 不清退避；快速崩溃比较边界改 `<=`。watch：新增 `watch_healthy_reset_s`（默认 30s），持续健康 ≥ 该值才重置 `crash_backoff_s`，短暂 healthy 只重置 `misses` | `test_gap_rf04_supervisor_brief_fresh_resets_backoff`、`test_gap_rf04_watch_brief_healthy_resets_crash_backoff`、`test_hardening_rf04_watch_sustained_healthy_clears_backoff`、既有 `test_f34_supervisor_rapid_crash_uses_exponential_backoff` / `test_standalone_watch_crash_backoff_grows` | ✅ 已修复 |
| G5 R-F05 持续事件写放大 | 新增 `_allow_degrade_event`（burst=2 + 周期间隔 `max(tick_ms*60, 60s)` + suppressed 计数）：`undecidable` 与 `tick_error` 同 reason 先 2 条后限频，周期聚合事件带 `suppressedSinceLast`；`stats` 全量计数与心跳状态每 tick 保留 | `test_gap_rf05_source_unavailable_undecidable_event_not_rate_limited`、`test_hardening_rf05_undecidable_periodic_aggregation`、既有 `test_run_loop_catches_tick_exception_and_continues` | ✅ 已修复 |
| G6 R-F07 假健康载荷 | `default_canonical_probe` 有界读 body（64KB）：2xx 空 body 兼容旧契约，非空必须为 JSON object，否则回落 `/session/status`；`KernelHTTPClient.healthz` 仅接受 JSON object（拒绝 `null`/垃圾） | `test_gap_rf07_probe_accepts_200_non_json_garbage_without_fallback`、`test_gap_rf07_client_healthz_accepts_null_json_payload`、`test_hardening_rf07_probe_garbage_falls_back_to_valid_status`、`test_rf07_probe_404_falls_back_and_500_degrades_and_client_invalid_json` | ✅ 已修复 |
| G7 R-F08 terminatedSessions 无界 | 明确用途为「有界信息性终止记录（不用于抑制）」；新增 `_max_terminated_cap = min(max_sessions, 1024)`，add 时容量淘汰、restore 截断、`_prune_scope` 按 scope 清理 | `test_gap_rf08_terminated_sessions_unbounded_restore_and_growth`、`test_rf08_restored_terminated_sessions_do_not_falsely_suppress` | ✅ 已修复 |
| G8 R-F09 篡改窗口误判 | `_window_floor = min(MIN_HANG_WINDOW_MS, 合法 config.window_ms)`；restore/cache/`_resolve_window`/`_candidate` 统一校验（负值/0/超 MAX/低 floor 拒绝）；缓存越界清除，entry 越界 fail-closed 重置为默认且置未解析并计数 | `test_gap_rf09_tampered_restored_window_negative_premature_terminate`、`test_gap_rf09_tampered_window_cache_negative_accepted` | ✅ 已修复 |
| G9 R-F10 lease 校验跳过 | `saved_lease` 非空时要求当前 lease `current_id == saved_lease`（None/缺失均不匹配）→ fail-closed 拒绝 restore | `test_gap_rf10_lease_guard_bypassed_when_current_lease_missing`、`test_rf10_state_instance_events_scope_lease_mismatch_rejected` | ✅ 已修复 |
| G10 R-F11 scope 裁剪泄漏 | `_prune_scope` 同步清理不在 registry 的 `windowCache`（含孤儿键）、`_root_attempts`、`_terminated_sessions`、`_window_resolve_alert_ms` | `test_gap_rf11_prune_scope_leaks_guard_side_tables` | ✅ 已修复 |
| G11 R-F12 questionPending 永久抑制 | `to_state_dict` 不再持久化瞬时 `questionPending`/`inFlightPart`（写 False）；`from_state_dict` 不从 state 恢复这两个标志；restore 统计 `transient_flags_reset` | `test_gap_rf12_restored_question_pending_blocks_arbitration_forever` | ✅ 已修复 |
| G12 R-F13 清单失败绕过节流/跳过 status | `refresh_sources` 在 `list_sessions` 失败时推进 `_last_inventory_at_ms`、记录 `_inventory_error` 与 degraded 快照，继续完成廉价 `status`/permission/question 观测后再 raise `SourceUnavailable`；错误保持到下一次成功清单刷新 | `test_gap_rf13_inventory_failure_retried_every_tick_and_skips_status`、`test_hardening_rf13_inventory_failure_recovers_after_interval` | ✅ 已修复 |
| G13 R-F16 缺 instance 元数据 | `_restore_state` fail-closed：要求 `instance` 为 Mapping，且 `eventsPath` 非空匹配、`scopeDirectory` 键存在并严格比较、`leaseId` 键存在且类型合法；缺任一即拒 | `test_gap_rf16_state_without_instance_metadata_restores_into_any_guard`、`test_hardening_rf03_state_oversize_and_missing_instance_fields` | ✅ 已修复 |

### 加固波命令与通过数

```
# 红队文件（30 原用例 + 6 条加固回归）
& "D:\miniconda3\python.exe" -m pytest modules/模块0_核适配层/test_redteam_20261215_f34.py -q --no-header -p no:cacheprovider
→ 36 passed in 3.03s

# 全部既有 f34 测试（含 resilience 14 / supervisor 18 / eureka_guard / logic / integration / pacing / adapter / mapping / stream / limits / transport）
$files = Get-ChildItem modules/模块0_核适配层 -Filter "test_f34_*.py" | ForEach-Object { $_.FullName }
& "D:\miniconda3\python.exe" -m pytest @files -q --no-header -p no:cacheprovider
→ 206 passed, 1 skipped in 83.93s

# 相关规模守卫回归
& "D:\miniconda3\python.exe" -m pytest modules/模块0_核适配层/test_r18_session_scale_guard.py -q --no-header -p no:cacheprovider
→ 5 passed in 1.78s
```

### 加固波残余与风险

1. **G1 语义边界**：G1 以 pidfile 的 `heartbeatPath` 身份字段区分「本守卫近期 pidfile 的启动窗口」与「外来/最小 pidfile」；既有 `E-04`（外来 fresh heartbeat 且最小 pidfile）保持允许接管，这是为不回归既有契约而保留。红队 G1 夹具已补全为真实 guard pidfile 身份字段（断言未变）。
2. **G8 下界口径**：持久化窗口校验 floor = `min(MIN_HANG_WINDOW_MS, config.window_ms)`，因既有 eureka 测试/config 使用 250/300/400ms 合法小窗口；负值/0/超 MAX 一律拒绝；task-part 读取仍按 `[MIN_HANG_WINDOW_MS, MAX]` 校验。
3. **G3 截断 vs 拒绝**：单条目超 `max_sessions` 采用截断并计数（保留可用状态），文件尺寸超 `max_state_bytes` 采用整份拒绝并计数；两者都 fail-closed 计数。
4. **G5 观测断言更新**：原红队 PASS 观测用例 `test_rf15_run_loop_swallows_tick_exceptions_and_keeps_state` 原先钉「3 tick=3 条 tick_error」，与 G5 限频契约冲突，已同步为新契约：`tick_errors==3` 保留、事件=burst 2、`tick_error_events_suppressed==1`、rc/stopped/pidfile 释放不变（非 GAP 判据放宽；既有 `test_f34_guard_resilience` 的 2 tick=2 事件断言仍原样通过）。
5. **G2 并发首写竞态**：sidecar 冲突判定为读后写（非跨进程锁）；两 kind 首次并发写同一空路径的理论竞态尚未压测；跨 kind 顺序写/重启恢复已由用例验证。
6. **G10 eureka 扩展表**：base 侧表已按 scope 裁剪；eureka 的 `_root_repacing_attempts/_pending_repacing/_last_cancel_reason` 仍在 kernel endpoint 变更/重启时清空（未在本次 G10 清单内，登记观察）。
7. **未做**：真实 socket 慢读实测（沿用异常注入）、真实多进程 state 并发写压测、`time_wall_grant` active grant 交互、真实 eureka 栈重启活测（保持停止态）。
8. **测试范围**：全量 `test_f34_*.py`（206 passed / 1 skipped）+ `test_r18_session_scale_guard.py`（5 passed）；未跑模块0 其余无关套件。
