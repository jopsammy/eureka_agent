# SH · shell 域语义清单（opencode TUI）

> 域 key：`shell`｜前缀：`SH`｜负责叶：L1｜基线：`opencode/packages/tui/`（只读，证据相对该目录）
> 语义：app shell / 路由切换(home·session·plugin) / 键位系统 / 命令面板与 slash / which-key / help / 启动与加载态 / 终端标题 / 鼠标选择复制 / exit。

## 语义子面清单（子面 → 条目段）

- **A 启动与 Provider 装配**：SH-001、SH-005、SH-006、SH-080
- **B 启动加载态**：SH-002、SH-003、SH-004
- **C 路由切换（home / session / plugin）**：SH-007、SH-009、SH-010、SH-011、SH-012
- **D 启动参数**：SH-013、SH-014、SH-015、SH-016
- **E 终端标题**：SH-017、SH-018
- **F 键位系统（base / leader / 模式栈 / 别名 / 文本域层）**：SH-019～SH-026
- **G 命令面板与 slash**：SH-027～SH-030
- **H which-key**：SH-031～SH-035
- **I Help**：SH-036
- **J 对话框 modal 外壳**：SH-037～SH-039
- **K Spinner 与加载动画**：SH-040～SH-042
- **L Logo 与动态背景**：SH-043、SH-044
- **M 布局与边框工具**：SH-045、SH-046
- **N 鼠标捕获与选择复制**：SH-047、SH-048
- **O 退出 / 挂断 / 挂起**：SH-049～SH-051
- **P 事件驱动（tui.* / session.* / installation.*）**：SH-052～SH-057
- **Q 命令目录（palette 打开器 / toggle）**：SH-058～SH-069
- **R 默认快捷键族（session / messages / input / dialog / diff）**：SH-070～SH-076
- **S 配置解析与键位覆盖**：SH-077～SH-079

## 条目表

| id | semantic | trigger | expected | data_source | priority | platform | evidence |
|---|---|---|---|---|---|---|---|
| SH-001 | 启动挂载完整 Provider 树并渲染 App 外壳 | 启动 TUI（run） | 依次挂载 Exit/Epilogue/ErrorBoundary/Paths/TerminalEnv/Startup/Clipboard/Keymap/Args/KV/Toast/Route/Config/Plugin/SDK/Permission/Project/Sync/Data/Theme/Local/Prompt/Dialog/Frecency/History/PromptRef/Editor/Location，就绪后渲染 App | local state（renderer） | P0 | none | src/app.tsx:245, src/app.tsx:365 |
| SH-002 | 启动加载态：底部居中 spinner + 文案；未就绪 500ms 后才出现，就绪后最多保持 3s 再淡出 | 自动（ready 变化） | 未就绪显示 "Loading plugins..."；就绪显示 "Finishing startup..."，3s 内消失 | local state | P0 | none | src/component/startup-loading.tsx:8, src/component/startup-loading.tsx:42, src/component/startup-loading.tsx:55 |
| SH-003 | OPENCODE_FAST_BOOT 跳过初始加载态 | 环境变量 OPENCODE_FAST_BOOT | skipInitialLoading=true 时不渲染 StartupLoading | env | P2 | none | src/app.tsx:278, src/app.tsx:1129 |
| SH-004 | 启动探测终端主题模式（dark/light），1000ms 超时默认 dark，预取调色板防首帧闪烁 | 自动 | 主题以终端模式初始化；超时回退 dark | renderer | P1 | 终端能力 | src/app.tsx:240, src/app.tsx:242 |
| SH-005 | renderer 销毁触发 shutdown，run 返回并写 epilogue/stderr | renderer destroy | 退出渲染循环，按 reason 写 stderr、按 epilogue 写 stdout | local state | P1 | none | src/app.tsx:236, src/app.tsx:357 |
| SH-006 | 顶层 ErrorBoundary 捕获渲染异常显示 ErrorComponent（可 reset） | 渲染错误 | 显示错误组件而非崩溃，提供 reset | local state | P1 | none | src/app.tsx:255 |
| SH-007 | Home 布局：居中 Logo + 输入 Prompt + home footer 槽 + Toast；prompt 最大宽 75 或按配置/auto | route=home | Logo 置中、prompt 居中、footer 在底、toast 可见 | route + config | P0 | none | src/routes/home.tsx:33, src/routes/home.tsx:70 |
| SH-008 | Home 输入占位提示（normal 三条 / shell 三条） | 输入为空 | 占位文案展示 | local state | P1 | none | src/routes/home.tsx:17 |
| SH-009 | 路由进入会话：route=session 渲染 Session，按 sessionID keyed 重建 | route.navigate session / --session / --continue | 进入对应会话视图，切换 sessionID 重建 | route | P0 | none | src/app.tsx:1116 |
| SH-010 | 返回 Home：session.new 或当前会话被删或清空 | 命令 / 事件 | 导航 home 并清 dialog | route + local | P0 | none | src/app.tsx:582, src/app.tsx:1008 |
| SH-011 | 插件路由渲染：route=plugin；缺失时显示 PluginRouteMissing 并可回 home | route=plugin | 有路由渲染视图；无则占位+回 home | plugin runtime | P2 | none | src/app.tsx:1079, src/app.tsx:1122 |
| SH-012 | 插件槽位 app_bottom / app 按插件顺序渲染（which-key dock/overlay 等） | 插件注册槽位 | 槽位内容渲染 | plugin runtime | P1 | none | src/app.tsx:1124 |
| SH-013 | --session 直接进入会话；--fork 先 fork 再进入；失败 toast "Failed to fork session" | 启动参数 sessionID/fork | 导航或 fork 结果；错误可见 | args | P1 | none | src/app.tsx:492, src/app.tsx:524 |
| SH-014 | --continue(-c) 自动进入最近更新的根会话；--fork 时 fork 后进入 | 启动参数 continue | 取 time.updated 最新且 parentID 为空的会话 | sync store | P1 | none | src/app.tsx:501 |
| SH-015 | --agent/--model/--prompt 启动参数应用；非法 model 格式 warning toast | 启动参数 | 设置 agent/model/prompt；非法 model 显示 warning | args | P2 | none | src/app.tsx:479, src/routes/home.tsx:44 |
| SH-016 | 无可用 provider 时自动弹出 provider 连接对话框 | sync complete 且 provider 为空（状态转换） | 弹出 DialogProviderList | sync store | P1 | none | src/app.tsx:540 |
| SH-017 | 终端标题随路由更新：home→"OpenCode"；session→"OC \| 标题"（>40 截为 37+"..."）；plugin→"OC \| id" | 路由/会话变化 | 标题同步；disable 标志或用户关闭时不更新 | sync + local | P2 | terminal-title | src/app.tsx:452, src/app.tsx:468 |
| SH-018 | 终端标题开关（terminal.title.toggle），持久化 kv；关闭即清空标题 | 命令 | 切换并持久化，禁用时清空 | kv store | P2 | terminal-title | src/app.tsx:880 |
| SH-019 | base 模式绑定仅 base 生效；无 mode 绑定在 modal/autocomplete/question 等仍生效 | 按键 | base 绑定随模式隐藏，mode-less 常驻 | keymap config | P0 | none | src/keymap.tsx:53, src/app.tsx:966, test/keymap.test.tsx:66 |
| SH-020 | leader 键（默认 ctrl+x）进入 leader 序列，超时默认 2000ms | leader 键 | 进入 pending leader 等第二键；超时清除 | config | P0 | none | src/config/keybind.ts:41, src/config/keybind.ts:46, src/keymap.tsx:219, src/config/index.tsx:21 |
| SH-021 | 全局快速切换 leader+1..9 切到快速槽会话 | `<leader>1..9` | 切换对应快速槽会话 | local state | P1 | none | src/app.tsx:92, src/config/keybind.ts:108, src/app.tsx:620 |
| SH-022 | 键位别名展开 enter→return、esc→escape、pgup→pageup、pgdown→pagedown | 键位配置字符串 | 历史别名编译为真实键 | config | P1 | none | src/keymap.tsx:112, test/keymap.test.tsx:21 |
| SH-023 | pending 序列：escape 清除、backspace 弹出末键 | pending 中按 esc/backspace | 序列清除/回退 | keymap | P1 | none | src/keymap.tsx:227 |
| SH-024 | 文本域聚焦时启用 input 层（移动/选择/删除/撤销/重做/单词移动/全选/提交/换行） | Textarea 聚焦 | 输入编辑快捷键生效；非文本域不拦截 | keymap | P0 | none | src/keymap.tsx:136, src/keymap.tsx:175, src/keymap.tsx:229 |
| SH-025 | 模式栈：modal/autocomplete/question 压栈改变 opencode.mode，弹栈恢复 base | dialog / autocomplete / question | 高优先模式绑定生效，关闭恢复 base | keymap | P1 | none | src/keymap.tsx:53, src/ui/dialog.tsx:81 |
| SH-026 | app.exit 仅在输入为空时可触发（防止有输入时误退） | ctrl+c/ctrl+d/`<leader>q` 且输入为空 | 空输入退出；有输入不触发 | local state | P0 | none | src/app.tsx:975 |
| SH-027 | 命令面板：列出可达且非隐藏命令，含标题/描述/分类/键位 footer，suggested 分组 | ctrl+p / command.palette.show | 面板显示命令列表，选中执行并关闭 | keymap commands | P0 | none | src/app.tsx:562, src/component/command-palette.tsx:26, src/config/keybind.ts:57 |
| SH-028 | slash 命令由带 slashName 的 palette 命令生成并支持别名，输入 "/" 触发补全 | 输入 "/" | /sessions(/resume,/continue)、/new(/clear)、/models(/mo)、/agents、/mcps、/connect、/org(/orgs,/switch-org)、/status、/debug、/themes、/help、/exit(/quit,/q)、/workspaces、/variants | keymap commands | P0 | none | src/keymap.tsx:260, src/app.tsx:575, src/app.tsx:587 |
| SH-029 | 隐藏命令不出现在面板/slash，但仍可由键位/事件触发 | 命令可见性 | hidden=true 命令不可见于面板与 slash | keymap | P1 | none | src/keymap.tsx:49, src/app.tsx:565, src/app.tsx:624 |
| SH-030 | suggested 命令置顶分组（session.list 有会话、session.new 在会话中、model.list 常驻、provider.connect 未连接、console.org.switch 有组织） | 面板打开 | Suggested 分类顶部显示 | local + sync | P2 | none | src/app.tsx:574, src/app.tsx:584, src/component/command-palette.tsx:64 |
| SH-031 | which-key 面板：默认关闭，ctrl+alt+k 显示/隐藏按分类分组可达键位 | ctrl+alt+k | 面板显示当前可达绑定 | keymap + kv | P0 | none | src/feature-plugins/system/which-key.tsx:602, src/feature-plugins/system/which-key.tsx:537 |
| SH-032 | Home 提示 "Show keyboard shortcuts with <trigger>" | home 页 | 展示 which-key 触发键提示 | keymap | P1 | none | src/feature-plugins/system/which-key.tsx:171, src/feature-plugins/system/which-key.tsx:581 |
| SH-033 | which-key 布局切换 dock↔overlay（ctrl+alt+shift+k），持久化 kv | ctrl+alt+shift+k | dock 贴底 / overlay 覆盖，记忆下次 | kv store | P2 | none | src/feature-plugins/system/which-key.tsx:549, src/feature-plugins/system/which-key.tsx:166 |
| SH-034 | which-key pending 预览开关（ctrl+alt+shift+p）：overlay 下按前缀键自动展开 | ctrl+alt+shift+p | 有待续序列时自动面板，持久化 | kv store | P2 | none | src/feature-plugins/system/which-key.tsx:561, src/feature-plugins/system/which-key.tsx:196 |
| SH-035 | which-key 分组导航/滚动/首尾；鼠标点 tab 切组；无绑定显示 "No reachable bindings" | ctrl+alt+方向/[ ]./p n/pgup pgdn/home end；鼠标点 tab | 切组、滚动、跳首尾；空态文案 | keymap + local | P2 | none | src/feature-plugins/system/which-key.tsx:286, src/feature-plugins/system/which-key.tsx:426, src/feature-plugins/system/which-key.tsx:458 |
| SH-036 | Help 对话框（/help 或 help.show）：标题 Help + 提示按命令面板键 + esc/enter 或点 ok 关闭 | /help / 命令 | 对话框显示，esc/enter/鼠标关闭 | local state | P0 | none | src/ui/dialog-help.tsx:6, src/ui/dialog-help.tsx:11, src/app.tsx:809 |
| SH-037 | 对话框 modal：全屏遮罩，按尺寸 medium(60)/large(88)/xlarge(116) 定宽，最大≤终端宽-2 | 打开任意 dialog | 遮罩+居中面板 | local state | P1 | none | src/ui/dialog.tsx:11, src/ui/dialog.tsx:22 |
| SH-038 | 对话框关闭：esc / ctrl+c 弹栈并回焦；点遮罩空白关闭；有选区时点击不关闭（保全复制） | esc / ctrl+c / 鼠标点遮罩 | 关闭当前对话框；有选中文本不误关 | local state | P1 | none | src/ui/dialog.tsx:105, src/ui/dialog.tsx:28, src/ui/dialog.tsx:188 |
| SH-039 | 对话框栈：replace 清旧栈压新栈，clear 全关并回焦；打开压 "modal" 模式 | dialog.replace / dialog.clear | 单层替换、全清、焦点恢复 | local state | P1 | none | src/ui/dialog.tsx:139, src/ui/dialog.tsx:150, src/ui/dialog.tsx:81 |
| SH-040 | Spinner：动画帧 ⠋⠙⠹… 80ms；动画关闭时静态 "⋯ 文案" | 加载/等待 | 有动画时有色 spinner+文案；animations_enabled=false 静态 | kv + local | P1 | none | src/component/spinner.tsx:10, src/component/spinner.tsx:12 |
| SH-041 | 注册 spinner 组件到 opentui 组件目录（若未注册） | 模块加载 | spinner 组件可用 | local state | P2 | none | src/component/register-spinner.ts:4 |
| SH-042 | Knight-Rider 扫描动画工具（帧/颜色/尾迹/非激活色） | 被流式/加载组件调用 | 生成帧与颜色渐变 | local state | P2 | none | src/ui/spinner.ts:199, src/ui/spinner.ts:272, src/ui/spinner.ts:336 |
| SH-043 | Home 双色 Logo（左 muted 右 text bold），`_ ^ ~ ,` 映射半块/阴影字符 | home | 正确渲染 "opencode" ASCII logo | theme | P1 | none | src/component/logo.tsx:6, src/logo.ts:1 |
| SH-044 | BgPulse 动态背景（GO upsell 艺术+圆环脉冲），仅 retry-action 对话框用；限 30fps | retry-action 对话框显示 | 背景动画渲染；离场恢复原 FPS | theme + renderer | P2 | rgb(真彩) | src/component/bg-pulse.tsx:71, src/component/bg-pulse.tsx:77, src/component/bg-pulse-render.ts:123 |
| SH-045 | setPreLayoutSiblingMargin 在 Yoga 布局前置兄弟间距（供消息流算滚动几何） | 布局帧 | 布局前更新 margin 使滚动几何一致 | local state | P2 | none | src/util/layout.ts:8, src/util/layout.ts:20 |
| SH-046 | 边框常量：EmptyBorder（无竖线）/ SplitBorder（仅左右 ┃ 竖线） | 组件使用 | 分割面板显示左右竖线 | local state | P2 | none | src/ui/border.ts:1, src/ui/border.ts:15 |
| SH-047 | 鼠标捕获启用/禁用：默认开，config.mouse=false 或 OPENCODE_DISABLE_MOUSE 关闭 | 配置/环境变量 | 关闭后终端鼠标不被 TUI 接管 | config + env | P1 | mouse | src/app.tsx:202, src/config/index.tsx:65, src/config/index.tsx:115 |
| SH-048 | 选中复制：mouseup 自动复制选中文本并 toast "Copied to clipboard"；实验开关下改为右键复制+按键拦截 | 鼠标选择释放 / 右键 | 有选中复制并提示；无选中不复制 | clipboard | P1 | mouse | src/app.tsx:437, src/app.tsx:1093, src/app.tsx:423 |
| SH-049 | 应用退出：app.exit / ctrl+c / ctrl+d / `<leader>q`（输入为空）写会话 epilogue | 键位/命令 | 结束渲染、输出 epilogue，`opencode -s <id>` 提示 | local state | P0 | none | src/app.tsx:827, src/app.tsx:975, test/app-lifecycle.test.tsx:63 |
| SH-050 | SIGHUP（终端挂断）销毁 renderer 并清理（清空标题、恢复监听、dispose 一次） | SIGHUP 信号 | 清理一次、标题恢复、注销监听 | process | P1 | POSIX 信号 | src/app.tsx:231, test/app-lifecycle.test.tsx:10 |
| SH-051 | 终端挂起（terminal.suspend，ctrl+z，非 win32）：suspend 后 SIGTSTP，SIGCONT 恢复 | ctrl+z | 挂起并恢复终端 | local state | P2 | suspend(posix);win32 禁用 | src/app.tsx:867, src/config/keybind.ts:223, src/config/index.tsx:90 |
| SH-052 | tui.command.execute 事件（同 workspace）分发命令 | 事件 | 执行对应命令 | event(sdk) | P2 | none | src/app.tsx:985 |
| SH-053 | tui.toast.show 事件显示 toast（title/message/variant/duration） | 事件 | toast 弹出 | event(sdk) | P2 | none | src/app.tsx:990 |
| SH-054 | tui.session.select 事件导航到指定会话 | 事件 | 切换会话 | event(sdk) | P2 | none | src/app.tsx:1000 |
| SH-055 | session.deleted 事件（当前会话）回 home + toast "The current session was deleted" | 事件 | 回 home 并提示 | event(sdk) | P2 | none | src/app.tsx:1008 |
| SH-056 | session.error 事件显示错误 toast（忽略 MessageAbortedError，5s） | 事件 | 显示错误消息 5s | event(sdk) | P0 | none | src/app.tsx:1018 |
| SH-057 | 版本更新：update-available 弹确认（可 skip 记住版本）→ 升级 → 完成 alert → 退出；失败 toast | 事件 | 询问更新；skip 后不再提示该版本；失败可见 | event(sdk) + kv | P2 | none | src/app.tsx:1031, src/app.tsx:169 |
| SH-058 | 模型/变体命令：model.list(/models)、cycle_recent(f2/shift+f2)、cycle_favorite、variant.cycle(ctrl+t)、variant.list(/variants) | 命令/键位 | 切换模型/变体；无变体时提示 "No variants available" | local state | P1 | none | src/app.tsx:629, src/app.tsx:704, src/config/keybind.ts:121, src/config/keybind.ts:132 |
| SH-059 | agent 命令：agent.list(/agents)、agent.cycle(tab)、agent.cycle.reverse(shift+tab) | 命令/键位 | 切换/循环 agent | local state | P1 | none | src/app.tsx:677, src/app.tsx:696, src/config/keybind.ts:129 |
| SH-060 | MCP 命令：mcp.list(/mcps) 打开 MCP 开关对话框 | 命令 | 打开 MCP 对话框 | local state | P1 | none | src/app.tsx:686 |
| SH-061 | provider.connect(/connect) 打开 provider 连接对话框 | 命令 | 打开 provider 列表 | local state | P1 | none | src/app.tsx:738 |
| SH-062 | status(/status) 与 debug(/debug) 信息对话框 | 命令 | 打开状态/调试对话框 | local state | P1 | none | src/app.tsx:763, src/app.tsx:772 |
| SH-063 | 主题：theme.switch(/themes)、theme.switch_mode（浅/深）、theme.mode.lock（锁定/解锁） | 命令 | 主题列表/切换深浅/锁模式 | local state | P1 | none | src/app.tsx:781, src/app.tsx:790, src/app.tsx:799 |
| SH-064 | docs.open 在浏览器打开 opencode 文档 | 命令 | 打开外部浏览器 | local state | P2 | none | src/app.tsx:818 |
| SH-065 | 工作区：workspace.copy_path 复制工作树路径（toast）、workspace.list(/workspaces，实验特性) | 命令 | 复制路径/打开工作区管理 | local state | P2 | none | src/app.tsx:595, src/app.tsx:610 |
| SH-066 | console.org.switch（/org、/orgs、/switch-org）仅在有多个可切换组织时出现 | 命令（条件） | 打开组织切换对话框 | sync store | P2 | none | src/app.tsx:748 |
| SH-067 | permission.mode 切换自动批准权限 | 命令 | 开/关自动批准 | local state | P1 | none | src/app.tsx:946 |
| SH-068 | app 级 toggle：animations / file_context / diffwrap / paste_summary / session_directory_filter | 命令 | 切换对应开关并持久化 | kv store | P2 | none | src/app.tsx:893, src/app.tsx:902, src/app.tsx:911, src/app.tsx:921, src/app.tsx:934 |
| SH-069 | app.debug / app.console / app.heap_snapshot（隐藏命令，无默认键） | 命令 | 调试面板/控制台/heap 快照 | local state | P2 | none | src/app.tsx:835, src/app.tsx:844, src/app.tsx:853 |
| SH-070 | session 操作键位：`<leader>n` 新建、`<leader>l` 列表、`<leader>g` 时间线、`<leader>c` 压缩、`<leader>q` 队列、ctrl+r 重命名、ctrl+d 删除、ctrl+b 后台、escape 中断、ctrl+f 固定、`<leader>x` 导出、`<leader>down/right/left/up` 子/父会话 | 键位 | 触发对应会话操作 | keymap | P1 | none | src/config/keybind.ts:86, src/config/keybind.ts:89, src/config/keybind.ts:93, src/config/keybind.ts:98, src/config/keybind.ts:102 |
| SH-071 | 消息滚动键位：pgup/pgdown（及 ctrl+alt+b/f）、ctrl+alt+y/e 行、ctrl+alt+u/d 半页、ctrl+g/home 首、ctrl+alt+g/end 末 | 键位 | 消息区按页/行/半页滚动，跳首尾 | keymap | P1 | none | src/config/keybind.ts:135, src/config/keybind.ts:137, src/config/keybind.ts:139, src/config/keybind.ts:141 |
| SH-072 | 输入默认键位：return 提交、shift/ctrl/alt+return 与 ctrl+j 换行、方向/选择/行首尾/删除/撤销重做/单词移动/全选、ctrl+v 粘贴、ctrl+c 清空 | 键位 | 输入编辑与提交行为 | keymap | P1 | none | src/config/keybind.ts:161, src/config/keybind.ts:163, src/config/keybind.ts:164, src/config/keybind.ts:188 |
| SH-073 | 对话框选择键位：up/ctrl+p、down/ctrl+n、pageup/pagedown、home/end、return 提交、space 切换(MCP)、esc 隐藏补全 | 键位 | 对话框/补全项导航与提交 | keymap | P1 | none | src/config/keybind.ts:202, src/config/keybind.ts:203, src/config/keybind.ts:208, src/config/keybind.ts:216 |
| SH-074 | 输入历史 previous/next（up/down） | 键位 | 上/下切换历史条目 | keymap | P1 | none | src/config/keybind.ts:199, src/config/keybind.ts:200 |
| SH-075 | 其它 leader/杂项键位：`<leader>e` 外部编辑器、`<leader>b` 侧栏、`<leader>s` 状态、`<leader>y` 复制消息、`<leader>u/r` 撤销/重做、`<leader>h` 折叠/提示、`<leader>t` 主题 | 键位 | 触发对应命令 | keymap | P1 | none | src/config/keybind.ts:77, src/config/keybind.ts:78, src/config/keybind.ts:81, src/config/keybind.ts:83, src/config/keybind.ts:146 |
| SH-076 | diff viewer 键位族：esc/q 关闭、enter/space 切换、right 展开、left 折叠、tab 切焦点、]/[ 切 hunk、n/p 切文件、b 文件树、s 单 patch、d 源、v 视图、? 帮助 | 键位（diff 打开后） | diff 视图导航与切换 | keymap | P2 | none | src/config/keybind.ts:61, src/config/keybind.ts:62, src/config/keybind.ts:66, src/config/keybind.ts:67 |
| SH-077 | 配置 schema 与校验：attention/leader_timeout/prompt/scroll_speed/scroll_acceleration/diff_style/mouse/keybinds/plugin，默认值填充，非法值抛错 | 加载配置 | 合法配置解析并补默认；非法抛错 | config | P1 | none | src/config/index.tsx:8, src/config/index.tsx:88, test/config.test.tsx:26 |
| SH-078 | 键位覆盖：未知键报错、缺省填默认；terminalSuspend=false 时禁用 suspend 并把 ctrl+z 并入 input_undo（显式 undo 保留） | 配置覆盖 | 覆盖生效；未知键抛错；无 suspend 时 ctrl+z 归撤销 | config | P1 | suspend 相关 | src/config/keybind.ts:449, src/config/keybind.ts:462, src/config/index.tsx:90, test/config.test.tsx:89 |
| SH-079 | 键位显示格式化：pgup/pgdn/del 显示别名、meta→alt、leader 显示为实际键 | 渲染快捷键 | 面板/footer 显示可读键名 | config | P2 | none | src/keymap.tsx:190, src/keymap.tsx:195, src/keymap.tsx:200 |
| SH-080 | 插件宿主生命周期：启动插件 start 失败打印错误但仍标记 ready；退出时 dispose 插件 | 启动/退出 | 插件加载错误不阻塞；退出释放插件 | plugin runtime | P2 | none | src/app.tsx:408, src/app.tsx:220 |

## 平台 / 终端依赖（单列汇总）

- **win32 / ConPTY**：启动时 `win32DisableProcessedInput`、退出时 `win32FlushInputBuffer`（src/app.tsx:214, src/app.tsx:358），属 Windows 终端预处理输入处理。
- **terminal-title**：`renderer.setTerminalTitle`（SH-017/SH-018，src/app.tsx:452）。
- **mouse**：鼠标捕获开关（SH-047）与选择复制（SH-048），src/app.tsx:202/1093。
- **suspend（POSIX, win32 禁用）**：SH-051，src/app.tsx:872。
- **SIGHUP（POSIX 信号）**：SH-050，src/app.tsx:231。
- **rgb 真彩**：BgPulse 动画在半块/真彩终端效果不同（SH-044，src/component/bg-pulse-render.ts:171）。
- **kitty keyboard 协议**：`useKittyKeyboard:{}`（src/app.tsx:199），影响组合键解析。

## 诚实边界

- **未读文件**：本域外文件（routes/session/index.tsx、prompt/index.tsx、context/*、feature-plugins/system/diff-viewer.tsx 等）未读——其用户可见语义归 SV/PR/DG/CH 等域；本域仅在 app.tsx 交叉引用处点到会话/输入/插件的接线，不展开其内部语义。
- **BgPulse 挂载点**：`BgPulse` 仅在 `component/dialog-retry-action.tsx:83` 被消费（DG 域），本域只登记其动画组件语义与平台差异，不认定为 home 背景（home 实际用静态 `Logo`）。
- **无实现项**：`help.show` / `docs.open` / 多数 toggle 无默认键位（Definitions 为 "none"），仅经命令面板/slash 触发；未臆造快捷键。
- **数据源不确定**：部分事件驱动项（SH-052～SH-057）真实载荷来自 SDK SSE 事件，本域仅据 `event.on("<name>")` 接线登记，未核事件 schema 细节。
- **测试覆盖**：`test/keymap.test.tsx` 覆盖别名与模式绑定；`test/app-lifecycle.test.tsx` 覆盖 SIGHUP 与 app.exit epilogue；`test/config.test.tsx` 覆盖配置解析/覆盖/suspend；其余启动/which-key/help 语义无直接单测（疑似测试覆盖缺口，非「测试覆盖但无实现」）。
