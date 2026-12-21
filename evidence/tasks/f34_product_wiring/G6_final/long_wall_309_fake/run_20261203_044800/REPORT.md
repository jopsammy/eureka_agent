# F34 长墙 B（guard_window 900s）· G6-L6 独立验证报告（受控假 provider）

- 断面：2026-12-03 04:47 (+08:00)
- 角色：G6-L6 中层独立验证（≠实现者）；只读 + 跑装置；**未改产品 / probe / manifest / 锚点 / current-note**
- 召回：`G0-zero-mask-meta-discipline-ritual`（逐节点显式加载）
- 授权：`--human-approved --approval-ref "user-2026-12-03-f34-15min-special"`
- 隔离：full **offset 309**（vite 5482 / cdp 9642 / api 23642(+1 23643) / kernel 23645 / bridge 9079 / hsg 9088；开跑前实测全 FREE）；共享 23336/8770 未触碰
- 受控 provider 端口：**12599**（开跑前 FREE）

---

## 0. 结论速览（四值）

| 判据 | 四值 | 一句话 |
|---|---|---|
| **B. guard_window（900s）** | **UNDECIDABLE**（受控 provider 接线 BLOCKED；**非 PASS、非产品 FAIL**） | DUT 未执行 `sleep(1200)`：核强制 `F701_MODEL_STREAM=1`，非流式假 provider 的 tool_call 被流式解析器判 `model_stream_incomplete` → child `terminal=failed` → 守卫 900s 仲裁路径**从未被触达** |
| P0 preflight | **PASS**（9/9 checks） | 见 §2 |
| guard window | **900000ms**（tick 1000） | heartbeat `/dev-309/f34/heartbeat.json` |
| provider_model | **deepseek-flash**（provider Cherry-deepseek） | preflight `provider_model.deepseek_flash=true` |

> **未执行 15min guard_window 长跑**：DUT 无法启动 bash；探针 `run_guard_window` 无早停，会空等 `min(1400s)` ≈ 23min 才返回误导性 `guard_window_no_termination_observed`，**超出 15min 特别授权**。按 MDLT「动作后立即读回 / 无预期变化即早停（B-86）」早停并如实报告。

---

## 1. 根因（两个接线阻断，均在核侧，非守卫缺陷）

### 1.1【决定性】核强制流式，假 provider 非流式
- `modules/模块0_核适配层/kernel_guardian.py:1366` `ProkaryonBackendStrategy.prepare_env` **无条件** `F701_MODEL_STREAM="1"`（覆盖启动 env 的 `0`）。live 实测：核进程 env `F701_MODEL_STREAM=1`。
- `modules/模块i_EurekaProkaryon/session/model_runner.py:852-856`：流式路径无 `[DONE]` → `model_stream_incomplete`。
- `test_reports/f34_product_wiring/probe/fake_tool_provider.py`：`do_POST` 恒返回**单包 JSON**（无 `data:`/`[DONE]`），不支持 SSE。
- ⇒ 核拿到 tool_call 后解析失败，child 会话 `terminal=failed`，无 bash part，守卫无静默命令可仲裁。

### 1.2【次要，同样阻断】核用 provider 契约 base，忽略 F701_MODEL_BASE
- `session/provider_runner_pool.py:216-224` 以 `provider_contract.json` 的 `base_url` 构造 runner；`kernel_guardian.py:1389` 注入 `EUREKA_PROVIDER_CONTRACT`。
- 默认 `contracts/provider_contract.json` base = `https://api.deepseek.com/v1`、models 仅映射 `deepseek-v4-flash`；而当前 seed 模型 = `deepseek-flash`。⇒ 按任务字面（仅设 F701）会打到真实 API（key=fake → 401）或 `provider_contract_model_missing`。
- 本次为隔离「流式」阻断，已在**证据目录内**放置受控 fixture `provider_contract_fake.json`（base→127.0.0.1:12599，映射 deepseek-flash & deepseek-v4-flash→deepseek-flash），仅 test 用，未改产品契约。

---

## 2. 实测证据

### 2.1 微探针（model_runner × 假 provider，无栈）
`stream_gate_20261203_044237/stream_gate.json`：
- `stream=false` → **OK**，返回 `tool_calls=[{name:"bash", arguments:{command:"... sleep(3)"}}]`
- `stream=true` → **FAIL** `ModelCallError(code=model_stream_incomplete)`

### 2.2 起栈（start_dev，detached+json）
- `status=ready`，`healthy=true`，elapsed 44.9s；kernel 26128(23645)、bridge 9079、hsg 9088、vite 5482、api 23642。
- `start_dev.json`：见证据目录。

### 2.3 P0 preflight（探针 run_preflight，offset 309）
`live_gate.json.preflight`：**PASS**；9 checks 全 true（target_identity / port_reconcile / kernel_health / agent_api / eureka_state / provider_model / guard_health / input_surface / resource；free_mb 7477）。

### 2.4 guard / 核 env
- `guard_heartbeat`：`windowMs=900000`, `tickMs=1000`, `kernelBaseUrl=http://127.0.0.1:23645`, fresh=true。
- 核进程 env：`F701_MODEL_BASE=http://127.0.0.1:12599/v1`、`F701_MODEL=deepseek-flash`、**`F701_MODEL_STREAM=1`**、`EUREKA_PROVIDER_CONTRACT=<fixture>`、`EUREKA_MODEL_REF=Cherry-deepseek/deepseek-v4-flash`、`EUREKA_SAFETY_PROGRESS_TIMEOUT_S=null`（取默认 1200）。

### 2.5 受控 provider 请求/响应（关键）
`fake_provider.log`：`req seq=0 stream=true tools=['task','bash',...] first=true` → `resp seq=0 finish_reason=tool_calls tool=bash`。
- `fake_provider_request_received=true`；`fake_provider_stream_flags=[true]`
- `bash_parts=0`；child `terminal_reason=failed`；`gate=WIRING_BLOCKED(fake_provider_answered_but_kernel_did_not_execute_bash)`
- grant：已签发（timeout_s=1200）但 **consumed_at_ms=null**（bash 未启动）。

---

## 3. 收口 / 清理

- 停栈：`EUREKA_SPECTRUM_OFFSET=309 EUREKA_ISOLATION=full python start_dev.py --stop --json` → `ports_released=true`，guard_stops kernel/bridge/f34 rc0；health_after 全 false。
- 停 provider：精确 PID 36256（cmdline 校验 `fake_tool_provider`）→ killed。
- 端口复核：5482 / 9642 / 23642 / 23643 / 23645 / 9079 / 9088 / 12599 **全 FREE**。
- 共享面：23336 owner=25248 **前后不变**；8770 owner=26840 **前后不变**（未被本次触碰）；无相关残留进程。
- registry：`OFFSET_REGISTRY.md` 无 309 持久登记行（本人写边界仅限本证据目录，未写 registry）；端口已 FREE。

---

## 4. 残余 / 未闭合（不伪填）

1. **B guard_window 产品断言未验证**：terminal=interrupted / silenceMs≈900s / cancelReason=arbiter / kill=job_object **均未发生**，因 DUT 未执行命令。
2. **核强制流式 vs 非流式假 provider 不兼容**（决定性命中）。
3. **默认 provider 契约 base 忽略 F701**（次要命中；且契约模型映射与当前 seed 模型 `deepseek-flash` 不一致）。
4. 本报告为 **controlled-provider 边界**结论：只证「守卫 900s 路径不可达」，不冒充真实模型 PASS。

**修复建议（需产品侧授权/变更，非本验证可自决）**：
- (a) 允许 `F701_MODEL_STREAM=0` 透传到 prokaryon 核（停止无条件强制 1）；或
- (b) 提供 **SSE 能力**的受控假 provider（`data:` + `[DONE]`）；或
- (c) 同步 `provider_contract.json` 模型映射（含 `deepseek-flash`）并在测试时指向假 base。
修复后再复跑本 recipe 的 `guard_window` 臂方可验证 K-safety(1200) + 守卫 900s 仲裁。

---

## 5. 证据索引
- `live_gate.json`（P0 + 核 env + provider 请求 + gate）
- `start_dev.json` / `stop_dev.json`
- `fake_provider.log` / `provider_pid.json`
- `stream_gate_20261203_044237/stream_gate.json`（流式不兼容微探针）
- `provider_contract_fake.json`（受控 fixture，仅 test）
