# f42 Phase1 · MDLT recipe 输入包（_LIVE/RECIPE_INPUT）

> 给 **recipe 登记支**（mdlt-machinery manifest 负责人）的实测事实与判据素材。本文件**不是** manifest，不写 mdlt 资产；只提供"recipe 需要什么前置 / 怎么驱动 / 观测什么 / 阈值 / 当前是否可跑"。
> 依据：2026-11-26 `dev-11` 真实栈实测。判定值严格四值。

## 0. 通用前置（所有 Phase1 TUI recipe）

- **装置**：`dev-11`（offset 11）：vite `5184` / cdp `9344` / api `23344` / 共享桥 `8770` / prokaryon 核 `23336`。就绪三源：`start_dev --status=healthy` + `GET :8770/healthz` 200 + `GET :23336/healthz` 200。
- **启动前提**：`EUREKA_BRIDGE_STANDALONE_GUARD_PATH=<本实例 guard>`（否则触发全局 guard 串味，见 RESULTS D1）。
- **驱动器**：`_LIVE/tools/conpty_drive.py`（无窗 ConPTY）+ 编排脚本（`b1_tui_stream.py` / `b5_retarget.py`）。
- **真实 provider**：模型固定 `deepseek-flash`；key 只读注入，不打印不落盘。
- **断言容忍**：`/api/event` 有 durable 回放，初始 transcript 可能非空 → 用**增量** `lines` 或**新文本**，勿假设 `lines=0`。
- **时间墙**：单案 ≤120s、整轮 ≤300s；脚本内建 deadline；子进程无窗；收尸按 PID。

## 1. 逐 recipe 输入

### f42.p11（FC1：连桥流式）
- **前置**：装置就绪；TUI 可连 `8770`。
- **驱动**：①外部 `POST /api/session {"agent":"eureka"}` → 取 `data.id`；②`POST /api/session/<sid>/prompt {"prompt":{"text":"只回复四个字符：OK42"}}`；③TUI 经 ConPTY 启动 `--bridge http://127.0.0.1:8770`。
- **观测**：桥侧 SSE 帧含 `part.text`/`session.next.text.delta` 且 `text/delta=OK42`；TUI 屏 `lines=` 增长、屏含 `OK42`。
- **阈值**：至少 1 次真实 delta 到达 + `lines_max>0` + `OK42` 命中。
- **当前**：**PASS**（消费侧）。**注意**：D6 —— TUI 无自发 prompt 路径，"TUI 发起 prompt"须接线后重跑。
- **证据**：`b1_bridge_stream.json`、`b1_tui_stream.{json,txt}`。

### f42.p12（FC1：长历史 + CJK 渲染）
- **前置**：同 p11；中文 prompt。
- **驱动**：`b2_cjk_input` 同类（键入 `你好`+Enter）或注入含 CJK 的历史。
- **观测**：strip ANSI 后屏含连续 CJK（`你好`）；CJK 按显示宽度换行。
- **阈值**：CJK 命中 + `FFFD=0`（编码无损坏）。
- **当前**：**PASS**（CJK 输入回显）。长历史/滚动窗口可复用 `transcript.tail_window` 单测 + 活测叠加。
- **证据**：`b2_cjk_input.{json,txt}`。

### f42.p13.input（FC2：输入/命令/档位）
- **前置**：同 p11。**已知 D2**：真实桥在流时按键吞吐低，需大等待窗。
- **驱动**：ConPTY 键入 `/help`+Enter；`/mode spawned`+Enter；CJK 普通输入+Enter。
- **观测**：`/help` → 帮助模态含 `/quit` `/retarget`；`/mode spawned` → 状态栏 **显示**切换并标注"显示切换，不改变实际 SurfaceMode"（D5 相关：不改真实模式）；普通输入 → transcript 行增。
- **阈值**：命令解析成立 + 显示正确。**建议新增响应性阈值**：单键回显 p95 ≤300ms 或 `/help` ≤3s（当前实测常达秒级，D2）。
- **当前**：**PASS**（功能）/ **D2 响应性待 owner 判定**。
- **证据**：`b2_help_30s.{json,txt}`、`b2_cjk_input.{json,txt}`、`b2_ascii_help_longwait.json`（9s 仅 `/hel` 差分）。

### f42.p14.decision（FC3：root 可裁 / spawned 摘除）
- **前置**：root 需**真实控制台**（ConPTY 即真控制台）；spawned 可用 `--surface-parent` 或非控制台 stdin。
- **驱动**：①root：ConPTY 启动 → 屏 `档位:root（可裁决）`；②argv 负向：`--surface-parent` → `档位:spawned（无裁决，等 root）`；③stdin 负向：`DETACHED_PROCESS`/非控制台 stdin → `spawned`（且 raw 行为按环境）。
- **观测**：模式标签互斥；**裁决入口是否存在**（本轮二进制**无任何裁决键**）。
- **阈值**：模式判定三分成立。**root 真实裁决提交**需 D5 接线后才可判；当前该子项 = `BLOCKED`。
- **当前**：**模式判定 PASS / 裁决提交 BLOCKED**。
- **证据**：`c_root_help.txt`（root）、`b3_spawned_argv.{json,txt}`（argv）、`d2_negctl_inherit_console.txt`（非控制台 stdin→spawned）、`d1_negctl_detached.txt`（无控制台→raw 失败）。

### f42.p15.surface（FC4：后端口双向 + 无 decision 类）
- **前置**：二进制需能按 spawned/父地址 bind 回传监听。**当前不成立（D3）**。
- **驱动（设计）**：父端 loopback 注入 `surface.navigate`/`surface.observe` → 子端收；父端发 `surface.decision.allow`/`decision.*` → 子端 `unknown/forbidden` 拒绝。
- **观测**：双向帧 + 拒绝原因（`forbidden decision class` / `unknown surface message class`）。
- **阈值**：双向成立 + 所有 `decision.*` 被拒 + 无监听泄漏。
- **当前**：**BLOCKED**（二进制恒 root 上下文、不 bind；仅单测覆盖，见 `p1_5/VERDICT.md`）。
- **解除条件**：P1.5 把 `SurfaceContext` 与 `--surface-parent`/父地址接线后再跑。

### f42.p16.retarget（FC5：切桥重置 + 旧任务不终止）
- **前置**：真实桥 + 一个替代 endpoint（可不可达）。
- **驱动**：建真实会话并 prompt → TUI 键入 `/retarget http://127.0.0.1:9`+Enter。
- **观测**：模态"已切换桥目标（旧桥任务保留）"；旧桥会话事后 `GET /api/session/<sid>/message` 200。
- **阈值**：模态出现 + 旧会话可检索（不终止）。新桥可用性可选（不可达也应只影响新流）。
- **当前**：**PASS**（29 键约 35s，D2 影响时长）。**完整"新桥重连后继续接收"** 需新 endpoint 服务后再补。
- **证据**：`b5_retarget.{json,txt}`。

### f42.p17（FC6：极简只读树）
- **前置**：存在真实子会话（如 `task` 拉起的子会话）+ TUI 有取树数据路径。**当前不成立（D4）**。
- **驱动（设计）**：造根/子会话 → TUI 取树 → 屏显示树；断言无写/控制入口。
- **观测**：树节点数/层级；状态栏 `cluster:N`（N>0）；只读（无写 hook）。
- **当前**：**BLOCKED**（运行期恒 `cluster:0`；`set_cluster` 无生产调用点）。
- **证据**：运行期 `cluster:0`（`c_root_help.txt`/`b1_tui_stream.txt`）+ 代码引用（RESULTS D4）。

### f42.p18（FC7：TUI→IDE 深链）
- **前置**：cherry 逐文件 token（[V3]）+ 模块8 reveal。**当前未授权**。
- **当前**：**BLOCKED(token)**，不在本轮范围。

### f42.p19.multi（FC8：多实例 + 一键；拉起=spawned 无裁决）
- **前置**：cherry 多开 token + 已有实例。
- **驱动（设计）**：GUI 一键拉起 TUI → 断言被拉起实例 `档位:spawned`、无裁决入口。
- **当前**：**BLOCKED(token)**；但"拉起=spawned"的判定内核已由 `b3_spawned_argv` 提供可用判据。

## 2. 判据阈值建议（供 manifest 定稿）

| recipe | 最低通过阈值 | 备注 |
|---|---|---|
| p11 | ≥1 真实 delta + TUI `lines_max>0` + 助手文本命中 | 用新文本，勿依赖 `lines=0` |
| p12 | CJK 连续串命中 + `FFFD=0` | strip 后判定 |
| p13 | `/help` 命令集命中 + `/mode` 显示标注 + 普通输入成行 | 另加响应性阈值（建议 ≤3s/命令） |
| p14 | 三分模式标签互斥成立 | root 裁决提交另行 gated |
| p15 | 双向帧 + `decision.*` 全拒 | 需先接线 |
| p16 | 模态 + 旧会话事后可检索 | 新桥续流可选 |
| p17 | `cluster:N>0` + 只读断言 | 需先接线 |
| p19 | 被拉起实例 `spawned` + 无裁决入口 | 需 cherry token |

## 3. 器械自检要点（各 recipe 必带）

- 注入类：核/桥侧可检索到该 prompt/会话（`GET /api/session/<sid>/message` 200 且含文本）。
- UI 类：锚点命中数 >0（如屏含 `eureka-tui`/`lines=`/`OK42`）+ ConPTY `spawn_ok` + `bytes_read>0`。
- 进程类：`PTY.pid` 与实际 owner 一致；退出码取得（泵读后）。
- 任一自检不成立 → `UNDECIDABLE`，不得写红/绿。

## 4. 第二轮回填（2026-11-26：L1/L2/L4，可填实 `<TBD>`）

### f42.p15.surface（FC4）——**已可跑（L1 PASS），可填实**
- **前置**：TUI 以 spawned 启动：`eureka-tui.exe --bridge http://127.0.0.1:8770 --surface-parent <parent-id> --surface-id=<sid>`（**空格形式**）；env `EUREKA_SURFACE_LISTEN_FILE=<file>`（发现端口）+ `EUREKA_SURFACE_REJECT_FILE=<file>`（拒绝证据）；ConPTY/真实控制台。
- **驱动**：等 listen 文件 → TCP 连 → 依次发 `surface.observe` / `surface.navigate` / `surface.decision.allow` / `decision.permission` / `surface.navigate{payload:{permission:...}}`。
- **观测/阈值**：`surface.state` 回帧含 `surface_mode="spawned"`；`surface.navigate` 无回帧（接受）；`surface.decision.allow` → `unknown surface message class`；`decision.permission` → `forbidden decision class`；reserved payload → `forbidden reserved payload key`。全部满足 = PASS。
- **器械自检**：父端 send/recv 字节数、`surface.state` 帧、reject 文件逐行。
- **证据**：`L1_backport.json`、`L1_surface_reject.log`。

### f42.p18（FC7）——**段2/3/4 可填实；段1（OS start）判 FAIL/需修**
- **段1（OS 唤起）**：当前 dev 注册表 `electron.exe "%1"` 缺 app 路径 → FAIL；recipe 若要覆盖 OS 路径，须先修 `ProtocolClient`（dev 双注册覆盖）并保证 OS 唤起携带实例 userData（或 dev 用单实例默认 userData）。
- **段2/3/4（推荐驱动）**：真实 second-instance：`electron.exe --user-data-dir=<primaryUserData> <appPath> "eurekaagent://reveal?path=...&line=1&lineEnd=1&source=chat_ref"` + 同 env（`EUREKA_DEV_USER_DATA` 等）；renderer 探针 `window.api.protocol.onReceiveData` 计数 >0 + DOM `main.rs`/`.monaco-editor`/`.ide-reveal-line` 出现（转移前 false→后 true）。
- **阈值**：2·3·4 全 PASS；段1 单独如实标注。
- **证据**：`L2b_second_instance.{json,png}`；`L2_deeplink.json`（段1/3）。

### f42.p19.multi（FC8）——**当前 BLOCKED（构建陈旧），重建后可填实**
- **阻塞证据**：`out-offset-11/{preload,main}/index.js` 02:31 不含 `eurekaTui`；`window.api.eurekaTui` undefined。需 cherry 重建 + GUI 重启（本支线不写 cherry）。
- **重建后驱动**：CDP `window.api.eurekaTui.previewSpawn()` / `spawn()` → 取 pid → `psutil` 核 cmdline 含 `--surface-parent gui:<tag>` + `--bridge <url>` → 找该 pid 的 LISTEN 口 → `surface.observe` 读 `surface_mode="spawned"` → `window.api.eurekaTui.kill({pid})` 并按 pid 核清。
- **负向**：spawned 无裁决 → 若无按键注入路径则记 `UNDECIDABLE`（结构性证据 `app.rs:61-63` spawned 清 pending、无裁决键）。
- **证据（待重建后）**：`L3_spawn.json`。

### f42.p14.decision（FC3）——**环境事实：root 裁决不可达（L4 结论②）**
- prokaryon 无 permission/question 生产路径（`http_api.py:535-542` 501；`u0_kernel_adapter.py:1486-1489/1553-1554` strict 前 fail-closed）。recipe 的"root 触发权限→裁决"子项应记 `BLOCKED(上游无生产路径)`；仅"模式判定三分"可 PASS。

## 5. 第三轮回填（2026-11-26：R1–R4）

### f42.p17（FC6 只读树）——**可从 `<TBD>` 填为可执行（本轮 PASS）**
- **前置**：TUI 以 spawned 起并开后端口（`--surface-parent gui:<id>` + `EUREKA_SURFACE_LISTEN_FILE`），或 root 起（树只读、与模式无关）。
- **关键顺序**：**先起 TUI，再创建会话**（桥 durable 回放不重放历史 `session.created`）。
- **造父/子**：父 `POST http://127.0.0.1:8770/api/session {"agent":"eureka"}`；子 `POST http://127.0.0.1:23336/session {"parentID":<父>,"title":"f42-tree-child","agent":"eureka","model":{"id":"deepseek-flash","providerID":"deepseek"}}`。
- **判据（数值优先）**：后端口 `surface.observe` → `surface.state.payload.cluster >= 2`；屏含子 `title`；`/help` 无 tree/cluster/edit/write/delete。**不要**只靠状态栏 `cluster:N` 扁平文本（差分重绘会拆数字）。
- **证据**：`R4_tree.json`（cluster_n=2、child title）、`R4_surface_listen.txt`。
- **只读断言**：`cluster_tree.rs` 静态自测（无 control/write token）+ 无控制键。

### f42.p19.multi（FC8）——**仍不可填实（产品缺陷 E5：spawn 即死）**
- **现状**：构建已新（`eurekaTui` API 在位），`previewSpawn` 正确返回 `args=["--surface-parent","gui:dev-11","--bridge","http://127.0.0.1:8770"]`；`spawn()` 返回 pid 但子进程 **~0.1s 退出**（detached 无控制台 → `enable_raw_mode` os error 6）。存活 ≥5s、后端口 `surface_mode`、按 pid 清理均不可达。
- **判据应写**：`FAIL(launcher_detached_no_console)` 直到 `EurekaTuiLauncher.spawn` 改为让子进程获得新控制台（建议 `cmd /c start` 或非 DETACHED 路径，需实测）。
- **修好后可执行步骤**（预填）：CDP `window.api.eurekaTui.previewSpawn()`→`spawn()`→`psutil` 核 cmdline 含 `--surface-parent gui:<tag>`+`--bridge`→子 pid 的 LISTEN 口 → `surface.observe` 读 `surface_mode="spawned"`→`kill({pid})` 并核 pid 消失；负向 spawned 无裁决（按键不可注入则 `UNDECIDABLE`，引 `app.rs:61-63`）。
- **证据**：`R3_spawn_diag.json`、`R3_detached_rawmode.txt`、`L3_spawn.json`。

## 6. 第四轮回填（2026-11-26：S1–S6）

### f42.p19.multi（FC8）——**可填实（本轮 PASS）**
- **前置**：dev-11 ready；GUI 5344 CDP 可连；`window.api.eurekaTui` 可用。
- **步骤**：`previewSpawn()` 记 `surfaceOrigin="human:gui"` + `args=["--surface-origin","human:gui","--bridge",<url>]` → `spawn()` 取 pid → 采样 **≥5s 存活** → `psutil` 核 cmdline 含 `--surface-origin human:gui` + `--bridge`、**不含** `--surface-parent` → `kill({pid})` 并核 pid 消失。
- **判据**：alive ≥5s + cmdline 三项 + 精确清理。**后端口**：`root_gui` 按设计不 bind → `surface_mode` 记 `N/A(by design)`，模式由 S4 行2 屏标 `ROOT (GUI)` + cmdline 佐证。
- **负向**：本行 root_gui 不适用；spawned 无裁决按键级无法注入 → `UNDECIDABLE`（引 `app.rs:61-63`）。
- **证据**：`S5_spawn_gui.json`。

### f42.p18（FC7）——**OS `cmd start` 段1 仍 FAIL；main→renderer 段2/3/4 PASS（补充路径）**
- **E1 已修**：handler 含 app 路径（`S2_registry.json has_app_path=true`）。
- **段1 FAIL**：真实 `cmd /c start "" "<url>"` → dev-11 探针 0 帧、8–10s 无新 electron main、cmd 未返回（挂起）。原因：OS 唤起不带实例 `EUREKA_DEV_USER_DATA` → 不加入运行中的 dev-11。
- **段2/3/4 PASS（补充）**：`electron "<app>" "<url>" --user-data-dir=<dev-11 userData>` + 同 env → dev-11 收 `protocol-data`、DOM 跳到新文件（`pre false→final true`）。
- **recipe 建议**：段1 记 `FAIL(os_handler_no_instance_identity)` 并给最小复现；段2/3/4 用补充路径，**显式标注"非 OS"**。修好前提 = handler 能定位/加入运行实例（instance userData/offset 或单实例转发）。
- **证据**：`S3_os_deeplink.json`、`S3_os_clean.json`、`S2_registry.json`。

### f42.p17（FC6）——**复验 PASS（可填实）**
- 同 §5：先起 TUI → 桥建父 → 核建子（parentID）→ 后端口 `surface.observe` `payload.cluster>=2`（本轮 2）+ 屏含子 title + 无控制命令。证据 `R4_tree.json`、`S6_stdout.txt`。

## 7. 第五轮定稿（2026-11-26：OS 深链 PASS）

### f42.p18（FC7）——**可填实（PASS，OS ShellExecute）**
- **前置**：运行实例 dev-11；注册表 handler 含 app 路径 **且** `--user-data-dir=<运行实例 userData>`（本轮实测 `points_dev11_instance=true`）。
- **步骤**：①新锚点文件（如 `src/ui/command.rs`）；②CDP renderer 装新探针 `window.api.protocol.onReceiveData`；③构造 `eurekaagent://reveal?path=<URL编码>&line=1&lineEnd=1&source=chat_ref`；④**用 `os.startfile(url)`（或 PowerShell `Start-Process <url>`）触发**；⑤判 `protocol-data` 帧 n>0 + DOM 含新文件名（+ `.monaco-editor`）+ `electron main 计数=1`。
- **不要用** `cmd /c start "" "<url>"` 作判据：本轮 plain 与 `%%` 转义均 0 帧且 cmd 挂起（调用侧问题，非产品）。
- **四值**：PASS（本轮：pre anchor=false → n=1/anchor true/monaco=1；无滞留 main）。
- **证据**：`R3_os_shellexecute.json`、`R3_os_deeplink.json`、`R3_cmd_escape.json`、`R2_registry.json`。

## 8. 第六轮定稿（2026-11-26：TUI Ctrl-O 端到端 PASS）

### f42.p18（FC7）——**可填实（真端到端 PASS）**
- **前置**：dev-11 ready；handler 含 app 路径 + `--user-data-dir=<实例 userData>`；选择新锚点文件（本轮 `src/ui/scroll.rs`）。
- **驱动**：ConPTY 起 **root TUI**（无 `--surface-origin`/`--surface-parent`），env `EUREKA_REVEAL_PATH=<abs>`（不设 `EUREKA_REVEAL_OPEN=0`），`--bridge <url>`；在 TUI 内发 **Ctrl-O(0x0F)**。TUI 经 `rundll32 url.dll,FileProtocolHandler "<url>"` → OS → GUI。
- **判据（逐环）**：
  1. CDP `protocol-data` +1 且 url 含锚点文件名；
  2. IDE 真跳：**非树** `[title*="<file>"]` 计数 pre=0 → post>0（先 fixture 跳到别的文件把 pre 置 0；**勿用整页 innerText**，文件树会假阳性）；
  3. 无滞留 `rundll32`/`cmd`；`electron main=1`；
  4. TUI trigger 后 alive、Ctrl-C exit 0。
- **反向对照**：env `EUREKA_REVEAL_OPEN=0` 再 Ctrl-O → `protocol-data` 0 帧。
- **四值**：本轮 **PASS**（环1–4 全真；reverse PASS）。
- **证据**：`P18_final.json`、`P18_final_open.txt`、`P18_final_suppress.txt`；方法/失败样本 `P18_e2e*.json`、`P18_dom3/4.json`。

## 9. 第七轮回填（V1/V2/V3）

### f42.p11（FC1 工具帧）——**可填实（PASS）**
- 步骤：ConPTY root TUI → 键入工具指令（`Call the bash tool ... echo f42tool`）→ 断言屏含 `[tool]bash`；桥 SSE 有 `tool.call`/`tool.result`；`GET /api/session/<sid>/message` 200 含 tool。thinking 帧按模型实际（本次 0）记"未观测"，不判红。
- 证据：`V1_tool.json`。

### f42.p12（FC1 长历史/滚动/resize）——**可填实（PASS；1 子项 UNDECIDABLE）**
- 步骤：小视口（rows=20）+ 外部 prompt 生成长输出 → `PageUp/Home/End` 断言 `MANUAL/FOLLOW`；`set_size(140,40)/(60,20)` 后 CJK 无 `\ufffd`、状态栏在。
- 判据：**用已渲染行 token 计数**（`L<i>` 去重≥30），不用 `lines=N` 数字。
- 证据：`V3_scroll.json` / `V3_scroll_rejudge.json`。manual 态下追新内容未直接观测 → 该子项 `UNDECIDABLE`。

### f42.p13.input（FC2 粘贴/IME）——**粘贴 FAIL（P1.3 未接线）；IME 组合态 BLOCKED(platform)**
- 实测：`\x1b[200~第一行\n第二行\x1b[201~` 第二行丢失；raw `\n` 提前提交。代码：无 `EnableBracketedPaste`、`Event::Paste` 被忽略、`on_paste` 仅测试调用。
- 最小复现：`tools/v2_paste_ime.py`。证据：`V2_paste.json`。
- 建议：recipe 该子项记 `FAIL` 直到接线；IME 记 `BLOCKED(platform)`（CJK 最终字符另测通过）。

