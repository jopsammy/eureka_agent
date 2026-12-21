# F701 / R13.5 · 叶 P2 证据包（U0 显式 kernel backend + 不回落 4096 + A_main_kernel）

> 交付叶：P2（只改 `modules/模块0_核适配层/**`；未改 public / cherry / prokaryon / r12_equiv3）
> 变更档：`.trae/documents/20261113_模块0_U0显式kernel后端与A_main_kernel.md`

## 1. 改动文件 / 规模

| 文件 | 改动 |
|---|---|
| `modules/模块0_核适配层/u0_kernel_adapter.py` | +~390 行：backend 解析、strict base、健康缓存/前置门、resolver/reanchor/candidate 禁回落、reply fail-closed、A_main_kernel 计时与快照 |
| `modules/模块0_核适配层/u0_http_bridge.py` | +~41 行：`/healthz` 增 `kernel_backend` + `kernel_timing` 块；`error_status` 增 501 分支 |
| `modules/模块0_核适配层/u0_bridge_standalone.py` | +9 行：strict backend 不回落 lease/canonical |
| `modules/模块0_核适配层/__init__.py` | +3 导出（kernel_backend / kernel_backend_info / kernel_timing_snapshot） |
| `modules/模块0_核适配层/test_u0_kernel_backend_r13_5.py` | 新增（455 行，12 用例） |
| `modules/模块0_核适配层/test_u0_blackbox.py` | 仅登记 healthz add-only 白名单 + 新块类型断言（既有断言未放宽） |

## 2. 解析逻辑与 fail-closed（file:line）

- `kernel_backend()` → `u0_kernel_adapter.py:202`（`EUREKA_KERNEL_BACKEND`；未知值按 `opencode`）
- `_strict_base_url()` / `_active_base_url()` → `:213` / `:227`（strict 唯一 base = `EUREKA_KERNEL_BASE_URL`）
- `kernel_backend_info()` → `:265`（读回块）
- `resolve_shared_kernel_endpoint()` strict 分支 → `:362`（lease/canonical **零触点**；缺配置/不健康 → `(None,"absent")`）
- `_resolve_initial_kernel_base()` strict 分支 → `:402`（缺配置返回 `""`，绝不回落 4096）
- `_ensure_strict_ready()` → `:857`（缺 base / 非法 base / `/api/health` 非 2xx → `KernelConnectionError`）
- `_raise_capability_missing()` → `:889`（`error_code="EUREKA_CAPABILITY_MISSING"`）
- reply 前置拒绝：`reply_permission:1202`、`reply_question_answers:1259`、`reject_question:1301`
- `_request_json` strict 前置门 → `:1057`；SSE 前置门 → `connect_event_stream:1740`
- `candidate_kernel_ports` strict → `:670`；`reanchor_kernel_base` strict = 不重锚（`:746`）
- `prewarm` strict 未就绪不构造 client → `:905`
- bridge：`error_status` 501 分支 `u0_http_bridge.py:2535`；`kernel_backend_healthz_block()` `:2567`；`kernel_timing_healthz_block()` `:2588`；payload 注入 `:4415-4416`
- standalone：`u0_bridge_standalone.py:931`

**fail-closed 行为**：strict 下缺 `EUREKA_KERNEL_BASE_URL` / base 不健康 / base 非法 ⇒
任何核调用（HTTP、SSE）在**网络之前**抛 `KernelConnectionError`；reply 两路抛
`PermissionReplyError` / `QuestionReplyError`（`error.code=EUREKA_CAPABILITY_MISSING`）
且**零网络请求**。`opencode` 路径逐字不变（lease → 显式 env → canonical）。

## 3. readback 字段 / `/healthz` 读取

`kernel_backend_info()` ⇒ `{backend, base_url, source, health, strict, state}`：

| 字段 | strict(prokaryon) | opencode |
|---|---|---|
| backend | `prokaryon` | `opencode` |
| source | `explicit` / `absent` | 启动解析 `lease`/`canonical`/`absent` |
| health | True/False（TTL 缓存；`refresh=True` 同步重探） | True/False/None（通道状态） |
| strict | True | False |
| state | `up`/`down`（= backend_state） | `up`/`down`/`unknown` |

`/healthz` 读取：`GET http://127.0.0.1:<bridge>/healthz` → `data.kernel_backend`（同上六字段）
+ `data.kernel_timing`（A_main_kernel 快照）。既有字段 `kernelChannel/kernelBaseUrl/...` 不变。

## 4. A_main_kernel 字段来源

`interrupt_session`（`u0_kernel_adapter.py:1331`）：
- `t_interrupt_request`：发起 abort POST 前客户端 epoch ms（`time.time()`）
- `t_interrupt_ack`：abort POST 返回 epoch ms
- `t_idle_confirmed`：核确认空闲 epoch ms；来源 = abort 响应 `confirmedAt`（f39 W1-B2）或
  strict 下 `GET /session/status` 的 busy 谓词转 idle 时刻；未确认 = `null`
- `a_main_kernel_ms`：客户端单调时钟差（perf_counter），未确认 = `null`（**不写 0**）
- `confirmed` / `confirm_source ∈ {abort_response,status_poll,null}` / `confirm_error`

快照：`kernel_timing_snapshot()` ⇒ `{metric:"A_main_kernel", last, count, sum_ms,
confirmed_count, unconfirmed_count, timeout_ms}`。**独立于 F34 `A_main`**（无共享字段/落点）。
确认轮询有界：`U0_A_MAIN_KERNEL_CONFIRM_TIMEOUT_S`（默认 5s，单调时钟 deadline 早停）+
`U0_A_MAIN_KERNEL_POLL_INTERVAL_S`（默认 0.05s）；非 sleep 撞概率。

## 5. 红先证（两跑制）

- **RED**：`red_run.log`，exit code **1**，`9 failed, 3 passed`。
  主断言原文：`AssertionError: prokaryon 必须解析到显式 base；实际 (7088, 'lease')`。
  另：`DID NOT RAISE PermissionReplyError`；`缺失 kernel_timing_snapshot / kernel_backend_info`。
  3 passed = opencode 基线（lease/canonical 路径）——**判据非恒真**。
- **GREEN**：`green_run.log`，exit code **0**，`12 passed`。

## 6. pytest 结果

- 任务命令：`python -m pytest modules/模块0_核适配层 -q -k "kernel_backend or r13_5"`
  → **RC=0，12 passed，1298 deselected**（`module_k_run.log`，12.29s）。
- 回归（adapter 面）：`test_u0.py` + `test_u0_kernel_reanchor.py` +
  `test_f28_cross_layer_idempotency.py` + `test_u0_config_reload.py`
  → RC=0，117 passed / 5 skipped（`regress_adapter.log`）。
- 回归（bridge/healthz 面）：`test_u0_http_bridge.py` + `test_u0_blackbox.py` +
  `test_u0_bridge_backlog.py` + `test_u0_bridge_standalone.py`
  → 118 passed，**1 failed（预存在，非本改动）**；详见 §7。
- 其他：`regress_healthz.log`（80 passed）、`regress_misc.log`（73 passed/10 skipped）。

## 7. 未完成 / 风险

1. **预存在失败（非本改动）**：`test_u0_blackbox.py::TestRouteFreeze` 断言路由总数 38，
   实际 **42**（多出 `/api/hsg/header/context`、`/api/capability/semantics`、`/api/u6/signal`
   等 f35/f37 存量路由）。本叶**未改 `_ROUTES`**，也未改该断言（不伪造绿）。
2. **预存在失败（非本改动）**：`test_u0_timing.py` 8 例——fake handler 缺
   `_reject_if_madoka_off`（f26 门引入后的 fixture 漂移），与本改动无因果链。
3. **契约面**：新增函数未写入 `public/interface_stub/U0_kernel_adapter.pyi`（public/ 禁改）；
   该 stub 已存在既有漂移（如 `interrupt_session` 签名），如需纳入契约须走 s0601（lead 决策）。
4. **健康探测端点依赖 P1**：strict 健康判据 = `GET <base>/api/health` 2xx；若 P1 的
   `/api/health` 未就绪，桥会以 `state=down` fail-closed（预期行为，非静默回落）。
5. **A_main_kernel 确认窗口**：默认 5s 为保守上界（非判绿窗口，env 可覆盖）；p50 由消费方
   按样本计算（当前只存 last/count/sum）。
6. **RED 期一次性事故（已修复，如实登记）**：首轮 RED 在测试加固前，有 3 例未 patch
   `KERNEL_BASE_URL`，曾向运行中的 4096 共享核发出 `POST abort`（不存在的 ses_t/ses_stub，
   no-op）与 `POST /permission/:id/reply`（404 PermissionNotFound）。无状态变更、未重启核/桥；
   加固后 RED/GREEN 全部只打本地 stub（器械自检：stub 计数断言）。
7. **opencode guardian**：prokaryon 模式下不得启用 opencode 核 guardian spawn（本叶未改
   `kernel_guardian.py`；lead 起独立实例时应避免 guard 拉 opencode 核）。

## 8. lead 起独立 bridge 的确切 env

```text
EUREKA_KERNEL_BACKEND=prokaryon
EUREKA_KERNEL_BASE_URL=http://127.0.0.1:23336        # P1 prokaryon 实例；必填，禁止 4096
EUREKA_BRIDGE_HOST=127.0.0.1
EUREKA_BRIDGE_PORT=<独占口，勿用 8770 共享桥>
EUREKA_BRIDGE_BIND_MODE=strict
PYTHONPATH=D:\eureka_agent\modules
# 可选（观测/窗口）
EUREKA_KERNEL_BACKEND_HEALTH_TTL_S=5
EUREKA_KERNEL_BACKEND_PROBE_TIMEOUT_S=1.5
U0_A_MAIN_KERNEL_CONFIRM_TIMEOUT_S=5
U0_A_MAIN_KERNEL_POLL_INTERVAL_S=0.05
# 若走 standalone guard：--env 透传上述项；guard 自身解析 strict 时只认显式 base
```

## 9. 追加收口（prokaryon 历史消息对象投影）

- 投影：`_normalize_prokaryon_message()` `u0_kernel_adapter.py:1540`；
  `_project_prokaryon_messages()` `:1641`；`fetch_session_messages` strict 分支 `:1685`。
- 字段清单：`message_id→info.id`；`role→info.role`（`type` 由 `_project_message` 派生）；
  `created_at_ms(int)→info.time.created`；parts：`text{text}` / `reasoning{text,time}` /
  `tool_call{tool_call_id→callID, name→tool, state}` + `tool_result{ok,content}` 归并为
  tool.state（仅 ok 为 bool → completed/error；output=content）/ `step-start|step-finish{reason}`。
- 缺失语义：缺 `created_at_ms` 不写 `time`；缺 parts 不写 `content`；无 0/默认值；未知 part 丢弃。
- 空 `messages` → `[]`；strict 不回退 `/api/session/:id/message`；opencode 路径逐字不变。
- RED：`red_message_projection.log`（3 failed / 14 passed，`KernelConnectionError: HTTP 404
  ... /api/session/ses_m/message`）；GREEN：`green_message_projection.log`（17 passed）。
- 回归：`regress_message_consumers.log`（158 passed）、`regress_gov_consumer.log`（31 passed）。
- 风险：prokaryon 无 step-finish part → 消费方 `_child_session_finished` 走既有
  「idle 且已有 assistant」结算回退（不伪造 step-finish）；`message.content` 摘要字段未用于投影。

## 追加收口 2（prokaryon 默认模型注入 · EUREKA_KERNEL_DEFAULT_MODEL）

- 根因（dev-51 实测）：cherry `createKernelSession` 未传 model；prokaryon 原生要求
  `model={provider,model_id}`（session/execution.py），返回 400 "model 缺失（必填）"。
- 实现：`default_kernel_model_config()` `u0_kernel_adapter.py:219`（原始配置值）；
  `_default_kernel_model()` `:225`（解析 `provider:model_id`，非法/缺省 → None，不伪造）；
  `create_session` 注入 `:1185`（仅 strict/prokaryon 且 model 缺失/空 dict；显式 model 不覆盖）；
  `kernel_backend_info().default_model` `:327`（additive，null=未配置）。
- 注入条件：`EUREKA_KERNEL_BACKEND=prokaryon` ∧ (`model is None` ∨ `model == {}`) ∧
  env 可解析 → `payload["model"]={"provider","model_id"}`；opencode 不注入；未配 env 不注入。
- 红先证：`red_default_model.log`（2 failed / 2 passed，`assert {} == {'model_id': ...}`）；
  GREEN：`green_default_model.log`（22 passed）。
- 回归：`regress_create_session.log`（175 passed）；任务命令
  `-k "kernel_backend or r13_5"` → RC=0，22 passed，1298 deselected。
- lead env：`EUREKA_KERNEL_DEFAULT_MODEL=deepseek:deepseek-flash`（provider:model_id）。
- 风险：格式非法即视为未配置（保留 400 透传，不猜默认）；该 env 只影响 prokaryon 的
  create_session，不影响 prompt/abort/readback。
