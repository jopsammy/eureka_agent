---
timestamp: "2026-12-07 21:20:00"
issue_id: "模块i-20261207-WP1"
status: "已完成（只读现状审计）"
doc_type: "只读勘察报告（非变更档）"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/builtin_tools.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/execution.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/prompt_assembly.py"
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/system_env_hint.py"
  - "d:/eureka_agent/start_dev.py"
  - "d:/eureka_agent/.eureka/documents/20261207_壳层_命令壳失败模式与规避手册.md"
affected_modules: ["模块i_EurekaProkaryon"]
---

# WP1 — Eureka 产品侧命令面现状审计（只读）

> 性质：只读事实盘点，**不声称产品红/绿**。每条结论附 `file:line` 或可复算探针输出；推断均标「推断」。
> 探针：`C:\Users\jopsa\AppData\Local\Temp\opencode\probe_shell_product.py`（已复跑，见 §D）。

## 〇、结论先行（5 条最重要发现）

1. **bash 的 cwd 与文件工具不同源**：文件工具经 `CURRENT_REPO_ROOT` 落到会话工作目录，而 bash spawn 不传 `cwd`，继承核进程 cwd = `modules/模块i_EurekaProkaryon/`（`builtin_tools.py:1573-1596`；`start_dev.py:2360-2363`）。同一 turn 里 `read x` 与 `bash type x` 看的是两个目录。
2. **模型完全不知道自己在 cmd.exe 上**：bash 描述只写 “Run an arbitrary shell command string”，结果只回 `{stdout, exit_code}`；系统提示仅一句「本系统属于 windows 系统，是中文系统。」（`builtin_tools.py:131-145`、`system_env_hint.py:253-265`）。POSIX 写法（`ls`/`$HOME`/单引号）100% 失败（探针 §D）。
3. **主 agent 的实际写盘通道就是 bash**：无 `edit` 工具；`eureka` 的 `write` 只许写 `sandbox/undo_turn_e2e/`（`builtin_tools.py:87-88,725-729`）。因此 F2/F4/F6/F7 这些静默失败直接落在写盘路径上。
4. **编码三方不一致**：bash 输出用 `utf-8→mbcs→latin-1`（`builtin_tools.py:1169-1179`），`read` 只用 `utf-8 errors=replace`（`:1097`），`write` 固定 UTF-8（`:1145`）；bash 的 `echo 中文>file` 实测写出 GBK+空格+CRLF（探针 `ECHO_FILE_HEX d6d0cec4…0d0a`）。→ bash 写的文件用 `read` 读回是乱码。
5. **bash 输出无上限**：`proc.stdout.read()` 一次读全，无截断（`builtin_tools.py:1786,1828-1829`）；大输出（`dir /s`、`type` 大文件）会整块进上下文，无 `truncated` 信号。

---

## A. 当前工具面契约表

> 工具白名单：`ALLOWED_TOOL_NAMES`（`builtin_tools.py:87-88`）＝ `f701_echo, task, bash, read, write, governance_submit, skill, grep, glob, list, websearch, webfetch, attach_file`。**无 `edit`。**

| 工具 | 参数（schema） | 权限（agent 矩阵） | cwd / 根语义 | 输出上限 | 主要错误码 |
|---|---|---|---|---|---|
| `bash` | `command`（唯一必填；`additionalProperties:false`）`builtin_tools.py:131-145` | 全 agent 可用；**无审批门/白名单**（`:651-652`） | **无 cwd 参数**；继承核进程 cwd（`:1573-1596`） | **无**（全量读，`:1786,1828`） | `bash_bad_arguments` `tool_context_missing` `bash_cancelled` `bash_spawn_failed` `bash_timeout` `bash_failed` `bash_internal_error`（`:1764-1831,4063-4067`） |
| `read` | `path`（`:155-163`） | Geass 仅 `public/**`；Homura 仅锚点根；其他全仓只读（`:1056-1062`） | `CURRENT_REPO_ROOT`（`:1022-1024`） | 4MB（`MAX_READ_BYTES` `:721`） | `tool_not_allowed` `tool_bad_arguments` `path_not_allowed` `file_not_found` `read_failed` `file_too_large`（`:1071-1098`） |
| `write` | `path`,`content`（`:174-184`） | `Geass=public/`、`Homura=锚点根`、**`eureka=sandbox/undo_turn_e2e/`**、其余拒绝；自定义 agent 需 `allowed_tools` 含 write（`:725-733,1101-1139`） | `CURRENT_REPO_ROOT`（`:1112`） | 2MB（`MAX_WRITE_BYTES` `:720`） | `tool_not_allowed` `path_not_allowed` `file_too_large` `write_failed`（`:1101-1165`） |
| `grep` | `pattern`,`path=.'`,`include`,`max_results`（默认100/上限500）（`:311-340,2921`） | 同 read（`:2400-2406`） | `CURRENT_REPO_ROOT`（`:2443`） | 结果 200KB；扫描 20000 文件；20s；单行 500 字符（`:2371-2379`） | `grep_pattern_too_complex` `grep_bad_pattern` `grep_cancelled` `grep_timeout` `grep_internal_error` `path_not_allowed`（`:2895-2984`） |
| `glob` | `pattern`,`path=.'`,`max_results`（默认200/上限1000）（`:341-367`） | 同 read | `CURRENT_REPO_ROOT` | 200KB；20000 文件；20s（`:2371-2379`） | `glob_bad_pattern` `path_not_allowed` `glob_internal_error`（`:3046-3119`） |
| `list` | `path=.'`,`max_results`（默认200/上限500）（`:368-388`） | 同 read | `CURRENT_REPO_ROOT` | 200 条/500（`:3126`） | `path_not_allowed` `list_cancelled` `list_internal_error`（`:3122-3165`） |
| `edit` | **不存在** | — | — | — | 调用即 `tool_not_allowed`（`:4045-4047`） |

补充：所有工具结果统一由 `execution.py:3187-3194` 序列化为 `{"ok","content","error_code"}` 喂回模型；**无二次截断**。

---

## B. bash 执行链路逐段审计（spawn → IO → decode → exit_code → result → model）

| 段 | 位置 | 事实 |
|---|---|---|
| 入口/校验 | `builtin_tools.py:1764-1773` | `command` 非空字符串；需要 `{service,session}`；父 halt 已置位→`bash_cancelled` |
| 超时解析 | `:1536-1564,1776` | 默认墙 **300s**（`:653`），env `EUREKA_BASH_TIMEOUT_S` 覆写；可选 grant 覆盖单次 |
| spawn | `:1567-1596` | `base={stdout:PIPE, stderr:STDOUT, stdin:DEVNULL, shell:True}`；**无 `cwd`、无 `env`**。Windows：`CREATE_NO_WINDOW|CREATE_SUSPENDED` → JobObject assign → resume；失败回退 `CREATE_NO_WINDOW` |
| shell 类型 | `:1577` | `shell=True` → Windows 上即 `COMSPEC`=**cmd.exe**（探针确认）；非 PowerShell |
| IO 读取 | `:1784-1791` | 独立 reader 线程 `proc.stdout.read()` **一次读全**；stderr 已并入 stdout |
| 轮询/树杀 | `:1797-1826` | 20ms 轮询；halt/超时→`_terminate_bash_tree`（JobObject 主，回退 `taskkill /PID /T /F`），返回 typed error + 审计 |
| decode | `:1828` → `:1169-1179` | 整段 buffer 按 `utf-8 → mbcs → latin-1` 尝试；**单一编码套整段**，无分段/流式 |
| exit_code | `:1829` | `int(proc.returncode or 0)`；`None`→0（`0` 与「未知」不可区分） |
| result | `:1829-1832` | `content={stdout, exit_code}`；`rc!=0` → `ok:false, error_code:"bash_failed"`；**无 stderr 分栏、无 cwd、无 shell、无 truncated** |
| model | `execution.py:3187-3194` | 原样 JSON 进 tool message；无截断 |

---

## C. 缺口表

| # | 现象 | 影响 | 严重度 | 证据 | 已证实 |
|---|---|---|---|---|---|
| G1 | bash cwd 与文件工具根不一致：bash 从 `modules/模块i_EurekaProkaryon/` 起，`read/grep/glob/list` 从会话工作目录起 | 命中率：`bash type x`/`python s.py` 与 `read x` 指向不同目录；跨会话 workspace 切换后更明显 | **高** | `builtin_tools.py:1573-1596`（无 cwd）+ `:1022-1024`（文件工具根）；`start_dev.py:2360-2363`（核 cwd=PROKARYON_DIR） | 代码证实；cwd 实际值=推断（start_dev 启动路径） |
| G2 | 模型不知 shell 方言：工具描述/系统提示均无 cmd/PowerShell/cwd/编码信息 | 命中率：POSIX 写法必然失败；模型靠试错 | **高** | `builtin_tools.py:131-145`；`system_env_hint.py:253-265`；`prompt_assembly.py:392-431`（无 shell 段） | 探针 §D |
| G3 | bash 输出无上限、无 `truncated` | 上下文浪费/溢出；大输出淹没有效信息 | **中高** | `:1786,1828-1829` | 代码证实 |
| G4 | 编码三方不一致：bash=mbcs 回退、read=utf-8 replace、write=utf-8 | 静默错误：bash 写的 GBK 文件被 `read` 读成乱码；混合输出整段乱码 | **高** | `:1169-1179` vs `:1097` vs `:1145`；探针 `ECHO_FILE_HEX` | 探针证实 |
| G5 | 无 `edit`；`eureka` 的 `write` 仅 `sandbox/undo_turn_e2e/` | 命中率/静默错误：主 agent 只能靠 bash 写/改盘，直接踩 F2/F4/F6/F7 | **高** | `:87-88,725-729,1101-1139` | 代码证实 |
| G6 | exit_code 假 0 与单 `&` 吞失败（F6/F7） | 静默错误：在错误状态上继续施工 | **最高** | 探针 `F6 rc0 MASKED=0`、`F7_single rc0`、`F7_double rc7` | 探针证实 |
| G7 | 双引号被 PowerShell 吞（F4） | 静默错误：写出的内容缺字符且仍合法 | **最高** | 探针 `F4` 输出 `[Write-Output ab]`（`a"b`→`ab`） | 探针证实 |
| G8 | `echo 中文>file` 三重污染（F2） | 静默错误：GBK+空格+CRLF 坏文件 | **高** | 探针 `ECHO_FILE_HEX d6d0cec4d0b4c8eb0d0a` | 探针证实 |
| G9 | 混合链乱码（F3） | 可见错误：PowerShell+cmd 混在同一链必乱 | **中高** | `:1169-1179`（整段单编码）；手册 §五 | 手册实证 + 代码机制 |
| G10 | 命令长度墙 ~8171（F9） | 命中率：整条失败，白付一次调用 | 中 | 手册 §十一 | 手册实证（未在本轮复跑） |
| G11 | `read` 对非 UTF-8 文件只做 replace | 静默/可见错误：读 GBK/其它编码文件乱码 | 中 | `:1097` | 代码证实 |

---

## D. 平台差异

### Windows 实测（探针 `probe_shell_product.py` 复跑结果）

| 用例 | 命令 | rc | 输出/字节 | 结论 |
|---|---|---|---|---|
| POSIX `ls` | `ls -la` | 1 | `'ls' 不是内部或外部命令…` | 不可用 |
| `$HOME` | `echo $HOME` | 0 | 字面 `$HOME` | 变量不展开 |
| 单引号 | `echo 'single quoted'` | 0 | 字面 `'single quoted'` | 单引号不剥离 |
| 单 `&` | `cmd /c exit 7 & echo AFTER` | **0** | `AFTER` | 失败被吞（F7） |
| 双 `&&` | `cmd /c exit 7 && echo NEVER` | **7** | 空 | 失败传播 |
| `%ERRORLEVEL%` 同行 | `cmd /c exit 7 & echo MASKED=%ERRORLEVEL%` | 0 | `MASKED=0` | 假 0（F6） |
| 双引号 | `powershell ... [Write-Output a"b]` | 1 | `[Write-Output ab]` | 双引号被吞（F4） |
| 写文件 | `echo 中文写入>file` | — | `d6d0cec4d0b4c8eb 0d0a` | GBK+CRLF（F2） |

> 说明：`_decode_console` 对纯 GBK 走 `mbcs` 能正确解出中文；探针中显示乱码是外层终端二次解码所致，**以 hex 为准**（`d6d0cec4`=GBK「中文」）。

### POSIX（代码推断，标「推断」）

- `shell=True` → `/bin/sh`；`ls`/`$HOME`/单引号按 POSIX 语义工作。**推断**。
- `_decode_console` 第二档 `mbcs` 在非 Windows 无此 codec → `LookupError` 跳过 → 回落 `latin-1`；纯 UTF-8 输出第一档即成功。**推断**（`builtin_tools.py:1174`）。
- 无 JobObject，超时走 `proc.kill()`/`taskkill` 分支外的直接 kill（`:1579-1580,1697`）。**推断**。

### F1–F11 在产品侧是否成立

| 编号 | 产品侧 | 说明 |
|---|---|---|
| F1 PS 输出 GBK | **部分缓解** | `_decode_console` 有 mbcs 回退，纯 GBK 可解；但见 F3 |
| F2 echo 重定向污染 | **成立** | 探针 `ECHO_FILE_HEX` |
| F3 混合链乱码 | **成立** | 整段单编码：utf-8 失败后 mbcs 会把 utf-8 段解成乱码 |
| F4 双引号被吞 | **成立** | 探针 `F4` |
| F5 here-string/多行 | **成立** | 单行 cmd 投递（`:1577`） |
| F6 ERRORLEVEL 假 0 | **成立** | 探针 `F6` |
| F7 单 `&` 吞失败 | **成立** | 探针 `F7` |
| F8 `2>nul` 拦不住 stdout | **成立** | 手册 §十（未复跑） |
| F9 长度墙 ~8171 | **成立** | 手册 §十一（未复跑） |
| F10 PS 启动 226ms | **成立** | 手册 §十二（未复跑） |
| F11 chcp 不持久 | **成立** | 每次新 cmd（`:1577`） |
| **新增 G1** cwd 不一致 | **成立** | 手册未覆盖；本审计新增 |
| **新增 G2** 无方言元信息 | **成立** | 手册未覆盖；本审计新增 |
| **新增 G3** 输出无上限 | **成立** | 手册未覆盖；本审计新增 |
| **新增 G4** 三方编码不一致 | **成立** | 手册未覆盖；本审计新增 |

---

## E. 现有测试（哪些钉住了当前行为）

| 测试文件 / 用例 | 钉住的行为 | 改契约会破坏什么 |
|---|---|---|
| `test_task_bash.py::test_bash_arbitrary_command_executes_no_approval_gate`（`:498`） | 任意命令可执行、无审批门、`exit_code==0`、stdout 含文本 | 加审批门/改 result 结构会红 |
| `::test_bash_shell_operators_not_rejected`（`:510`） | `echo one && echo two` 两段都出现 | 改 shell 方言/解析会红 |
| `::test_bash_non_whitelisted_command_is_attempted`（`:519`） | 非白名单→`bash_failed`（非 `bash_not_allowed`） | 改错误码会红 |
| `::test_bash_requires_context`（`:528`） | 缺上下文→`tool_context_missing` | 改前置会红 |
| `::test_bash_timeout_is_typed_error`（`:534`） | 短墙→`bash_timeout`，<5s | 改超时路径会红 |
| `::test_bash_cancelled_when_parent_already_halted/mid_run`（`:546,555`） | halt→`bash_cancelled` | 改取消语义会红 |
| `test_bash_process_tree.py`（`:91,109,133,149,179,325,554`） | JobObject/taskkill 树杀、grant 超时覆盖、孤儿计数 | 改 spawn/树杀会红 |
| `test_w6a_repo_root.py::test_read_uses_current_repo_root`（`:217`） | `read` 走 `CURRENT_REPO_ROOT` | **注意：无任何测试钉 bash cwd** → G1 是测试盲区 |
| `test_search_tools.py`（`:105-371,443`） | grep/glob/list 的 `truncated`/预算/超时无孤儿 | 改搜索预算会红 |
| `test_system_env_hint.py`（`:127` 等） | 系统提示逐字为「本系统属于 windows 系统，是中文系统。」 | **扩充提示会红** → 需同步改测试 |
| `test_prompt_assembly_system_hint.py`（`:85-190`） | 提示作为第 6 段注入 + 缓存失效 | 同上 |

> 结论：bash 的 spawn/超时/树杀/取消被充分钉住；**cwd、编码、shell 方言、输出上限均无测试**。改这几项不会撞既有测试，但需要新增测试。

---

## F. 三个最高杠杆的改动点（只给方向，不写实现）

1. **让 bash 与文件工具同根 + 把方言/编码写进可见契约**：bash spawn 显式 `cwd=_repo_root_path()`（或会话工作目录），并在 tool 描述/结果中回传 `{shell, cwd, encoding}`；系统提示补一句壳方言与路径语义。→ 直接消除 G1/G2，命中率最大单项。
2. **统一编码与解码**：bash 输出改为「按会话工作目录约定编码解码 / 或强制子进程 UTF-8 输出」，`read` 增加与 bash 一致的编码回退；`write` 已是 UTF-8 作为基准。→ 消除 G4 与 F1/F3 的静默错读。
3. **给 bash 结果加边界与失败可见性**：stdout 截断 + `truncated/truncated_bytes`；`exit_code=None` 不再折叠为 0；可选把 `stderr` 分栏。→ 消除 G3 与「假成功」的一半来源（F6/F7 仍需提示词/手册侧规避）。

---

## G. 未解问题（当前不可判定）

1. **bash 实际 cwd 的运行期值**：代码证明「不传 cwd、继承核进程 cwd」，`start_dev.py:2363` 以 `cwd=PROKARYON_DIR` 启动；但若核由其它 launcher/测试直接起，实际值可能不同。→ 取证：核进程 `/healthz` 或一次 `bash pwd`（Windows `cd`）实测。
2. **非中文 Windows 下 `mbcs` 的实际 code page**：推断为系统 ANSI 页（如 cp1252），中文输出会乱码；未在非中文机实测。
3. **POSIX 全链路**：仅代码推断，未在 Linux/mac 实跑；`_decode_console` 的 `mbcs` LookupError 路径未实测。
4. **F8/F9/F10/F11 本轮未复跑**：沿用 `.eureka/documents/20261207_壳层…手册.md` 的实证；产品侧是否完全一致未独立复核。
5. **`exit_code=None` 的真实触发频率**：`int(proc.returncode or 0)` 把 `None` 折叠为 0；正常 `poll()!=None` 退出后 `returncode` 应非 None，但异常 kill 路径是否可能留 None 未取证。
6. **bash 输出无上限的实际爆量场景**：未量化（如 `dir /s`、`type` 4MB 文件）对上下文 token 的冲击。

---

## 附：复算命令

```powershell
# 复跑产品同构探针（只读、临时目录、带超时）
python "C:\Users\jopsa\AppData\Local\Temp\opencode\probe_shell_product.py"
# 关键源码锚点
# builtin_tools.py: bash spec 131-145 / spawn 1567-1596 / run 1751-1832 / decode 1169-1179
#                   write 权限 725-729,1101-1139 / CURRENT_REPO_ROOT 715-716,1022-1024
# execution.py:     CURRENT_REPO_ROOT set 2482 / result->model 3187-3194
# start_dev.py:     核启动 cwd 2360-2363
```
