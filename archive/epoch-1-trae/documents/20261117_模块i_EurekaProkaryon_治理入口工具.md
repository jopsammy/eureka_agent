---
timestamp: "2026-11-17 10:30:00"
issue_id: "模块i-20261117-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/builtin_tools.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_task_bash.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_governance_entry.py"
  - "d:/eureka_agent/test_reports/f46_governance_entry/probe_governance_entry.py"
  - "d:/eureka_agent/test_reports/f46_governance_entry/live_tool_surface.py"
  - "d:/eureka_agent/test_reports/f46_governance_entry/restart_dev58_kernel.py"
  - "d:/eureka_agent/test_reports/f46_governance_entry/start_dev58_kernel.py"
affected_modules: ["模块i_EurekaProkaryon"]
---

# 治理入口工具（governance_submit + task 治理 allowlist）

## 第一章：问题分析

### 问题现象

dev-58 已默认新核（端口 23336），但 MDLT 三案 A/B/C 全 FAIL：

1. **B 案**：新核 `builtin_tools.ALLOWED_TOOL_NAMES` 中没有 `governance_submit`，模型无法提交治理
   （工具面返回 `tool_not_allowed`），治理入口在真实会话里不可达。
2. **A 案**：`TASK_ALLOWED_SUBAGENTS=("general",)`，`task` 工具拒绝 `GN-004` / `Geass` / `Homura`，
   治理族无法经任务面拉起。
3. **C 案**：模型退化成 `general`，6 个 child 全部 `agent=eureka`、`governanceType=null`，
   左栏无族徽标——治理族身份在出生事实里丢失。

0/0 契约与桥健康，根因是**新核缺少治理入口 / 任务 allowlist**，不是资源预算。

### 影响范围

- 模块i（EurekaProkaryon）session 内置工具面：`governance_submit` 不可用、`task` 治理族不可用。
- 下游：Cherry 左栏治理族徽标（依赖 child `agent`）、治理上交链路（依赖工具面）。

### 根因分析

- `builtin_tools.py` `ALLOWED_TOOL_NAMES` / `TOOL_SPECS` 未登记 `governance_submit`。
- `TASK_ALLOWED_SUBAGENTS` 仅 `general`；`_run_task` 硬编码 `agent="eureka"`。
- 工具意图门从 `TOOL_SPECS` 提取（已具备自动生效能力），故新增登记即可。

## 第二章：修复方案

### 方案描述

A. 在 `builtin_tools.py` 新增 `governance_submit` 的 spec + dispatch：
   - 参数对齐 `.opencode/tool/governance_submit.ts` 的线协议。
   - dispatch 从执行上下文 `session.session_id` 强制取发起会话（覆盖任何模型参数，不得省略/伪造）；
     从 `EUREKA_BRIDGE_BASE_URL`（缺省 `http://127.0.0.1:` + `EUREKA_BRIDGE_PORT`，缺省 8770）
     拼 `/api/governance/submit`，`urllib` POST JSON，超时 10s。
   - 成功返回桥响应归一快照（`{ok,status,...}`）；桥报错 / 不可达 / 非 JSON 一律 typed error，永不抛。
   - `wait` 缺省 false，不阻塞治理终态。

B. `TASK_ALLOWED_SUBAGENTS = ("general","GN-004","Geass","Homura")`：
   - `general` → child `agent="eureka"`（现状）；
   - 治理三族 → child `agent=subagent_type`，仍用父 provider/model；
   - title 保持 `(@<subagent_type> subagent)` 签名；
   - 工具 spec `subagent_type.enum` 同步四值。

C. 工具意图自动生效：`tool_intent.py` 从 `TOOL_SPECS` 提取，无需硬编码。

### 替代方案

- 在 TS 侧 `governance_submit` 之外新增 Python 独立 HTTP 客户端模块：否决——工具面统一在
  `builtin_tools.py` 维护，无需新增文件与注册面。
- 让 `task` 把治理族也映射成 `eureka`：否决——会继续丢失族身份并破坏权限矩阵。

### 风险评估

- 新增工具扩大了模型可调用面：但 `governance_submit` 仅转发到桥，桥侧仍执行 Madoka 校验 / 人类裁决，
  不构成绕过；且不改 `read`/`write` 既有权限矩阵。
- `task` 放开治理族：child 的 `read`/`write` 按 `agent` 矩阵裁决（GN-004 只读、Geass 仅 public、
  Homura 仅 anchors），不是放宽为 `eureka`。

## 第三章：实现步骤

- [ ] 1. `builtin_tools.py`：`ALLOWED_TOOL_NAMES` 增加 `governance_submit`。
- [ ] 2. `builtin_tools.py`：新增 `governance_submit` 的 `TOOL_SPECS` 条目。
- [ ] 3. `builtin_tools.py`：新增桥址解析 + `_run_governance_submit` + dispatch 分支。
- [ ] 4. `builtin_tools.py`：`TASK_ALLOWED_SUBAGENTS` 扩为四值；task spec enum 同步；
       `_run_task` 按 `subagent_type` 选择 child `agent`。
- [ ] 5. 新增 `test_governance_entry.py`（mock bridge）+ 更新 `test_task_bash.py`。
- [ ] 6. 新增 F40 入口探针 `test_reports/f46_governance_entry/probe_governance_entry.py`（red/green）。
- [ ] 7. 精确重启 dev-58 核（23336），只读验证工具面可见。

## 第四章：预期效果

### 验证方式

- RED（改前）：`governance_submit` → `tool_not_allowed`；`task` 拒绝 `GN-004`。
- GREEN（改后）：spec/dispatch 命中；mock bridge 收到 `session_id` 与 args；
  `task` 治理 child `agent=GN-004`；`general` 仍 `eureka`；
  缺 `session_id` / 桥不可达 → typed error；未授权 agent 仍不得写 `public/`。
- 回归：`test_task_bash.py` / `test_governance_file_tools.py` / `test_execution.py` / `test_tool_intent.py`。
- 入口：F40 `test_entry_adapter.py`（case ≤120s / whole ≤300s）。
- 运行期：dev-58 核 23336 重启后，真实会话工具面可看到 `governance_submit` 与四值 task spec（只读验证）。

### 回滚方案

- 回退 `builtin_tools.py` 至本变更前版本（移除 `governance_submit` 登记与 `_run_governance_submit`，
  `TASK_ALLOWED_SUBAGENTS` 恢复 `("general",)`，`_run_task` 恢复 `agent="eureka"`）。
- 重启 dev-58 核以加载回退版本。

## 结果

### 实际修改

- `modules/模块i_EurekaProkaryon/session/builtin_tools.py`
  - `ALLOWED_TOOL_NAMES` + `governance_submit`；新增其 `TOOL_SPECS` 条目（线协议对齐 TS）。
  - 新增桥址解析 / `_run_governance_submit` / dispatch 分支（`urllib` POST、10s 超时、typed error、永不抛）。
  - `TASK_ALLOWED_SUBAGENTS = ("general","GN-004","Geass","Homura")`；task spec enum 同步。
  - `_run_task`：`general → agent="eureka"`，治理三族 `agent=subagent_type`；title 签名不变。
- `modules/模块i_EurekaProkaryon/session/test_governance_entry.py`（新增，mock bridge）。
- `modules/模块i_EurekaProkaryon/session/test_task_bash.py`（更新登记断言 + 治理 child 出生身份用例）。
- `test_reports/f46_governance_entry/`（探针 / red-green / live 工具面 / 重启与启动脚本）。

### 测试结果（F40 唯一入口；case120 / whole300 / step30 / stall30）

- RED（消融：恢复改前 registries）：`test_reports/f46_governance_entry/evidence/red_pre_fix/` —
  `governance_submit → tool_not_allowed`；`task GN-004 → task_subagent_not_allowed`（PASS，0.552s）。
  （改前的真实运行期症状即任务背景中的 MDLT A/B/C 全 FAIL；本 RED 为可复算的变因对照/消融。）
- GREEN：`test_reports/f46_governance_entry/evidence/green/` — 5 组 PASS（3.145s）：
  spec/登记命中；mock bridge 收到上下文强制 `session_id` + args；治理 child `agent=GN-004`，
  general 仍 `eureka`；缺 `session_id` / 桥不可达 typed error；未授权 agent 仍不得写 `public/`。
- 回归：`test_reports/f46_governance_entry/evidence/pytest_regression/` — **102 passed**（10.883s）。
- 运行期只读工具面（重启后真实会话，deepseek-flash）：
  - `task`：`evidence/live_task_r3/` PASS — child `agent=GN-004`，title `f46-live (@GN-004 subagent)`。
  - `governance_submit`：`evidence/live_gov/` PASS — 工具存在；非法 `submission_type` →
    `tool_bad_arguments`（未发生 bridge POST / 未提交任何治理内容）。

### 运行期（dev-58，精确 PID）

- 旧核 23336 owner=27004 → 精确 `taskkill /PID 27004 /T /F`；新核 **pid=24320**（11:00:20 启动，
  晚于 `builtin_tools.py` mtime 10:52:07）。
- 全栈健康：kernel 23336 healthz=200、bridge 8770 healthz=200、vite 5231 / cdp 9391 / api 23391 LISTENING；
  侧车 `test_reports/logs/prokaryon_kernel_dev-58.json` `owned=true,reused=false`。
- **4096 / 23333 未触碰**（当前均非 LISTENING）；未按进程名/端口模糊杀他路。

### 经验教训（工艺）

- **D-T2 器械缺陷**：`tool.result` 在事件账本（truth DB `event` 表）而非 message part 投影；
  live 探针首版读 message page 导致假 UNDECIDABLE。修正为只读 truth DB 取 `tool.result`。
- **PowerShell `Get-NetTCPConnection` 会长时间挂起**：owner 探测改为 **netstat 优先 + 单次 PS 兜底**；
  首次重启在 kill 后卡在 owner 轮询触发 110s wall（旧核已杀、新核未起）→ 用无 PowerShell 的
  `start_dev58_kernel.py` 快速恢复（不重复杀、不抢端口）。
- 重启脚本与启动脚本均内建代码级墙（110s/100s）+ 健康/停滞判定 + 仅按自身 PID 清理。
