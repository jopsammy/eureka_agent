# T1 修复报告 · 桥进程 `bridge_to_kernel` 真实传输采样

- 角色：实施叶（只负责模块0 桥进程真实传输采样；未触碰 `public/**` / `.eureka/**` / UI / 其他模块 / live 栈）
- 时间：2026-12-16 22:0x（初版）；2026-12-16 22:xx（独立复核缺口补修，见 §6）
- 变更档：`.trae/documents/20261216_模块0_桥核传输真实采样修复.md`
- 结论口径：实现与测试已完成（`PASS` 为自测结果，**待独立复核**）；live 桥未 reload / 未重启。

## 1. 改前根因

1. `comm_health._DEFAULT_REGISTRY` 为进程内内存 registry；`f34_eureka_guard.wire_kernel_transport()` 只在 guard 独立进程注册 `f34_to_kernel`，不跨进程进入桥进程 registry。
2. 桥进程 `u0_http_bridge.py` 从未调用 `comm_health.wire_samplers` / `collect_once` / `report_rtt("bridge_to_kernel", ...)`，桥 registry 恒空。
3. `/healthz.comm` 无 `bridge_to_kernel` 样本时，`comm_healthz_block` 的 `_fill` 按既有诚实退化逻辑合成 `unknown/unwired/sampled_at_ms=null`；模块17 冻结映射 `unknown→abnormal`，产出 `transport_health=abnormal/no_transport_sample`，造成「未观测被误标连接异常」的假警报。
4. 既有测试只测手动注入 registry / 模拟 `f34_to_kernel`，未验证生产桥进程真的启动采样。

## 2. 改法（方案 A，不改 public 契约）

- `modules/模块0_核适配层/u0_http_bridge.py`
  - 新增 `make_bridge_kernel_transport_sampler`（L4550）：桥自有真实 HTTP 往返采样器，`GET <kernelBase>/healthz`，404/405 回退 `/session/status?busy_only=1`；禁用代理、短超时（默认 1.0s，`EUREKA_BRIDGE_TRANSPORT_PROBE_TIMEOUT_S` 可覆盖）；收到任一完整 HTTP 响应（含业务 4xx/5xx）即按传输成功返回真实 `rtt_ms`；超时/网络错误 `rtt_ms=None`（不可观测，绝不判死）；拒绝仅带 `refusal=True`、`peer_alive=None`（无独立死亡证据，不产生 dead/disconnected_confirmed）。纯线程内 HTTP，不 spawn 子进程（无窗口问题）。
  - 新增 `_wrap_bridge_transport_transient_hold`（L4649）：有界瞬态保持，仅吸收单次失败并复用上一次真实成功 RTT（至多 1 个采样周期/1 次失败）；连续第二次失败立即按真实 timeout/refusal/network 上报，不吞持续不可达、不凭空造 healthy。
  - 新增 `start_bridge_transport_sampler` / `stop_bridge_transport_sampler`（L4696 / L4749）：注册 `bridge_to_kernel` 采样器（有界 hold 包装）并由 daemon 线程按 `comm_health.collect_interval_ms()`（默认 1000ms）调用 `collect_once()`；`threading.Event` 可优雅停止/join。
  - `run_bridge`（L13670 / L13682）：启动时接线并起线程，`finally` 中停止；接线失败仅告警，不阻断桥主链路。
  - `comm_healthz_block` 与 `_fill` 未改：`/healthz` 读面仍为纯缓存读，不触发采样/探测，不推进 `sampled_at_ms`，采样失败不使 healthz 变 5xx，未接线退化逻辑保留。
- `modules/模块0_核适配层/u0_kernel_adapter.py`
  - 新增桥进程门控 `_bridge_transport_report_enabled`（仅 `EUREKA_BRIDGE_OWNER_PID == os.getpid()`）与 `_report_bridge_transport_sample`（L1735/L1740）。
  - `_request_json`（L1765）在真实核请求路径测 RTT：收到任一完整 HTTP 响应（含业务 4xx/5xx）即按传输成功上报真实 RTT（业务状态码不污染传输成功率/不误判 slow→reconnecting）；超时/不可达/重试失败 `report_unobservable`，绝不伪造 `disconnected_confirmed`。上报异常全部吞掉，不改请求/异常语义。
- 未改 `comm_health.py`、未改 `public/**`、未改阈值/枚举/映射；未触碰 T2（renderer）/ T3（blackbox）写面；已清理 `modules/模块0_核适配层/__pycache__` 本写面临时残留。

## 3. 文件清单与 SHA256

| 文件 | 改前 SHA256 | 改后 SHA256（当前） |
|---|---|---|
| `modules/模块0_核适配层/u0_http_bridge.py` | `7096B888B8D24448C58DB6B37CB540718E1B1F5BA0C3A8CA4A4CF22F18E88AA3` | `A993E2CBE2C69D2929C6C6D73664E9CF83CC57EC7706502C67507B91F59F0C0D` |
| `modules/模块0_核适配层/u0_kernel_adapter.py` | `1CCDEDE01B27237F25CF6E5B2F2FBE765A2A60167A5EF34DDA3649C8CF0C7715` | `8F22290A199F11775C56F6E03C71A61914FA153968B05FE2046BBB3510EF9D66`（T4 改后；本轮 T1 未改） |
| `modules/模块0_核适配层/test_bridge_kernel_transport_sampling.py` | 新增 | `B150E79E2445E7B43AABC97F7BDBF9E6F31FDE83620F7B9D3271A6401389BEDF` |
| `modules/模块0_核适配层/comm_health.py` | `7FEA7BD605BD7EE289A55891E9EBC77463C1362E30D2E0B6E0A617D68F805E92` | 未改（同值） |
| `.trae/documents/20261216_模块0_桥核传输真实采样修复.md` | 新增 | 变更档（含两轮复核缺口补修记录） |

> 历史 SHA：首轮 T1 `3DD56966…`/`8CD7DD12…`/`6D5A2396…`；复核 05 补修后 `532C16B5…`/`C2121075…`/`3FAC964A…`；当前以本表为准。

新增测试覆盖（红先证两跑制）：

1. 未接线旧形态反事实：`state != healthy`、`sampled_at_ms is None`、`reason` 含 `unwired`、`transport_health != normal`、`channels.bridge_to_kernel == abnormal`。
2. 真实 bridge HTTP server + 假核端点：接线后 `/healthz.comm.channels.bridge_to_kernel.state == healthy`、`transport_health.state == normal`；连续 3 次 `/healthz` 不增加 `sampler_invocations`/假核 hits、不推进 `sampled_at_ms`。
3. 核不可达（closed port，连续 4 次）与超时：`state ∈ {unknown,slow}`、非 `dead`、`transport_health` 非 `disconnected_confirmed`；真实 bridge `/healthz` 仍 200。
4. 采样线程 daemon、可停止/join、停止后不再采样、无 subprocess spawn（patch `Popen`/`run` 抛错仍通过）。
5. 桥进程真实 `_request_json` 路径在 `EUREKA_BRIDGE_OWNER_PID` 门控下上报 `bridge_to_kernel` 样本；非桥进程不上报（门控存在）。
6. `run_bridge` 源码断言：serve 前调用 `start_bridge_transport_sampler()`，退出路径调用 `stop_bridge_transport_sampler()`。
7. 业务 HTTP 4xx/5xx（7×200+404+409+500 混合）后 `success_rate==1.0`、`state==healthy`、`transport_health==normal`；网络错误/超时仍不可观测且不判死。
8. 单次瞬态超时保持上次成功样本至多 1 次；连续第 2 次 timeout 立即 `unknown` 且不产生 `dead`/`disconnected_confirmed`；无先前成功/超 hold 窗不造 healthy。

## 4. 测试输出摘要

- 改前红先证（先写测试、未改代码）：
  - `python -m pytest modules/模块0_核适配层/test_bridge_kernel_transport_sampling.py -q`
  - 结果：`4 failed, 1 passed`（新函数缺失/真实路径未上报 sample → 红；旧形态反事实 1 通过）。
- 改后新测试：
  - `python -m pytest modules/模块0_核适配层/test_bridge_kernel_transport_sampling.py -q`
  - 结果：`7 passed in 2.06s`。
- 相关回归：
  - `module0 test_m17_comm_healthz_block / test_healthz_channel_truth / test_comm_health / test_comm_health_transport / test_u0_module17_wiring` → `92 passed in 0.82s`。
  - `test_u0_kernel_backend_r13_5 / test_u0_kernel_reanchor` → `29 passed in 60.23s`。
  - `test_u0_p4_process_state / test_f34e_transport_wiring_and_root_strict` → `21 passed in 5.76s`。
  - `test_u0_http_bridge.py`：首次直接运行 `74 passed, 5 failed`，5 失败均在 `TestHealthzB7Contract`，原因为本机 httpx 走系统代理收到 502 空体（非本改动路径；手工 urllib 直连 `/healthz` 返回 200）；设 `NO_PROXY=127.0.0.1,localhost` 重跑 → `79 passed in 61.57s`。
- 语法检查：`python -m py_compile ...` 通过。

## 5. 残余 / 不可判定 / 边界

- **未做 live reload**：live 桥 `pid 40472` 仍为旧代码；本次没有触碰/重启 live 栈，live 验收（`GET /healthz.comm.channels.bridge_to_kernel.state=="healthy"`、`transport_health=="normal"`）必须由主线程后续统一 build/reload 后复验，当前对 live 新行为 `不可判定`。
- **未做 UI/CDP 像素验证**：本叶仅模块0；前端「传输：连接异常」还受 kernel `/state.axes.transport` 的 `no_transport_sample` 覆盖（T2/T3 范围），即使桥 comm 变 healthy/normal，UI 最终显示需 T2/T3 联动复核。
- **独立复核**：测试与结论为本叶自建，按纪律须由独立方复算/复核；本报告不宣称独立验证通过。
- **其他**：f34 guard 自己的 `f34_to_kernel=abnormal` 另案未查；未改任何契约/枚举/阈值；未用真实 live 核做本次测试（用真实本地 HTTP bridge + 假核端点，以及真实 closed port/慢端点故障注入）。
- **`__pycache__`**：`modules/模块0_核适配层/__pycache__` 已清理且确认不存在（测试改用 `python -B` + `-p no:cacheprovider`）。

## 6. 独立复核缺口补修（`05_p0_fix_verification.md` §2.4）

1. **业务 HTTP 4xx/5xx 不再污染传输成功率**：`_request_json` 改为收到任一完整 HTTP 响应即 `report_rtt(ok=True, rtt_ms=真实往返)`；仅 timeout/网络错误/重试失败走 `report_unobservable`。新增 `test_business_http_4xx_5xx_do_not_pollute_transport_success_rate`：改前 `success_rate=0.7`、state slow（红）；改后 `success_rate=1.0`、healthy、transport normal。
2. **单次 1s 超时脉冲最小缓解（不改 comm_health/阈值）**：新增 `_wrap_bridge_transport_transient_hold`，上一真实成功样本在 hold 窗内时仅吸收第 1 次失败（复用上次成功 RTT 最多 1 次）；连续第 2 次失败按真实 timeout/refusal/network 上报。hold 窗 = `max(2*interval, interval+probe_timeout)+0.5s`，仅为覆盖等待+首探针耗时；实际额外保持仅 1 个采样周期。测试覆盖：单次 timeout 保持 healthy/normal，第 2 次立即 unknown、不判死；无先前成功或超窗不造 healthy。未改 `comm_health.py` 冻结阈值/映射/契约。
3. **补修红先证 / 测试结果**：
   - 改前红（新增 3 例先跑）：`3 failed, 7 passed`（4xx/5xx 污染 + `_wrap...` 缺失）。
   - 改后新测试：`python -B -m pytest modules/模块0_核适配层/test_bridge_kernel_transport_sampling.py -q -p no:cacheprovider` → `10 passed in 2.30s`。
   - 改后回归：`test_m17_comm_healthz_block / test_healthz_channel_truth / test_comm_health / test_comm_health_transport / test_u0_module17_wiring / test_u0_kernel_backend_r13_5 / test_u0_kernel_reanchor / test_u0_p4_process_state / test_f34e_transport_wiring_and_root_strict` → `142 passed in 56.41s`；`test_u0_http_bridge.py`（`NO_PROXY=127.0.0.1,localhost`）→ `79 passed in 58.36s`。

## 7. 第二轮复核缺口收敛（`06_final_code_verification.md` §2.3-1）

- **问题**：`_wrap_bridge_transport_transient_hold` 成功即重置 `hold_used=False`，`ok/timeout/ok/timeout…` 交替失败被永久吸收为 healthy（50% 失败被掩平）。
- **最小收敛（仅桥側；`comm_health` 阈值/契约不改）**：
  - 常量：`BRIDGE_TRANSPORT_HOLD_COOLDOWN_S = env EUREKA_BRIDGE_TRANSPORT_HOLD_COOLDOWN_S 或 15.0`；`BRIDGE_TRANSPORT_HOLD_COOLDOWN_INTERVALS = 3.0`。
  - `start_bridge_transport_sampler` 设冷却窗 `max(3*interval, 15s)`；`_wrap_bridge_transport_transient_hold` 在 hold 后记录 `cooldown_until_t = now + cooldown_s` 与 `failure_since_ok=True`。
  - 成功仅更新真实成功样本/RTT 并清 `failure_since_ok`，**不重置冷却窗**；冷却窗内失败、连续第 2 次失败、交替失败均原样返回真实 timeout/refusal/network；无先前成功/超 hold 窗仍不造 healthy。孤立单次 timeout 在冷却窗外仍被吸收 1 次。
- **红先证 / 测试**：
  - 新增 `test_alternating_ok_failure_is_not_permanently_absorbed`：改前红 `1 failed, 10 passed`（t=3 第二次交替 timeout 仍 `healthy`，期望 `unknown`）；改后绿 `11 passed in 2.54s`。保留孤立 timeout 吸收、连续失败、无成功/超窗、4xx/5xx 不污染用例。
  - 关键回归：`test_bridge_p1_hardening / test_bridge_kernel_transport_sampling / test_m17_comm_healthz_block / test_healthz_channel_truth / test_comm_health / test_comm_health_transport / test_u0_module17_wiring / test_w2_healthz_prewarm_decouple / test_bridge_global_sse_tail` → `140 passed in 29.08s`；`test_u0_http_bridge.py`（`NO_PROXY=127.0.0.1,localhost`）→ `79 passed in 58.42s`。
- **当前 SHA**：`u0_http_bridge.py` `A993E2CBE2C69D2929C6C6D73664E9CF83CC57EC7706502C67507B91F59F0C0D`；`test_bridge_kernel_transport_sampling.py` `B150E79E2445E7B43AABC97F7BDBF9E6F31FDE83620F7B9D3271A6401389BEDF`；`u0_kernel_adapter.py` 本轮未改（`8F22290A199F11775C56F6E03C71A61914FA153968B05FE2046BBB3510EF9D66`，T4 改后）；`comm_health.py` 未改（`7FEA7BD605BD7EE289A55891E9EBC77463C1362E30D2E0B6E0A617D68F805E92`）。
- **残余/边界**：冷却窗基值/倍率可在桥侧 env/常量调整；未触碰 T4 readiness/prewarm、`public/**`、`.eureka/**`、UI、live 栈；未 live reload；独立复核待发生。
