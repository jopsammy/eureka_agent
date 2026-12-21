# F701-a 工具调度修复报告（无上限 / 先记 tool.call / 终态兜底 / 租约心跳）

> 角色：F701-a lead。纪律：G0（lelouch）→ popper-sword / popper-sword-coding；先布探针后判定。人类裁决：**非设计分叉，自主修复**；新核解除一切工具调度硬上限、工具调度必须流畅。
> 范围：仅 prokaryon 核（模块 i，session/arms）+ 单测；**未改** UI / 集群树 / `public/**` / `current-note` / 其他支线。

---

## 1. 根因（证据先行，非假设）

异常会话 `ses_fdaf7ho7jotrqdma2kokgdpi`：`created→user→busy→assistant(tool_calls=3×task)→part.text`，**无 tool.call/tool.result/session.terminal**，`/state=idle`，DOM running。

代码追溯（证据 file:line）：
1. **`tool.call` 原先在阻塞 dispatch 之后才写**：`_run_turn_model` 旧代码 `dispatch_tool(...)`（`session/execution.py:837`）先执行、`_append_tool(...)`（:840，内含 tool.call+tool.result）后才落账。`task` 工具 `_run_task`（`builtin_tools.py:644-748`）是**同步阻塞**：create child → prompt → 轮询 child `state()` 直到 terminal / `DEFAULT_TASK_TIMEOUT_S=600s`。故 3 个 task 期间**一条 tool.call 都不落**（与被测现象逐字吻合）。
2. **长阻塞期间无租约续租**：`_maybe_renew_locked` 只在模型轮次前后调用；`runner.chat` + `dispatch_tool`（最长 600s/task）期间不续租。本栈 lease TTL=180s ⇒ 租约过期 → 后续 append/terminal 被 fence 拒绝 → 会话落 `idle` 且无 terminal。
3. **非异常出口无终态兜底**：`_run_turn` 只对 exception 写 terminal；`_turn_cancelled`/`_append_tool` 失败等 `return` 路径不写 terminal。
4. **硬上限**：`DEFAULT_MAX_TOOL_ROUNDS=3 / DEFAULT_MAX_MODEL_CALLS=4 / DEFAULT_TASK_MAX_DEPTH=2` 会以 `TOOL_ROUND_LIMIT` 拒绝（人类要求解除）。

探针（已落 stderr `[exec-probe]`）：`tool.call.appended` / `tool.result.appended` / `tool.dispatch_exception` / `terminal.fallback[_failed|_defer_reclaim]` / `lease.renew_failed`。

---

## 2. 改动文件 + sha256

| 文件 | sha256 | 改动 |
|---|---|---|
| `session/execution.py` | `7d7029c3…4294d` | ① 先全部 append `tool.call` 再执行、后 append `tool.result`（拆 `_append_tool_call`/`_append_tool_result`）；② 移除轮次/模型调用硬上限（不拒绝）；③ `_run_turn` 加 **turn 级租约心跳**（ttl/3，≤10s）防长任务 lease 过期；④ `_ensure_turn_terminal` 终态兜底（已 terminal 不重写；halt+无错误=租约冻结→交 reclaim，E12 兼容）；⑤ 结构化探针 |
| `session/config.py` | `2728c320…c3a62f` | `max_tool_rounds/max_model_calls` 默认 `None`（不受固定上限）；env 仅保留旋钮 |
| `session/builtin_tools.py` | `0e4c0c89…7f16b` | `DEFAULT_TASK_MAX_DEPTH=None`（默认不限深度；env 正整数才作可选上限） |
| `arms/fake_openai_server.py` | `caf3f429…e41030` | 新增 `multi_task`（一次 3×task）与 `multi_round(max_rounds)` 有界模式（确定性复测用） |
| `session/test_a1_model.py` | `45961eae…1428ca` | 新增：tool.call 先于 dispatch（RED）、dispatch 异常不丢调用、无上限（6 轮）、env 旧键不拒绝、3×task 全记录、终态兜底；多 tool 顺序断言更新 |
| `session/test_governance_entry.py` / `test_governance_file_tools.py` | `6c1952f1…` / `435b4050…` | 陈旧断言同步（read-only agent 写 public：接受 `tool_not_allowed|path_not_allowed`，仍断言 ok=False 被拦截） |

> 说明：`test_a1_model.py` 为本机一次误操作（PowerShell `Set-Content` 误转码）后从 `_freeze/E2B_20261111` 恢复并重新应用/同步本轮改动；文件可编译、全部测试通过。其既有注释为历史 mojibake 文本（仅注释，不影响行为/断言）。

---

## 3. 工具事件序列（关键改动）

修复后一轮含 N 个 tool_calls 的顺序（因果正确）：
```
message.assistant(tool_calls=[...])
tool.call#1, tool.call#2, ...            <- 先全部落“模型请求了什么”
(执行 dispatch_tool 各调用)
tool.result#1(causation=tool.call#1), ...<- 再落结果（失败也 ok=false）
message.assistant(final) / part.text / session.terminal
```

---

## 4. 复测证据

### 4.1 三并行 task_calls（真实核/真实模型 deepseek-flash）
session `ses_3ugvypkwlj724yjnbtp5wrqs`：
```
event_types = created, user, status,
              assistant, tool.call, tool.call, tool.call,      # seq 4,5,6
              tool.result, tool.result, tool.result,            # seq 7,8,9  ok=true
              assistant, part.text, session.terminal
counts = tool.call:3  tool.result:3  terminal:1
record_before_execute = true   (all tool.call seq < all tool.result seq)
terminal.reason = completed
```
→ 3 个 tool.call、3 个 tool.result（真实成功）、最终 assistant、terminal；**未卡 running**。

### 4.2 普通工具仍正常（真实核）
session `ses_5hqdboby5ak7c6isi2nrt2mr`：`tool.call(1) → tool.result(1, ok) → assistant → part.text → terminal completed`。

### 4.3 4+ 轮不被上限拒绝（确定性单测）
`test_multi_round_no_default_tool_round_limit`：默认配置下 **6 轮** tool_calls 全部执行、无 `TOOL_ROUND_LIMIT`、terminal completed。`test_env_limit_keys_do_not_reject_tools`：即便 env 设旧上限键，5 轮仍不被拒绝。

### 4.4 单测
- `pytest session`：**227 passed**（含 `test_a1_model` 全部 + 新增 6 例）。
- 关键新例：`test_tool_call_appended_before_dispatch`（dispatch 时 tool.call 已在流——RED→GREEN）、`test_tool_dispatch_exception_writes_failed_result_and_terminal`、`test_three_parallel_task_calls_all_recorded_and_terminal`、`test_ensure_turn_terminal_fallback_no_idle_without_terminal`。
- `test_r15_e12_lease_reclaim` 7 例通过（终态兜底不误伤租约回收→idle 语义）。
- `test_governance_*` 32 passed。
- `py_compile` 全绿。

---

## 5. 重启 / 端口 / PID
- kernel 23349：原 **40212** → 精确 `Stop-Process -Id 40212`，guardian 自动重生 → **25176**（ready）。
- bridge 8788：原 **11452** → 精确 `Stop-Process -Id 11452`，standalone 自动重生 → **35800**。
- 未触碰：Cherry 23333 / 共享 23336·8770·8779 / vite / electron / 其他支线。

---

## 6. 剩余风险 / 注记
1. **无限轮的边界**：默认无固定上限；安全兜底保留 = 取消（interrupt/halt/cancel_event）、异常 fail-closed、租约/资源竞争（fence 显式失败）、模型自身停止。这是人类明确要求的“不设上限”。
2. **模型侧行为**：一次 3 task 与 6 轮复测在真实模型上由 prompt 驱动（本次 3×task 成功 3/3）；模型是否多轮/多工具属模型决策，非核调度拒绝。
3. **终态兜底与租约回收**：`halt 且无错误` 的冻结路径不代写 terminal（交 reclaim → idle+`lease_expired`），避免把可回收会话误判终态；错误路径写 `failed`、正常写 `completed`、取消（真实 interrupt 已先写 terminal）不重复写。
4. `test_a1_model.py` 恢复自 11-11 冻结副本并已按当前 `session.status` 事件与无上限语义重同步；注释为历史 mojibake（仅注释）。
5. 契约变更留痕文档（rules-6）建议后续补：本轮为人类显式裁决的行为变更（解除上限 + tool.call 先写），未新增 `.trae/documents` 文档；如需正式留痕可补 `20261121_模块i_工具调度修复.md`。
