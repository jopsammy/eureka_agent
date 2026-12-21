# 跨平台 shell 同构：事实基座与先例（WP2）

> 日期：2026-12-07 ｜ 角色：叶（只读研究 + 本地只读核对）｜ 范围：Windows / macOS / Linux
> 标注：✅ 已证实（本地实测或官方原文）｜◐ 推断（有依据但未直接验证）｜? 不可判定/未核验
> 本地实测机：Windows 10.0.26200，Windows PowerShell 5.1.26100，控制台代码页 936，无 WSL 发行版。

## 一页结论

**推荐路线 = A + C 为主，B 仅作显式可选档。** 即：原生 shell + 平台自适应契约（A），文件操作一律走结构化工具/argv 直执行（C），shell 只承担管道、重定向、构建与任意 CLI；不让模型学“一套三平台通用的 shell 命令”，而是让模型学“一套通道选择规则 + 一套稳定的工具契约”。

理由：先例中没有任何产品做到“同一 shell 字符串三平台通吃”——Claude Code、opencode、Codex、Gemini CLI、Cursor 全部在 Windows 上特殊分支（Git Bash 或 PowerShell），并把读/写/搜/改推给专用工具（证据见 §4）。Windows 默认没有可用 POSIX shell（本机 `bash.exe` 是 WSL 桩，`sh` 不存在，✅实测），所以 B 若作为默认路径必然引入打包与路径映射债务。

**最小差异集（3–5 条，必须吸收）**

1. **文件面不走 shell**：read/write/edit/glob/grep/list/delete/copy/move 由结构化工具承担；shell 内禁止 `cat/type/echo>/sed/rm/cp/mv/dir/findstr` 作为主路径（先例一致：Claude Code / opencode / Gemini / Cursor）。
2. **统一 shell 工具契约**：`command: string`、`workdir`、`timeout_ms`、`run_in_background`；**无持久 shell 状态**（不靠 `cd`、不靠 `export` 跨调用），路径一律绝对路径 + 双引号。
3. **每轮注入平台与 shell 身份**（`OS`、`shell`、路径分隔符、编码），并附极短 per-shell 备忘：cmd `%VAR%`/无 `;`/`&&`；PS 5.1 无 `&&`/`$env:`/反引号；sh `$VAR`/单引号/`&&`/`--`。opencode 已在描述中注入 `OS: ${os}, Shell: ${shell}`（✅ `shell/shell.txt:3`）。
4. **UTF-8 管道由 runner 强制**：子进程环境注入 `PYTHONUTF8=1`、`PYTHONIOENCODING=utf-8`，POSIX 侧 `LANG/LC_ALL=C.UTF-8` 兜底；对子进程字节一律按 UTF-8 解码；`chcp 65001` 只用于交互 TTY，不作为管道修复手段。
5. **可移植命令白名单 + argv 直执行**：`git/node/npm/pnpm/python/pip/uv/curl/gh/docker` 等已知 CLI 走 argv（不经 shell 解析）；只有管道/重定向/环境组合才进 shell；失败返回 `exit + stderr + 平台 + shell + 可行动提示`。

### 关键风险（结论先行）

- **不要用 `chcp` 修管道**：本机实测 `chcp 65001` 后 Python 默认管道仍写 cp936 字节并 mojibake；必须设 `PYTHONUTF8/PYTHONIOENCODING`（✅ §3 实测）。
- **PowerShell 5.1 是主要事故源**：`&&` 直接语法错误、`$OutputEncoding=us-ascii` 把非 ASCII 变 `?`、原生 stderr 触发 `NativeCommandError` 噪声（✅ §2/§3 实测）。
- **cmd 的 8191 字符墙**与 `%VAR%` 行内展开陷阱（✅ 官方文档 + 实测）。
- **捆绑 POSIX shell 的许可证/体积/路径映射**：busybox-w32 为 GPLv2，Git for Windows 为 GPLv2 + 多组件许可（✅ [S9][S10]）；B 方案须过许可证审查与资产边界评审。

---

## 2. 三大平台默认 shell 语义差异矩阵

> 依据：本地实测（§7）+ 官方文档（cmd [S1]、PowerShell [S4][S5]、POSIX/dash [S7][S8]）。“sh”列以 POSIX/dash 为基线，bash/zsh 扩展另注。

| 意图 | cmd.exe | Windows PowerShell 5.1 | POSIX sh（dash/busybox） | 主要陷阱 |
|---|---|---|---|---|
| 列目录 | `dir` | `Get-ChildItem`（`ls`/`dir` 是别名） | `ls` | 别名与真实 cmdlet 行为不同；`dir /s /b` 不能移植 |
| 读文件 | `type f` | `Get-Content f`（`cat` 别名） | `cat f` | cmd `type` 不支持多文件通配；PS 输出是对象流 |
| 写文件 | `echo x>f`（ANSI/OEM） | `Set-Content`；`>` 在 5.1 默认 **UTF-16LE BOM** | `printf '%s\n' x > f`（字节） | 编码默认值三平台不同（§3） |
| 删除 | `del f` / `rd /s /q d` | `Remove-Item -Recurse -Force` | `rm -rf` | cmd 无 `-rf`；PS 的 `rm` 需 `-Recurse` |
| 复制 | `copy a b` / `xcopy` | `Copy-Item` | `cp -r` | cmd 不展开通配；sh 由 shell 展开 |
| 移动 | `move a b` | `Move-Item` | `mv` | 跨盘/覆盖语义不同 |
| 查找内容 | `findstr /s /n pat *` | `Select-String` | `grep -rn pat .` | 正则方言/编码/退出码不同（1=无匹配） |
| 查找文件 | `dir /s /b name` | `Get-ChildItem -Recurse -Filter` | `find . -name` | Windows 通配由程序处理，sh 由 shell 处理 |
| 环境变量 | `%VAR%`，`set X=1` | `$env:VAR`，`$env:X='1'` | `$VAR`，`X=1` | `set X=1 & echo %X%` 实测输出 `[%X%]`（整行先展开）✅ |
| 串联 | `&`；`&&` 可用 | 5.1 **无 `&&`**（语法错误）；用 `; if ($?) {}` | `;`、`&&`、`||` | PS 5.1 实测 `echo a && echo b` → ParserError ✅ |
| 条件 | `if exist f (...)` / `if errorlevel` | `if ($?) {}` / `if (Test-Path)` | `[ -f f ] && ...` | `[` 在 cmd 不存在；PS `if` 是语言关键字 |
| 后台 | `start /b cmd` | `Start-Process` / `Start-Job` | `cmd &` | agent 侧应统一用 `run_in_background`，不要自拼 `&`（先例一致） |
| 超时 | `timeout /t 5`（等待/睡眠） | `Start-Sleep -Seconds 5` | `sleep 5`；`timeout 5 cmd` 是 coreutils | 名称同义不同：cmd `timeout` ≠ coreutils `timeout`；命令超时只能由工具层墙实现 |
| 退出码 | `%errorlevel%` | `$LASTEXITCODE`（原生）/ `$?`（cmdlet） | `$?` | PS 原生 stderr 会包成 `NativeCommandError`（实测噪声）✅ |
| 引号/转义 | 双引号包空格；`^` 转义；`&` 在引号内安全 | 双引号可插值，单引号 verbatim；反引号转义 | 单引号 verbatim，双引号插值；`\` 转义 | 从 PowerShell 调 cmd 时 `&` 会先被 PS 解析（实测 ParserError）✅ |
| 命令长度墙 | **8191** 字符（cmd 自身） | CreateProcess **32767** | POSIX `ARG_MAX`（Linux 约 2MB，macOS 约 1MB，? 未核验） | 长参数/长 diff 必须走文件或 stdin |
| 编码 | OEM 代码页（本机 936） | 5.1 管道/重定向默认不统一（见 §3） | locale（通常 UTF-8） | 三平台无共同默认编码 |

**结论**：同一意图在 cmd / PowerShell / sh 下的“写法 + 默认编码 + 退出码语义 + 通配展开方”四项都不同。任何“只学一套字符串”的方案都必须先消掉这四项，而先例选择的是“注入平台信息 + 推给专用工具”，不是抹平 shell。

---

## 3. 编码事实、强制 UTF-8 配方与副作用

### 3.1 事实

- **Windows 控制台有两个代码页**（输入/输出），`chcp` 改的是**控制台窗口**的代码页，不是进程私有；改后启动的程序用新页，已启动的（除 cmd 自身）继续用旧页；`chcp` **不改 ANSI 代码页**，所以 argv/`fopen`/ANSI API 仍按 ANSI 页（✅ 微软 [S1][S2]；本机实测子进程 `cmd /c chcp 65001` 后父控制台 `chcp` 变 65001，且 `[Console]::OutputEncoding` 在已缓存进程里仍显示旧值）。
- **PowerShell**：`[Console]::OutputEncoding` 决定“读外部程序输出”的解码；`$OutputEncoding` 决定“把管道数据送给外部程序”的编码；5.1 的 `$OutputEncoding` 默认 **us-ascii**，非 ASCII 会变 `?`（✅ 本机 `$OutputEncoding.WebName=us-ascii`；实测 `'中文' | python -c "...read()"` → `b'??\r\n'`）。PS 7 默认 UTF-8；PS 5.1 的 `>`/`>>` 走 `Out-File`，默认 UTF-16LE BOM（✅ [S4]）。
- **Python**：Windows 控制台用 `WriteConsoleW`（UTF-8 语义，✅ PEP 528 [S6]）；**管道/文件**默认用系统 ANSI 代码页（本机实测 `sys.stdout.encoding=gbk`、`locale=cp936`）；`PYTHONUTF8=1` 或 `-X utf8` 强制 UTF-8；`PYTHONIOENCODING=utf-8` 只覆盖 stdio（✅ 本机三组实测）。`open()` 默认同样跟 locale：本机默认写中文文件字节 `214,208,206,196`（GBK），`PYTHONUTF8=1` 后 `228,184,173,230,150,135`（UTF-8）✅。
- **Node**：字符串按 UTF-8 输出；TTY 下 libuv 解 UTF-8 再 `WriteConsoleW`（代码页无关），管道下就是原始 UTF-8 字节（✅ [S11]）。因此 Node 生产者本身是 UTF-8，读取方必须按 UTF-8 解码。
- **macOS/Linux**：编码由 locale 决定；现代发行版通常 `LANG=*.UTF-8`；`LC_ALL=C`/POSIX locale 是 ASCII 语义，Python 3.7+ 在 POSIX locale 下自动进 UTF-8 Mode（✅ PEP 540 [S6]）。`/bin/sh` 在 Debian/Ubuntu 是 dash、Alpine 是 busybox ash、macOS 默认是 bash 3.2 的 sh 模式（✅ [S8]）。

### 3.2 强制 UTF-8 管道配方（runner 侧）

```text
spawn env（全平台）:
  PYTHONUTF8=1
  PYTHONIOENCODING=utf-8:replace
  PYTHONLEGACYWINDOWSSTDIO 不设置
  NO_COLOR=1  TERM=dumb  PAGER=cat  GIT_PAGER=cat
POSIX 兜底:
  LANG=C.UTF-8  LC_ALL=C.UTF-8（若系统无 C.UTF-8 则 LANG=en_US.UTF-8）
读取:
  子进程 stdout/stderr 字节一律 Buffer → UTF-8 解码（替换非法序列）
交互 TTY（仅人类终端）:
  chcp 65001 + PowerShell: [Console]::OutputEncoding=[Text.UTF8Encoding]::new()
  退出前恢复原代码页 / 原编码
```

**副作用（必须写进设计）**

- `PYTHONUTF8=1` 会改 Python 的 `open()`、文件系统编码、argv/env 解码（PEP 540/529），依赖 GBK 文件名的旧脚本可能行为变化（✅ [S6]）。
- `chcp 65001` 作用于整个控制台且**持久**，可能让旧版仅支持 OEM 页的 Windows 程序乱码；它不是进程级设置（✅ [S1][S3]）。
- 强改 PS 5.1 `$OutputEncoding` 会让期望 OEM/ANSI 的原生工具收到错误字节（✅ 实测 ASCII 默认会丢非 ASCII）。
- Windows PowerShell 5.1 的 `>` 产出 UTF-16LE BOM；若下游按 UTF-8 读会带 NUL/BOM 噪声（✅ [S4]）。脚本文件含非 ASCII 时，5.1 需要 UTF-8 BOM 才能正确解析（✅ [S4]）。
- 强制 UTF-8 不能修复“程序本身按 locale 写文件”的行为；文件内容编码仍需显式参数（如 `Set-Content -Encoding utf8`、`open(..., encoding='utf-8')`）。

---

## 4. 先例对照（产品 / 参数 / 平台处理 / 输出上限 / 错误提示）

| 产品 | shell 工具参数 | Windows 处理 | 输出上限/截断 | 错误/反馈 | 来源 |
|---|---|---|---|---|---|
| **Claude Code** | `command`、`description`、`timeout`（默认 120000，最大 600000）、`run_in_background`、`dangerouslyDisableSandbox` | 有 Git Bash 用 Bash 工具；无则自动用 PowerShell 工具；PS 以 `-ExecutionPolicy Bypass`（进程级）；`pwsh` 优先、回落 5.1 | 流式写工作文件，>5GB 杀；内联约 30k 字符，失败约 10k；超出给文件路径 + 2k 预览 | 超时/转后台/退出码有明确文案；`cd` 仅在退出 0 且仍在项目内才保留；明确建议用专用 Read/Edit/Grep | [S12][S13] |
| **opencode（legacy）** | `command`、`timeout`、`workdir`（**无 description/background**） | 默认 shell 顺序：`pwsh` → `powershell` → Git Bash → `%COMSPEC%`/cmd；macOS 回落 `/bin/zsh`，Linux `bash`→`/bin/sh`；PS 用 `-NoProfile -Command`，cmd 用 `/c`，bash/zsh 用 `-lc` | 2000 行 / 50KB；超出写全文文件并给路径；stdout+stderr 合并 | 超时文案、`<shell_metadata>`、退出码；描述里明确“用专用工具，不要用 cat/grep/find/sed” | 本地 ✅ `shell.ts:293-310,347,540-594`；`shell/id.ts`；`shell/prompt.ts:78-118`；`truncate.ts:15-16`；`core/shell.ts:13-23,98-137,166-200` |
| **opencode（V2 core）** | `command`、`workdir`、`timeout`（默认 120s，最大 600s） | Windows 默认 `%COMSPEC%` 或 `cmd.exe`；POSIX `/bin/sh`；注释明确“TODO: 恢复 PowerShell/cmd 特殊处理” | 捕获 1MB；超出标记 truncated；输出按 UTF-8 解码 | `Command exited with code N` / `Command timed out...` / `Unable to execute command` | 本地 ✅ `core/src/tool/bash.ts:19-21,49,109,158-196` |
| **Codex CLI** | `shell`：`command: string[]`、`workdir`、`timeout_ms`、`sandbox_permissions`/`justification`；`shell_command` 变体为 `command: string`；`exec_command`：`cmd`、`workdir`、`tty`、`yield_time_ms`、`max_output_tokens` | Windows 描述直接给 PowerShell 示例（`powershell.exe -Command`、`$env:`、here-string）；POSIX 建议 `["bash","-lc"]`；`exec_command` 默认用户 shell | `max_output_tokens` 默认 10000；PTY 会话返回 session id | sandbox/升级权限显式参数；要求“总是设 workdir，不要 cd” | [S14][S15][S16] |
| **Gemini CLI** | `run_shell_command`：`command`、`description`、`dir_path`、`is_background`、`delay_ms` | Windows 固定 `powershell.exe -NoProfile -Command`；其他平台 `bash -c` | 返回 Stdout/Stderr/Exit Code/Background PIDs；指导 quiet flags、禁用 pager | 明确 stderr/exit code/process error/signal；后台 PID | ✅ [S17][S18] |
| **Cursor** | `run_terminal_cmd`：`command`、`is_background`、`explanation`、`required_permissions`（`git_write/network/all`） | Windows 实际默认走 PowerShell（即使配置 cmd/Git Bash 也常被忽略；已知 bug，论坛 2026-03-16 确认） | 输出写 `<agent_tools>/.txt` 供其他工具读；沙箱默认开 | 用户审批；沙箱失败提示请求权限；要求非交互 flags、禁 pager | ✅ [S19][S20][S21] |
| **Aider** | **无模型 shell 工具**；`/run`、`/test` 是用户命令；模型在回复里给 bash 块，需显式 `y` 批准 | 继承用户环境；`subprocess.Popen(shell=True)` 或 pexpect；无沙箱/无超时 | 输出加入下一轮上下文（用户确认 token 数）；`/test` 非零退出自动加入 | 每条模型建议命令显式确认（`--yes-always` 也不自动批准 shell） | ✅ [S22][S23][S24] |

**共同模式（✅ 已证实）**：六者全部在 Windows 上特殊处理（Git Bash / PowerShell / cmd），没有“同一 shell 字符串三平台直通”；五者（除 Aider 无工具）都有 `workdir/cwd`；五者有超时；五者有输出上限或转文件；四者明确建议文件操作走专用工具。Aider 说明“不做 shell 工具”也是合法设计，但代价是自主性低。

---

## 5. “同构 shell”候选方案对比

| 方案 | 能解决的失败类 | 引入的新失败类 | 跨平台一致性 | 实现/维护成本 | 治理/打包风险 |
|---|---|---|---|---|---|
| **A. 原生 shell + 平台自适应契约** | 语法方言、路径、引号、退出码：由“每平台一份备忘 + 注入 OS/shell”吸收；文件面交给专用工具 | 模型仍需记 3 套方言；PS 5.1/7 差异；Windows 上 pwsh 是否存在不确定 | 中（意图一致，写法不一致） | 低（提示词 + 分支 + 测试） | 低（无新增二进制） |
| **B. 捆绑 POSIX shell**（busybox-w32 / Git Bash / PowerShell Core / Node runner） | 统一 `ls/cat/grep/rm &&` 一套语法；脚本可移植 | 路径映射（`C:\`↔`/c/`、盘符、UNC、空格/中文路径）；子进程仍是 Windows 二进制（git/node/npm 不认 `/c/...`）；CRLF/权限/symlink；启动开销；杀软/企业策略；WSL 无发行版时不可用 | 高（仅 shell 层）/ 低（跨到原生 CLI 仍断） | 高（打包、升级、体积、签名） | **高**：busybox-w32=GPLv2；Git for Windows=GPLv2 + 多组件许可；须过资产边界/许可证审查（✅ [S9][S10]） |
| **C. 不用 shell 做文件操作**（argv 直执行 + read/write/edit/glob/grep） | 引号/转义/编码/通配/长度墙的大部分；文件内容与编码可控；可移植 | 每个意图都要有结构化工具；管道/构建/任意 CLI 仍需 shell；工具覆盖不足会逼模型回退 shell | 高（覆盖范围内） | 中（工具面 + 契约 + 测试） | 低（无新增二进制） |
| **D. 声明式命令 IR / 容器 Linux** | IR：把 argv、管道、重定向、env 变成结构化节点，彻底消歧义；容器：把 shell 固定成 Linux | IR：实现重、无先例、模型学习成本；容器：路径/挂载/工具链/凭据与宿主分裂，桌面产品不可行 | IR 高 / 容器高但环境漂移 | IR 高 / 容器高 | IR 中；容器高（分发、权限、网络） |

**选择建议**：A+C 为默认；B 作为“项目级显式开关”（例如仓库声明 `shellProfile: posix-bundled`），且只在 Windows 上补齐；D 的 IR 只作为长期演进方向，不建议本期落地（◐ 推断：无先例，收益/成本比未验证）。

---

## 6. 可移植命令子集与“按意图选通道”

### 6.1 语义足够一致、可走 argv 的 CLI（✅ 已证实其跨平台发行）

`git`、`node`、`npm`/`pnpm`、`python`/`pip`/`uv`、`curl`、`gh`、`docker`、`cargo`、`go`、`rg`（若随产品分发）、`jq`（若分发）。注意：**一致的是 argv 与退出码，不是输出格式/编码**；仍需 UTF-8 解码与超时。

### 6.2 必须走结构化工具或平台分支的意图

| 意图 | 选通道 | 说明 |
|---|---|---|
| 读文件 / 写文件 / 编辑 | 结构化 `read`/`write`/`edit` | 避免 `cat/type/echo>/sed`；编码由工具固定 UTF-8 |
| 列目录 / 查找文件 | 结构化 `list`/`glob` | 避免 `dir/find/ls` 的通配与排序差异 |
| 搜内容 | 结构化 `grep` | 避免 `findstr/Select-String/grep` 的正则/编码/退出码差异 |
| 删除 / 复制 / 移动 | 结构化 FS API（优先）或 argv | 绝不让模型拼 `rm -rf` / `rd /s /q`；删除需治理审批 |
| git / npm / python / node / curl / gh / docker | argv 直执行（不经 shell） | 参数含空格/中文也安全；避免引号方言 |
| 管道 / 重定向 / 组合命令 | 平台 shell（注入 shell 备忘） | 例：`git log --oneline | head` 在 cmd 无 `head`，应改用工具截断 |
| 条件 / 循环 / 环境组合 | 平台 shell（明确禁止跨平台复制） | 或提供脚本文件 + 明确解释器 |
| 长任务 / dev server / watcher | `run_in_background` 工具参数 | 不要自拼 `&`/`start /b`；先例一致 |
| 交互式 / TUI（vim、top、rebase -i） | PTY 通道（可选） | Gemini `node-pty`；Codex `tty`；不要塞进普通 shell |
| 超时控制 | 工具层时间墙 | cmd `timeout` 是睡眠不是超时；sh `timeout` 不一定存在（macOS 默认无 GNU timeout，? 未核验） |

**一句话**：模型只学“意图 → 通道”，不学“意图 → 三平台命令字符串”；只有落到“任意管道/构建”时才需要 shell 方言，而方言由工具注入的 `OS/shell` 备忘兜底。

---

## 7. 证据来源清单

### 7.1 外部来源（访问日期均为 2026-12-07）

- [S1] Microsoft Learn, `chcp`（代码页、作用域、已启动程序继续用旧页）: https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/chcp
- [S2] Microsoft Learn, Console Code Pages（输入/输出两套代码页；推荐 UTF-8/65001）: https://learn.microsoft.com/en-us/windows/console/console-code-pages
- [S3] Entropymine, “Win32 I/O character encoding part 2: chcp 65001”（chcp 只改 OEM，不改 ANSI/argv）: https://entropymine.wordpress.com/2018/11/28/win32-i-o-character-encoding-part-2-chcp-65001/
- [S4] Microsoft Learn, about_Character_Encoding（PS 5.1 重定向 UTF-16LE；PS7 utf8NoBOM；`$OutputEncoding` 语义）: https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_character_encoding
- [S5] PowerShell Docs PR #10877（`$OutputEncoding` 只影响发给外部程序；读外部输出用 `[Console]::OutputEncoding`）: https://github.com/MicrosoftDocs/PowerShell-Docs/pull/10877
- [S6] Python 文档：`PYTHONUTF8`/`PYTHONIOENCODING`（https://docs.python.org/3/using/cmdline.html）；`sys.stdout` Windows 控制台/管道差异（https://docs.python.org/3/library/sys.html）；PEP 528（https://peps.python.org/pep-0528/）；PEP 540（https://peps.python.org/pep-0540/）
- [S7] Microsoft Learn, “Command prompt line string limitation”（cmd 8191）: https://learn.microsoft.com/en-us/troubleshoot/windows-client/shell-experience/command-line-string-limitation ；CreateProcessW 32767: https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-createprocessw
- [S8] Greg's Wiki, Bashism（dash 不支持 `[[ ]]`/数组/`source`/`$'...'` 等）: https://mywiki.wooledge.org/Bashism ；Ubuntu dash manpage: https://manpages.ubuntu.com/manpages/noble/man1/dash.1.html
- [S9] busybox-w32 LICENSE（GPLv2 only）: https://raw.githubusercontent.com/rmyorston/busybox-w32/master/LICENSE
- [S10] Git for Windows MinGit（BusyBox-w32 单 exe、MinGit 最小分发；GPLv2 + 组件许可）: https://gitforwindows.org/mingit
- [S11] Node.js libuv `tty.c`（TTY 用 WriteConsoleW，UTF-8→UTF-16）: https://github.com/nodejs/node/blob/main/deps/uv/src/win/tty.c ；Node `child_process`（shell 默认 `/bin/sh` / `ComSpec`）: https://nodejs.org/api/child_process.html
- [S12] Claude Code Tools reference（Bash 参数、超时、输出上限、后台、PowerShell 工具）: https://code.claude.com/docs/en/tools-reference
- [S13] Claude Code Advanced setup（Git for Windows 可选；无 Git Bash 用 PowerShell；`CLAUDE_CODE_GIT_BASH_PATH`）: https://code.claude.com/docs/en/setup
- [S14] OpenAI Codex `shell_spec.rs` / `spec.rs`（`shell` argv、`shell_command` string、`exec_command` PTY/max_output_tokens）: https://github.com/openai/codex/blob/main/codex-rs/core/src/tools/handlers/shell_spec.rs
- [S15] Codex PR #6510（`shell_command` 假设：Windows 不再让模型生成 `["pwsh.exe","-Command"]`）: https://github.com/openai/codex/pull/6510
- [S16] Codex `ShellCommandToolCallParams`（command/workdir/timeout_ms/with_escalated_permissions）: https://docs.rs/codex-protocol/latest/codex_protocol/models/struct.ShellCommandToolCallParams.html
- [S17] Gemini CLI Shell tool 文档（Windows `powershell.exe -NoProfile -Command`、其他 `bash -c`、参数与返回）: https://geminicli.com/docs/tools/shell/
- [S18] Gemini CLI `shell.ts` / dynamic declaration（is_background、dir_path、返回字段）: https://github.com/google-gemini/gemini-cli/blob/main/packages/core/src/tools/shell.ts
- [S19] Cursor `run_terminal_cmd` 提示词（command/is_background/explanation/required_permissions）: https://www.promptbrowser.cc/cursor-prompts?file=Agent+Tools+v1.0.json
- [S20] Cursor issue #3711（run_terminal_cmd 忽略 shell 配置、Windows 用 PowerShell）: https://github.com/cursor/cursor/issues/3711
- [S21] Cursor 论坛（2026-03-16）：Windows 上 shell 检测默认 PowerShell 的已知 bug: https://forum.cursor.com/t/agent-model-tries-using-powershell-commands-when-cmd-is-the-default-terminal/154914
- [S22] Aider in-chat commands（`/run`、`/test`）: https://aider.chat/docs/usage/commands.html
- [S23] Aider `commands.py`（`cmd_run`/`cmd_git`，`shell=True`）: https://github.com/Aider-AI/aider/blob/main/aider/commands.py
- [S24] Agent Safehouse Aider 分析（无沙箱/无超时；模型建议命令需确认）: https://agent-safehouse.dev/docs/agent-investigations/aider

### 7.2 本地证据（file:line / 命令输出）

- `opencode/packages/core/src/tool/bash.ts:19-21`：默认 120s、最大 600s、捕获 1MB；`:49` Windows 默认 `COMSPEC`/cmd、POSIX `/bin/sh`；`:109` 描述声明同样的默认 shell；`:158-196` 执行与错误文案。
- `opencode/packages/opencode/src/tool/shell.ts:293-310`：PS 用 `-NoLogo -NoProfile -NonInteractive -Command`，其余 `shell` + `detached`；`:347` 默认 2min；`:540-580` 超时/截断/全量文件；`:597-643` shell 选择与 prompt 渲染。
- `opencode/packages/opencode/src/tool/shell/prompt.ts:7-8,43-76,221-291`：PS/pwsh/cmd/bash 四套 profile；`:78-118` 明确“用专用工具，不要 cat/grep/find/sed”；`:273-291` 注入参数。
- `opencode/packages/opencode/src/tool/shell/shell.txt:3`：`Be aware: OS: ${os}, Shell: ${shell}`。
- `opencode/packages/core/src/shell.ts:13-23`：bash/dash/sh/zsh 标 posix、powershell/pwsh 标 ps；`:98-106` Windows 候选顺序 `pwsh`→`powershell`→gitbash→COMSPEC；`:132-137` macOS 回落 `/bin/zsh`；`:166-200` 每 shell 的启动参数。
- `opencode/packages/opencode/src/tool/truncate.ts:15-16`：2000 行 / 50KB。
- `opencode/packages/opencode/src/util/process.ts:59-69,149-163`：`windowsHide`、Windows 用 `taskkill /T /F` 清树。
- 本机实测（Windows 10.0.26200 / PS 5.1 / CP936）：
  - `chcp` → 936；`[Console]::OutputEncoding=gb2312`；`$OutputEncoding=us-ascii`。
  - `cmd /c chcp 65001` 后父控制台 `chcp` → 65001（**控制台级、持久**）；恢复 936。
  - `cmd /c 'set X=1 & echo [%X%]'` → `[%X%]`（行内展开陷阱）。
  - `powershell -NoProfile -Command "echo a && echo b"` → ParserError（5.1 不支持 `&&`）。
  - `'中文' | python -c "...stdin.buffer.read()"` → `b'??\r\n'`（`$OutputEncoding` ASCII 丢字）。
  - `python -c "print(sys.stdout.encoding, locale.getpreferredencoding(False))"` → `gbk cp936`；`PYTHONUTF8=1` → `utf-8 utf-8`；`PYTHONIOENCODING=utf-8` → `utf-8`。
  - `python -c "open(...,'w').write('中文')"` 默认字节 `214,208,206,196`（GBK），`PYTHONUTF8=1` 后 `228,184,173,230,150,135`（UTF-8）。
  - `chcp 65001` 后 Python 默认（未设 `PYTHONUTF8`）仍输出 `����A`；设 `PYTHONUTF8=1` 后 `中文B` 正常——**chcp 不能替代 Python 编码环境**。
  - `bash -c ...` → WSL 无发行版错误；`sh` 不存在——**Windows 默认无 POSIX shell**。
  - `python -c "subprocess.check_output('echo %OS%', shell=True)"` → `Windows_NT`；`shell=False` 跑 `dir` → `FileNotFoundError`。
  - Node `exec('echo %OS%')` → `Windows_NT`；`node -e "Buffer.from('中文','utf8').length"` → 6。

---

## 8. 未解问题（当前不可判定）

1. **macOS `/bin/sh` 在目标用户机上的实际指向**（默认 bash 3.2，但用户可改；`/etc/shells` 差异）——? 需目标机采样。
2. **macOS 是否自带 GNU `timeout`**（默认无，Homebrew coreutils 才有）——? 未核验，影响“超时命令”白名单。
3. **Windows 上 `pwsh` 的存在率与 5.1 占比**（企业机/无 Store 机）——? 无目标机数据；先例（Claude/openCode）都做了回落，说明不能假设 pwsh。
4. **busybox-w32 的确切体积与命令覆盖缺口**（`sed/awk/grep` 选项子集、中文路径、长路径）——? 需实测；GPLv2 已证实，但分发义务细节需法务确认。
5. **Codex `exec_command` 与 `shell` 的默认启用矩阵**（何时用 PTY、`max_output_tokens` 上限策略）——? 源码可见，但产品默认随版本变化。
6. **Cursor 新版是否已修复“Windows 默认 PowerShell 忽略配置”**——? 论坛 2026-03 仍称已知 bug，后续版本未核验。
7. **“统一 shell 字符串”是否真的能提升模型命中率**（而非只是减少方言错误）——? 需 A/B 度量；本报告只给事实基座，不给效果结论。
8. **长任务后台的统一语义**（进程组/作业对象、Windows Job Object、macOS 进程组）——? 先例各自实现，未形成跨平台契约。
