# G1 · 模块0 U0/桥/comm 契约接线证据报告

> 叶自评，不越级宣称全局闭合；函数/行号以本报告落盘时工作区为准。

## 1. 结论与范围

- 完成模块0 G1 生产消费模块17公开契约（`anyaforger_public` 公开入口，按 `public/interface_stub/anyaforger_api.pyi` 1.0.0；不 import 私有实现）：
  - `u0_kernel_adapter.py`：provider 装配/注入 + 模块17 canonical envelope/axes 校验 + `axes` 1.4.0 透传/校验。
  - `u0_http_bridge.py`：启动装配 provider + `/api/session` 列表与 `/api/session/status?...` add-only canonical axes + healthz comm 不覆盖真实采样 + schema pin 1.4.0。
  - `comm_health.py`：模块17 `map_transport_health` 映射/校验 + 显式 unknown 语义。
- 写面：仅 `modules/模块0_核适配层/{u0_kernel_adapter.py,u0_http_bridge.py,comm_health.py}`、模块0 测试、本证据目录、变更档 `.trae/documents/20261215_模块0_u0桥comm契约接线.md`。未写 `public/**`、cherry、`.eureka/.anchors`、四锚冻结区、模块17、G2 写面；未提交 git；未启停/杀活栈。

## 2. 改动文件与 SHA-256（改前 → 改后）

| 文件 | 改前 SHA-256 | 改后 SHA-256 |
|---|---|---|
| `modules/模块0_核适配层/u0_kernel_adapter.py` | `414346CD2BCAD0D3836C2D146842B70029AF7A21F815C528DF23E92ED20CDB01` | `1FC20BFDC6AC902F365AE365401E0A984B405C979F4DD01078705876D187B177` |
| `modules/模块0_核适配层/u0_http_bridge.py` | `B83EFBB9F5CE2AB61049B2A180093CB0B5E0757B0F763EDA69EF7EA9DC3EA44D` | `E2D0E68285B9E8BF7455CE4C0249689498D4C5A6D5D85AB677C0F76ECE16018C` |
| `modules/模块0_核适配层/comm_health.py` | `D63724DF76D5B194B61DB80A681A1242816CF961C46E0BE021062E52C3979B6D` | `7FEA7BD605BD7EE289A55891E9EBC77463C1362E30D2E0B6E0A617D68F805E92` |

测试文件改动/新增：

- 修改：`test_u0_compat_state_axes_passthrough.py`、`test_state_idempotency_redteam.py`、`test_activation_handshake_bridge.py`、`test_healthz_channel_truth.py`、`test_comm_health_transport.py`、`test_m17_comm_healthz_block.py`
- 新增：`test_u0_module17_wiring.py`
- 证据：`test_reports/anyaforger_full_wiring/module0/G1/{RED_reverted.log,GREEN_targeted.log,REGRESSION.log}`

## 3. 模块17 公开契约生产调用点（grep file:line）

- `u0_kernel_adapter.py`
  - `:86` `from anyaforger_public import (...)`
  - `:875` `_ANYA_PROVIDER = create_provider(normalized)`
  - `:900` `init_anyforger_provider()`（导入期装配；`get_anyforger_provider` 可在测试注入）
  - `:5365-5366` `provider.build_envelope(frame)` / `provider.axes_payload(envelope)`
  - `:5415-5418` `_tx_validate_state_view` 对 `axes` 调本地 1.4.0 校验 + 模块17 canonical 校验；`:5623` compat 深拷贝透传 `axes`（无 axes 旧帧行为保持）。
- `u0_http_bridge.py`
  - `:173` `from anyaforger_public import (...)`
  - `:216` `_ANYA_PROVIDER = create_provider(normalized)`
  - `:12617` `create_bridge_server` 启动装配 `init_anyforger_provider()`；`:12837` `run_bridge` 启动装配再调
  - `:5458-5459` `provider.build_envelope(payload)` / `provider.axes_payload(envelope)`
  - `:5479-5482` 列表/status axes 派生亦经 provider envelope/axes_payload
  - `:4761` `"session_state_view": "1.4.0"`（schema pin）
- `comm_health.py`
  - `:60` `from anyaforger_public import (...)`
  - `:206` `_M17_TRANSPORT_PROVIDER = create_provider(...)`
  - `:667` `provider.map_transport_health(raw_view, channel_id=...)`；`:669` 兜底公开函数 `map_transport_health(...)`

上述均经 `anyaforger_public` 公开入口，不 import `state_envelope` 私有实现。

## 4. 测试两跑证据

### RED（回退新行为后的反事实实现，测试先红）

- 命令：`python -m pytest modules/模块0_核适配层/test_u0_compat_state_axes_passthrough.py modules/模块0_核适配层/test_state_idempotency_redteam.py modules/模块0_核适配层/test_activation_handshake_bridge.py modules/模块0_核适配层/test_healthz_channel_truth.py modules/模块0_核适配层/test_comm_health_transport.py modules/模块0_核适配层/test_m17_comm_healthz_block.py modules/模块0_核适配层/test_u0_module17_wiring.py -q`
- 结果：**13 failed, 108 passed**（rc=1）
- 日志：`test_reports/anyaforger_full_wiring/module0/G1/RED_reverted.log`
- 失败覆盖：axes 透传/跨轴不变量、schema 1.4.0 axes/B04/pin、healthz comm 显式 unknown/不覆盖真实采样、comm transport 映射、provider 注入命中、列表/status axes add-only。

### GREEN（本实现）

- 同命令（上列 7 个目标测试文件）
- 结果：**121 passed**（rc=0）
- 日志：`test_reports/anyaforger_full_wiring/module0/G1/GREEN_targeted.log`

### 相关回归

- 命令：`python -m pytest modules/模块0_核适配层/{test_comm_health.py,test_u0_session_list_proxy.py,test_u0_bridge_compat_reconcile.py,test_u0_bridge_run_start_seq.py,test_u0_terminal_adapter.py,test_f28_cross_layer_idempotency.py,test_u0_fetch_busy_shape_drift.py,test_r15_stop_fresh_read.py} -q`
- 结果：**119 passed, 2 skipped**（rc=0）
- 日志：`test_reports/anyaforger_full_wiring/module0/G1/REGRESSION.log`

## 5. 关键实现摘要

- `_tx_validate_state_view` 增 optional `axes`：本地按 `session_state_view` 1.4.0 校验必需 13 键/optional `transport_health`、全字段类型/枚举、unknown key 拒绝，以及 `running ⇒ liveness 非空` / `suspended ⇒ suspend_kind` / 仅 `interrupted` 允许 `terminal_resumable` 三态（其余 null）等跨轴不变量；再经模块17 provider `build_envelope`+`axes_payload` 复核。顶层旧 1.3.0 轴键仍只做单轴类型兼容（避免误伤既有 idle+liveness 类型校验用例）。
- `_tx_state_from_compat`：`axes` 存在则深拷贝透传（缺失不伪造）；canonical 字段透传保持，旧帧行为不变。
- `comm_health`：`transport_health_axis` 经模块17映射/校验；`healthz_block` add-only 携带 `transport_health`；无真实采样时桥 `comm_healthz_block` 只注入 `state="unknown"`（transport `abnormal`），不映射 `healthy/slow`、不冒称 `disconnected_confirmed`，已有真实采样不覆盖。
- 桥列表：有 canonical 数据时由 `provider.build_envelope`/`axes_payload` 产出 `axes` 与顶层 canonical 轴，legacy 行不新增字段；`/api/session/status` 默认仍返回 busy id list，`?with_axes=1`（兼容 `axes=1`/`include_axes=1`/`include=axes`）返回 add-only `{session_ids, axes}`。
- B04：`session_state_view` 1.4.0 pattern 收紧后移除 xfail，真拒绝 `run_id="rs3\n"`。

## 6. 残差 / 未闭合项

1. `modules/模块i_EurekaProkaryon/session/activation.py` 的 `session_state_view` pin 仍为 `1.3.0`（属内核 K1a 写面，本叶禁改）；本叶测试已改为桥 pin=1.4.0，并对 kernel activation 仅断言其余三键一致与 `session_state_view ∈ {1.3.0,1.4.0}` 待 K1a 同步。V1 集成复核时应确认 K1a 已把 activation pin 同步到 1.4.0。
2. 宽回归中的既有失败（非本叶引入，未改相关代码）：
   - `test_u0_terminal_consumer_contract.py::test_tx7_consumer_contract`（既有 red 6/7 green 4/5；`failed` 缺 error_code 旧问题）。
   - `test_u0_bridge_terminal_routes.py::test_green_no_bridge_aggregation_or_aep`（既有 `/api/session` 期望 404 实得 200；D 报告已登记）。
   - `test_u0_blackbox.py::test_no_stat_mtime_anywhere_in_bridge_source`（既有静态 `os.stat(` 命中；非本叶新增）。
   - `test_u0_http_bridge.py::TestHealthzB7Contract::*` 5 项：本机 httpx 默认 `trust_env` 走系统代理导致空响应/502；同请求 `trust_env=False` 返回 200 且含正确 `contracts.session_state_view=1.4.0`，属环境/既有测试配置问题，未改测试。
3. 通道 B 真实核/桥活测与人类活测未做（本叶仅隔离单测；活栈禁动）；最终由 V1/人类验收。
4. 模块17 provider 在导入不可用时安全退化为 None（本机模块17在盘可用；降级路径不伪造健康）。

## 7. 复算命令

```powershell
python -m pytest modules/模块0_核适配层/test_u0_compat_state_axes_passthrough.py modules/模块0_核适配层/test_state_idempotency_redteam.py modules/模块0_核适配层/test_activation_handshake_bridge.py modules/模块0_核适配层/test_healthz_channel_truth.py modules/模块0_核适配层/test_comm_health_transport.py modules/模块0_核适配层/test_m17_comm_healthz_block.py modules/模块0_核适配层/test_u0_module17_wiring.py -q
python -m pytest modules/模块0_核适配层/test_comm_health.py modules/模块0_核适配层/test_u0_session_list_proxy.py modules/模块0_核适配层/test_u0_bridge_compat_reconcile.py modules/模块0_核适配层/test_u0_bridge_run_start_seq.py modules/模块0_核适配层/test_u0_terminal_adapter.py modules/模块0_核适配层/test_f28_cross_layer_idempotency.py modules/模块0_核适配层/test_u0_fetch_busy_shape_drift.py modules/模块0_核适配层/test_r15_stop_fresh_read.py -q
Get-FileHash -Algorithm SHA256 modules/模块0_核适配层/u0_kernel_adapter.py,modules/模块0_核适配层/u0_http_bridge.py,modules/模块0_核适配层/comm_health.py
```
