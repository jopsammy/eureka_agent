---
timestamp: "2026-11-17 11:00:00"
issue_id: "模块i-20261117-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/builtin_tools.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/test_governance_file_tools.py"
  - "d:/eureka_agent/test_reports/f45_file_tools/probe_file_tools.py"
  - "d:/eureka_agent/STARTUP.md"
affected_modules: ["模块i_EurekaProkaryon"]
---

# 模块i_EurekaProkaryon 治理文件工具（read / write）

## 第一章：问题分析

### 问题现象

dev-58（start_dev 默认新核 prokaryon，端口 23336）下，Geass 契约写入失败。
新核 `session/builtin_tools.py` 的 `TOOL_SPECS` / `ALLOWED_TOOL_NAMES` 只有
`f701_echo` / `task` / `bash`（bash 仅 loopback ping 白名单），**没有 read/write 文件工具**。
Geass 子会话因此明确回复「不具备文件写入能力」，0/0 契约无法落盘（public/ 未改）。
Homura 锚点写入同样会失败。

### 影响范围

- 新核（prokaryon）治理写链路：Geass（public/ 契约）、Homura（`.anchors/**`、`.eureka/.anchors/**`）。
- 不影响旧核（opencode 4096）路径；不影响 `public/**` 现状（本轮不改 public）。

### 根因分析

新核内置工具面是最小面（echo/task/bash-ping），从未提供文件工具；Geass/Homura 在
新核上执行已批准的写入时无可用工具，任务在工具层即失败。缺少的不是 prompt，而是
**受权限/路径门约束的治理文件工具**。

## 第二章：修复方案

在 `modules/模块i_EurekaProkaryon/session/builtin_tools.py` 新增两个工具并登记
`TOOL_SPECS` / `ALLOWED_TOOL_NAMES`：

- `read {path}` → `{ok, content:{path,text}}`
- `write {path, content}` → 原子写（temp + os.replace）→ `{ok, content:{path,bytes}}`

**权限矩阵（显式代码门，不靠 prompt）**，agent 取自执行上下文 `context["session"].agent`：

| agent | read | write |
|---|---|---|
| `Geass` | 仅 `public/**` | 仅 `public/**` |
| `Homura` | 仅 `.eureka/.anchors/**`、根 `.anchors/**` | 同 read |
| `GN-004` | 全仓只读 | 拒绝 |
| 其他（eureka/general 等） | 全仓只读 | 拒绝 |
| 缺失 / 空 / 未知上下文 | 拒绝 | 拒绝 |

路径门：`Path.resolve()` 后必须落在仓库根内（禁止 `..` 逃逸、symlink 逃逸、绝对路径出仓）。
`write` 单文件上限 2MB、只写文本、不得写目录、父目录必须存在；失败返回 typed error，不抛异常。

**不引入通用 shell；不放开 bash ping 白名单；不改 task。**

### 替代方案

- 用 bash 扩展执行写文件：违反「不引入通用 shell」，否决。
- 仅靠 prompt 限制 Geass 写 public：无代码级约束，否决。
- 给所有 agent 开放全仓写：越权，否决。

### 风险评估

- 新增工具对所有会话可见（`TOOL_SPECS` 全局），但写权限由代码门按 agent 限制，默认拒绝。
- 测试需注入临时仓库根（模块级 `REPO_ROOT` 可在测试内改），避免污染真实 `public/**`。
- 原子写失败时保留原文件（temp 文件清理），不产生半写文件。

## 第三章：实现步骤

- [x] `builtin_tools.py`：新增 `read` / `write` 规格 + 登记白名单
- [x] `builtin_tools.py`：新增 `REPO_ROOT` / 路径解析 / 权限判定 / `_run_read` / `_run_write`
- [x] `dispatch_tool` 增加 read/write 分支（永不抛）
- [x] 新增 `session/test_governance_file_tools.py`（永久回归资产，18 passed）
- [x] 新增 `test_reports/f45_file_tools/probe_file_tools.py`（F40 adapter 红/绿探针）
- [x] `STARTUP.md` 追加新核治理文件工具说明
- [x] `test_task_bash.py` 登记断言同步（`read`/`write` 属新增登记项的必要连带，非放宽）

## 第四章：预期效果

### 验证方式

- RED：改前 `write`/`read` 未登记，Geass 调 `write public/x` → `tool_not_allowed`。
- GREEN（F40 adapter）：权限矩阵 + 反例 + 2MB 上限 + `..` 逃逸 + 原子写失败不破坏原文件。
- 真实新核：重启 dev-58 prokaryon（精确 PID），Geass 子会话只读 `read` 真实 `public` 文件成功。
- 不实际改 `public/**`（真实契约落盘另提 retry4，由主线程批准）。

### 回滚方案

仅回退 `builtin_tools.py` 的 read/write 分支与登记项即可；无 schema/契约变更。

## 最终结果

> 本档只闭合「新核治理文件工具」这一变更；**不宣称全局闭合**。

### 改动清单

- `modules/模块i_EurekaProkaryon/session/builtin_tools.py`：`read` / `write` 登记 + 权限/路径门 + 原子写。
- `modules/模块i_EurekaProkaryon/session/test_governance_file_tools.py`：新增 18 条回归用例。
- `modules/模块i_EurekaProkaryon/session/test_task_bash.py`：`ALLOWED_TOOL_NAMES` 断言同步（必要连带）。
- `test_reports/f45_file_tools/probe_file_tools.py`：红/绿探针（F40 adapter）。
- `test_reports/f45_file_tools/live_geass_read.py` + `query_tool_results.py`：真实新核只读证据。
- `test_reports/f45_file_tools/restart_dev58_kernel.py`：精确 PID 重启脚本。
- `STARTUP.md`：新增「新核治理文件工具」小节。

### RED 证据（改前，`tool_not_allowed`）

- 证据：`test_reports/f45_file_tools/evidence/red_pre_fix/`（adapter PASS，exit 0）。
- 摘要：`RED tool names: ['f701_echo','task','bash']`；`write`/`read` 均返回
  `{'ok': False, 'error_code': 'tool_not_allowed'}`。

### GREEN 证据（F40 adapter）

- 矩阵/反例/原子写：`test_reports/f45_file_tools/evidence/green_matrix/`（PASS，0.53s）
  → `GREEN OK: 13 groups passed`（注入临时根 `.../Temp/eureka_file_tool_*`，不触碰真实 public）。
- 永久回归：`.../evidence/pytest_file_tools/` → `18 passed`。
- 既有回归：`.../evidence/pytest_regression/` → `48 passed`（task_bash + tool_intent）；
  `.../evidence/pytest_execution/` → PASS（4.66s）。
- 覆盖：Geass/Homura 作用域、GN-004/eureka/general 只读、缺上下文拒绝、`..`/绝对路径逃逸、
  2MB 上限、写目录/缺父目录、read 缺失文件、注入 `os.replace` 失败保留原文件、
  `tool_intent` 自动提取新工具名。

### 真实新核证据（dev-58，prokaryon 23336）

- 精确重启：旧 kernel pid **13040** → 新 kernel pid **27004**（只杀 23336 owner 树；
  bridge 8770 pid 29648 不变；4096 / 23333 保持 free；dev vite 5231 / api-cdp 23391 不变）。
- 重启后 `GET /healthz` 23336 + 8770 均 200。
- live 只读（F40 adapter PASS）：session `ses_diazbb6iyzh25urhlrs65fvh`，agent=`Geass`，
  model=`deepseek:deepseek-flash`；
  - 事件 `tool.call` name=`read`，arg=`public/schema/sandbox_cosmology_test.schema.json`；
  - 事件 `tool.result` `ok=true`，content keys=`[path,text]`，text 以该 schema 开头；
  - 终态 `completed`，assistant 文本 = `离谱文档条目`（与 expected 一致）。
  - 证据：`test_reports/f45_file_tools/live_geass_read_result.json`、
    `test_reports/f45_file_tools/live_geass_read_events.json`、
    `test_reports/f45_file_tools/evidence/live_geass_read/`。
- **未实际改 `public/**`**：本轮仅 read；unit/矩阵写盘全部注入临时根。

### 未闭合项

1. 真实契约落盘（Geass 写真实 `public/**`）本轮未执行；按任务约定另提 retry4，需主线程批准。
2. symlink 逃逸未单独构造真实符号链接用例（Windows 创建 symlink 需特权）；已由
   `Path.resolve()` + 根内判定覆盖，登记为残余验证项。
3. 未做 Geass 在真实新核上的**写**验证（避免污染 public）；写路径由注入根 GREEN 覆盖。
4. 未宣称全局闭合（Homura 锚点真实写入、端到端治理链另批验证）。

