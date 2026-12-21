---
timestamp: "2026-11-13 00:00:00"
issue_id: "模块i-20261113-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/builtin_tools.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_task_bash.py"
affected_modules: ["模块i"]
---

# 第一章：问题分析

## 问题现象

R13.5 叶 P8：F34 single-tier 提示词（`test_reports/f34/r13/harness/probe_round13.py:673-677`）要求
模型真实调用 `task`（subagent_type=general）→ child 执行 `bash ping -n 120 127.0.0.1` →
回 `OK-S-<nonce>`。P7 已实证 prokaryon 当前 **0 child**：新核工具白名单只有 `f701_echo`
（`modules/模块i_EurekaProkaryon/session/builtin_tools.py:15`），`dispatch_tool` 对 `task` / `bash`
一律返回 `tool_not_allowed`；且工具循环调用 `dispatch_tool(tool_call["name"], tool_call["arguments"])`
时**不传任何执行上下文**（`execution.py:555`），工具面无法创建 child 会话。

因此 single-tier 的行为链在第一环（task）即断裂，无法产生 delegated child，F34 single-tier 不可判定。

## 影响范围

- 新核（prokaryon）执行面的工具委派能力：`task` / `bash` 不可用 → F34 single-tier / parent / deep 等 tier 全线不可判定。
- 不影响旧核（opencode / 共享 4096）、不涉及 `public/` 契约、不涉及 Cherry 渲染层。

## 根因分析

1. **工具白名单最小面**：`ALLOWED_TOOL_NAMES = ("f701_echo",)` 与 `TOOL_SPECS` 只有 echo
   （`builtin_tools.py:15-31`），`task` / `bash` 未登记。
2. **dispatch 无上下文**：`dispatch_tool(name, arguments)`（`builtin_tools.py:53`）无 `ExecutionService` /
   `SessionState` 句柄，即便登记 `task` 也无从 `create_session` / `prompt` / `interrupt`。
3. **工具意图门已有**：`tool_intent.has_tool_intent` 从 `TOOL_SPECS` 自动提取工具名
   （`tool_intent.py:37-58`），登记新工具后自动生效——无需改 `tool_intent.py`。

# 第二章：修复方案

## 方案描述

1. `builtin_tools.py`
   - `TOOL_SPECS` 新增 `task`（`description` / `prompt` / `subagent_type`）与 `bash`（`command`）；
     `ALLOWED_TOOL_NAMES` 扩为 `("f701_echo", "task", "bash")`。
   - `dispatch_tool(name, arguments, context=None)`；`context` 协议 = `{"service": ExecutionService,
     "session": SessionState}`（可选）。缺上下文时 `task` / `bash` 显式返回 `tool_context_missing`，
     **不得假成功**。
   - `bash` 严格白名单：仅接受正则 `^ping -n ([1-9][0-9]{0,2}) 127\.0\.0\.1$`，N ≤ 180；
     `subprocess.Popen(["ping","-n",N,"127.0.0.1"])`（无 shell、无管道/重定向），
     超时 N+30s（`EUREKA_BASH_TIMEOUT_S` 可绝对覆写，测试用短墙），父会话 `halt` 置位即 kill 并返回
     `bash_cancelled`；返回 `{ok, content:{stdout}}`。Windows 子进程带 `CREATE_NO_WINDOW`。
   - `task`：`subagent_type` 必须 `general`；经 `service.create_session` 建 child（agent=`eureka`、
     model=父会话 model、metadata 记 `parent_session_id` / `tool:"task"` / `task_depth`），
     `service.prompt(child_sid, {"text": prompt})`；轮询 child 到 terminal（50ms 步进，单步远小于 30s 墙）；
     父 `session.halt` 置位 → `service.interrupt(child)` + `task_cancelled`；超时 → `task_timeout`；
     child terminal reason 非 completed 或无最终 assistant 文本 → `task_failed`；创建/入 prompt 失败 →
     `task_create_failed` / `task_prompt_failed`（typed error，不伪造）。
     默认总墙 `EUREKA_TASK_TIMEOUT_S=600`（需覆盖 child `ping -n 120` + 模型轮次），
     递归深度上限 `EUREKA_TASK_MAX_DEPTH=2`（超限 `task_depth_exceeded`）。
2. `execution.py`：工具循环调用 `dispatch_tool(..., context={"service": self, "session": sess})`；
   父 turn 取消经 `sess.halt` 被 task 等待感知；工具轮上限（`max_tool_rounds`）不变。
3. 新测试 `session/test_task_bash.py`：红先证 + child 真实落在 truth 事件面（`session.created`）
   且文本含 nonce + 父取消 → child interrupted + child 失败 → `task_failed` + bash 白名单/超时/取消。

## 替代方案（否决）

- 在 `execution.py` 内直接特判 `task` / `bash`：否决——工具语义散落执行循环，与「工具登记表 =
  唯一工具面」纪律冲突，且无法单测。
- 让 `dispatch_tool` 反向 import `execution`：否决——循环导入；改用 context 协议（鸭子类型）注入。
- 打通旧核（opencode `task` 工具）：否决——人类已裁 A（补最小 task/bash），不回落旧核、不碰共享面。

## 风险评估

- `bash` 白名单误放行 → 用**整串全匹配**正则 + 无 shell 参数列表 + N 上限 180；仅 loopback。
- 父取消后 child 残留 → task 等待循环每次 tick 检查 `session.halt`，置位即 `interrupt(child)`。
- 递归 task → `task_depth` 元数据 + 上限剪枝。
- 工具意图词扩张：`task` / `bash` 进入 `TOOL_SPECS` 后成为 `has_tool_intent` 的具名词
  （单词边界的独立 `task` / `bash` 会命中）。门本身不变（无意图 prompt 不提供工具）；此点作为残余项登记。

# 第三章：实现步骤

- [x] 1. `builtin_tools.py`：新增 `task` / `bash` spec + `ALLOWED_TOOL_NAMES` 扩展。
- [x] 2. `builtin_tools.py`：`dispatch_tool(name, arguments, context=None)` 分派 + 两个实现。
- [x] 3. `execution.py:555`：传入 `context={"service": self, "session": sess}`。
- [x] 4. 新增 `session/test_task_bash.py`（红先证 + 绿用例）。
- [x] 5. 经 F40 适配器取证：red_pre_fix / green / 回归。

# 第五章：实际结果（2026-11-13）

## 改动落点

| 文件 | 改动 |
|---|---|
| `modules/模块i_EurekaProkaryon/session/builtin_tools.py` | `ALLOWED_TOOL_NAMES=("f701_echo","task","bash")`；`TOOL_SPECS` +2；`dispatch_tool(..., context=None)`；`_run_bash`（整串正则 + 无 shell Popen + 超时/取消 kill + 控制台解码）；`_run_task`（create→prompt→轮询→interrupt/超时/失败映射）；`_child_final_text`（分页取最后 assistant 文本） |
| `modules/模块i_EurekaProkaryon/session/execution.py:555` | `dispatch_tool(..., context={"service": self, "session": sess})` |
| `modules/模块i_EurekaProkaryon/session/test_task_bash.py`（新增） | 18 用例：登记/意图、task 真链路（nonce + truth `session.created` + metadata）、父取消→child interrupted、child 失败→`task_failed`、缺上下文/非 general、bash 白名单/超时/取消 |

## 验证数字（全部经 F40 唯一入口）

- 红先证：改前 `RED_CONFIRMED`（`tool_not_allowed` / 无 context），改后同脚本 `NOT_RED`。
- 绿：`session/test_task_bash.py` **18 passed**；session 全量 **144 passed**（基线 126，无损）。
- 消融：临时去掉 `execution.py` 的 `context=` → 3 个 task 真链路用例转红
  （`tool_context_missing`）；还原后 18 passed → 该行是承重改动。
- 端到端：child 在 truth 事件面 `session.created`（seq=0，agent=eureka，model 继承父），
  `child_assistant_texts=["", "OK-S-p8evid001"]`，`metadata.parent_session_id/tool/task_depth` 齐备。

## 证据落点

`test_reports/f34/r13_5/task_bash/p8/`：`REPORT.md`（索引）、`red_pre_fix/`、`red_post_fix/`、
`final_green/`、`regress_baseline/`、`regress_final/`、`ablation/`、`green_restore/`、
`evidence_child_final/`、`evidence_child_db_nonce.json`。

## 残余

1. `task`/`bash` 成为 `has_tool_intent` 具名词（独立单词即命中）；门未变，如需收紧需改
   `tool_intent.py`（本叶边界外）。
2. 真实 provider / 真实 `ping -n 120` 的 single-tier MDLT 属通道 B，由上层合并后执行。

# 第四章：预期效果

## 验证方式

- 红先证：改前 `dispatch_tool("task"/"bash")` → `tool_not_allowed`（脚本断言通过 = 缺陷存在）；
  改后同脚本必须 FAIL（判据有区分力）。
- 绿：`test_task_bash.py` 全绿；child 在 truth 事件面 `session.created` 且 `message.assistant`
  文本含 nonce；父取消 → child interrupted；child 失败 → `task_failed`；bash 白名单/超时/取消。
- 回归：`modules/模块i_EurekaProkaryon/session` 全量（基线 126 passed）无损。

## 回滚方案

单文件回滚 `builtin_tools.py` / `execution.py`（工具白名单恢复 `f701_echo`，dispatch 去掉 context），
删除 `test_task_bash.py`；无 `public/` / 契约 / 共享面影响。
