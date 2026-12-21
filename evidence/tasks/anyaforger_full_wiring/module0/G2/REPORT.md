# G2 · 模块0 守护统一与 f34 终止退役（叶自评，不越级宣称全局闭合）

## 结论

- **范围**：模块0 守护族（f34e/f34 基类/f34_guard_supervisor/bridge_guardian/kernel_guardian/u0_aux_guardian/guardian_config）+ `start_dev.py` chatbox 看护覆盖。
- **统一原则**：无独立死亡证据永不 terminate / 重启；health miss / slow / unknown / rootStrict 到期只观察 + 升级（EC-6/L2 / awaitingHumanDecision）。
- **红先证两跑**：
  - RED：`red_before_green/RED_new_criteria.log` → **16 failed, 7 passed**（旧实现会 terminate/restart/缺 helper/缺阈值源属性）
  - GREEN：`red_before_green/GREEN_new_criteria.log` → **23 passed**
  - 回归：`GREEN_regression_module0_guardians.log` → **409 passed, 1 skipped**；`GREEN_regression_updated_tests.log` → **175 passed, 1 pre-existing unrelated failure**
- **写面**：仅改本叶授权文件 + 测试 + 本报告 + 变更档；未写 `public/**`、cherry、核、模块17、`.eureka/.anchors`、四锚；未启停活栈/未按名杀进程。

## 一、改动文件与改前-改后 hash

| 文件 | 改前 sha256 | 改后 sha256 | 变更摘要 |
|---|---|---|---|
| `start_dev.py` | `3d83d8165a175168e033d6fcb7fbdcbd2655416be804edd76266bfe7442221c9` | `4cff647e4454c9217a22a7d917fae9dcfc3783e1f787e95eac24b2af00038d05` | 新增 `_ensure_chatbox_guardian_coverage` + `_startup_chatbox` 接线；写前复核 hash/mtime/size 无并发漂移 |
| `bridge_guardian.py`（根级） | `39c456208f477273ae2ef7a6c829f5a8a2d1fe7cc89715fcd4db5c371ef09a87` | `8bec36e0289c716c008f84809530280e42720c8fa6ee2aace4a60ec8c1e5a399` | SharedBridgeSupervisor/BridgeGuardian health miss 只观察/升级；仅独立死亡证据重启；清旧 owned-hung kill 路径 |
| `modules/模块0_核适配层/f34_eureka_guard.py` | `2cb72413f88c4c72c10203c7badb773d0321e4d8cac8b85b565eb5c1cbb4a7fc` | `f133f9a2c0b1705a412323aa52fcdf8922e63caf73e367a8b40a193b7a7ffd3d` | 旧 transport/rootStrict/opt-in terminate 退役；只观察/升级；阈值+pacing 单源；heartbeat `terminatePolicy` |
| `modules/模块0_核适配层/f34_hang_guard.py` | `0304ce921e9954fc35a8376ef84b71d6551c69407f4e1a285f0894a46b899f73` | `ddb8f5d53d9ee07c92273e5a777c7f2c09ea1bfe111eee8a668a3a3a9c01b2c0` | 基类注入 `death_evidence_provider`；无证据显式拒绝 terminate + `terminate_suppressed` 事件；DEFAULT_WINDOW_MS 单源 |
| `modules/模块0_核适配层/f34_guard_supervisor.py` | `50b9a6bcdf0fb11a6b0e16d58ac8797a416e350271d293c162920251d813a1e9` | 同改前（未改） | 核对：无 `terminate_session` / session 判死，仅按 pidfile 精确 PID 看护/重启 guard 进程 |
| `modules/模块0_核适配层/kernel_guardian.py` | `13785abd53b55545b8829158bab4f830fe5623afa04c250513423ebb7dcbef39` | `23ef45e3ed04f92ec506109345f324520ce35264298fd4f09ecb382f0ed32d89` | 存活 pid 一律 no-kill（取消 comm 分叉）；`_reclaim_unhealthy`/`action=reclaim` 退役 → `ours_unhealthy_no_kill` 升级；pacing 单源 |
| `modules/模块0_核适配层/guardian_config.py` | `e46a5bc50e8e3e8ffa55f1c433b6871bd695bfce8022a44b1c411293a59c6de1` | `391435fdb35a1f7441bb1e4db70e9f634c1f189a6edff73cef86cf96a483fbee` | 阈值单源=`module17:anyaforger_public`（公开 `get_thresholds/get_policy_thresholds/THRESHOLD_VERSION`）；新增 `F34_THRESHOLDS`/`GUARDIAN_PACING`/`threshold_version()`/`policy_thresholds()`；本地无等价键显式登记映射 |
| `modules/模块0_核适配层/u0_aux_guardian.py` | `ada9c6b80b89fedb528c6f805c9bec6f99989ca47c027ce8818fe5ee3d3d6673` | `c0bf8ad08983ac281e76756905cb2ba50947f3aca7620b6a410e63a2608572bb` | ward 存活额外健康失败只观察；核 health miss 只升分（`kernel_unobservable_escalated`）；仅 `kernel_death_evidence_fn` 独立证据退出 |

- 并发检查：`start_dev.py` 写前 hash `3d83d816…` 与开工记录一致（mtime/size 未漂移），仅改本叶 helper/接线区段，写后 `4cff647e…`；已记录于 `verify_g2.log`。
- 复算：`python -X utf8 test_reports/anyaforger_full_wiring/module0/G2/verify_g2.py` → `verify_g2.log`（含 before/after hash + grep 计数）。

## 二、逐项处置表（FC4/FC8）

| 执行器 / 项 | 处置 | 证据/测试 |
|---|---|---|
| f34e 旧 transport terminate（`transport_terminate_retired=False`） | **退役**：字段保留可读不再启用；无独立死亡证据返回 observe/escalate；`terminate_calls=0` | `test_f34_terminate_retired.py::test_legacy_transport_terminate_retired_false_no_longer_kills`；`test_f34_transport_retire.py` 已迁移；grep `root_strict_connected_opt_in_disabled=0` |
| f34e rootStrict connected opt-in | **退役**：`_can_terminate_on_root_strict` 恒 False；`transport_root_strict_connected_terminate` 保留可读显式拒绝；`rootStrict` 到期只升级/等待人类 | `test_f34_terminate_retired.py::test_root_strict_connected_opt_in_switch_no_longer_enables_terminate`、`test_root_strict_connected...`；heartbeat `terminatePolicy.root_strict_connected_terminate=refused_retired` |
| f34 基类 `HangGuard.terminate_session` | **对齐**：默认无 `death_evidence_provider` → 显式拒绝（`terminate_suppressed`/awaitingHumanDecision，client.terminate=0） | `test_f34_terminate_retired.py::test_base_hang_guard_refuses_terminate_without_independent_death_evidence` |
| 独立死亡证据路径 | **保留**：显式 provider / comm `disconnected_confirmed` 仍允许清理 | `test_independent_death_evidence_still_allows_cleanup`、`test_f34_transport_retire.py` death tests |
| `f34_guard_supervisor` | **核对对齐，无改动**：无 session terminate/判死；仅按 pidfile 精确 PID 看护 guard 进程 | grep `terminate_session=0`（verify_g2.log）；`test_f34_guard_supervisor.py` 通过 |
| `SharedBridgeSupervisor`（bridge_guardian） | **对齐**：health miss 只观察/升级（`owned_unhealthy_observed` / `unobservable_no_death_evidence`）；仅 owned 进程退出 / sidecar 进程已死（且端口未监听）才重启；外来占口 `skipped_occupied` 保留；移除 `_owned_hung_identity`/`_terminate_owned_hung_proc` 旧 kill 路径 | `tests/test_bridge_guardian_no_kill.py`、`tests/test_bridge_guardian_owned_hung.py`、`tests/test_r93_guardian_strict_bind.py`；grep 旧方法 0 命中 |
| `BridgeGuardian` 栈内守护 | **对齐**：周期 health miss 达阈值只发 `owned_unhealthy_observed`，不 terminate/不重启；仅 `proc.wait` 退出码（独立死亡证据）走既有退避 respawn | `tests/test_bridge_guardian_no_kill.py::test_bridge_guardian_health_miss_alive_never_kills_then_exit_respawns`、`test_bridge_guardian_owned_hung.py` |
| `start_dev.py` chatbox ensure 覆盖 | **补齐**：新增 `_ensure_chatbox_guardian_coverage`（外部托管检测 + 核/f34 ensure-only + lazy_deferred 显式 WARN）；`state.guardian_coverage` 暴露 kernel/f34/bridge | `tests/test_start_dev_chatbox_guardian_coverage.py`（4 tests）；`tests/test_start_dev_chatbox_bridge_standalone.py` 回归通过 |
| `kernel_guardian` 存活 pid health miss | **对齐**：取消 `comm_enabled` 分叉，存活 pid 一律只升级 `kernel_slow_unobservable`；仅 lease pid 退出后 3 连失 respawn | `test_kernel_guardian_no_kill.py`、`test_mod17_guardian_no_kill.py`、`test_u0_kernel_guardian.py`、`test_u0_kernel_guardian_p3_deep_health.py`、`test_kernel_guardian_prokaryon.py` |
| `OURS_UNHEALTHY_CONFIRM_THRESHOLD` 旧路径 | **退役 reclaim**：常量保留=3 用于观察/升级计数；`action=reclaim`/`_reclaim_unhealthy` 删除；达阈值返回 `fail_loud:ours_unhealthy_no_kill` + 升级事件，不杀 pid/不清 lease/spawn=0 | `test_kernel_guardian_no_kill.py::test_ours_unhealthy_no_reclaim_kill_after_confirmations`、`test_f36_w5a_gaps.py` A17/c3c 已迁移 |
| `u0_aux_guardian` ward 存活健康失败 | **对齐**：只发 `ward_unhealthy_observed`（awaitingHumanDecision），不 terminate/不重启；仅 `proc.poll()` 退出码才重启 | `test_u0_aux_guardian_no_kill.py`、`test_u0_aux_guardian.py` |
| `u0_aux_guardian` 核 health miss | **对齐**：达阈值只发 `kernel_unobservable_escalated`、不 terminate ward、守护继续；仅显式 `kernel_death_evidence_fn`（独立证据）才 `_kernel_dead` 退出 | `test_u0_aux_guardian_no_kill.py::test_kernel_unobservable_no_ward_kill_then_death_evidence_exits` |
| `u0_aux_guardian` spawn 失败清理 / 显式 stop | **保留**（非 health-miss 判死）：CREATE_SUSPENDED assign/resume 失败时精确清理未运行子进程、显式 `_shutdown`/`stop_flow` 精确 PID 停止；理由=生命周期清理/运维停止，非存活健康判死 | `test_u0_aux_guardian.py` h2/h3/stop_flow tests |
| `comm_health` 四态/阈值 | **保留**（G1 写面，未改）；aux/kernel/bridge 消费的阈值经 guardian_config 对齐模块17 | `test_bridge_guardian_config.py::test_c5/c6` |
| 阈值注释矛盾（③-C10） | **修复**：`guardian_config.py`/`bridge_guardian.py` 的「判死/health miss kill」旧注释更新为观察/升级语义；单源来源显式 `THRESHOLD_SOURCE=module17:anyaforger_public` | `test_bridge_guardian_config.py` c5/c6 |
| 阈值注释矛盾（③-C5：V1/F34 主兜底） | **未修（超写面）**：位于 `modules/模块i_EurekaProkaryon/session/config.py:164-168`（K2 内核写面），按写面纪律登记残差给组长/K2 | 见残差 ④ |
| 阈值单源映射 | 见 `guardian_config.py` 顶部登记：kernel/bridge miss+poll、lease_ttl、f34 window/observe/escalate、pacing attempts/interval、aux miss/max/window 来自模块17；`quiesce_threshold`/`restart_backoff_s`/`stable_reset_s`/`ward_startup_grace_s`/`status_stale_s` 本地保留（显式登记，模块17 无等价键）；键名兼容保留 | `test_bridge_guardian_config.py::test_c5_module17_threshold_single_source`、`test_c6_executor_defaults_read_module17_mapping` |

## 三、复算命令与结果

```powershell
# 红先证两跑（新判据）
python -m pytest modules/模块0_核适配层/test_f34_terminate_retired.py tests/test_bridge_guardian_no_kill.py modules/模块0_核适配层/test_kernel_guardian_no_kill.py modules/模块0_核适配层/test_u0_aux_guardian_no_kill.py tests/test_start_dev_chatbox_guardian_coverage.py modules/模块0_核适配层/test_bridge_guardian_config.py -q -p no:cacheprovider
# RED: 16 failed, 7 passed -> red_before_green/RED_new_criteria.log
# GREEN: 23 passed -> red_before_green/GREEN_new_criteria.log

# 回归（G2 目标套件）
python -m pytest tests/test_bridge_guardian.py tests/test_bridge_guardian_owned_hung.py modules/模块0_核适配层/test_f34_eureka_guard.py modules/模块0_核适配层/test_f34_hang_guard_logic.py modules/模块0_核适配层/test_f34_hang_guard_integration.py modules/模块0_核适配层/test_f34e_transport_wiring_and_root_strict.py modules/模块0_核适配层/test_f34_transport_retire.py modules/模块0_核适配层/test_f34_guard_supervisor.py modules/模块0_核适配层/test_f34_guard_resilience.py modules/模块0_核适配层/test_f34_pacing_reconnect.py modules/模块0_核适配层/test_f34_prokaryon_adapter.py modules/模块0_核适配层/test_f34_stream_ready_semantics.py modules/模块0_核适配层/test_f34_session_mapping.py modules/模块0_核适配层/test_f34_subagent_limits_timeouts.py modules/模块0_核适配层/test_redteam_20261215_f34.py modules/模块0_核适配层/test_mod17_guardian_no_kill.py modules/模块0_核适配层/test_u0_kernel_guardian.py modules/模块0_核适配层/test_u0_kernel_guardian_p3_deep_health.py modules/模块0_核适配层/test_kernel_guardian_prokaryon.py modules/模块0_核适配层/test_kernel_lease_ttl.py modules/模块0_核适配层/test_u0_aux_guardian.py modules/模块0_核适配层/test_hsg_cui_guardian_integration.py tests/test_start_dev_chatbox_bridge_standalone.py tests/test_start_dev_guardian_ensure.py -q -p no:cacheprovider
# 409 passed, 1 skipped -> red_before_green/GREEN_regression_module0_guardians.log

# hash / grep 证据
python -X utf8 test_reports/anyaforger_full_wiring/module0/G2/verify_g2.py
```

## 四、残差 / 既有失败 / 未闭合

1. **既有失败（非本叶新增；相关文件/区段未改或位于他支线写面）**：
   - `tests/test_start_dev_chatbox_hsg.py` 3 项（`_startup_chatbox` 未调用 `_ensure_chatbox_hsg`，为 2026-12-04 注释所述历史回归；本叶未改 HSG 接线）
   - `tests/test_start_dev_startup_defects.py` d1/d6 2 项（`cleanup` / `cmd_stop` 区段，非本叶改动区段）
   - `tests/test_f34_eureka_guard_standalone.py` 3 项（stop/launch_detached；本叶未改 standalone 文件）
   - `modules/模块0_核适配层/test_f36_w5a_gaps.py::test_A10f_resolve_shared_kernel_port_static_no_runtime_ports` 1 项（断言 cherry `portSpectrum.ts` 旧函数 `resolveLeaseKernelPort`，当前文件已由他支线改为 `tryResolveSharedKernelPort`；非本叶写面）
2. **B 报告 ③-C5 注释矛盾**：`modules/模块i_EurekaProkaryon/session/config.py:164-168`（V1/F34 主兜底）在 K2 内核写面，本叶未写；请组长转 K2 处理。
3. **`_ensure_chatbox_guardian_coverage` 生产默认路径**：外部核在线且无 f34 时 ensure-only 调用 `_wire_hang_guard`（默认 WARN 不阻断）；核不在线时 `lazy_deferred` + WARN（不 eager 起核/守护，保持 f43 lazy 语义）。真实活栈通道 B 验证属 V1/人类活测停点。
4. **通道 B**：本叶仅通道 A 隔离测试；通道 B 隔离活测由 V1 按 `anyaforger_full_wiring_live@v1` 执行/登记。
5. **既有失败基线**：本叶未对上述既有失败做全量基线复跑（无改前完整日志）；其触发文件/断言均在本叶改动文件/区段之外。
