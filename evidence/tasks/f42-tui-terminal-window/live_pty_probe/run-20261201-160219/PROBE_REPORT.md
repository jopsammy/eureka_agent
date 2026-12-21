# f42 TUI PTY 机制独立取证报告

- 取证者：独立验证叶（≠ 实现者），已召回 `G0-zero-mask-meta-discipline-ritual`
- 日期：2026-12-01
- run 目录：`test_reports/f42-tui-terminal-window/live_pty_probe/run-20261201-160219/`（run-scoped）
- 目标：机械验证「eureka-tui 在 node-pty(ConPTY) 下能进入 raw-mode 并真实渲染 ANSI；无真实控制台的纯管道下会失败」

## 1. 判定

**PASS（核心机制成立）** —— 一句话依据：无控制台管道复现了历史失败 `enable_raw_mode: 句柄无效 (os error 6)`（exit 1 / 29ms / 无 ANSI），而 node-pty(ConPTY) 下 raw-mode 成功且捕获到真实 ANSI 渲染（备用屏 `\x1b[?1049h` + CSI + truecolor SGR + 边框 + 标题），无 raw-mode 错误，存活至 3s 时限被杀。

> ⚠️ 重要环境前提（见 §5）：**本机 `cherry-studio-v1.9/node_modules` 内的 node-pty 缺 win32 原生件**（npm 包只随附 linux prebuild；安装期 `prebuild-install` 离线未跑）。as-installed 直接加载会 BLOCKED。为验证机制，我从官方 release 取同版本 `0.14.1` 的 **win32-x64 / node ABI137** prebuild 解压到**临时副本**（cherry 本体未改）后跑 GREEN。真实 Electron 运行时需其安装步骤拉取 electron-ABI 的 win32 prebuild——这是**部署缺口，不是机制缺陷**。

## 2. 证据表（四值，不压扁）

| 跑次 | 器械 | 结果 | 关键数据 | 判定 |
|---|---|---|---|---|
| **RED-faithful**（无控制台管道） | `python Popen(eureka-tui, stdio=PIPE, creationflags=DETACHED_PROCESS)`（等价 Electron GUI 父进程无控制台） | 复现历史失败 | exitCode=1，alive=29ms，stderr=`eureka-tui error: enable_raw_mode: 句柄无效。 (os error 6)`，无 ANSI | ✅ 复现失败 |
| RED-node-pipe（隐藏控制台） | `node child_process.spawn(stdio:'pipe', windowsHide:true)` | 未失败 | alive=2037ms(SIGKILL)，stdout 11761B 含 ANSI，rawModeError=false | 注：windowsHide→CREATE_NO_WINDOW 给隐藏控制台，raw-mode 仍成功（失败是「无控制台」而非「管道本身」） |
| **GREEN-cherry**（as-installed） | `require('@homebridge/node-pty-prebuilt-multiarch')`（cherry node_modules） | **BLOCKED** | loaded=true, spawned=false, `Cannot find module '../build/Release/conpty.node'`（win32 原生缺失） | BLOCKED（as-installed） |
| **GREEN-temp**（官方 win32 prebuild） | 同版本 `0.14.1` 官方 win32-x64/node-ABI137 prebuild → 临时副本 → node-pty ConPTY | **成功** | firstData=102ms，alive=3186ms（时限 kill），7328B，hasESC/AltScreen/CSI/BracketPaste=true，rawModeError=false，exitCode=0xC000013A（我们 kill 的 Ctrl-C 退出） | ✅ PASS（机制） |

## 3. GREEN ANSI 样例（前段可见化）

```
\x1b[?9001h\x1b[?1004h\x1b[?25l\x1b[2J\x1b[m\x1b[H
\x1b]0;D:\...\eureka-tui.exe\x07            ← OSC 窗口标题
\x1b[?1049h                                 ← 进入备用屏（ratatui/crossterm）
...
\x1b[38;2;88;110;117m\x1b[48;2;253;246;227m\xe2\x94\x8c eureka-tui \xe2\x94\x80...  ← truecolor + 边框 + 标题
```

- 含 `eureka-tui` 标题、边框（`┌─`）、truecolor SGR（`38;2;…`）、中文「会话」⇒ 真实 TUI 渲染，非乱码/空输出。
- 非致命噪声：`conpty_console_list_agent.js: AttachConsole failed`（node-pty 后台辅助进程；TUI 正常渲染，不影响判定）。

## 4. 环境 / 资源

- 二进制：`modules/模块16_TUI终端面/target/release/eureka-tui.exe`（2,638,336B，2026-12-01 12:30:54）
- 桥：`http://127.0.0.1:8770/healthz` → 200，`kernelChannel=up`（活桥，非 dummy）
- node：v24.18.0（ABI137）；node-gyp 11.5.0 + VS2022 BuildTools + node 头缓存可用
- 资源门：avail before=8598MB / after=9008MB（≥6144 通过）；单跑 ≤3s + 脚本内 deadline + 超时 kill；全部子进程 `windowsHide`/`DETACHED`（无可见窗、未起 Electron）；只按自身 PID 清理（无残留 eureka-tui/winpty-agent；列表中的 `OpenConsole.exe` 属 Windows Terminal 本体，未触碰）
- 本进程 RSS：未单独计量（单条短命 node 进程，avail 全程远高于 6144MB）

## 5. 诚实边界

1. **as-installed 缺 win32 原生**：cherry `node_modules` 只随附 linux prebuild（npm tarball `files` 仅 linux-*）；安装期 `prebuild-install` 离线未跑。as-installed 加载即 BLOCKED（GREEN-cherry 已记录该错误）。真实 Electron app 需其安装步骤补齐 win32（electron-ABI）prebuild。
2. **GREEN 用临时副本**：官方 `0.14.1` win32-x64/node-ABI137 prebuild 解压到 `C:\Users\jopsa\AppData\Local\Temp\opencode\npty-build\pkg`，cherry 本体未改。ABI 为 **node ABI137**，非 Electron ABI（真机 Electron 运行时同机制、ABI 不同；未单独取 electron prebuild 验证）。
3. **源码自编译不可行**：npm 包不含 C++ `src/`（仅 binding.gyp + lib + linux prebuild + third_party conpty DLL）；`node-gyp rebuild` 因缺 `node-addon-api` 与缺源码失败。故只能走官方 prebuild。
4. **RED 的条件性**：`windowsHide:true`（CREATE_NO_WINDOW → 隐藏控制台）下纯管道**不失败**（raw-mode 成功、正常渲染）；失败只在**真正无控制台**（DETACHED，等价 Electron GUI 父进程）时出现。故「纯管道失败」的准确含义是「无控制台失败」。
5. **直跑探针，非适配器证据**：因 as-installed node-pty 不可加载，未走 `test_reports/_harness/test_entry_adapter.py`；本报告为直跑探针证据。
6. GitHub 裸站 HEAD 超时，但 release 资产直链可用（200），故官方 prebuild 可获取。

## 6. 证据文件清单（run 目录内）

- `verdict_final.json` —— 综合判定（本报告机器版）
- `verdict.json` / `runner.log` —— run_probe 原始（RED-node-pipe + GREEN-cherry）
- `red_noconsole.py` / `red_noconsole_summary.json` / `red_noconsole_stderr.bin` / `red_noconsole_stdout.bin` —— **RED-faithful 原始证据**
- `red_pipe.js` / `red_summary.json` / `red_stdout.bin` / `red_stderr.bin` / `red_node_stdout.txt` —— RED-node-pipe
- `green_pty.js` / `green_summary.json` / `green_node_stdout.txt` —— GREEN-cherry（as-installed BLOCKED）
- `green_temp/` —— **GREEN-temp 原始证据**：`green_summary.json` / `green_raw.bin` / `green_visible.txt` / `green_node_stdout.txt` / `green_node_stderr.txt`
- `build_npty.py` / `build_npty.log` —— 源码构建尝试（失败，证 src 缺失）
- 临时副本（非仓内）：`C:\Users\jopsa\AppData\Local\Temp\opencode\npty-build\pkg`、prebuild tarball `npty-prebuild-node-v137.tar.gz`

## 7. 复现命令

```powershell
# RED-faithful（无控制台管道 → os error 6）
python "D:\eureka_agent\test_reports\f42-tui-terminal-window\live_pty_probe\run-20261201-160219\red_noconsole.py"

# GREEN-temp（官方 win32 prebuild 已解压到临时副本）
python "D:\eureka_agent\test_reports\f42-tui-terminal-window\live_pty_probe\run-20261201-160219\run_green_temp.py"

# as-installed GREEN（预期 BLOCKED：win32 原生缺失）
python "D:\eureka_agent\test_reports\f42-tui-terminal-window\live_pty_probe\run-20261201-160219\run_probe.py"
```
