# f42 Phase1 · 通道 B 手法库与陷阱（_LIVE/METHODS）

> 组级 lead 汇总（含叶 C 的 `METHODS_conpty.md` 与 B1/B2/B3/B5 实操）。
> 定位：**可复算的驱动手法 + 陷阱**，供后续 MDLT（TUI 部分）增强与 recipe 登记消费。**失败路径优先记录**。
> 纪律：无窗、只按精确 PID 收尸、不启停共享核/桥、不打印密钥。

## 0. 结论速览

| 手法 | 可用性 | 用途 |
|---|---|---|
| **pywinpty 3.1.2 ConPTY**（`winpty.PTY(cols,rows,backend=ConPTY)`） | ✅ 首选 | 无窗真实控制台：读屏 + 按键 + exit code |
| 外部 HTTP 驱动真实桥（`POST /api/session`、`/prompt`、`GET /api/event`） | ✅ | 造"真实 provider 回合"，让 TUI 消费全局 SSE |
| `DETACHED_PROCESS` | ✅ | 正确"无控制台"负向（raw mode 失败） |
| `CREATE_NO_WINDOW` 继承父控制台 | ⚠ 只读 | 可读初始屏，不可注入，须按 PID 杀 |
| `Start-Process -NoNewWindow` + 重定向 | ⚠ 只读 | 同上 |
| `wt.exe` / `Start-Process` 默认新窗 | ❌ | 会弹窗且无屏捕获接口 |
| "管道 stdin → raw 失败"作负向 | ❌ **误区** | crossterm 直开 `CONIN$`，管道不影响 raw；会挂住 |

## 1. 可复用驱动器（全在 `_LIVE/tools/`）

| 脚本 | 作用 | 关键参数 / 说明 |
|---|---|---|
| `conpty_drive.py` | 通用 ConPTY 驱动：起 exe、读屏、按步发送、Ctrl-C、exit code | `--exe --args="..." --rows --cols --send ... --enter --ctrl-c --wait-ms --quiet-ms --startup-ms --deadline-s --capture --json --assert-contains`；`--args` 值以 `--` 开头用 `--args=...` |
| `b1_bridge_probe.py` | 桥级：建真实会话 + prompt + 抓 SSE（脱敏） | 校验 provider/模型/事件名，先于 TUI 级排障 |
| `b1_tui_stream.py` | TUI 级：并发"真实回合 + 读 TUI 屏" | 断言 `lines>0` + 助手文本（如 `OK42`）出现 |
| `b2_input_latency.py` | 按键回显延迟探针 | **本轮 UNDECIDABLE**（composer 检测正则失配），保留骨架 |
| `b5_retarget.py` | 运行时 `/retarget` 活测 | 断言模态 + 旧桥会话事后可检索 |

**通用 python 骨架**（与 `conpty_drive.py` 一致）：
```python
import winpty
p = winpty.PTY(cols, rows, backend=winpty.Backend.ConPTY)
p.spawn(exe, "--bridge http://127.0.0.1:8770")
time.sleep(2.0); screen = p.read(blocking=False)      # str
p.write("/help"); p.write("\r"); p.write("\x03")        # 0x03 = Ctrl-C 键
while not dead: p.read(blocking=False); dead = not p.isalive()   # 必须泵读
exit_code = p.get_exitstatus()
```

## 2. 真实桥的造回合方法（B1）

1. 先 `GET /api/event` 订阅（先订阅后 prompt，避免漏帧）。
2. `POST /api/session` body `{"agent":"eureka"}` → 响应 `{"data":{"id":"ses_..."}}`（**id 在 `data` 下**，勿只看顶层）。
3. `POST /api/session/<sid>/prompt` body `{"prompt":{"text":"..."}}`。
4. 真实帧样例（deepseek-flash）：`session.created → message.user → session.status(busy) → part.text(text=...) → session.next.text.delta(delta=...) → session.status/idle`。
5. TUI 的 `BridgeClient` 订阅**全局** `/api/event`（无 session 过滤）→ 外部回合的帧会被 TUI `event_adapter` 消费、进 transcript（`lines=` 增长）。

## 3. 陷阱（Pitfalls）——实现层必读

1. **ConPTY 输入/读屏**：`read(blocking=False)` 返回 `str`（CJK 正确，`FFFD=0`）；空数据 ≠ 进程死，判死用 `isalive()`+`get_exitstatus()` 且要**泵读**推进（`METHODS_conpty.md §5-1/2`）。
2. **CJK 在 raw 流里不连续**：宽字符逐字带光标定位（`命 ESC[..H 令`）；**剥 CSI/OSC/ESC 后**才相邻。ASCII 连续串（`eureka-tui`/`FOLLOW`/`cluster:`/`/quit`）可直接搜。
3. **strip 是"拍平"不是网格**：抓屏是整场累积拼接；精确布局需 VT 模拟器（未做）。
4. **Ctrl-C**：raw 下 `0x03` 是按键事件（非 SIGINT）；本 TUI 处理它才退出，否则按 PID `TerminateProcess` 兜底。
5. **管道负向误区**：crossterm 0.29 直开 `CONIN$/CONOUT$`，`cmd /c type nul | exe` **不报 raw 失败而是挂住**；正确"无控制台"负向用 `DETACHED_PROCESS`。
6. **输入吞吐**：真实桥在流时按键吞吐下降（见 RESULTS D2）；长命令（如 `/retarget`）需大等待窗（本轮 29 键约 35s）。recipe 里要给足 `wait` 或改用品控通道。
7. **全局 SSE 重放**：`/api/event` 会做 durable store-tail 回放（本轮空闲实测 ~5 帧/10s；初始屏可能被多行事件填充），断言要容忍 transcript 初始非空（用增量 `lines` / 新文本，不要假设 `lines=0`）。
8. **start_dev 桥守护侧车串味**：默认全局 guard 侧车会让新 offset attach 到他路 guard → `bridge_healthz_timeout`（RESULTS D1）；启动前设 `EUREKA_BRIDGE_STANDALONE_GUARD_PATH=<本实例>`。
9. **无窗**：ConPTY 无窗；辅助进程用 `creationflags=0x08000000`；禁 `wt.exe` / `Start-Process` 默认新窗。
10. **收尸**：只按 `PTY.pid` 精确 kill；禁按名/端口/树。`cmd |` 的孙进程持管道会让 `communicate()` 假死。

## 4. 复算命令（节选）

```powershell
$T="D:\eureka_agent\test_reports\f42\phase1\_LIVE\tools\conpty_drive.py"
$E="D:\eureka_agent\test_reports\f42\phase1\_LIVE\evidence"
$EXE="D:\eureka_agent\modules\模块16_TUI终端面\target\release\eureka-tui.exe"

# root 模式屏读 + /help + 退出（桥不可达，快）
python $T --exe "$EXE" "--args=--bridge http://127.0.0.1:1" --rows 30 --cols 100 `
  --send "/help" --enter --ctrl-c --wait-ms 1500 --startup-ms 1200 `
  --capture "$E\c_root_help.txt" --json "$E\c_root_help.json" --assert-contains /quit

# 真实桥 + CJK 输入（慢，需大窗）
python $T --exe "$EXE" "--args=--bridge http://127.0.0.1:8770" --rows 30 --cols 110 `
  --send "你好" --enter --ctrl-c --wait-ms 22000 --quiet-ms 1200 --startup-ms 2000 `
  --deadline-s 70 --capture "$E\b2_cjk_input.txt" --json "$E\b2_cjk_input.json" --assert-contains "你好"

# spawn 判定负向（argv 令牌）
python $T --exe "$EXE" "--args=--surface-parent --bridge http://127.0.0.1:8770" --ctrl-c `
  --capture "$E\b3_spawned_argv.txt" --json "$E\b3_spawned_argv.json" --assert-contains spawned

# B1 TUI 消费真实流 / B5 retarget（自带编排）
python "D:\eureka_agent\test_reports\f42\phase1\_LIVE\tools\b1_tui_stream.py"
python "D:\eureka_agent\test_reports\f42\phase1\_LIVE\tools\b5_retarget.py"
```

> 叶 C 的详细证据与失败路径：`METHODS_conpty.md`（ConPTY 安装、自检阶梯 a/b/c/d、ANSI 原理、exit code 坑等）。

---

## 5. 第二轮新增手法（L1–L4）

### 5.1 后端口跨进程驱动（L1）
- **发现端口**：给子 TUI 设 `EUREKA_SURFACE_LISTEN_FILE=<file>`（app `run()` 写入 `listen_addr`），轮询该文件即得 `127.0.0.1:<ephemeral>`（本轮 1577 / 2438）。无此文件时可用 `psutil.net_connections` 按子 pid 找 LISTEN。
- **使子为 spawned**：必须用**空格形式** `--surface-parent <id>`（`SurfaceMode::detect` 只认精确 `--surface-parent`）；`--surface-parent=<id>` 只会让 `SurfaceContext` 成 child，但 `SurfaceMode` 仍判 root（不一致坑）。
- **发起帧**：`{"type":"surface.observe","surface_id":"parent","payload":{}}` → 回 `surface.state`（含 `surface_mode`）。`surface.navigate` 被接受但无回帧。
- **拒绝证据**：子 TUI 设 `EUREKA_SURFACE_REJECT_FILE=<path>`，拒绝原因逐行落盘（unknown class / forbidden decision / reserved payload key），是比屏读更稳的机判证据。

### 5.2 CDP over websockets（L2/L3）
- `websockets` 16.0 可用；`GET :9344/json/list` 选 `type=page` 且 url 含 5184；连 `webSocketDebuggerUrl`；`Runtime.enable` 后 `Runtime.evaluate {returnByValue,awaitPromise}`。
- **renderer 探针**：`window.api.protocol.onReceiveData(d=>window.__f42Proto.push(d))` 可独立于 idePanelHost 捕获 `protocol-data`。
- **preload 隔离世界不可 `require`**：`typeof require` 在隔离世界为 undefined（preload 用模块级 require），故**不能**用 CDP 隔离世界 `ipcRenderer.emit` 伪造 IPC；也不要据此判产品无通道。

### 5.3 OS 深链（段1）诊断
- 先读 `HKCU\\Software\\Classes\\eurekaagent\\shell\\open\\command`。**可用形态** = `"electron.exe" "<app path>" "%1"`；观测到的 dev 形态 `"electron.exe" "%1"` 缺 app 路径 → 畸形。
- dev 的 `setAsDefaultProtocolClient` 若被后续无参调用覆盖，即落成畸形；且 OS 唤起不带 `EUREKA_DEV_USER_DATA`，多开 dev 实例天然对不上 userData。
- 畸形 handler **不要执行**（会弹 "unable to find Electron app" 类错误窗）；以注册表证据判段1 FAIL。

### 5.4 真实 second-instance 驱动（绕过段1，验证段2/3/4）
- 启动第二实例：`electron.exe --user-data-dir=<primaryUserData> <appPath> "eurekaagent://..."`，并传 `EUREKA_DEV_USER_DATA=<primaryUserData>` / `EUREKA_INSTANCE_TAG` / `EUREKA_SPECTRUM_OFFSET`。
- **关键坑**：只传 env **不匹配锁**；必须同时给 `--user-data-dir=<primaryUserData>`（本轮实测：仅 env → 子进程存活且不转发；加 flag → 子进程 exit 0、无新 CDP target、primary 收到 `second-instance`）。
- 收尾：second-instance 子进程会自行 `app.quit()`；用 watchdog 若 >3–6s 仍存活则按 pid 终止。

### 5.5 构建陈旧检测（L3）
- 活测 GUI 新 API 前先比对 `out-*/{preload,main}/index.js` mtime 与源 mtime，并 grep 新符号（如 `eurekaTui`）。零命中 = 运行实例无该 API（`window.api.eurekaTui` undefined），应判 `BLOCKED(build stale)` 而非产品 FAIL。

### 5.6 陷阱补充
- **探针监听器累积**：多次 `onReceiveData(d=>window.__f42Proto.push)` 会让同一 IPC 被多个旧闭包各推一次（旧闭包按名字引用新数组）→ 同帧多份；活测前用新数组名或重载页面。
- **DOM 残留**：上一轮 `requestJump` 会把 IDE 面板留在打开态；下一轮 `pre.hasMainRs` 可能已 true，不能当"本次跳转"证据——用**跳转前 false→后 true** 或截图时序。

---

## 6. 第三轮新增（构建 / 重启 / P1.9 / P1.7）

### 6.1 重建 cherry（只构建）
- `out-offset-N` 由 `electron.vite.config.ts` 依 `EUREKA_SPECTRUM_OFFSET>0` 生成；构建命令不经 npm，直接：
  `python -c subprocess.run([node, "<cherry>/node_modules/electron-vite/bin/electron-vite.js", "build"], env=EUREKA_SPECTRUM_OFFSET=11, cwd=<cherry>, creationflags=0x08000000, timeout=300)`
  本次 15.6s / rc=0。**verify**：`out-offset-11/preload/index.js` 含 `eurekaTui`、`main/index.js` 含 `eureka-tui:spawn`。
- `npm run build` 还含 `generate:openapi + typecheck`，慢且易被并发改动拖累；仅需刷新 bundle 时用 electron-vite build 即可。

### 6.2 重启 GUI 的坑（重要）
- `start_dev.py --stop`（shared）虽不显式列桥，但其 **start_dev child 树 `/T` 会连带杀死 standalone 桥 guard/桥**（guard 是 child 树内子进程）；核不受影响。停止后 8770 变 FREE。
- 需保桥时：改用**端口 owner 精确停 dev/vite/electron**，或接受桥被重启并用同口径 `start_dev.py --json`（offset + 本实例 guard）恢复。
- 恢复后 `runtime_ports` / state 的 kernel pid 是**快照**，live owner 可能因 guardian 重生而不同（本轮 34040→35224）；以端口 owner 为准。

### 6.3 P1.9 spawn 即死（detached 无控制台）
- `child_process.spawn(..., {detached:true, stdio:'ignore', windowsHide:false})` 在 Windows = `DETACHED_PROCESS`（**无控制台**）。console-subsystem 的 TUI 因而 `enable_raw_mode` 失败退出（rc=1, os error 6）。
- 复现：对 exe 直接 `DETACHED_PROCESS` + pipe stderr → `eureka-tui error: enable_raw_mode: 句柄无效 (os error 6)`。
- 诊断法：CDP `spawn()` 取 pid → `psutil` 立刻 `running` + cmdline 正确 → 随即 `NoSuchProcess`；同时用同参数在 ConPTY 里能稳定运行（排除二进制/参数问题）。

### 6.4 P1.7 真树（关键顺序 + 数值判据）
- **顺序**：桥 `/api/event` 的 durable 回放不含历史 `session.created` → 必须**先起 TUI，再创建会话**，否则 cluster 永远 0。
- **造 child**：桥 `POST /api/session` 只透传 id/agent/model，不能设 parent；需对**核** `POST :23336/session {parentID,title,agent,model}`；桥会镜像其 `session.created`（含 parentID）。
- **判据用数值不靠扁平屏**：状态栏 `cluster:N` 的数字变化在 strip 后可能不连续（ratatui 差分只重绘数字格）；改读后端口 `surface.observe` 的 `payload.cluster`（本轮 =2）为准，屏读只作 `child title`/`cluster` 面板的辅助证据。
- 只读断言：`/help` 无 tree/cluster/edit/write/delete；`cluster_tree.rs` 自带静态自测（无 control/write token）。

---

## 7. 第四轮新增（装置恢复 / OS 深链 / 起源矩阵 / P1.9）

### 7.1 装置恢复
- 全线下线后按原口径 `start_dev.py --json`（offset 11 + `EUREKA_BRIDGE_STANDALONE_GUARD_PATH` 本实例）即可起全部面；**不要** `--stop`（会连带本实例 standalone 桥）。
- 恢复后核为 owned 新起；端口 owner 为准。

### 7.2 OS 深链探针的污染与清理（重要）
- 复用同一 renderer 页面时，旧探针数组与 DOM（上一轮 `requestJump` 打开的 IDE 面板）会污染判据。**每次 OS 测试用全新数组 + 一个未跳过的文件锚点**（如 `client.rs` vs `deep_link.rs`），并先读 `pre`。
- `cmd /c start "" "<url>"` 在本环境观测到 **挂起**（10s 未返回）且 8s 内**无新 electron main**；用 `subprocess` 带 pipe 捕获更会因孙进程持句柄而假死。正确姿势：`start` 用 `stdout/stderr=DEVNULL`、8s 超时、并按 **cmd 精确 PID** 终止；同时用 `psutil` 扫新 electron main。
- OS 拉起不携带实例 `EUREKA_DEV_USER_DATA` → 不加入运行中的 dev-11（单例锁按 userData 分）。要验证 main→renderer→store 链路，用**同 handler 命令 + 匹配实例 env + `--user-data-dir`** 的补充路径，并明确标注"非 OS"。

### 7.3 起源矩阵判据
- `SurfaceContext.is_root() = parent_id.is_none()`：`root` / `root_gui` **都**不 bind 后端口 → 无 `surface.state`；判据用屏标（`ROOT` / `ROOT (GUI)` / `SPAWNED`）。
- 有 `--surface-parent` 才有后端口，可读 `surface_mode` / `origin`（spawned/machine）。
- **等号形 `--surface-parent=x` 现亦判 SPAWNED**（历史"等号形判 root"的坑已修，本轮自测确认）。
- 管道 stdin 用 `DETACHED_PROCESS`/非控制台 + 抓屏（`conpty_drive --negctl-inherit-console`）可得 `SPAWNED`；注意按 PID 收尸。

### 7.4 P1.9 一键拉起（E5 修后）
- launcher 已改 `detached:false, windowsHide:false, stdio:'ignore'`：Electron（无控制台）会为 console 子系统子进程分配新控制台，TUI **存活**（本轮 ≥5s）。
- 断言：cmdline 含 `--surface-origin human:gui` + `--bridge`，不含 `--surface-parent`；`kill({pid})` 后 pid 消失。
- `root_gui` 无后端口（同 7.3）→ 不能经 `surface.state` 读 `surface_mode`；用屏标（S4 行 2）+ cmdline 佐证。

---

## 8. 第五轮新增（只重启 dev / OS 触发真伪）

### 8.1 只重启 dev（保留桥/核）
- 进程树：`start_dev child → { vite(node) → electron(main), bridge guard → bridge, HSG }`；核/guardian 不在该子树上。
- 正确停 dev：`taskkill /PID <electron main> /T /F` → `taskkill /PID <start_dev child> /F`（**不带 /T**，避免连带 bridge guard/HSG）。
- 然后同口径 `start_dev.py --json` → attach 桥、reuse 核、重建 dev/HSG。校验 `electron main 计数=1` + 三源 200。
- **不要** `start_dev --stop`（会 `/T` 连带 standalone 桥 guard）。

### 8.2 注册表带 `--user-data-dir` 后
- handler 形如 `electron.exe "<app>" "--user-data-dir=<实例 userData>" "%1"`：OS 唤起会加入**运行中的该实例**（单实例锁按 userData 匹配），经 `second-instance` 把 URL 交给运行实例。

### 8.3 OS 触发的正确姿势（关键坑）
- **`cmd /c start "" "<eurekaagent://...>"` 在本环境不可用**：plain 与 `%%` 转义都 0 帧且 cmd **挂起**（不是产品失败）。
- **可用**：Python `os.startfile(url)`（ShellExecuteEx，等价资源管理器双击协议）或 PowerShell `Start-Process <url>`；本次 `os.startfile` → dev-11 收到 `protocol-data` + IDE 跳到新文件 + 无滞留 main。
- 每次 OS 测试：**新探针数组 + 新锚点文件**（避免旧 DOM/旧帧污染）；判据 `n>0` + DOM 含新文件名 + `electron main=1`。

---

## 9. 第六轮新增（TUI Ctrl-O 真端到端 + ring2 锚点方法）

### 9.1 TUI Ctrl-O → OS → GUI
- ConPTY 起 root TUI（无 origin/parent），env `EUREKA_REVEAL_PATH=<abs>`，不设 `EUREKA_REVEAL_OPEN=0`；`pty.write("\x0f")` 即 Ctrl-O；TUI 侧 `rundll32 url.dll,FileProtocolHandler "<url>"`（CREATE_NO_WINDOW，fire-and-forget）→ OS → 运行实例。
- 抑制对照：env `EUREKA_REVEAL_OPEN=0` → Ctrl-O 不发 OS（protocol-data 不增）。

### 9.2 ring2（IDE 是否真跳）锚点坑（重要）
- **文件树是假阳性源**：IDE 树列出全部文件，`document.body.innerText.includes('scroll.rs')` 在未跳转前也为 true。**不可**用整页文本。
- **`.view-lines.innerText` 不可靠**：面板隐藏/切页时返回 `""`，且内容异步加载（store 跳转后数秒才就绪）。
- **可靠锚点**：编辑器标签头的 `title` 属性，选**非树**元素：
  `[...document.querySelectorAll('[title]')].filter(e=>/scroll\.rs/.test(e.title) && !e.closest('.ant-tree')).length`
  → pre=0 → post=1。
- **fixture**：若目标 tab 已在，先 OS reveal 另一个文件（如 modal.rs）把 pre 置 0，再测目标；否则 pre 非 0 会误判。
- 等待：store 跳转（protocol-data）与编辑器标签更新是两段；需分别等（帧 + tab 计数），不要用"帧到即完"。

### 9.3 判据建议
- ring1 帧 url 含目标文件名；ring2 非树 `[title*=目标]` pre=0→post>0；ring3 helpers 空 + electron main=1；ring4 TUI alive/exit 0；reverse（抑制）0 帧。

---

## 10. 第七轮新增（工具帧 / 粘贴 / 长历史）

### 10.1 工具帧观测（V1）
- 真实键入工具指令（如 `Call the bash tool ... echo f42tool`）→ 桥 SSE `tool.call` / `tool.result`；TUI `event_adapter` 渲染为 `[tool]bash`。
- 对账：SSE `message.user`（含提示词）取 `sessionID` → `GET /api/session/<sid>/message` 200 且含 tool。
- thinking 帧取决于模型是否发 reasoning；无帧 ≠ TUI 缺陷（记"未观测"）。

### 10.2 粘贴/IME（V2）
- **本 TUI 未接 bracketed paste**：run_loop 只 `Event::Key`，无 `EnableBracketedPaste`、`Event::Paste` 被 `_=>{}` 吞；`on_paste` 仅测试调用。
- 实测：raw `\n` 会按 Enter 提交首行；`\x1b[200~...\x1b[201~` 的第二行丢失。→ 多行粘贴不可用（P1.3 缺陷）。
- IME 组合态 ConPTY 不可驱（平台限制）；只能验证最终 CJK 字符。
- 复现脚本：`tools/v2_paste_ime.py`。

### 10.3 长历史/滚动/长输出（V3）
- 长输出用**外部 prompt**（避免长打字）：`POST /api/session` + `/prompt`，TUI 经全局 SSE 消费；用 `rows=20` 小视口降低所需行数。
- **不要用 `lines=N` 数字做行数判据**（ratatui diff 只重绘变化数字，扁平流会拆）；改用**已渲染行 token**（如 `L<i>` 去重计数）。
- 滚动键：`PageUp=\x1b[5~`、`Home=\x1b[H`、`End=\x1b[F`；状态栏 `MANUAL/FOLLOW` 为可靠 ASCII 判据。
- resize：`winpty.PTY.set_size(cols, rows)`（注意参数是 **cols,rows**）；resize 后断言状态栏存在、CJK 串仍在、无 `\ufffd`。






