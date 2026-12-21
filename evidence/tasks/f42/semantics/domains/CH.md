# CH · chrome 域（侧栏 / footer / 状态栏 / 遥测 / 主题 / 语法高亮 / 宽字符 / home tips / 终端集成 / 插件）

> 基线：`opencode/packages/tui`（只读，SolidJS + @opentui）。叶 L6，2026-11-26。
> 证据路径均相对 `opencode/packages/tui/`。本域只描述 opencode 现有语义，不含 eureka 侧结论。

## 一、语义子面清单

- **侧栏框架**：固定宽 42 列 / 高 100% / 背景 `backgroundPanel` / 内容 scrollbox（主题滚动条）；>120 列自动出现，≤120 列以覆盖层 + 暗遮罩出现；subagent 会话永不显示；`<leader>b` 切换并按 kv 记忆。
- **侧栏面板（按 slot order）**：Context(100) → MCP(200) → LSP(300) → Todo(400) → Modified Files(500)；底部 footer slot。
- **侧栏标题头**：会话标题（粗体）/ 非 latest 通道显示 sessionID / workspace 名称+连接状态 / share URL。
- **侧栏底**：路径（`~` 缩写 + `:branch`）、Getting started 卡片（无付费 provider 且未 dismiss）、`• OpenCode <version>`。
- **session footer（底部状态栏）**：左目录[:branch]，右 pending 权限数 / LSP 数 / MCP 数 / `/status`；未连接时周期交替 `Get started /connect`。
- **subagent footer**：`Label (i of N)` + `tokens (pct) · $cost` + `Parent/Prev/Next` 键位提示（可点击）。
- **composer 状态行（footer 语义区）**：cwd、usage（context% · cost）或 `agents`、`commands` 键位提示；busy 时 spinner + `esc interrupt` / `esc again to interrupt`；retry 消息 + 倒计时 + attempt，可点击展开。
- **home footer**：选中目标目录[:branch]、MCP 计数 + `/status`、右侧版本号。
- **home tips**：满足显示条件时单条随机 tip，`● Tip`，高亮段，`<leader>h` 开关持久化；win32 用 undo 提示替换 suspend 提示。
- **主题**：34 个内置主题（dark/light 双变体）、plugin 主题、自定义 JSON（全局/项目/向上逐级）、自动 `system` 主题（终端 16 色推导）、模式 lock/unlock、选择持久化。
- **语法高亮**：tree-sitter 解析器清单（36 个 filetype，md/js/ts 用内置）+ 语法作用域配色规则（code/markdown/diff/status）。
- **filetype / 宽字符 / 格式化**：扩展名→语言映射；grapheme + `Bun.stringWidth` 显示宽度；货币/千分位/截断/时长格式化。
- **终端集成**：终端标题（按路由）、suspend（非 win32）、win32 Ctrl+C 控制台模式、退出前 flush、resize 重排、复制（选择复制/OSC52/原生命令）、通知与声音、图片剪贴板读取。
- **插件体系**：内置插件表、slot（single_winner/replace）、插件管理器（启用/停用/安装）、插件路由、v1 `api.command` 兼容层。

## 二、重点面逐项语义

### 2.1 侧栏（用户所说「右侧怪怪的」的对照面）

**构成顺序**（`src/routes/session/sidebar.tsx:26-100` + 各 feature 插件注册顺序）：
1. 标题头：`sidebar_title` slot（`single_winner`）默认渲染会话标题（粗体）、非 `latest` 通道追加 sessionID、有 workspace 时渲染 workspace 名称 + 连接状态图标、有 share 时渲染 share URL。
2. `sidebar_content` slot（按 order 串接）：
   - **Context**（order 100）：最后一条 `tokens.output > 0` 的 assistant 消息，tokens = input+output+reasoning+cache.read+cache.write；占 model `limit.context` 的百分比（无 limit → `0%`）；`session.cost` 以 USD 格式显示 `spent`。
   - **MCP**（order 200）：按名称排序；状态色点 + 名称 + 文本（Connected / Disabled / Needs auth / Needs client ID / failed 时显示错误文本）；条目 >2 可折叠，折叠标题追加 `(N active, M errors)`。
   - **LSP**（order 300）：每条 `id root` + 状态点（connected 绿 / 其他红）；空态按配置区分 `LSPs are disabled` / `LSPs will activate as files are read`；>2 可折叠。
   - **Todo**（order 400）：仅当存在未完成 todo 才出现；>2 可折叠；条目样式归 SV 域（`TodoItem`）。
   - **Modified Files**（order 500）：session diff 列表；文件名 `truncateLeft` 到约 `36 - 计数宽`；`+N` 绿 / `-N` 红；>2 可折叠。
3. 底部 footer（`sidebar_footer`，`single_winner`）：默认 `• OpenCode <InstallationVersion>`；上方是路径行（父目录 muted、末段高亮）与 Getting started 卡片（仅当无付费 provider 且 `dismissed_getting_started=false`；`✕` 点击写入 kv 关闭）。

**尺寸与交互**：固定 `width={42}`、`height="100%"`，padding 上下 1 / 左右 2；内容区可滚动（垂直滚动条轨道 `background`、滑块 `borderActive`）；折叠/展开与 dismiss 均为鼠标 `onMouseDown`；窄屏覆盖层为绝对定位、右对齐、全屏 `RGBA(0,0,0,70)` 暗底。

**可见性**：`session.parentID` 存在 → 恒隐藏；否则 `sidebarOpen()` 为真则显示；`sidebar="auto"` 且终端宽 >120 → 显示；否则隐藏。切换命令 `session.sidebar.toggle`（默认 `<leader>b`）写 kv `sidebar` 为 `hide`/`auto`。

### 2.2 footer / 状态栏（用户所说「下方提示不完善」的对照面）

**session footer（`src/routes/session/footer.tsx`）**：单行，左 = 当前目录 + `:branch`（`~` 缩写）；右 = 状态组，按连接态二选一：
- 未连接：每 10s 起在 `Get started /connect`（亮 5s）与空白之间切换；
- 已连接：`△ N Permission(s)`（warning，仅 >0）/ `• N LSP`（>0 绿点，否则 muted 点）/ `⊙ N MCP`（有 failed 红 ⊙，否则绿 ⊙，仅 >0）/ 固定 `/status`。

**subagent footer（`subagent-footer.tsx`）**：仅 subagent 会话显示；左侧 `Label (i of N)`（Label 从 title 的 `@x subagent` 提取并 titlecase，N = 同 parentID 兄弟数、按创建时间排序）+ `tokens (pct) · $cost`；右侧三个键位提示 `Parent/Prev/Next` + 实际快捷键（keymap 查询），hover 背景变 `backgroundElement`，点击 dispatch 命令；底边左侧 1 列分隔线，背景 `backgroundPanel`。

**composer 状态行（`src/component/prompt/index.tsx:1510-1687`）**：idle 时左 = 会话目录（或插件 `hint`），右 = 有 usage 则 `tokens (pct) · $cost` 否则 `<键> agents`，并固定 `<键> commands`；shell 模式显示 `esc exit shell mode`；busy 时 spinner（动画关闭 → `[⋯]`）+ 右端 `esc interrupt`，已按一次变为 `esc again to interrupt`（primary 色）；retry 时显示错误消息（>80 截断，>120 可点击打开对话框）+ `[retrying in Xs attempt #N]`；workspace 创建/移动、`(new working copy)` 各占位。

## 三、item 表

| id | semantic | trigger | expected | data_source | priority | platform | evidence |
|---|---|---|---|---|---|---|---|
| CH-001 | 会话侧栏容器固定 42 列、满高、面板底色、水平内边距 2 | 进入 session 路由且侧栏可见 | 右侧固定 42 列面板，内容不溢出到主区 | local state | P0 | none | src/routes/session/sidebar.tsx:28-38 |
| CH-002 | 侧栏自动显示规则：宽 >120 时默认出现，subagent 会话恒不显示 | resize / 进入会话 | `session.parentID` 存在时不出现；>120 列自动出现，否则需手动打开 | sync store + local state + 终端尺寸 | P0 | none | src/routes/session/index.tsx:263-269 |
| CH-003 | 侧栏手动开关并记忆 | `session.sidebar.toggle`（默认 `<leader>b`） | 在 hide/auto 间切换，当前会话立即显隐，kv `sidebar` 持久化 | local state + kv | P0 | none | src/routes/session/index.tsx:666-677; src/config/keybind.ts:81 |
| CH-004 | 窄终端下侧栏以覆盖层出现并压暗背景 | 宽 ≤120 且手动打开侧栏 | 侧栏贴右覆盖主区，其余区域 70 alpha 黑遮罩 | local state | P1 | none | src/routes/session/index.tsx:1324-1340 |
| CH-005 | 侧栏内容独立滚动，滚动条使用主题色 | 侧栏内容超出高度 / 滚轮 | 仅侧栏滚动，轨道 background、滑块 borderActive，滚动加速按配置 | local state + config | P0 | mouse | src/routes/session/sidebar.tsx:38-47; src/util/scroll.ts:18-27 |
| CH-006 | 侧栏标题头显示会话标题与附加身份信息 | 侧栏可见 | 标题粗体；非 latest 通道显示 sessionID；有 workspace 显示名称+状态；有 share 显示 URL | sync store | P0 | none | src/routes/session/sidebar.tsx:49-84 |
| CH-007 | 侧栏底部默认品牌行显示版本号 | 侧栏可见（无插件替换） | `• OpenCode <version>` | local state | P2 | none | src/routes/session/sidebar.tsx:89-99 |
| CH-008 | 无付费 provider 时侧栏显示 Getting started 卡片，可关闭 | 侧栏可见且全部 provider 无计价模型/未连接 | 卡片文案 + `/connect` 提示；点 `✕` 后不再出现（kv） | kv + provider store | P1 | mouse | src/feature-plugins/sidebar/footer.tsx:12-18,34-65 |
| CH-009 | 侧栏底部显示当前目录与 git 分支 | 侧栏可见 | `~` 缩写路径 + `:branch`；父段 muted、末段高亮 | sync store + vcs | P1 | none | src/feature-plugins/sidebar/footer.tsx:19-30,67-70 |
| CH-010 | Context 面板显示 token 总量、上下文占用百分比与累计花费 | 侧栏可见 | 无 assistant 用量时显示 `0 tokens` / `0% used` / `$0.00 spent`；有则显示真实值 | sync store（消息 tokens、session.cost、模型 context limit） | P0 | none | src/feature-plugins/sidebar/context.tsx:13-46 |
| CH-011 | MCP 面板显示每个服务器的连接状态，可折叠并汇总 | 侧栏可见且 MCP 列表非空 | 状态点颜色区分 connected/failed/disabled/needs_auth/needs_client_registration；>2 条可折叠；折叠时 `(N active, M errors)` | sync store（mcp） | P1 | mouse | src/feature-plugins/sidebar/mcp.tsx:10-78 |
| CH-012 | LSP 面板显示已连接语言服务器与空态说明 | 侧栏可见 | 每条 `id root` + 状态点；空态区分 disabled / will activate as files are read；>2 可折叠 | sync store（lsp）+ config | P1 | mouse | src/feature-plugins/sidebar/lsp.tsx:10-44 |
| CH-013 | Todo 面板显示未完成待办 | 存在未完成 todo | 仅未全完成时出现；>2 可折叠；条目为状态图标 + 文本 | sync store（todo） | P1 | mouse | src/feature-plugins/sidebar/todo.tsx:11-27 |
| CH-014 | Modified Files 面板列出本会话改动文件与增删行数 | 侧栏可见且 diff 非空 | 文件名左截断适配 42 列；`+N` 绿 / `-N` 红；>2 可折叠 | sync store（session_diff） | P0 | mouse | src/feature-plugins/sidebar/files.tsx:17-49 |
| CH-015 | 空信息面板不占位 | 面板无数据 | Modified Files / MCP / Todo 无内容时整块隐藏；Context / LSP 始终显示 | local state | P2 | none | src/feature-plugins/sidebar/files.tsx:20; mcp.tsx:30; todo.tsx:15 |
| CH-016 | 侧栏面板顺序由插件 slot order 决定 | 启动加载内置插件 | 顺序 Context(100) → MCP(200) → LSP(300) → Todo(400) → Files(500)；插件可插入/替换 | local state | P2 | none | src/feature-plugins/sidebar/context.tsx:50-54; mcp.tsx:82-85; lsp.tsx:50-53; todo.tsx:34-37; files.tsx:55-58 |
| CH-017 | 底部状态栏左侧显示目录与分支 | session 路由常驻 | `~` 缩写目录 + `:branch` | sync store + vcs | P0 | none | src/routes/session/footer.tsx:52-54; src/context/directory.ts:7-16 |
| CH-018 | 底部状态栏显示待处理权限数 | 存在 pending permission | `△ N Permission(s)` warning 色，N>1 用复数 | sync store（permission） | P0 | none | src/routes/session/footer.tsx:16-19,63-68 |
| CH-019 | 底部状态栏显示 LSP 数量与有/无状态 | 已连接 | `• N LSP`；N>0 绿点否则 muted 点 | sync store（lsp） | P0 | none | src/routes/session/footer.tsx:15,69-71 |
| CH-020 | 底部状态栏显示 MCP 数量、错误标记与 /status 提示 | 已连接且 MCP>0 | `⊙ N MCP`（failed 时红 ⊙），固定 `/status` | sync store（mcp） | P0 | none | src/routes/session/footer.tsx:13-14,72-85 |
| CH-021 | 未连接时底部周期提示连接入口 | 未连接（10s 后起） | 每 5s 亮 / 10s 灭交替显示 `Get started /connect` | local state | P2 | none | src/routes/session/footer.tsx:27-50,56-61 |
| CH-022 | subagent 底部显示身份与兄弟序号 | 当前会话有 parentID | `Label (i of N)`，Label 来自 title `@x subagent` 并 titlecase | sync store（session/messages） | P1 | none | src/routes/session/subagent-footer.tsx:17-31,80-87 |
| CH-023 | subagent 底部显示上下文用量与花费 | 存在带 output 的 assistant 消息 | `tokens (pct) · $cost`，无 context limit 时只显示 tokens | sync store | P1 | none | src/routes/session/subagent-footer.tsx:33-55,88-94 |
| CH-024 | subagent 底部提供 Parent/Prev/Next 键位提示 | subagent 会话 | 显示命令名 + 实际快捷键；hover 高亮、点击触发 | local state + keymap | P0 | mouse | src/routes/session/subagent-footer.tsx:59-61,96-127 |
| CH-025 | composer 状态行 idle 显示 cwd 与键位/用量提示 | 输入框 idle | 左 cwd；右 `tokens (pct) · $cost` 或 `<键> agents`，并显示 `<键> commands` | local state + sync store | P0 | none | src/component/prompt/index.tsx:1642-1678 |
| CH-026 | busy/retry 时状态行显示 spinner、esc 中断与重试信息 | 会话 status != idle | spinner（动画关 → `[⋯]`）；`esc interrupt`→`esc again to interrupt`；retry 显示消息+倒计时+attempt，长消息可点击展开 | sync store（session_status） | P0 | none | src/component/prompt/index.tsx:1510-1590; src/config/keybind.ts:146 |
| CH-027 | shell 模式状态行提示退出方式 | composer 处于 shell 模式 | `esc exit shell mode`；编辑器中转文件标签按状态着色 | local state | P1 | none | src/component/prompt/index.tsx:1652-1658,1679-1684 |
| CH-028 | home 底部显示选中目标目录与分支 | home 路由且已选目标（非 new） | `~` 缩写目录 + `:branch` | local state + vcs | P1 | none | src/feature-plugins/home/footer.tsx:10-25,76 |
| CH-029 | home 底部显示 MCP 计数与版本 | home 路由 | MCP>0 时 `⊙ N MCP  /status`；右侧版本号 | sync store + local state | P2 | none | src/feature-plugins/home/footer.tsx:27-62,76-79 |
| CH-030 | home tips 的显示条件与居中窄栏布局 | home 路由 | maxWidth 75、居中；会话数>0 或已连接且未隐藏才显示 | local state（session count、provider、kv） | P1 | none | src/feature-plugins/home/tips.tsx:26-52 |
| CH-031 | tips 单条随机展示并高亮关键字 | tips 显示 | 每次挂载随机一条且稳定；`● Tip` warning 色，`{highlight}` 段用 text 色 | local state | P1 | none | src/feature-plugins/home/tips-view.tsx:99,135-161 |
| CH-032 | tips 可开关并持久化 | `tips.toggle`（默认 `<leader>h`） | 立即隐藏/显示 home tips，kv `tips_hidden` 记忆 | kv | P2 | none | src/feature-plugins/home/tips.tsx:10-24; src/config/keybind.ts:225 |
| CH-033 | 无 provider 时固定显示连接提示，win32 替换 suspend 提示 | tips 显示 | 无付费模型 → `Run /connect to add an AI provider`；win32 用 undo 提示替代 suspend 提示 | local state + process.platform | P2 | win32 | src/feature-plugins/home/tips-view.tsx:71-72,136-142,285-287 |
| CH-034 | 内置主题库可切换（34 个，各含 dark/light 变体） | 主题选择/`system` 生成 | 默认 `opencode`；全部内置主题均含 dark 与 light 两套色值 | local state（DEFAULT_THEMES） | P2 | none | src/theme/index.ts:130-164 |
| CH-035 | 主题选择持久化且配置可覆盖 | 选择主题 / 配置 `theme` | kv `theme` 记忆；配置存在时以配置为准；无有效主题回落 `opencode` | kv + config | P1 | none | src/context/theme.tsx:114-130,256-267,293-298 |
| CH-036 | 依据终端背景亮度自动判定 dark/light 并生成 system 主题 | 启动 / 终端配色变化 | 背景亮度 >0.5 → light；`system` 主题由 16 色调色板推导，无调色板时回落 opencode | renderer palette | P2 | truecolor | src/theme/index.ts:353-358,360-469; src/context/theme.tsx:155-179 |
| CH-037 | 主题模式可锁定/解锁 | `theme.mode.lock` / `theme.switch_mode` | 锁定后忽略终端模式上报；kv `theme_mode_lock` 记忆 | kv + renderer 事件 | P2 | none | src/context/theme.tsx:202-225,288-292 |
| CH-038 | 自定义主题从全局与项目 themes 目录发现，项目覆盖全局 | 启动 / SIGUSR2 刷新 | 扫描 `~/.config/opencode/themes` 与逐级 `.opencode/themes`，同名后目录覆盖 | 文件系统 | P2 | none | src/context/theme.tsx:37-61,236-246; test/theme.test.ts:71-81 |
| CH-039 | 插件可注册主题，重名保留首个 | 插件 `theme.add/upsert` | 无 `theme` 对象的条目被拒；同名 add 返回 false 且不覆盖 | plugin API | P2 | none | src/theme/index.ts:215-239; test/theme.test.ts:9-37 |
| CH-040 | 主题颜色解析：透明背景、引用/循环检测、选中前景对比、菜单底色回退 | 解析主题 | `transparent`/`none` → alpha 0；引用可跨 defs；循环抛错；无 `selectedListItemText` 时用对比色/背景；无 `backgroundMenu` 时用 `backgroundElement` | local state | P1 | none | src/theme/index.ts:95-111,241-299 |
| CH-041 | 思考中内容降低不透明度 | 渲染 reasoning/thinking 文本 | 使用 subtle syntax，前景 alpha = thinkingOpacity（默认 0.6） | local state | P2 | truecolor | src/theme/index.ts:291-292,560-584 |
| CH-042 | 主题切换命令与模式切换命令 | `theme.switch`（默认 `<leader>t`）/ `theme.switch_mode` / `theme.mode.lock` | 打开主题列表；切换 dark/light；锁定模式 | keymap + config | P1 | none | src/config/keybind.ts:78-80; src/app.tsx:783-805 |
| CH-043 | 语法作用域配色覆盖代码、markdown、diff 与状态 | 渲染带高亮的文本 | 关键字斜体、类型粗斜体、注释斜体、markdown 各级标题粗体、链接下划线、diff.plus/minus/delta 带底色 | local state（SyntaxStyle） | P1 | truecolor | src/theme/index.ts:586-1088 |
| CH-044 | 语法高亮支持的 filetype 清单（36 个，md/js/ts 用内置解析器） | 渲染代码块 | 未知 filetype 不高亮；已列出的 filetype 使用对应 wasm 解析器与查询 | local state | P1 | none | src/parsers-config.ts:1-386 |
| CH-045 | 非内置解析器在运行时从网络下载 wasm 与查询 | 首次渲染某语言代码块 | 需要网络；失败时该语言退化为未高亮（无本地缓存语义） | 网络 | P2 | none | src/parsers-config.ts:6-385 |
| CH-046 | 文件名映射到展示用语言，tsx/js 归一为 typescript | 渲染文件标题/代码块 | `.tsx/.js/.jsx` → typescript；未知扩展名 → undefined；空文件名 → none | local state | P1 | none | src/util/filetype.ts:3-130 |
| CH-047 | 无扩展名/未知扩展名的兜底 | 空或未知文件名 | 返回 `none`，不猜测语言 | local state | P2 | none | src/util/filetype.ts:125-129; test/util/filetype.test.ts:12-15 |
| CH-048 | 显示宽度按 grapheme 与真实终端宽度计算 | 计算光标/提及/截断位置 | emoji/组合字符/宽字符按显示宽度计，换行计 1；不按 UTF-16 长度 | local state | P1 | none | src/prompt/display.ts:1-47 |
| CH-049 | 数字与货币格式化（K/M、USD） | 显示 tokens/花费 | ≥1e6 → `x.yM`，≥1e3 → `x.yK`；花费 `$x.xx` | local state | P1 | none | src/util/locale.ts:30-37; src/feature-plugins/sidebar/context.tsx:8-11 |
| CH-050 | 文本截断样式（左截断/中间截断带省略号） | 侧栏文件名 / 长标题 | 超长时保留尾部或首尾，插 `…` | local state | P2 | none | src/util/locale.ts:61-79 |
| CH-051 | 重试/时长的人类可读格式 | 显示 retry 倒计时 | <60s → `Ns`，分钟/小时/天按档位格式化，0 返回空 | local state | P2 | none | src/util/format.ts:1-20 |
| CH-052 | 终端标题随路由变化并在退出时清空 | 进入 home/session/plugin 路由 | home 或默认标题 → `OpenCode`；会话有标题 → `OC | <截到 40 字符>`；插件 → `OC | <id>`；destroy 前先清空 | sync store + local state | P0 | none | src/app.tsx:452-476; src/util/renderer.ts:3-7 |
| CH-053 | 终端标题可禁用并持久化 | `terminal.title.toggle` / 环境 flag | 禁用后清空标题；kv `terminal_title_enabled` 记忆；`OPENCODE_DISABLE_TERMINAL_TITLE` 全局关闭 | kv + env | P2 | none | src/app.tsx:447,880-891 |
| CH-054 | suspend 终端并返回 shell | `ctrl+z`（默认） | `renderer.suspend()` 后发 SIGTSTP，收到 SIGCONT 恢复；win32 下命令禁用 | keymap + 进程信号 | P2 | linux/darwin | src/app.tsx:867-878; src/config/keybind.ts:223 |
| CH-055 | win32 下 Ctrl+C 作为输入而非 CTRL_C_EVENT | 启动时 | 清除 stdin 的 `ENABLE_PROCESSED_INPUT`，保证 Ctrl+C 可被应用捕获 | 平台 API | P1 | win32/ConPTY | src/app.tsx:214; src/terminal-win32.ts:30-42,69-129 |
| CH-056 | 退出时丢弃排队输入并输出错误/尾声 | 退出 app | `win32FlushInputBuffer()`；reason 写 stderr，epilogue 写 stdout | 平台 API + 进程 | P2 | win32 | src/app.tsx:357-362; src/terminal-win32.ts:47-54 |
| CH-057 | 终端 resize 时整体重排（根尺寸、侧栏阈值、diff 布局） | 终端尺寸变化 | 根容器取当前宽高；宽 >120 侧栏自动显示、diff 用 split，≤120 用 unified | 终端尺寸 | P0 | none | src/app.tsx:369,1089-1090; src/routes/session/index.tsx:263-271,2397,2451 |
| CH-058 | 鼠标选择文本可复制到剪贴板并提示 | 选择后松开鼠标 / 右键 / 选择态 `ctrl+c` | 复制成功 toast `Copied to clipboard` 并清除选择；无选择时右键不拦截 | renderer selection + clipboard | P1 | mouse | src/app.tsx:1093-1105; src/util/selection.ts:26-77 |
| CH-059 | 复制写入使用 OSC52 + 平台原生命令，失败静默回退 | 复制任意文本 | 非 TTY 不写 OSC52；tmux/screen 用 DCS 包裹；无原生命令时回落 clipboardy | 平台命令 | P2 | linux/darwin/win32 | src/clipboard.ts:23-27,76-123 |
| CH-060 | 从系统剪贴板读取图片用于粘贴 | 粘贴图片 | macOS 走 osascript、win32/WSL 走 PowerShell、linux 走 wl-paste/xclip，失败回落文本剪贴板 | 平台命令 | P2 | linux/darwin/win32 | src/clipboard.ts:29-74 |
| CH-061 | 需要输入/会话结束/出错时发送系统通知并去重 | `question.asked` / `permission.asked` / `session.status` idle / `session.error` | 主会话窗口失焦才通知、subagent 仅声音；同一请求去重；abort → `Session aborted`，SSE 超时 → `Model stopped responding` | sdk SSE event | P2 | none | src/feature-plugins/system/notifications.ts:9-87; test/cli/cmd/tui/notifications.test.ts:100-266 |
| CH-062 | 通知声音使用内置声音包，可注册/切换声音包与音量 | 触发通知 | 内置包含 default/question/permission/error/done/subagent_done；音量钳制 0–1；可见性可按 focused/blurred 跳过 | 本地音频 | P2 | 音频设备 | src/attention.ts:41-58,83-112,151-251; src/audio.ts:7-53 |
| CH-063 | 内置插件清单（12 个）按固定顺序加载 | 启动 | HomeFooter/HomeTips/Sidebar*/Notifications/PluginManager/WhichKey/DiffViewer | local state | P2 | none | src/feature-plugins/builtins.ts:21-35 |
| CH-064 | 插件 slot 体系（single_winner/replace）与插件错误隔离 | 插件注册 slot / 渲染 | 同名 slot 单赢家或替换；插件渲染异常只记日志不炸整屏 | plugin runtime | P2 | none | src/plugin/slots.tsx:25-64; src/routes/session/sidebar.tsx:49-55; src/app.tsx:1124-1127 |
| CH-065 | 插件管理器列出插件状态并可启用/停用 | `plugins.list` | 分类 Internal/External，状态 active/inactive/disabled；选中或 action 切换；失败 toast | plugin runtime | P2 | none | src/feature-plugins/system/plugins.tsx:135-232,238-262 |
| CH-066 | 插件安装对话框支持 npm 包名与 local/global 作用域 | `plugins.install` | tab 切换作用域；安装成功/失败/无 TUI 目标分别 toast | plugin runtime | P2 | none | src/feature-plugins/system/plugins.tsx:38-133 |
| CH-067 | 插件可注册路由，缺失路由有回退页 | 导航到 plugin 路由 | 已注册则渲染插件视图；未注册显示缺失页并可回 home | plugin runtime | P2 | none | src/plugin/api.ts:11-38; src/app.tsx:1079-1085 |
| CH-068 | v1 `api.command` 兼容层带弃用告警 | 旧插件调用 `api.command.*` | 每次 API 首次调用打印一次弃用提示，并桥接到 keymap | plugin API | P2 | none | src/plugin/command-shim.ts:43-108 |
| CH-069 | UI 偏好状态持久化到 state 目录并原子写 | 任意 kv.set | 写入 `kv.json`（文件锁 + 临时文件 rename），重启保留；读写失败仅记日志 | 文件系统 | P2 | none | src/context/kv.tsx:10-66; src/util/persistence.ts:22-32 |
| CH-070 | 启动/退出错误以可读文本呈现（配置/模型建议/避免空对象） | 启动失败 / 命令失败 | 配置错误带路径与逐项 issue；模型不存在给出建议与 `opencode models` 指引；不输出裸 `{}` | 错误对象 | P1 | none | src/util/error.ts:5-76,97-145 |
| CH-071 | 系统与终端描述字符串 | 状态/调试对话框 | `Windows 10.x (x64)` 形式；终端取 `TERM_PROGRAM`/`TERM` 并标注 tmux/screen | 环境变量 | P2 | none | src/util/system.ts:3-20 |
| CH-072 | 路径按 cwd 相对化、home 缩写 | 显示目录/路径 | 项目内显示相对路径；项目外显示 `~/...`；不可缩写时原样 | local state | P1 | none | src/context/path-format.tsx:6-23; src/runtime.tsx:3-9 |
| CH-073 | 滚动加速与自定义滚动速度 | 滚轮滚动 | `scroll_acceleration.enabled` → macOS 加速；`scroll_speed` → 固定速度；默认 3 | config | P2 | mouse | src/util/scroll.ts:1-27 |
| CH-074 | 布局前置的兄弟间距计算，保证滚动几何与渲染帧一致 | diff 视图等使用滚动容器的面板 | 在 Yoga 布局前按上一兄弟设置 marginTop | local state | P2 | none | src/util/layout.ts:8-25 |

## 四、平台/终端依赖

- `win32 / ConPTY`：Ctrl+C 控制台模式改写（CH-055/056）；suspend 命令在 win32 禁用（CH-054）；tips 的 undo/suspend 替换（CH-033）；剪贴板走 PowerShell（CH-059/060）。
- `mouse`：侧栏折叠、Getting started 关闭、subagent footer 按钮、复制选择（CH-005/008/011-014/024/058）。
- `truecolor / 256 色`：主题与语法配色（CH-036/041/043）；透明背景依赖终端 alpha。
- `linux/darwin`：原生剪贴板命令与 OSC52、suspend 信号（CH-054/059/060）。
- `音频设备`：通知声音（CH-062）。
- 网络：tree-sitter wasm/查询运行时下载（CH-045）。

## 五、诚实边界

- `win32InstallCtrlCGuard`（含 100ms 轮询兜底）在 `src/terminal-win32.ts` 内导出，但 `packages/tui/src` 内未见调用点；实际启用点可能在 tui 包外（CLI 入口），**未确认**。已确认接线的是 `win32DisableProcessedInput`（app.tsx:214）与 `win32FlushInputBuffer`（app.tsx:358）。
- 主题资产只抽读 `opencode.json` 与 `nord.json` 两个 + 目录清单确认 34 个文件名；其余主题 JSON 仅据 `DEFAULT_THEMES` 导入表确认存在，未逐个通读。
- `parsers-config.ts` 只记录「36 个 filetype 的解析器/查询来源」这一语义，未逐条核对每个 wasm 版本可用性。
- 优先级口径：契约 §五 将「终端标题」列在 P2；本叶派发指令明确要求 `terminal title/resize` 覆盖到 P0，故 CH-052/CH-057 记 P0（resize 亦属「打开即见正确布局」）。这是唯一一处与契约 P2 列表的字面不一致，特此标出供中层裁决。
- footer 的「键位提示」分布在三处：session footer（仅 `/status`）、subagent footer（Parent/Prev/Next）、composer 状态行（agents/commands/esc）。opencode 没有一条常驻的全局键位提示条——这是与「下方提示不完善」直接相关的结构性事实。
- 主题列表对话框、状态对话框本体归 DG 域，本域只记触发命令与主题数据面。
