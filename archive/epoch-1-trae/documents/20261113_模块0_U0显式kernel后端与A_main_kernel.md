---
timestamp: "2026-11-13 10:00:00"
issue_id: "模块0-20261113-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/u0_kernel_adapter.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
  - "d:/eureka_agent/modules/模块0_核适配层/u0_bridge_standalone.py"
  - "d:/eureka_agent/modules/模块0_核适配层/__init__.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_kernel_backend_r13_5.py"
affected_modules: ["模块0"]
---

# U0 显式 kernel backend + 不回落 4096 + A_main_kernel 可观测

## 第一章：问题分析

**问题现象**：R13.5 A0-wiring 硬门失败（`test_reports/f34/r13_5/wiring_audit.json`：W-A..W-E 全 false）。
R13 harness 仍以 `KERNEL=http://127.0.0.1:4096` 指向旧核；prokaryon 无运行期引用。

**影响范围**：F701/R14 性能臂无法在新核上开跑；A_main 归属不可判定。

**根因分析**（`u0_kernel_adapter.py`）：

- `resolve_shared_kernel_endpoint` / `_resolve_initial_kernel_base` 只有
  lease → 显式 env → canonical 4096 的单链，无「显式 backend」概念：即使
  `EUREKA_KERNEL_BASE_URL` 指向 prokaryon，lease/canonical 仍可压过/回落。
- 无 readback：外部无法确认「当前解析到哪个 backend / base / 为什么」。

## 第二章：修复方案

1. 新增 `EUREKA_KERNEL_BACKEND`（`opencode` 缺省 | `prokaryon`）。
   - `prokaryon`：`EUREKA_KERNEL_BASE_URL` 必填；`resolve_shared_kernel_endpoint`
     / `_resolve_initial_kernel_base` / `candidate_kernel_ports` / `reanchor_kernel_base`
     全部**禁止** lease/canonical 4096 回落；`/api/health` 不通过 ⇒ `KernelConnectionError`
     （fail-closed，backend_state=down）。
   - `opencode`：逐字保持既有 D15 行为。
2. 新增 `kernel_backend_info()` 读回（backend/base_url/source/health/strict/state），
   bridge `/healthz` add-only 增 `kernel_backend` 块。
3. `prokaryon` 下 `reply_permission` / `reply_question` / `reply_question_answers` /
   `reject_question` 前置拒绝（无网络调用），异常带 `error_code="EUREKA_CAPABILITY_MISSING"`；
   bridge `error_status` 对该 error_code 返回 501（其余既有映射不变）。
4. `interrupt_session` 增 `A_main_kernel` 观测（独立于 F34 `A_main`）：
   `tInterruptRequestMs` / `tIdleConfirmedMs` / `aMainKernelMs`；确认来源优先 abort 响应
   `confirmedAt`，否则 strict backend 下用既有 busy 谓词（`GET /session/status`）有界轮询；
   新增 `kernel_timing_snapshot()` 暴露 last/count/sum。

**替代方案**：改 prokaryon 端兼容别名——已由叶 P1 承担（本叶不改 prokaryon）。

**风险评估**：新增 env 缺省=opencode，既有路径行为不变；strict 分支仅在新 env 下生效。

## 第三章：实现步骤

- [x] 1. `u0_kernel_adapter.py`：backend 解析 / strict base / 健康缓存 / 前置门 / resolver 分支 / reanchor 禁回落
- [x] 2. `u0_kernel_adapter.py`：reply 两路（含 answers/reject）fail-closed
- [x] 3. `u0_kernel_adapter.py`：`kernel_backend_info()` + `kernel_timing_snapshot()` + `interrupt_session` 计时
- [x] 4. `u0_http_bridge.py`：`/healthz` `kernel_backend`（+ `kernel_timing`）块；`error_status` 501 分支
- [x] 5. `u0_bridge_standalone.py`：strict backend 下不回落 lease/canonical
- [x] 6. `__init__.py` 导出新增读回函数
- [x] 7. 新增 `test_u0_kernel_backend_r13_5.py`（红先证两跑制 + 本地 HTTP stub）

## 第四章：预期效果

**验证方式**：`python -m pytest modules/模块0_核适配层 -q -k "kernel_backend or r13_5"`

**回滚方案**：不设 `EUREKA_KERNEL_BACKEND` 即完全走既有 opencode 路径；如需回退代码，
按本档 related_files 逆向还原（新增函数与 env 分支为纯增量）。

## 最终结果

- 红先证（两跑制）：RED = 9 failed / 3 passed（RC=1，主断言
  `AssertionError: prokaryon 必须解析到显式 base；实际 (…,'lease')`）；
  GREEN = 12 passed（RC=0）。
- 任务命令：`python -m pytest modules/模块0_核适配层 -q -k "kernel_backend or r13_5"`
  → RC=0，12 passed，1298 deselected。
- 回归：`test_u0.py` / `test_u0_kernel_reanchor.py` / `test_f28_cross_layer_idempotency.py` /
  `test_u0_config_reload.py` → 117 passed / 5 skipped；
  `test_u0_http_bridge.py` / `test_u0_blackbox.py` / `test_u0_bridge_backlog.py` /
  `test_u0_bridge_standalone.py` → 118 passed / 1 failed（`TestRouteFreeze` 期望 38 实际 42，
  f35/f37 存量路由漂移，**非本改动**，本叶未改 `_ROUTES` 且未放宽断言）。
- 证据包：`test_reports/f34/r13_5/wiring_fix/p2/`（red_run.log / green_run.log /
  module_k_run.log / regress_*.log / README.md）。
- 未闭合项：① 新函数未纳入 `public/interface_stub/`（public/ 禁改，需 s0601 决策）；
  ② strict 健康探测依赖 P1 的 `/api/health`；③ opencode 侧 `test_u0_timing.py` 8 例
  fake-handler 漂移（`_reject_if_madoka_off` 缺失，预存在，与本改动无因果）。

## 追加收口（2026-11-13 · prokaryon 历史消息对象投影）

- 缺口：prokaryon `GET /session/:id/message` 返回对象 `{session_id,messages,next_cursor}`，
  U0 既有解析只认 opencode 数组 → 回退无该面的 `/api/session/:id/message` → 404 抛错。
- 修复：`_normalize_prokaryon_message()`（`u0_kernel_adapter.py:1540`）把单条消息映射为
  opencode `{info, parts}` 形状（`message_id→info.id`、`role→info.role`、
  `created_at_ms→info.time.created`；parts：text/reasoning/tool_call/tool_result/step-*），
  再复用 `_project_message`；`_project_prokaryon_messages()`（`:1641`）处理
  `{messages:[...]}`（空 → `[]`）；`fetch_session_messages` strict 分支（`:1685`）。
  `opencode` 路径逐字不变（非 strict 不进入本投影；strict 错误不再回退 legacy）。
- 缺失语义：缺 `created_at_ms` 不写 `time`；缺 parts → 不写 `content`；无 0/默认值伪造；
  未知 part 类型丢弃。tool_result 仅当 `ok` 为 bool 时映射 `completed`/`error`，`output`
  透传 `content`。
- 红先证：新增 5 例，RED = 3 failed / 14 passed（`KernelConnectionError: HTTP 404
  ... /api/session/ses_m/message`，即对象被当非法→回退 legacy）；GREEN = 17 passed。
- 回归：`test_u0.py` + `test_u0_http_bridge.py` → 158 passed；
  `test_u0_governance_consumer.py` → 31 passed。
- 证据：`test_reports/f34/r13_5/wiring_fix/p2/red_message_projection.log` /
  `green_message_projection.log` / `regress_message_consumers.log` /
  `regress_gov_consumer.log`。

## 追加收口 2（2026-11-13 · prokaryon 默认模型注入）

- 根因（dev-51 实测）：cherry `createKernelSession` 未传 model；prokaryon 原生要求
  `model={provider, model_id}`，返回 `400 {"code":"EUREKA_BAD_REQUEST","message":"model 缺失（必填）"}`。
- 新增 `EUREKA_KERNEL_DEFAULT_MODEL`（`provider:model_id`）：
  `default_kernel_model_config()`（`u0_kernel_adapter.py:219`）、`_default_kernel_model()`
  （`:225`，非法/缺省 → None 不伪造）、`create_session` 注入（`:1185`，仅 prokaryon 且
  model 缺失/空 dict；显式 model 不覆盖）；`kernel_backend_info().default_model`（`:327`）。
- 未配置 env：不注入（prokaryon 400 照常透传）；opencode 路径逐字不变（不注入）。
- 红先证：RED = 2 failed / 2 passed（`assert {} == {'model_id': ..., 'provider': ...}`）；
  GREEN = 22 passed。任务命令 → RC=0，22 passed，1298 deselected。
- 回归：`test_u0.py` + `test_u0_http_bridge.py` + `test_u0_identity_passthrough.py`
  → 175 passed。
- 证据：`red_default_model.log` / `green_default_model.log` / `regress_create_session.log`。
