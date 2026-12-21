# METHODS_conpty.md — Windows 真实控制台 / ConPTY 驱动手法（叶 C：f42-tui-surface 通道 B）

> 归属：`test_reports/f42/phase1/_LIVE/METHODS_conpty.md`（叶 C 产出，供上层组 lead / 后续 MDLT 增强消费）。
> 被测：`D:\eureka_agent\modules\模块16_TUI终端面\target\release\eureka-tui.exe`（`eureka-tui 0.1.0`，Rust/ratatui/crossterm 0.29）。
> 本文件**不作 FC 闭合声明**；闭合归上层。
> 产出机器可复用驱动器：`test_reports/f42/phase1/_LIVE/tools/conpty_drive.py`。

---

## 0. 结论速览

| 手法 | 可用性 | 一句话 |
|---|---|---|
| **pywinpty 3.1.2（ConPTY 后端）** | ✅ **可用，已作驱动器** | 无窗、可读屏、可注入字符/Enter/Ctrl-C、可拿 exit code。**首选。** |
| Python `ctypes` 手写 `CreatePseudoConsole` | ⏸ **未实现**（pywinpty 装成功，按任务指令走 pywinpty） | 保留为 pywinpty 不可用时的回退配方（见 §3）。 |
| 管道 / 重定向 stdin | ❌ **不是“无 root”的判据**（前提被证伪） | crossterm 直接开 `CONIN$`，不看 std handles。管道照样能进 raw mode。见 §4.1。 |
| **`DETACHED_PROCESS`（无任何控制台）** | ✅ 正确的“无 root”负向对照 | `enable_raw_mode: 句柄无效 (os error 6)`，rc=1。见 §4.2。 |
| `CREATE_NO_WINDOW`（继承父控制台） | ⚠ **只读、不可驱动** | 能跑、能读初始屏（重定向 stdout），但无法注入按键、无法干净退出，必须按 PID 杀。见 §4.3。 |
| `Start-Process -NoNewWindow` + 重定向 | ⚠ **只读、不可驱动** | 同 4.3：能读初始屏，不能注入、必须杀。见 §4.4。 |
| `wt.exe`（Windows Terminal） | ❌ **未执行（会弹窗）** | 设计上为 GUI 终端宿主，无 headless / 屏文本流 API；执行必开窗，违反无窗约束。见 §4.5。 |

---

## 1. 自检阶梯结果（a / b / c / d 全绿）

| 阶梯 | 断言 | 结果 | 证据 |
|---|---|---|---|
| **a** ConPTY 自身 | `cmd.exe /c echo HELLO_CONPTY` 捕获含 `HELLO_CONPTY` | **PASS**（exit 0, pid, bytes=47） | `evidence/a_cmd_echo.{json,txt,txt.raw}` |
| **b** 被测二进制在 ConPTY 可跑 | `eureka-tui.exe --version` 捕获含 `eureka-tui 0.1.0` | **PASS**（exit 0, bytes=41） | `evidence/b_version.{json,txt,txt.raw}` |
| **c** root 模式 + 交互 + 退出 | 初始屏含 `eureka-tui`/`FOLLOW`/`cluster:`；`/help`+Enter 后含 `/quit`/`/mode`/`命令:`/`档位:`；Ctrl-C 后退出 | **PASS**（exit 0, bytes=2230, ctrl_c_sent=true, exited=true） | `evidence/c_root_help.{json,txt,txt.raw}` |
| **d1** 负向对照（无控制台） | `DETACHED_PROCESS` 下 `enable_raw_mode` 失败 + rc=1 | **PASS** | `evidence/d1_negctl_detached.{json,txt}` |
| **d2** 对照（继承控制台） | `CREATE_NO_WINDOW` 下 raw mode **不**失败、进程存活、TUI 已渲染 | **PASS** | `evidence/d2_negctl_inherit_console.{json,txt,txt.raw}` |
| 附加 Start-Process | `-NoNewWindow` + 重定向可读初始屏、无需 raw 报错、必须杀 | 记录（只读，不可驱动） | `evidence/x_startprocess_{out,err}.txt` |

`c` 的关键捕获内容（去 ANSI 后，已确认 `FFFD=0`、CJK 正确）：
`…├ eureka-tui | 档位:root（可裁决）| 权限:无需审批 | FOLLOW off=0 lines=0 cluster:0 | Ctrl-C quit … /help 命令: /help /quit /clear /mode<root|spawned> /retarget<bridge_url>`。

---

## 2. 精确复算命令（可直接粘贴）

```powershell
$T="D:\eureka_agent\test_reports\f42\phase1\_LIVE\tools\conpty_drive.py"
$E="D:\eureka_agent\test_reports\f42\phase1\_LIVE\evidence"
$EXE="D:\eureka_agent\modules\模块16_TUI终端面\target\release\eureka-tui.exe"

# a：ConPTY 自身可用
python $T --exe "C:\Windows\System32\cmd.exe" --args "/c echo HELLO_CONPTY" `
  --rows 30 --cols 100 --wait-ms 1200 --startup-ms 800 `
  --capture "$E\a_cmd_echo.txt" --json "$E\a_cmd_echo.json" --assert-contains HELLO_CONPTY

# b：被测二进制在 ConPTY 可跑（注意：值以 -- 开头时必须用 --args=... 形式）
python $T --exe "$EXE" "--args=--version" `
  --rows 30 --cols 100 --wait-ms 1200 --startup-ms 900 `
  --capture "$E\b_version.txt" --json "$E\b_version.json" --assert-contains "eureka-tui 0.1.0"

# c：root 模式（故意不可达桥）→ 读屏 → /help+Enter → Ctrl-C → 退出码
python $T --exe "$EXE" "--args=--bridge http://127.0.0.1:1" `
  --rows 30 --cols 100 --send "/help" --enter --ctrl-c --wait-ms 1500 --startup-ms 1200 `
  --capture "$E\c_root_help.txt" --json "$E\c_root_help.json" `
  --assert-contains eureka-tui --assert-contains FOLLOW --assert-contains "cluster:" `
  --assert-contains /quit --assert-contains /mode

# d1：负向对照（无控制台 → enable_raw_mode 失败）
python $T --negctl-detached --exe "$EXE" "--args=--bridge http://127.0.0.1:1" `
  --wait-ms 1500 --capture "$E\d1_negctl_detached.txt" --json "$E\d1_negctl_detached.json"

# d2：对照（继承控制台 → raw mode 不失败，TUI 已渲染，按 PID 杀）
python $T --negctl-inherit-console --exe "$EXE" "--args=--bridge http://127.0.0.1:1" `
  --wait-ms 2000 --capture "$E\d2_negctl_inherit_console.txt" --json "$E\d2_negctl_inherit_console.json"
```

> 前置：`python -m pip install pywinpty`（本次实测 3.1.2 安装成功；Python 3.13.5 / Anaconda）。
> `--args` 的值若以 `--` 开头（如 `--version`、`--bridge …`），**必须**写成 `--args=--version`，否则 argparse 报 `expected one argument`。

---

## 3. 可用手法（推荐）

### M1 — pywinpty 3.1.2 的 ConPTY 后端（✅ 驱动器采用）

- **为什么可行**：ConPTY 给子进程一个**真实的、无窗的**控制台；`CONIN$`/`CONOUT$` 都存在，`enable_raw_mode()` 成功。
- **API 用法（实测）**：
  ```python
  import winpty
  p = winpty.PTY(cols=100, rows=30, backend=winpty.Backend.ConPTY)  # 位置参数/关键字均可；backend 0=ConPTY,1=WinPTY
  p.spawn(exe_path, "--bridge http://127.0.0.1:1")                   # appname, cmdline(其余参数串)
  pid = p.pid
  chunk = p.read(blocking=False)   # 返回 str（不是 bytes）
  p.write("/help")                 # 写输入；"\x03" = Ctrl-C
  p.isalive(); p.get_exitstatus()  # 后者在进程未结束前返回 None
  ```
- **能观测**：完整 VT 输出流（含 alternate screen / 光标定位 / SGR）、初始屏、状态栏、模态、字符回显；PID；exit code（进程结束后）。
- **不能观测**：真正的单帧“屏幕网格”（见 §5 ANSI 坑）；pywinpty 不暴露底层管道原始字节（只给 str）。
- **无窗**：ConPTY 本身无窗口；实测无桌面干扰。

### M2 — Python ctypes 手写 ConPTY（⏸ 保留配方，未实现）

- 因 pywinpty 安装成功，按任务指令走 M1，**本叶未实现、未实测** ctypes 路径（诚实边界）。
- 保留配方（若 pywinpty 不可用）：`kernel32.CreatePseudoConsole(COORD, hPipePTYIn, hPipePTYOut, 0, &hPC)` + `CreatePipe` 两条 + `InitializeProcThreadAttributeList` / `UpdateProcThreadAttribute(PROC_THREAD_ATTRIBUTE_PSEUDOCONSOLE=0x00020016)` + `CreateProcessW(EXTENDED_STARTUPINFO_PRESENT=0x00080000, bInheritHandles=FALSE)`；建后关 PTY 端手柄，读 `hPipeOut`、写 `hPipeIn`；收尾 `ClosePseudoConsole`（会 flush 并令输出管道 EOF）。注意 `CreateProcessW` 的 `dwCreationFlags` 用 `EXTENDED_STARTUPINFO_PRESENT`，**不要**混 `CREATE_NO_WINDOW`。

---

## 4. 失败 / 受限路径（**价值最高**，后续 MDLT 增强靠这些）

### 4.1 误区：“管道/重定向 stdin → enable_raw_mode 失败” —— **前提被证伪**

- **事实**：crossterm 0.29 在 Windows **按名字直开控制台设备**，不用 std handles：
  - `crossterm_winapi-0.9.1/src/handle.rs:143` `current_in_handle()` → `CreateFileW("CONIN$", …)`；
  - 同文件 `:116` `current_out_handle()` → `CreateFileW("CONOUT$", …)`；
  - `crossterm-0.29.0/src/terminal/sys/windows.rs:32` `enable_raw_mode()` → `Handle::current_in_handle()`。
- **推论**：只要进程**挂着某个控制台**，stdin/stdout 是否被重定向都无所谓——raw mode 照样成功。
- **实证**：`CREATE_NO_WINDOW`（继承父控制台）即便 `stdout`/`stderr` 重定向到管道、`stdin=DEVNULL`，进程仍存活 3s、stderr 无 raw 报错、stdout 已被写入整屏 VT（`ESC[?1049h … ┌eureka-tui──`）。见 `d2` 与附加 Start-Process。
- **含义**：`cmd /c type nul | eureka-tui.exe` **不会**触发 raw 失败，而会**挂住**（去读父控制台 CONIN$，无输入 → event::poll 阻塞）。**不要**把它当负向对照。

### 4.2 ✅ 正确负向对照：`DETACHED_PROCESS`（无任何控制台）

- 进程**不挂任何控制台** → `CreateFileW("CONIN$")` 失败 → `enable_raw_mode` 报错。
- 实测：`rc=1`，stderr = `eureka-tui error: enable_raw_mode: 句柄无效 (os error 6)`。见 `d1`。
- 这才是“没有真实控制台就没有 root”的可复算证据。

### 4.3 ⚠ `CREATE_NO_WINDOW`（继承父控制台）= 只读、不可驱动

- 能跑（raw mode OK），TUI 把整屏 VT 写到**被重定向的 stdout**（可读初始屏）。
- **不能**：注入按键（你在读父控制台的 CONIN$，无法定向写入）；**不能**干净 Ctrl-C 退出；必须 `Stop-Process -Id`/`TerminateProcess` 按 PID 杀。
- **副作用风险**：它把**父控制台**切进 raw mode（用父的 CONIN$），若杀进程时未 teardown，可能残留 raw 状态。故不适合做驱动器。

### 4.4 ⚠ `Start-Process -NoNewWindow -RedirectStandardOutput` = 只读、不可驱动

- 实测：存活（raw mode 未失败）、`out` 文件含 `ESC[?1049h`/`ESC[1;1H`/`┌eureka-tui──…`（初始屏可读），`err` 为空；按精确 PID 41208 杀掉。
- 同 4.3：无输入注入路径、须强杀；`-NoNewWindow` 仍借用父控制台。
- 若用 `Start-Process` 默认（新控制台）会**弹窗**，违反无窗约束，不采用。

### 4.5 ❌ `wt.exe`（Windows Terminal）= 设计上不适合（本叶**未执行**）

- `wt.exe` 是 GUI 终端宿主；**无** headless 模式、**无**可程序化读取的屏文本流/管道接口；执行即开窗。
- 为遵守“无窗 / 不干扰桌面”，**未执行**（executing 必弹窗）。结论：不适用于本任务的无窗屏读+按键注入。
- 文档性依据：`wt.exe` 参数（`-w <name>`、`--pos`、`--size` 等）均为窗口/布局控制，非屏捕获接口。

---

## 5. 坑（Pitfalls）——实现层面必须知道

1. **exit code 取得需要“泵读”**：pywinpty `isalive()`/`get_exitstatus()` 只在 `read()` 推动 IO 后才刷新；直接 `get_exitstatus()` 可能是 `None`（陈旧）。**正确姿势**：在等待循环里持续 `read(blocking=False)` 再查 `isalive()`（本驱动器 `pump_until_dead`）。实测：不泵读时 Ctrl-C 后误判“仍存活”；泵读后 0.3–1.4s 内正确识别死亡。
2. **EOF 误判**：ConPTY 输出管道**不会**因进程退出就立刻 EOF（伪终端端仍持有写端）；`iseof` 在进程存活/刚退出时不可靠。**不要**把“这次 read 没数据”当成“进程已退出”。判死用 `isalive()`+`get_exitstatus()`，不是“无数据”。
3. **ANSI 处理（关键）**：ConPTY 对**宽字符（CJK）逐字用光标定位**输出——`命 ESC[..H 令 ESC[..H :`。因此：
   - **原始流里搜连续中文串会失败**（`命令:`/`档位` 在 raw 中不相邻）；
   - **ASCII 连续串可靠**（`eureka-tui`/`FOLLOW`/`cluster:`/`/quit`/`/mode` 是连续 run）；
   - **去掉 CSI/OSC/ESC 序列后**，宽字符重新相邻，`命令:`/`档位` 才能命中。本驱动器用正则 `_RE_OSC/_RE_CSI/_RE_ESC2` 剥离后再断言。
   - **注意**：剥离光标定位会把整屏“拍平”（本 `c` 证据即一行），**不是**屏幕网格重建；要精确还原布局需 VT 屏幕模拟器（本叶未做，诚实边界）。
4. **Ctrl-C 在 raw mode 下**：ConPTY 不会把 `0x03` 翻成 SIGINT；它就是**一个按键事件**。eureka-tui 在 `handle_key` 里优先处理 `CONTROL+c` → `quit()`，故发 `0x03` 能正常退出（exit 0）。**若某 TUI 不处理 Ctrl-C，发 0x03 不会杀进程**——必须按 PID `TerminateProcess` 兜底。
5. **进程收尸只能按精确 PID**：用 `PTY.pid`（pywinpty）或 `Start-Process -PassThru` 的 `.Id`；**禁止**按进程名/端口/树杀。
6. **孙进程持有管道 → `communicate()` 假死**：`cmd /c type nul | eureka-tui.exe` 会派生子进程；只杀 `cmd` 后孙进程仍持有管道，父进程 `communicate()` 永不返回（本叶首轮批量探针即因此 60s 假死、且无输出）。**避免**用 `cmd |` 做自动化对照；如必须，先按父→子关系取得孙 PID 再精确收尸。
7. **读屏要“静默窗 + 总窗口”**：`read(blocking=False)` 是非阻塞；单次“读一下”极易漏帧（本叶早期 `/help` 捕获偶发失败）。正确姿势：`drain_until_quiet(total=wait_ms, quiet=quiet_ms)`——读到连续 `quiet` 无新数据或到 `total` 为止。默认 `wait=1500ms / quiet=300ms` 实测稳。
8. **逐字写入更稳**：整串 `write("/help")` 偶发不稳；逐字符写（每字 ~8ms）实测 3/3 稳。驱动器默认逐字（`--char-delay-ms` 可调）。
9. **`--args` 以 `--` 开头要 `=` 形式**：argparse 把 `--version` 当选项。用 `--args=--version`。
10. **pywinpty 返回 `str` 不是 `bytes`**：其内部已按 UTF-8 解码（本环境 CJK 正确，`FFFD=0`）。驱动器落盘的 `.raw` = 该 str 的 UTF-8 重编码，**非**底层管道字面字节（诚实边界）。**无需** `chcp 65001`：早期看到的“乱码”是 PowerShell 传中文实参被自身编码破坏，不是 ConPTY 问题。
11. **无窗纪律**：ConPTY 本身无窗；任何辅助进程用 `subprocess` `creationflags=CREATE_NO_WINDOW(0x08000000)` 或 `DETACHED_PROCESS(0x8)`；**避免** `Start-Process` 默认新控制台 / `wt.exe`（会弹窗）。

---

## 6. 诚实边界（未做 / 未验证 / 猜测）

- **ctypes ConPTY 路径未实现**：pywinpty 安装成功，按任务指令用 pywinpty；§3 M2 仅为配方，**未实测**。
- **`wt.exe` 未执行**：为守住无窗约束，基于其 GUI 性质判定不可用，**未做实际启动验证**。
- **未做屏幕网格重建**：只用“去 ANSI 后的拍平文本”做子串断言；光标定位导致布局信息丢失，精确 per-cell 快照需 VT 模拟器（未做）。
- **capture 是整场会话的累积拼接**（初始屏+各 send 增量+Ctrl-C 尾），**不是**单帧快照。
- **raw 字节非字面管道字节**（见 §5-10）。
- **按键覆盖有限**：只验证了 ASCII 字符、Enter(CR)、Ctrl-C(0x03)；**未验证**方向键/PageUp/PageDown/Tab/Esc/功能键/鼠标/IME。
- **未测 resize**：pywinpty `set_size` 存在但本叶未用；`ResizePseudoConsole` 未验证。
- **单一环境**：Win + Anaconda Python 3.13.5 + pywinpty 3.1.2 + crossterm 0.29；换环境需复验。
- **未作 FC 闭合声明**：本叶只交驱动器 + 证据 + 手法；闭合判据归上层。
