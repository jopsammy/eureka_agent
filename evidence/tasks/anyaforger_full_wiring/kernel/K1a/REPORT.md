# K1a · 内核状态读面 canonical 四轴 / tri-state / run_id / module17 公开消费

> 角色：`anyaforger-full-wiring` 内核分支 K1a 叶（叶自评；不宣称组级/全局闭合，最终验收归 group lead / V1）。
> 强制召回：`G0-zero-mask-meta-discipline-ritual`（Zero / lelouch 别名）已在本叶首动作显式加载并全程执行。
> 写面：仅 K1a 允许文件 + 任务显式特批模块0 锁死断言区段；未改 `readmodel/**`、`event/**`、`public/**`、`cherry-studio-v1.9/**`、`.eureka/**`、`.opencode/**`、`.trae/rules/**`、根 `AGENTS.md`、活栈；未新增生产文件。

## 一、结论 / 完成项对照（逐项 file:line 证据）

| # | 要求 | 结果 | 证据 |
|---|---|---|---|
| 1 | live 与 durable `/state` 同形：补 `liveness/suspend_kind/run_id`；`_sync`/`_apply_view_to_meta`/`SessionMeta.frame()`/`list_row()`/`state()` 活体/durable/fallback 一致 | ✅ | `execution.py:1252` (`frame`), `execution.py:1391` (`list_row`); `router.py:391-392` (`liveness`/`suspend_kind` 字段), `router.py:412` (`_frame_run_id`), `router.py:421` (`frame`), `router.py:482` (`list_row`), `router.py:1310` (`_sync`), `router.py:2877` (`_apply_view_to_meta`), `router.py:3159` (`_durable_state_frame`: view + fallback)；测试 `session/test_k1a_state_read_four_axes.py::test_live_durable_fallback_state_field_set_and_axes_consistent`（三路 `set(frame)` 相等 + 轴值相等 + axes 相等） |
| 2 | `terminal_resumable` 三态：legacy null 保真；新 interrupted bool；检查 `_derive_interrupted_resumable` / `_terminal_resumable_value` / router 同步/输出 | ✅ | `execution.py:888` (legacy 缺 resumable → `None`), `execution.py:1139` (`bool \| None`), `execution.py:1324` (`_terminal_resumable_value` 保真 tri-state); `router.py:1310` (`_sync` 不再用 `resumable=False` 压 legacy null), `router.py:2877`; `http_api.py:275` (`_axis_fields` 显式 `terminal_resumable=None` 不回落别名)；测试 `test_terminal_resumable_tri_state_legacy_null_preserved` |
| 3 | `run_id` 跨层语义单源说明 + 映射（frame `rs<seq>` vs readmodel 整数/`run_start_seq`）；不造第二真相/不改 readmodel | ✅ | 注释/实现：`execution.py:71-85` (`build_canonical_axes` docstring 明确两命名空间), `execution.py:1240-1252` (frame run_id), `router.py:412-420` (`_frame_run_id` docstring), `router.py:3255-3258` (durable 忽略整数 `view.run_id`，按 `run_start_seq` 派生 `rs<seq>`), `http_api.py:275-308` (仅接受 `rs<digits>` 字符串或 `run_start_seq` 派生；整数 run 计数不当 frame run_id)；测试 `test_run_id_cross_layer_mapping_single_source` |
| 4 | 核侧真实消费 module17 公开契约（`build_envelope`/`canonical_axes`/`create_provider`，经 `anyaforger_public`；不 import 私有实现）；生产调用点 + 契约校验测试 | ✅ | 生产调用点：`execution.py:46-85` (`_load_anyaforger_public` 只 import `anyaforger_public`；`create_provider` at `:63`；`provider.build_envelope` at `:82`；`pub.canonical_axes` at `:83`), 帧产出 `execution.py:1311` / `:1425`；router 复用同一适配 `router.py:344-349`, `router.py:458/510/3260/3361`；测试 `test_module17_public_consumption_and_axes_contract`（schema 1.4.0 axes 校验 + 与公开 `canonical_axes(build_envelope(base))` 逐字段相等 + 源码 grep 断言） |
| 5 | `state_axes_shadow.py` 退役/改兼容投影；canonical=四轴；shadow 不再并列；更新 shadow 测试 | ✅ | `state_axes_shadow.py:2`（DEPRECATED/非 canonical 说明）、`:77`（开关退役说明）、`:269-270`（输出显式 `canonical=False/deprecated=True`）；`execution.py` 已删除 `axes_shadow` additive 输出与 `_axes_shadow_frame`；`session/test_state_axes_shadow.py` 改为断言 flag=1 也不输出 `axes_shadow`；`test_axes_shadow_retired_and_marked_noncanonical` |
| 6 | `activation.py` schema pin 1.3.0 → 1.4.0 + 断言/测试更新 | ✅ | `activation.py:31` (`session_state_view: 1.4.0`)；`session/test_activation_handshake.py:158` 更新为 `1.4.0`；测试 `test_activation_pin_session_state_view_1_4_0` |
| 7 | `/session/status` 活体路径不依赖 readmodel 也有轴/明确一致策略；补 `run_id` 等 | ✅ | `router.py:482` (`list_row` 输出 lifecycle/liveness/suspend_kind/terminal_resumable/resumable/run_start_seq/run_id + axes)；`http_api.py:275-309` (`_axis_fields` 补 `run_id` + tri-state 修正)；测试 `test_session_status_live_path_axes_without_readmodel` |
| 8 | 更新锁死旧缺轴测试断言；补 live/durable 同形红先证测试；RED/GREEN 两跑落盘 | ✅ | 模块0 `test_state_idempotency_redteam.py:939-960` 已改为 router 同形新断言（`run_id`/`liveness`/`suspend_kind` 显式存在且未臆造）；RED=`test_reports/anyaforger_full_wiring/kernel/K1a/red_before_green/RED_pre_impl.log`（8 failed）；GREEN=`.../GREEN_post_impl.log`（324 passed） |
| 9 | 相关 `session/test_*` 回归（隔离临时 DB；`python -m pytest`；单次 ≤5min） | ✅ | 见 §四；324 passed in 16.54s（含 module17 49 passed 单独复跑） |

## 二、改动文件清单 + hash 前后

> 写前 hash 于本叶改码前采集；`test_state_axes_shadow.py` / `test_activation_handshake.py` 写前未采集（仅测试断言更新，改动内容可在 diff/报告中逐行复算）。

| 文件 | 写前 sha256 | 写后 sha256 |
|---|---|---|
| `modules/模块i_EurekaProkaryon/session/execution.py` | `281c345f38044c8763daa9f96f360dce06738e20ab9ca1823dad28abaf62cb06` | `ffac4ec54577860e726305154ea1c8eb8ff59f59a6d3fc1974fe587c362da788` |
| `modules/模块i_EurekaProkaryon/session/router.py` | `e69cbe0214e9d16e672a68086d623ddb2cba6198f8a8752b93833b16b019f1aa` | `0ae2e288f8be8d72b898aba914962feacb1cdca57f76af83f65ad5d3fcd9465c` |
| `modules/模块i_EurekaProkaryon/session/http_api.py` | `4dfc7bf16fb850730d89acbbc89ec053edda77bbebcd972216a523433f6f1cb1` | `2fe6c70f3e7b30f9a324fe5104294dc9e249bd35c54fd2e81afa0910a33815ce` |
| `modules/模块i_EurekaProkaryon/session/state_axes_shadow.py` | `340a9f2e270840f1cd7498ed6fc92004567a877f5662f4cfde39c7b5ed251f2e` | `cc2dd916988af435de4ac52ee8744f15e219ac9878d59b8afe0dc3087c96ae44` |
| `modules/模块i_EurekaProkaryon/session/activation.py` | `923721bdc3edf5fba1e464120615b7ded593062b7f9a9f87ea2c179cbc272b2c` | `832c9e03767fb3316e19da56212bf7f6c05bd4e1493538d7ab170c23cc98deca` |
| `modules/模块0_核适配层/test_state_idempotency_redteam.py`（特批锁死区段；含并行 G1 对同文件 pin 断言的更新） | `ebfbc5f0e0e1d5c3d567e6f6c8b4065c25cd523c32025379f411b59b1aa1deb4` | `6eb13d38cda3111d0aeb31797a554ddd8445d22570e9b8c18c9c06ff187e077b` |
| `modules/模块i_EurekaProkaryon/session/test_k1a_state_read_four_axes.py`（新增） | N/A（新增） | `719f81208ca88eeff41a22ea5b7c092c453d044f39431e9182866e41b05f61fd` |
| `modules/模块i_EurekaProkaryon/session/test_state_axes_shadow.py`（更新断言） | 未采集 | `81aa300a5c23974ba75389fa1994012dff1e1bc2a2c2893abce2f1f7c2fbce87` |
| `modules/模块i_EurekaProkaryon/session/test_activation_handshake.py`（pin 断言） | 未采集 | `5c3b4d180c76c8741f84c62231a5b7697a66cd8e3ecbcaf7cfaa6e1ed2c44598` |

### execution.py 同文件区段隔离记录（不碰 lease/reclaim/safety）

- 写前相关函数/行范围：模块导入与 state_axes_shadow import（~37-39）；`_derive_interrupted_resumable` 842-863；`SessionState.interrupted_resumable` 1090；`SessionState.frame` 1203-1263；`_axes_shadow_frame` 1265-1279；`_terminal_resumable_value` 1289-1297；`SessionState.list_row` 1353-1387。
- 写后对应：模块17 公开适配 40-85；`_derive_interrupted_resumable` 888；`interrupted_resumable` 1139；`frame` 1252-1322；`_terminal_resumable_value` 1324；`list_row` 1391-1427。
- **未修改** lease / reclaim / safety 区段（K2 串行写面保持原样）。

### 变更档

- `.trae/documents/20261215_模块i_K1a内核状态读面四轴.md`（先落盘再改码；最终结果已回填）。

## 三、生产调用点 grep（module17 公开契约）

```text
modules/模块i_EurekaProkaryon/session/execution.py:40  # anyaforger_public 公开适配说明
modules/模块i_EurekaProkaryon/session/execution.py:46  def _load_anyaforger_public()
modules/模块i_EurekaProkaryon/session/execution.py:54  import anyaforger_public
modules/模块i_EurekaProkaryon/session/execution.py:63  pub.create_provider({...})
modules/模块i_EurekaProkaryon/session/execution.py:71  def build_canonical_axes(frame)
modules/模块i_EurekaProkaryon/session/execution.py:82  provider.build_envelope(frame)
modules/模块i_EurekaProkaryon/session/execution.py:83  pub.canonical_axes(envelope)
modules/模块i_EurekaProkaryon/session/execution.py:1311  axes = build_canonical_axes(frame)   # SessionState.frame
modules/模块i_EurekaProkaryon/session/execution.py:1425  axes = build_canonical_axes(row)     # SessionState.list_row
modules/模块i_EurekaProkaryon/session/router.py:344  _canonical_axes_for_frame -> from execution import build_canonical_axes
modules/模块i_EurekaProkaryon/session/router.py:458/510/3260/3361  axes = _canonical_axes_for_frame(...)
```

- 不 import 模块17 私有实现：`execution.py` 源码无 `import state_envelope` / `from state_envelope`（测试断言）；仅经 `anyaforger_public`。

## 四、红先证两跑 + 回归结果

- **RED（实现前）**：`python -m pytest modules/模块i_EurekaProkaryon/session/test_k1a_state_read_four_axes.py "modules/模块0_核适配层/test_state_idempotency_redteam.py::test_rd09_router_frame_missing_optional_axes_not_fabricated" -q`
  - 日志：`test_reports/anyaforger_full_wiring/kernel/K1a/red_before_green/RED_pre_impl.log`
  - 结果：`8 failed in 1.12s`（新判据 7 例 + 模块0 锁死断言 1 例；失败原因分别为缺 axes / legacy null 被压 false / durable run_start_seq 未透传 / 缺模块17调用点 / axes_shadow 未退役 / pin 1.3.0 / SessionMeta 无 liveness 字段 / router frame 无 run_id）。
- **GREEN（实现后）**：同一组命令 + 相关回归（完整套件见日志）
  - 日志：`test_reports/anyaforger_full_wiring/kernel/K1a/red_before_green/GREEN_post_impl.log`
  - 结果：`324 passed, 8 warnings in 16.54s`（含模块0 `test_state_idempotency_redteam.py` 34 passed；不含模块17 独立套件，其单跑 49 passed 见下）。
  - 覆盖文件：`test_k1a_state_read_four_axes.py`、`test_state_axes_shadow.py`、`test_activation_handshake.py`、`test_mod17_leaf1_api_four_axes.py`、`test_mod17_leaf4_schema_contract.py`、`test_mod17_four_axes_events.py`、`test_mod17_edge_scenarios.py`、`test_mod17_resume_p3.py`、`test_mod17_task_wait_exempt.py`、`test_mod17_orphan_reconcile.py`、`test_redteam_20261215_health_recover.py`、`test_redteam_20261215_read.py`、`test_redteam_20261215_busy_pool.py`、`test_w3_session_status.py`、`test_fork_model_projection.py`、`test_tx7_consumer_contract.py`、`test_anyaforger_lease_stall_robustness.py`、`test_f702_kernel_safety_valve.py`、`test_failed_terminal_error_code.py`、`test_shard_recover_revive.py`、`test_20261208_history_readmodel_priority.py`、`test_r3_list_start_wiring.py`、`test_session_status_scale.py`、`test_session_status_pagination.py`、`test_mod17_r1_wiring.py`、`test_tx4_terminal_exec.py`、`test_terminal_route.py`、`test_phase0_reclaim_lock_decoupling.py`、`test_r15_e12_lease_reclaim.py`、`test_kernel_read_death_p0.py`、`modules/模块0_核适配层/test_state_idempotency_redteam.py`。
- 模块17 基线复跑：`python -m pytest modules/模块17_anyaforger-system -q` → `49 passed, 2 warnings in 0.48s`。
- 所有测试经 `python -m pytest`（Python 直接调用；临时 DB / FakeEventPort / 进程内 stub；未动真实 DB/活栈/未按名杀进程）。

## 五、验收自检

- [x] live/durable/fallback `/state` 字段集合一致（`test_live_durable_fallback_state_field_set_and_axes_consistent`：三路 `set(frame)` 相等 + 轴值相等）
- [x] `liveness`/`suspend_kind`/`run_id`/`terminal_resumable` tri-state 有测试（同上 + `test_terminal_resumable_tri_state_legacy_null_preserved` + `test_run_id_cross_layer_mapping_single_source`）
- [x] 生产调用点 grep file:line + 测试（§三 + `test_module17_public_consumption_and_axes_contract`）
- [x] shadow 退役/兼容投影说明 + 测试更新（`state_axes_shadow.py:2,269-270`；`test_state_axes_shadow.py` 更新；`test_axes_shadow_retired_and_marked_noncanonical`）
- [x] activation pin 1.4.0（`activation.py:31` + 测试）
- [x] 红先证 RED/GREEN 日志路径（§四）
- [x] 变更档路径（`.trae/documents/20261215_模块i_K1a内核状态读面四轴.md`）
- [x] 写面文件 hash 前后（§二；两份测试文件写前未采集已标注）
- [x] 测试命令与结果（§四）
- [x] 残差/闸门项（§六）

## 六、残差 / 闸门项 / 待 lead-K2-K1b 决定

1. **`session/builtin_tools.py`（K2 写面，本叶禁改）**：`_task_frame_terminal_resumable`（约 `builtin_tools.py:7727-7745`）在显式 `terminal_resumable=None` 时仍回落 `resumable`，可能将 legacy interrupted null 压成 `False`；建议 K2 按本次 `http_api._axis_fields` 同口径修（显式键在场即保真，不回落别名）。本叶未越界修改，转 K2/lead。
2. **`readmodel/query.py`（K1b 写面，本叶禁改）**：`get_state` / `list_sessions` 当前不返回 `run_start_seq`；本叶 `_durable_state_frame` 已优先读 `view.get("run_start_seq")`，缺失回落 cached meta / 0；K1b 补列后 durable/fallback 可完全对齐。K1b 接口提示：请保持 `view["run_id"]` 为整数 run 计数，不要与 frame `run_id` 字符串混淆。
3. **`_durable_state_frame` fallback 的 `run_start_seq`**：按现有事实保持 `0`（未额外扫描 `message.user`/读取 `run_opener_seq`；`run_id=rs0` 与 `run_start_seq=0` 同源自洽）。若 lead 要求 fallback 从 `session.terminal.run_opener_seq` / `event_run_terminal.run_start_seq` 精确取当前 run 起点，需要新增事件读取口径（K1b/K2 协商），本叶按“不臆造、按现行事实”未扩读。
4. **`state_axes_shadow.compute_axes`**：保留为 legacy 离线兼容投影并显式 `canonical=False/deprecated=True`；生产 `frame/list_row` 已不再产出 `axes_shadow`。后续如需彻底删除文件，需与旧测试/迁移脚本协调（当前测试仍覆盖 legacy 兼容函数）。
5. **Bare `SessionMeta` 无可派生 canonical lifecycle 时不产出 `axes`**：`router._canonical_axes_for_frame` / `execution.build_canonical_axes` 对非法/不可派生帧返回 None（不伪造）；同步/正常帧均产出。若 V1 要求所有 `/state`（含手工 bare meta）必有 `axes`，需先定义不可判定帧的合法轴投影（属契约口径调整，交 lead）。
6. **通道 B 隔离活测**：本叶仅通道 A/pytest（隔离）；未启活栈、未做提示词注入活测（按分工归 V1/后续）。
