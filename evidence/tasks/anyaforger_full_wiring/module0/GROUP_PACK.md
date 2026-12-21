# anyaforger-full-wiring · 模块0分支（G1/G2）组级收口包（GROUP_PACK）

> 生产者：模块0分支 group lead（中层，自建 task_id 以主线程捕获为准）
> 消费者：主线程 / V1 独立验证 / D1
> 状态：**组级验收通过；工作包三值 = `未闭合`（program-level 实现+通道 A 通过；待 V1 独立复核、通道 B 隔离活测、人类 [V]——本组不越级宣称全局闭合）**

## 一、组级契约与基线（冻结）

- 唯一 canonical 契约：`public/schema/terminal/session_state_view.schema.json` **1.4.0**（optional `axes` + `run_id` pattern 收紧）、`public/schema/module17/state_envelope.schema.json` **1.0.0**、`public/interface_stub/anyaforger_api.pyi` **1.0.0**（P0 已由 Geass 落盘，本组只读）。
- 模块17 装载口径（全组统一）：`sys.path` 加 `modules/模块17_anyaforger-system` → `from anyaforger_public import create_provider, AnyAForgerProvider` + 公开映射/校验/阈值函数；**只消费公开入口，不 import 私有实现**。
- 统一判死原则（G2 + G1 共用）：`unknown≠dead / slow≠dead / transport-never-terminal / closed≠dead`；仅独立死亡证据（进程退出 / owned pid 死 / sidecar 进程已死 / 显式 death_evidence_provider）才 terminate 或重启；health miss / slow / unknown / rootStrict 到期只观察+升级等待人类。
- 写面互斥：G1 = `u0_kernel_adapter.py` / `u0_http_bridge.py` / `comm_health.py` + 对应测试；G2 = `f34_eureka_guard.py` / `f34_hang_guard.py` / `f34_guard_supervisor.py` / `bridge_guardian.py`（根级）/ `kernel_guardian.py` / `guardian_config.py` / `u0_aux_guardian.py` / `start_dev.py` + 对应测试。逐对不相交，已核对无越界写（无 `public/**`、cherry、`.eureka/.anchors`、四锚冻结区、模块17 写）。

## 二、逐点三值 / 证据 / 残差 / task_id

| 点 | 三值 | task_id（真实，来自 task 工具返回） | 主证据 | 组级复跑（独立于叶） | 残差 |
|---|---|---|---|---|---|
| **G1** | `未闭合`（组级实现+通道A通过） | `ses_d863d8c16ffeCen13LHDqIMdQl` | `test_reports/anyaforger_full_wiring/module0/G1/REPORT.md`；`RED_reverted.log`（13 failed/108 passed）；`GREEN_targeted.log`（121 passed）；`REGRESSION.log`（119 passed/2 skipped）；变更档 `.trae/documents/20261215_模块0_u0桥comm契约接线.md` | 本人复跑目标 7 文件：**121 passed in 2.18s**；三生产文件 SHA256 与报告一致 | ① 内核 `session/activation.py` 的 `session_state_view` pin 仍 1.3.0（K1a 写面，本组禁改；V1 集成复核须确认 K1a 同步）；② 既有宽回归失败（非本组引入，清单见下）；③ 通道 B/人类活测未做 |
| **G2** | `未闭合`（组级实现+通道A通过） | `ses_d863d1f81ffeM48C9eSV80VLzJ` | `test_reports/anyaforger_full_wiring/module0/G2/REPORT.md`；`red_before_green/RED_new_criteria.log`（16 failed/7 passed）；`GREEN_new_criteria.log`（23 passed）；`GREEN_regression_module0_guardians.log`（409 passed/1 skipped）；`GREEN_regression_updated_tests.log`（175 passed/1 pre-existing）；`verify_g2.log`；变更档 `.trae/documents/20261215_模块0_守护统一与f34退役.md` | 本人复跑新判据 6 文件：**23 passed in 1.09s**；生产文件 SHA256 与报告一致；抽查 f34 基类/f34e `terminate_session` 均先 `_independent_death_evidence()` 门禁 | ① B 报告 ③-C5 注释矛盾在 `modules/模块i_EurekaProkaryon/session/config.py:164-168`（K2 写面，本组禁改，转 K2）；② 既有失败清单（见下）；③ 通道 B/人类活测未做 |

## 三、G1 关键交付与证据定位

- 模块17 生产消费（grep 实测）：
  - `modules/模块0_核适配层/u0_kernel_adapter.py:86` 公开入口、`:875` `create_provider`、`:5365-5366` `provider.build_envelope` / `axes_payload`；`:5165`/`:5345` `_tx_validate_axes_payload`/`validate_state_axes_payload`；`:5417` `_tx_validate_state_view` 校验 `axes`；compat 透传。
  - `modules/模块0_核适配层/u0_http_bridge.py:173` 公开入口、`:216` `create_provider`、`:5458-5459` envelope/axes_payload、`:4761` pin `"session_state_view": "1.4.0"`（另有 `:12617`/`:12837` 启动装配）。
  - `modules/模块0_核适配层/comm_health.py:60` 公开入口、`:206` `create_provider`、`:667`/`:669` `map_transport_health`。
- 行为：`axes` 1.4.0 值域/跨轴不变量/未知键校验；旧帧无 `axes` 行为保持；桥 `/api/session` 列表与 `/api/session/status`（`?with_axes=1` 等）add-only canonical 轴/`axes`；`/healthz.comm` 无真实采样时显式 `unknown`、不覆盖真实采样；B04 xfail 移除并真拒绝 `rs3\n`；1.3.0 断言更新为 1.4.0。
- 测试：修改 `test_u0_compat_state_axes_passthrough.py`、`test_state_idempotency_redteam.py`、`test_activation_handshake_bridge.py`、`test_healthz_channel_truth.py`、`test_comm_health_transport.py`、`test_m17_comm_healthz_block.py`；新增 `test_u0_module17_wiring.py`。

## 四、G2 关键交付与证据定位（逐项处置表摘要）

| 项 | 处置 | 主要测试 |
|---|---|---|
| f34e 旧 transport terminate / rootStrict opt-in | 退役：字段保留可读但不启用终止；无独立死亡证据只观察/升级/等待人类；heartbeat `terminatePolicy`（`root_strict_connected_terminate="refused_retired"`） | `test_f34_terminate_retired.py`；`test_f34_transport_retire.py`、`test_f34e_transport_wiring_and_root_strict.py` 已迁移 |
| 基类 `f34_hang_guard.terminate_session` | 注入 `death_evidence_provider`；默认无证据显式拒绝（`terminate_suppressed` + awaitingHumanDecision） | `test_f34_terminate_retired.py::test_base_hang_guard_refuses_terminate_without_independent_death_evidence` |
| `bridge_guardian.py`（SharedBridgeSupervisor + BridgeGuardian） | health miss 只观察/升级（`owned_unhealthy_observed`）；仅进程退出/sidecar 已死+端口未监听才重启；外来占口 `skipped_occupied` 保留；旧 `_terminate_owned_hung_proc`/`owned_hung_detected` grep 0 命中 | `tests/test_bridge_guardian_no_kill.py`、`tests/test_bridge_guardian_owned_hung.py`、`tests/test_bridge_guardian.py` |
| `start_dev.py` chatbox ensure | 新增 `_ensure_chatbox_guardian_coverage`（外部托管检测 + 核/f34 ensure-only + lazy_deferred 显式 WARN）+ `_startup_chatbox` 接线；写前 hash `3d83d816…` 写后 `4cff647e…`，无并发漂移 | `tests/test_start_dev_chatbox_guardian_coverage.py`（4 tests） |
| `kernel_guardian` | 存活 pid 一律 no-kill；仅确死/lease pid 退出后按阈值 respawn；`reclaim`/`_reclaim_unhealthy` 退役为 `ours_unhealthy_no_kill` 升级（spawn=0） | `test_kernel_guardian_no_kill.py`、`test_mod17_guardian_no_kill.py`、`test_u0_kernel_guardian*.py`、`test_kernel_guardian_prokaryon.py` |
| `u0_aux_guardian.py`（辅助 HSG/CUI） | ward 存活健康失败→仅 `ward_unhealthy_observed`；核 miss→`kernel_unobservable_escalated`；仅 `kernel_death_evidence_fn` 独立证据退出；spawn 失败清理/显式 stop 保留并登记 | `test_u0_aux_guardian_no_kill.py`、`test_u0_aux_guardian.py` |
| 阈值单源 | `guardian_config.py` 经公开 `anyaforger_public.get_thresholds/get_policy_thresholds/THRESHOLD_VERSION` 单源（`THRESHOLD_SOURCE=module17:anyaforger_public`）；补 `F34_THRESHOLDS`/`GUARDIAN_PACING`/aux 映射；无等价键本地保留并显式登记；清旧判死注释 | `test_bridge_guardian_config.py` c5/c6 |
| `f34_guard_supervisor.py` | 核对无 session terminate/判死（未改） | `test_f34_guard_supervisor.py`；`verify_g2.log` grep=0 |

## 五、写面清单与 SHA-256（改前 → 改后；组级已复核）

### G1 生产
| 文件 | 改前 | 改后（实测一致） |
|---|---|---|
| `modules/模块0_核适配层/u0_kernel_adapter.py` | `414346CD2BCAD0D3836C2D146842B70029AF7A21F815C528DF23E92ED20CDB01` | `1FC20BFDC6AC902F365AE365401E0A984B405C979F4DD01078705876D187B177` |
| `modules/模块0_核适配层/u0_http_bridge.py` | `B83EFBB9F5CE2AB61049B2A180093CB0B5E0757B0F763EDA69EF7EA9DC3EA44D` | `E2D0E68285B9E8BF7455CE4C0249689498D4C5A6D5D85AB677C0F76ECE16018C` |
| `modules/模块0_核适配层/comm_health.py` | `D63724DF76D5B194B61DB80A681A1242816CF961C46E0BE021062E52C3979B6D` | `7FEA7BD605BD7EE289A55891E9EBC77463C1362E30D2E0B6E0A617D68F805E92` |

### G2 生产
| 文件 | 改前 | 改后（实测一致） |
|---|---|---|
| `start_dev.py` | `3d83d8165a175168e033d6fcb7fbdcbd2655416be804edd76266bfe7442221c9` | `4cff647e4454c9217a22a7d917fae9dcfc3783e1f787e95eac24b2af00038d05` |
| `bridge_guardian.py`（根级） | `39c456208f477273ae2ef7a6c829f5a8a2d1fe7cc89715fcd4db5c371ef09a87` | `8bec36e0289c716c008f84809530280e42720c8fa6ee2aace4a60ec8c1e5a399` |
| `modules/模块0_核适配层/f34_eureka_guard.py` | `2cb72413f88c4c72c10203c7badb773d0321e4d8cac8b85b565eb5c1cbb4a7fc` | `f133f9a2c0b1705a412323aa52fcdf8922e63caf73e367a8b40a193b7a7ffd3d` |
| `modules/模块0_核适配层/f34_hang_guard.py` | `0304ce921e9954fc35a8376ef84b71d6551c69407f4e1a285f0894a46b899f73` | `ddb8f5d53d9ee07c92273e5a777c7f2c09ea1bfe111eee8a668a3a3a9c01b2c0` |
| `modules/模块0_核适配层/kernel_guardian.py` | `13785abd53b55545b8829158bab4f830fe5623afa04c250513423ebb7dcbef39` | `23ef45e3ed04f92ec506109345f324520ce35264298fd4f09ecb382f0ed32d89` |
| `modules/模块0_核适配层/guardian_config.py` | `e46a5bc50e8e3e8ffa55f1c433b6871bd695bfce8022a44b1c411293a59c6de1` | `391435fdb35a1f7441bb1e4db70e9f634c1f189a6edff73cef86cf96a483fbee` |
| `modules/模块0_核适配层/u0_aux_guardian.py` | `ada9c6b80b89fedb528c6f805c9bec6f99989ca47c027ce8818fe5ee3d3d6673` | `c0bf8ad08983ac281e76756905cb2ba50947f3aca7620b6a410e63a2608572bb` |
| `modules/模块0_核适配层/f34_guard_supervisor.py` | `50b9a6bc…` | 未改（核对） |

### 测试 / 证据 / 文档
- G1：见 `module0/G1/REPORT.md` §2；变更档 `.trae/documents/20261215_模块0_u0桥comm契约接线.md`。
- G2：新增 `test_f34_terminate_retired.py`、`tests/test_bridge_guardian_no_kill.py`、`test_kernel_guardian_no_kill.py`、`test_u0_aux_guardian_no_kill.py`、`tests/test_start_dev_chatbox_guardian_coverage.py`；迁移 `tests/test_bridge_guardian_owned_hung.py` 等（清单见 `module0/G2/REPORT.md` §一/三）；变更档 `.trae/documents/20261215_模块0_守护统一与f34退役.md`。

## 六、红先证两跑与组级复跑汇总

| 套件 | RED | GREEN | 组级复跑 |
|---|---|---|---|
| G1 目标（7 文件） | 13 failed / 108 passed（`G1/RED_reverted.log`） | 121 passed（`G1/GREEN_targeted.log`） | **121 passed**（group lead, 2.18s） |
| G1 相关回归（8 文件） | — | 119 passed / 2 skipped（`G1/REGRESSION.log`） | — |
| G2 新判据（6 文件） | 16 failed / 7 passed（`G2/red_before_green/RED_new_criteria.log`） | 23 passed（`GREEN_new_criteria.log`） | **23 passed**（group lead, 1.09s） |
| G2 守护大回归 | — | 409 passed / 1 skipped（`GREEN_regression_module0_guardians.log`） | — |
| G2 更新测试回归 | — | 175 passed / 1 pre-existing failure（`GREEN_regression_updated_tests.log`） | — |

**既有失败基线（非本组引入；叶报告已列，转 V1/对应 owner 复核）**：
- `test_u0_terminal_consumer_contract.py::test_tx7_consumer_contract`；
- `test_u0_bridge_terminal_routes.py::test_green_no_bridge_aggregation_or_aep`（`/api/session` 404/200）；
- `test_u0_blackbox.py::test_no_stat_mtime_anywhere_in_bridge_source`（静态 `os.stat(`）；
- `test_u0_http_bridge.py::TestHealthzB7Contract::*` 5 项（本机 httpx 代理环境）；
- `tests/test_start_dev_chatbox_hsg.py` 3 项、`tests/test_start_dev_startup_defects.py` d1/d6 2 项、`tests/test_f34_eureka_guard_standalone.py` 3 项、`test_f36_w5a_gaps.py::test_A10f...` 1 项（cherry TS 他支线）。

## 七、残差 / 未闭合项（显式）

1. 通道 B（MDLT 隔离活测，recipe `anyaforger_full_wiring_live@v1`）与人类活测未做——归 V1/停点 ③；两组仅通道 A 隔离单测（未触活栈）。
2. V1 独立验证未做（本包为组级验收，非独立复核）。
3. 跨写面待他叶同步项：`session/activation.py` pin 1.3.0→1.4.0（K1a）；`session/config.py:164-168` V1/F34 注释矛盾（K2）。
4. `_ensure_chatbox_guardian_coverage` 在核不在线时 `lazy_deferred`+WARN（保持 f43 lazy 语义），真实活栈行为待 V1 通道 B 验证。
5. 两变更档 `issue_id` 均为 `模块0-20261215-01`（本仓当日多处同值，未改）。
