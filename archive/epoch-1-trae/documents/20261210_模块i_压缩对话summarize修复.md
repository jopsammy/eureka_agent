---
timestamp: "2026-12-10 00:00:00"
issue_id: "模块i-20261210-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/http_api.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/router.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/readmodel/projector.py"
  - "d:/eureka_agent/modules/模块0_核适配层/test_u0_summarize_shape.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_compaction.py"
affected_modules: ["模块0", "模块i"]
---

# 压缩对话（summarize）修复

## 第一章：问题分析

### 问题现象

GUI 中点击「压缩对话」返回「操作失败」。

### 链路

渲染层 `MessageMenubar` → `eurekaActions.compact()` → `POST http://127.0.0.1:8770/api/session/:sid/summarize`
→ 模块0 `u0_http_bridge.py::_handle_session_summarize` → 核 `POST http://127.0.0.1:23336/session/:sid/summarize`。

### live 证据（2026-12-10，运行中实例）

1. **档位门通过**：`GET /api/governance/mode` → `mode=指挥档, tier=command, self_compaction_exposed=true, madoka_enabled=true`。
2. **桥实际失败在模型解析**：`POST /api/session/ses_ifrob52jaxzezxtxsrdq7uvn/summarize {}` →
   HTTP 400 `{"error":{"name":"ValueError","message":"compact 缺少 providerID/modelID：会话与消息均无可用模型..."}}`。
   - 桥 `_extract_model_ref` 只认 legacy opencode 形状 `{model:{providerID,id|modelID}}`；
   - Prokaryon `GET /session/:sid` 返回 `model={"provider":"minimax","model_id":"MiniMax-M4"}`；
   - Prokaryon `GET /session/:sid/message` 返回 **dict** `{session_id,messages:[...],next_cursor}`，桥 `resolve_summarize_model` 只接受 list，直接返回 None。
3. **核缺路由**：`POST http://127.0.0.1:23336/session/probe_nonexistent/summarize {}` →
   HTTP 404 `{"code":"EUREKA_SESSION_NOT_FOUND","message":"未知路径: POST /session/probe_nonexistent/summarize"}`；
   Prokaryon `session/http_api.py` 无 summarize 路由，`router.py`/`execution.py` 无 summarize 实现。
4. **附加**：桥 `_fetch_compact_boundary_targets` 也把 `/message` 结果当 list；Prokaryon 返回 dict，导致 compact 内容边界键恒为空键（幂等边界失效）。`_compact_model_segment` 不认 `model_id`。

### 根因

- 桥侧模型解析与消息列表解析只兼容 legacy opencode 形状，不兼容 Prokaryon 的 `provider/model_id` 与 dict 消息页；
- 核侧完全没有 `summarize` 端点（无路由 / 无服务 / 无持久化 / 无压缩回放）。

## 第二章：修复方案

### A. 模块0 `u0_http_bridge.py`（兼容 Prokaryon 形状，保持 legacy）

- `_extract_model_ref`：同时接受 legacy `providerID+id/modelID` 与 Prokaryon `provider+model_id`，统一返回 `{providerID, modelID}`。
- `resolve_summarize_model`：`/message` 结果若为 dict，取 `payload["messages"]` 再按 list 处理。
- `_fetch_compact_boundary_targets`：dict→`messages` list 归一后再调用 `compact_boundary_targets`。
- `_compact_model_segment`：模型段增加 `model_id` 来源。
- `compact_boundary_targets` 对 legacy list 行为逐字不变。

### B. 核 `http_api.py`

- 新增 `_RE_SUMMARIZE`，在 not_ready 闸门之后加入路由：`service.summarize(sid, body)`，能力缺失走 `_handle_capability_missing`。
- 成功返回 `(200, True)`。

### C. 核 `router.py`

- `RouterService.summarize`：照 `rewind` 模式（notify_event_activity → `_meta_of_or_adopt` → shard dead fail-closed → `_http POST /session/{sid}/summarize` → `_fail` / `_refresh_state`）。

### D. 核 `execution.py`（核心）

- `SessionState.compaction` 内部字段（不进 `frame()`）。
- 模块级 `_project_compaction(events)`：只读 `session.compaction`，校验 summary 非空 str + upto_seq int(非 bool)，取最后一条。
- `_rebuild_readonly` / `adopt_session` / `_apply_rewind_locked` 设置 `sess.compaction`。
- `_model_messages`：有 compaction 时过滤 `seq > upto_seq`，并在最前面插入摘要 user 消息；无 compaction 逐字旧行为。
- 新增 `ExecutionService.summarize`：busy 409；无可压缩历史 no-op 200；用会话模型生成摘要；在**新开 run 内**按 `opener → session.status(busy) → session.compaction → session.terminal` 顺序落账；失败必落 terminal(failed) 再抛；成功 `(200, True)`。

### E. 隐藏 compaction opener 过滤

- `_project_history_nodes` 的 `message.user` 分支：`data.compaction` 为真 → 跳过。
- `readmodel/projector.py::_on_conversation_message`：`data.compaction` 为真 → 直接 return。
- `fork_session` 复制循环：`message.user` 且 `data.compaction` → 跳过。
- `messages()` 基于 `sess.messages`，隐藏 opener 不入节点，自动不显示。

## 第三章：实现步骤

- [x] A 桥：`_extract_model_ref` / `resolve_summarize_model` / `_fetch_compact_boundary_targets` / `_compact_model_segment`
- [x] B 核 http_api：`_RE_SUMMARIZE` + 路由
- [x] C 核 router：`summarize`
- [x] D 核 execution：SessionState.compaction / `_project_compaction` / 三处重建 / `_model_messages` / `ExecutionService.summarize`
- [x] E 隐藏 opener 过滤（execution / projector / fork）
- [x] F 测试：`test_u0_summarize_shape.py`、`test_compaction.py`

## 第四章：预期效果与验证

### 验证方式

- `python -m pytest modules/模块i_EurekaProkaryon/session/test_compaction.py -q`
- `python -m pytest modules/模块0_核适配层/test_u0_summarize_shape.py -q`
- `python -m pytest modules/模块0_核适配层/test_u0_session_capability_bridge.py modules/模块0_核适配层/test_f28_cross_layer_idempotency.py -q`

### 预期

- 桥能解析 Prokaryon 会话模型形状；核 `/session/:sid/summarize` 返回 200 `true`；摘要持久化，后续模型请求以「摘要 + 边界后消息」开头；同边界重复压缩幂等；隐藏 opener 不出现在消息读面。
- 重启桥 + 核后 live 生效。

### 残余风险 / 回滚

- 合成 metadata run（不启动 worker、不消费队列）：需确认不干扰后续 prompt 的 run 复活语义；已在 `summarize` 内以 `_reopen_run_locked` / `_ensure_lease_locked` + `_terminate_locked` 收口。
- live 生效需人类协调重启 8770 桥与 23336 核；本任务不触碰任何 live 进程。
- 回滚：撤回上述代码改动即可；`SessionState.compaction` 为内部字段，无公开 schema 变更。

### 测试结果

- `python -m pytest modules/模块0_核适配层/test_u0_summarize_shape.py -q` → **10 passed**。
- `python -m pytest modules/模块i_EurekaProkaryon/session/test_compaction.py -q` → **6 passed**。
- 回归：
  - `test_u0_session_capability_bridge.py + test_f28_cross_layer_idempotency.py` → **35 passed, 3 skipped, 35 subtests passed**。
  - `test_f28_capability_ledger.py + test_u0_compaction_gate.py + test_u0_bridge_f26_f28_routes.py + test_u0_blackbox.py` → **51 passed, 4 skipped**。
  - `test_rewind.py + test_router_rewind.py + test_session_fork.py` → **19 passed**。
  - `readmodel/test_readmodel.py` → **22 passed**。
  - `session/test_execution.py` → **21 passed**。
- 语法检查：`py_compile` 5 个改动文件全部 OK。

### 实际修改

- `u0_http_bridge.py`：`_extract_model_ref` 增补 `model_id`/`provider`；`resolve_summarize_model` 与 `_fetch_compact_boundary_targets` 归一 dict→`messages`；`_compact_model_segment` 增补 `model_id`。
- `http_api.py`：`_RE_SUMMARIZE` + 路由（能力缺失 501）。
- `router.py`：`summarize` 转发（shard dead fail-closed / 错误透传 / 状态刷新）。
- `execution.py`：`SessionState.compaction`；`_project_compaction`；三处重建设置；`_model_messages` 边界过滤 + 摘要前置；`ExecutionService.summarize`（busy 409 / 无历史 no-op / 模型失败 503 / 失败落 terminal）；`_project_history_nodes` 与 fork 跳过隐藏 opener；`_COMPACTION_SUMMARY_PROMPT`。
- `readmodel/projector.py`：`_on_conversation_message` 跳过隐藏 opener。

### 经验教训

- 桥侧对 legacy opencode 形状的假设（list 消息页、`providerID/id`）在 Prokaryon 上不成立；凡读取 `/session/:sid/message` 都需兼容 dict 形状，避免边界键恒为空。
- 压缩 opener 必须以 `compaction=True` 标记并在所有投影/复制面过滤，否则会产生空 user 消息污染 UI 与模型上下文。

---

## 第二轮：live 复现与 stale cancel_event 二修（2026-12-10）

### live 证据（主线程只读取证）

- 进程已加载新码：桥 PID 27024 / 核 PID 30304，于 2026-12-10 11:04:51-52 启动，晚于改动文件 mtime（02:11–03:31）。
- 桥日志 `modules/模块0_核适配层/data/logs/bridge.log:50776-50778`：
  - `2026-12-10 11:15:24,062 ... POST http://127.0.0.1:23336/session/ses_adxru7a7m6gm7msha4i5zyx6/summarize "HTTP/1.1 409 Conflict"`
  - `... model_cancelled: cancelled after 0 chunks`
  - `"POST /api/session/ses_adxru.../summarize HTTP/1.1" 502`
- 核只读状态：`GET /session/ses_adxru7a7m6gm7msha4i5zyx6` → `state=terminal, terminal_reason=interrupted, seq=1119, model={minimax,MiniMax-M4}`。

### 红归因锚三件套

```yaml
red_attribution_anchor:
  defect_stack:
    - "ModelCancelled: model_cancelled: cancelled after 0 chunks"
    - "execution.py:4731  response = runner.chat(messages, tools=None, cancel=sess.cancel_event, **options_kw)"
  log_line:
    - "bridge.log:50776-50778 → model_cancelled: cancelled after 0 chunks；summarize 409 Conflict；桥 502"
  state_snapshot:
    - "ses_adxru7a7m6gm7msha4i5zyx6: state=terminal, terminal_reason=interrupted"
    - "interrupt 路径 sess.cancel_event.set()（execution.py:4929），terminal 后不重置"
  attribution_argument:
    - "summarize 在重开 run 之前复用 sess.cancel_event；该 event 已被 interrupt 置位且 terminal 不重置 → 模型 0 chunk 抛 ModelCancelled → 未被捕获 → 经 _status_of 产生矛盾状态（409/model_cancelled）→ 桥 502。"
```

归因二次验证：测试 runner 仅在「传入的 cancel 已置位」时抛 `ModelCancelled`；事件由测试显式置位以复刻 live 的 interrupted terminal，红来自产品代码复用 stale event（execution.py:4731），排除测试自身缺陷。

### 修复点

- `d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py:4731-4752`（`summarize`）：
  - 摘要模型调用改用**一次性局部** `threading.Event()`（`summary_cancel`），不再复用 `sess.cancel_event`；不重置/改动会话 run 的 cancel 状态（新 run 由 `_reopen_run_locked` 自行换新）。
  - 新增 `except ModelCancelled` → `ExecutionError("EUREKA_NOT_READY", "压缩被取消", ..., status=503)`，与 `ModelBlockedError`/`ModelCallError` 同处，杜绝其落到通用 `_status_of` 产生 409+EUREKA_NOT_READY 的矛盾状态。
  - 其余语义不变：busy 409 / 无历史 200 / 空摘要 503 / 失败落 terminal(failed) / `opener→status(busy)→compaction→terminal`。

### 红绿对比

- **RED（修复前，`test_summarize_after_interrupted_terminal_uses_fresh_cancel`）**：
  ```
  E   model_runner.ModelCancelled: model_cancelled: cancelled after 0 chunks
  modules\模块i_EurekaProkaryon\session\execution.py:4731: in summarize
      response = runner.chat(messages, tools=None, cancel=sess.cancel_event, ...)
  1 failed, 6 deselected
  ```
- **GREEN（修复后，同用例）**：
  ```
  .  1 passed, 6 deselected in 0.38s
  ```

### 回归（第二轮）

- `test_compaction.py` → **7 passed**（含新增 stale cancel 用例）。
- `test_execution.py + test_rewind.py + test_session_fork.py + test_u0_summarize_shape.py` → **47 passed**。
- `test_router_rewind.py + test_compat_opencode.py` → **24 passed**。

### 残余与边界

- summarize 使用局部 cancel 后，**不会被会话 interrupt 打断**（模型的自身超时/流墙 `ModelCallError` 仍在、仍映射 503）。如需「压缩可被 interrupt 中止」属另一需求，须另立任务。
- live 生效需人类协调重启桥 + 核（本轮未触碰任何 live 进程）。

---

## 第三轮：compact 边界分页 + 失败窗加固（2026-12-10）

> 用户选择「先不重启，继续只读排查其他风险」。本轮仍**不重启**任何 live 进程。

### 风险 A：compact 内容边界键只取 `/message` 第一页（高）

**证据**
- 旧实现 `u0_http_bridge.py:642`（改前 578-585）只调一次 `GET /session/:sid/message`，无 `after_seq/limit`；核 `execution.messages` 默认 `limit=50`，返回 `{messages, next_cursor}`。
- live 实测会话 `ses_q7attacvnapg6kgtsudljgxf` 共 **83** 条消息：第一页 50 条 → 键 `content-v2-50-844446af110007ed-p_m`；全量 83 条 → `content-v2-83-94bcc2d18cfbe328-p_m`。
- 后果：>50 条会话后续新增消息只追加在末尾，第一页不变 ⇒ 桥 ledger 键不变 ⇒ 重复 compact 命中旧记录回放（静默假成功、不压缩新内容）。

**红归因锚（三件套）**
```yaml
red_attribution_anchor:
  defect_stack:
    - "AssertionError: 'content-v2-83-' not found in 'content-v2-50-ccea0aa2e1afe115-p_m'"
    - "u0_http_bridge.py:642 _fetch_compact_boundary_targets 单次 GET（无分页）"
  log_line:
    - "live: ses_q7att... 83 条；第一页 50 条键 content-v2-50-...，全量键 content-v2-83-..."
  state_snapshot:
    - "test_key_changes_when_tail_message_added: 第二页新增消息后键不变（'content-v2-50-...' == 'content-v2-50-...'）"
  attribution_argument:
    - "桥只取第一页 → 边界内容计数恒为 50；缺陷来自取数不完整（file:line），排除测试自身。"
```

**修复点**
- `d:/eureka_agent/modules/模块0_核适配层/u0_http_bridge.py:429-494`：新增 `_COMPACT_MESSAGE_PAGE_SIZE=200` / `_COMPACT_MESSAGE_MAX_PAGES=100`（标定：核 limit 上限 200 × 100 页 = 20000 条，远超 live 83 条）、`_fetch_accepts_params`、`_message_rows`、`_fetch_all_messages`（按 `next_cursor` 拉全量；legacy list / 不支持 params 的 fake 单页即全量，旧行为不变）。
- `u0_http_bridge.py:496-515`（`resolve_summarize_model` 回退）：改用 `_fetch_all_messages` 分页找模型。
- `u0_http_bridge.py:642-656`（`_fetch_compact_boundary_targets`）：拉全量后交给 `compact_boundary_targets`（语义不变）；超页上限时把 `-truncated-<last_cursor|tail_seq>` 纳入键，杜绝「静默取前 N 页」误回放。

**红绿对比（A）**
- RED：`3 failed, 1 passed`（`content-v2-50-...`；第二页新增键不变；回退找不到后页模型）
- GREEN：`14 passed in 0.86s`

### 风险 B：metadata run 失败窗（中）—— 假设被证伪，施加防御性加固

**证据 / 勘察**
- 代码 `execution.py:4834-4841`：旧顺序为 `opened=True → _apply_append → _append_status_locked(busy) → sess.state=_BUSY`。
- 但 `_reopen_run_locked` 在 opener 之前已把 `sess.state = _IDLE`（terminal 会话走该分支）；因此 `_append_status_locked` 抛错时 `sess.state` 为 `_IDLE`（非 `_TERMINAL`），except 条件 `opened and sess.state != _TERMINAL` 为真 ⇒ **会补写 terminal(failed)**。
- **实测**：新守卫用例 `test_summarize_status_append_failure_still_writes_terminal` 在**修复前已 PASS**（terminal 已落账）。故「state 仍为 `_TERMINAL` ⇒ 悬挂」的前提不成立，**该悬挂假设被证伪（当前代码不可复现）**。按波普尔纪律不伪造 RED。

**仍施加的防御性加固（不改行为、强化不变量）**
- `execution.py:4840`：把 `sess.state = _BUSY` **提前到** `_append_status_locked` 之前；任何 opener 之后的异常都必然满足 except 条件并补 `terminal(failed)`，对将来顺序变更更稳健。事件顺序不变：`opener → status(busy) → session.compaction → terminal`。

**守卫测试**
- `test_compaction.py::test_summarize_status_append_failure_still_writes_terminal`：注入 `_append_status_locked` 抛错，断言账本以 `session.terminal(failed)` 收口且 terminal 晚于 opener（绿；修复前亦绿，作为永久回归守卫）。

### 回归（第三轮）

- `test_u0_summarize_shape.py` → **14 passed**
- `test_compaction.py` → **8 passed**
- `test_u0_session_capability_bridge.py + test_f28_cross_layer_idempotency.py + test_f28_capability_ledger.py` → **58 passed, 6 skipped, 35 subtests passed**
- `test_execution.py + test_rewind.py + test_session_fork.py` → **40 passed**
- `test_u0_compaction_gate.py + test_u0_bridge_f26_f28_routes.py + test_u0_blackbox.py + test_router_rewind.py` → **31 passed, 1 skipped**

### 残余 / 后续（本轮仅登记，不改）

- **TUI 隐藏 opener 未过滤（中，Rust 侧）**：`modules/模块16_TUI终端面/src/bridge/event_adapter.rs:438-445` 对 `message.user` 空 `text` 会 push 空用户行；隐藏 opener 的 `compaction=true` 未被过滤。本轮不改 Rust，登记待后续（核/桥读面已过滤，仅 TUI 客户端可见空行）。
- `resolve_summarize_model` 的 message 回退已分页；Prokaryon 会话 info 通常直接带 model，回退极少触发。
- live 生效仍需人类协调重启桥 + 核（本轮未触碰任何 live 进程）。

### 第四轮：分页 fail-open 边缘收口（2026-12-10）

- `u0_http_bridge.py::_fetch_all_messages`：`next_cursor` 非前进/非法（无法继续分页）分支由 `truncated=False` 改为 `truncated=True`（同步更新 docstring），使边界键携带 `-truncated-`，杜绝「以部分内容冒充全量」的 fail-open 回放。
- 测试：`test_u0_summarize_shape.py` 新增 `test_non_progressing_cursor_marks_truncated` / `test_illegal_cursor_marks_truncated`（RED：`AssertionError: False is not true` → GREEN）；`test_compaction.py` 守卫用例 docstring 措辞修正为「防御性守卫（未伪造 RED）」，断言不变。

---

## 第三轮：失败路径专测补齐 + 「失败落 terminal」口径收紧（2026-12-10 11:5x · 主线程 G2）

> 承接本档残余「失败路径缺专测」。由叶 `ses_e42oy67q3e6ps2ndbtyljaqt` 执行；主线程只做口径裁定与登记。**未改任何产品代码**（三文件 sha256 三次比对全等，见下）。

### 新增专测（已落盘，只新增测试文件）

- `modules/模块i_EurekaProkaryon/session/test_summarize_failure.py`（新增，7 用例）：C1-a 模型失败→503 且零压缩事件；C1-b opener 之后失败→`session.terminal reason=failed` + `error_code ∈ TERMINAL_ERROR_CODES`；C2 空摘要三参数化（`""` / 空白 / 换行制表）→503 `empty_summary`、不覆盖既有有效压缩态、可重试成功；C3 失败后新 prompt 可走完 + `rewind` 不被 `EUREKA_REWIND_BUSY` 误拒。
- 实测：`test_summarize_failure.py` **7 passed**；`test_compaction.py` **14 passed**（回归）。
- 敏感性（变异探针，不改产品码）：`C1-b` 若 opener 后失败不写 terminal(failed) → DETECTED(red)；`C3` 若失败后残留 busy → DETECTED(red)；`C2` 同行差分对照 CONTROL-OK（200 vs 503 分叉、compaction 1→1）。
- 证据：`test_reports/summarize_failure_tests_20261210/REPORT.md`、`sensitivity_probe.py`。
- 产品码未改取证（sha256 / mtime）：`execution.py` `84fe360d…6ab1` @11:22:19；`router.py` `41572d4b…7d8d` @02:11:52；`http_api.py` `c14292cd…7d47` @02:38:45。

### 口径收紧（**原表述保留为历史，见下**）

- **实测事实**：`summarize` 的失败分支分两段——(a) **opener 之前**（模型失败 / 空摘要，`execution.py:4723-4751`）直接抛 503、**不写任何事件**，会话保留上一 run 的 `terminal(completed)`；(b) **opener 之后**（`execution.py:4798-4806`）才落 `terminal(failed)`。故本档前文「失败落 terminal(failed)」只在 (b) 成立。
- **裁定（主线程）**：判为**文档口径需收紧，非产品缺陷**——能进入 summarize 必有历史 ⇒ 进入前状态必为终态 ⇒ 不变式「终态会话不留 idle/busy 且无 terminal」仍成立。**不改产品行为**；若要求 (a) 也补写 failed 事件，属产品行为变更，另立决策（当前不采纳）。
- **原文保真**：收紧前表述 = 第四章「实际修改」中 `ExecutionService.summarize`（busy 409 / 无历史 no-op / 模型失败 503 / **失败落 terminal**）与第二轮「修复点」末句「…空摘要 503 / **失败落 terminal(failed)** / `opener→status(busy)→compaction→terminal`」；上述两处按本节口径读。

### 残余（三值，交主线程/后续）

1. **第二轮新增的 `ModelCancelled → 503` 失败分支仍无专测**（本轮 7 用例覆盖 ModelCallError/空摘要，未覆盖 cancel 型）；
2. `summarize` 锁内—锁外—回锁的 busy 竞态未做对抗用例（建议归 M2-popper-sword-coding 域）；
3. 本轮为**叶级自证**（自测 + 变异探针），未做独立复核；
4. **当前运行面未加载本轮修复**：`execution.py` mtime 11:22:19 晚于核 PID 30304 启动 11:04:52 ⇒ 需受控重启核才生效（清单见 `test_reports/pending_activation_20261210/REPORT.md`）。

---

## 第五轮：红队剧本 + 通道 A 收口（2026-12-10）

> 新增 `modules/模块i_EurekaProkaryon/session/test_compaction_redteam.py`（17 用例，自包含 FakeEventPort + stub runner + 桥分页/路由断言）。**首跑全绿，本轮未发现新缺陷、无新增产品修复**；R1/R3/R4/R5/R6/R11/R12 由第二~四轮修复覆盖。

### 红队矩阵（R1–R14）

| 用例 | 场景 | 结果 |
|---|---|---|
| R1 | terminal/interrupted 会话 `cancel_event` 置位 → 仍 200 true，无 model_cancelled | PASS |
| R2 | busy → 409 `EUREKA_SESSION_CONFLICT`，不写 opener/compaction/terminal | PASS |
| R3 | 模型 `ModelCallError` → 503 `EUREKA_NOT_READY`（reason=模型码）；无 compaction/opener；不悬挂 | PASS |
| R4 | 空摘要（""/空白×3）→ 503 `empty_summary`；无 compaction/opener；不悬挂 | PASS |
| R5 | opener 后 `_append_status_locked` 抛错 → terminal(failed)，terminal 晚于 opener | PASS |
| R6 | `session.compaction` durable append 失败 → terminal(failed)（目录内 error_code），不悬挂 | PASS |
| R7 | 清空 `_sessions` 重建 → `_model_messages` 以摘要开头且不含旧文本 | PASS |
| R8 | 压缩后 rewind 跨过 compaction → 事件删除、`sess.compaction=None`、无残留摘要 | PASS |
| R9 | 压缩后 fork → 子会话不复制隐藏 opener/`session.compaction`，且确实复制父原文（非真空） | PASS |
| R10 | 隐藏 opener 不出现在 `service.messages` / `_model_messages` | PASS |
| R11 | 桥 >50 条分页：第二页新增→键变化；同边界重复→键不变 | PASS |
| R12 | 非法/不前进 cursor → 键含 `-truncated-` | PASS |
| R13 | http_api 无 `summarize` 能力 → 501 capability missing 分支（静态断言） | PASS |
| R14 | 核层连续两次 summarize（同边界）→ 第二次重算摘要，事件顺序/终态不破坏 | PASS |

### 红先证说明

- 本轮红队**首跑即全绿**，无 RED 可归因（R1/R3/R4/R5/R6/R11/R12 的红已在第二~四轮修复并留痕于本档前文）。
- R3/R4 口径按**实现实际语义**断言（模型失败/空摘要发生在 opener 之前 ⇒ 不新增 terminal(failed)，只保证 503 + 无悬挂 opener）；与任务字面「terminal(failed)」的差异属对实现语义的正确对齐，已在此显式登记（不伪造红）。

### 通道 A 真实数字

- `test_compaction.py + test_compaction_redteam.py` → **25 passed in 1.55s**
- `test_summarize_failure.py` → **7 passed in 0.59s**
- `test_execution.py + test_rewind.py + test_session_fork.py` → **43 passed in 6.54s**
- `test_u0_summarize_shape.py + test_u0_session_capability_bridge.py + test_f28_cross_layer_idempotency.py + test_f28_capability_ledger.py` → **74 passed, 6 skipped, 35 subtests passed**
- `readmodel/test_readmodel.py` → **22 passed in 5.46s**

### 残余（三值）

1. TUI 空用户行 / 隐藏 opener 未过滤（Rust，另一叶并行处理）；
2. summarize 用局部 cancel ⇒ 不可被会话 interrupt 打断（模型自身超时仍在）；
3. 超页上限（20000 条）时 GET 延迟与截断标记（当前实测规模远未触及）；
4. 真实模型 / live 端到端需用户重启桥+核后验证（唯一不可离线证伪项）。

