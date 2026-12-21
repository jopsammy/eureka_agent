# eureka 侧能力基线（EC）· 模块16_TUI终端面

> 前缀 `EC`，冻结于 `_CONTRACT.md` §三（L8 产出，非 opencode item）。
> 性质 = **现状对照组**：只记录模块16当前**真实具备**的能力与可见行为（不做产品代码、不跑 dev/核/桥/cargo）。
> 证据一律相对 `modules/模块16_TUI终端面/`，形如 `src/ui/layout.rs:212`。
> 纪律：不把「注释/测试声称」当「已实现」；半实现/未实现显式写 `current_behavior`。
> 证据状态：本基线为 **静态阅读** 结论，未在任何真实终端/桥/核上活测。

## 语义子面（本域一览）

1. 启动与终端生命周期（raw mode / alternate screen / 粘贴模式 / 退出恢复）
2. 渲染循环与刷新（`run_loop` 节奏、tick 内容、resize）
3. 会话视图 / 流式上屏（transcript 追加、delta/tool/terminal/thinking 适配）
4. 滚动与跟随（键盘滚动、follow/manual、鼠标）
5. 右侧栏（cluster 面板：宽度/空态/截断/选择/滚动）
6. footer / 状态栏（字段、键位提示、pending 提示、modal 提示、spinner）
7. composer（编辑操作、历史、IME、换行、提交）
8. slash 命令
9. 对话框 / modal（info / confirm / 裁决问题框 / reveal）
10. 决策与权限（pending 检测、问题框、a/d/r、reply 通道、root/spawned 门）
11. 会话生命周期（建会话 / 发 prompt / 列表 / 切换 / retarget）
12. 错误与连接状态可见性
13. Surface 回传与模式判定
14. 门控 stub（未实现但有占位）
15. 宽字符 / CJK 处理
16. 测试覆盖线索

## 能力表

| id | capability | trigger | current_behavior | module16_evidence | notes |
|---|---|---|---|---|---|
| EC-001 | 启动进入终端（raw mode + alternate screen + 隐藏光标）与启动 banner | 进程启动（非 `--version`） | `run_terminal` 开 raw mode、进 alternate screen、隐藏光标；`run()` 先 `push_banner()` 在 transcript 首行写 `[banner] <mode_label>`；`--version`/`-V` 仅打印版本退出 | `src/main.rs:12-19`; `src/ui/layout.rs:182-190`; `src/app.rs:78-81`; `src/app.rs:301` | banner 用文本行而非独立标题块 |
| EC-002 | 主渲染循环节奏 | 常驻循环 | 每轮先 `terminal.draw(render_ui)`，再 `app.tick()`，再 `event::poll(50ms)` 阻塞等待；有事件时排空队列后立即重绘。无事件时约每 50ms 重绘一次（poll 驱动，非定时器） | `src/ui/layout.rs:205-238`; `src/app.rs:36-65` | 刷新由 poll 超时驱动；tick 内含 SSE 排空、scroll tick、surface poll |
| EC-003 | 终端尺寸变化 | 终端 resize | 无 `Event::Resize` 分支；`render_ui` 每帧读 `frame.area()`，借 ratatui draw 隐式适配新尺寸 | `src/ui/layout.rs:51`; `src/ui/layout.rs:258-269` | 无显式 resize 事件处理；布局每次全量重算 |
| EC-004 | 退出与终端恢复 | `Ctrl-C` / `Esc` / `/quit` | `Ctrl-C` 与 `Esc` 调 `app.quit()`；`/quit`(/exit/q) 同样置 `running=false`；`run_terminal` 无条件 disable raw mode + 关粘贴 + LeaveAlternateScreen + 显示光标 | `src/ui/layout.rs:275-278`; `src/ui/layout.rs:322`; `src/ui/layout.rs:197-200`; `src/app.rs:231` | `Esc` 在无 modal/pending 时才退出；否则先关 modal |
| EC-005 | 括号粘贴控制序列 | 进入/退出终端 | 进入时发 `EnableBracketedPaste`，退出时发 `DisableBracketedPaste` | `src/ui/layout.rs:187`; `src/ui/layout.rs:199`; `src/ui/layout.rs:247-254` | — |
| EC-006 | 三区垂直布局 | 每帧 | 垂直切分：transcript（Min 1）/ composer（Length=composer_h）/ status（Length=1） | `src/ui/layout.rs:53-66` | transcript 区带 `Block::bordered()` 标题 |
| EC-007 | composer 高度自适应 | 编辑内容含换行 | 高度 = `composer.text().lines().count().clamp(1,5)`，最多 5 行 | `src/ui/layout.rs:54` | 仅按逻辑换行计数；不按显示宽度换行估算高度 |
| EC-008 | 右侧 cluster 面板出现与宽度 | cluster 非空 | 集群为空时 transcript 满宽；非空时水平切分：[Min 20, **固定 Length 28**]，右栏 `Block::bordered().title("cluster")` | `src/ui/layout.rs:70-78`; `src/ui/layout.rs:96-109` | 宽度写死 28，不随终端宽度自适应，窄终端可能挤压左栏 |
| EC-009 | transcript 追加逻辑行 | 事件适配后 | `push_text` 每条追加一个 `TranscriptLine`（逻辑行，渲染期才换行） | `src/ui/transcript.rs:20-24` | 仅追加，无更新/替换单行 API |
| EC-010 | 流式 delta 上屏 | SSE `part.text.delta` / G07 delta | **每收到一个 delta 帧就 `push_text` 追加一条新逻辑行**；不按 message_id/part_id 聚合、不原地增长同一行 | `src/bridge/event_adapter.rs:80-82`; `src/bridge/event_adapter.rs:174-199` | 测试固化：1 帧→1 行、2 帧→2 行（`event_adapter.rs:320-334`,`386-399`）。**非真增量同屏**，是逐帧新行 |
| EC-011 | 工具事件行 | tool 类事件 | 归一为 `[tool] <name> <state>`（state 取 state/status/phase，空则不显示） | `src/bridge/event_adapter.rs:207-209`; `src/bridge/event_adapter.rs:240-254` | 无调用参数（input.command）展示 |
| EC-012 | 终止事务行 | terminal 投影 / 含 transaction_id+state | 渲染 `[terminal] state=.. cause=.. error_code=.. txn=..` | `src/bridge/event_adapter.rs:167-172`; `src/bridge/event_adapter.rs:223-238` | — |
| EC-013 | 推理事件行 | thinking/reasoning 事件 | 渲染 `[thinking] <text>` | `src/bridge/event_adapter.rs:210-212`; `src/bridge/event_adapter.rs:256-262` | — |
| EC-014 | 非 JSON 载荷兜底 | 无法解析为 JSON 的帧 | 以事件名前缀渲染 `[<event>] <raw>`，不 panic | `src/bridge/event_adapter.rs:67-79` | — |
| EC-015 | CJK/宽字符渲染 | 任意文本渲染 | 以 `unicode_width` 计算显示宽度；换行不拆宽字符；超宽单字符独占一行不丢弃 | `src/ui/cjk.rs:6-60`; `src/ui/transcript.rs:46-68` | 依赖 `unicode-width 0.2.3`（`Cargo.toml:22`） |
| EC-016 | 虚拟滚动窗口 | follow / manual | follow=true → `tail_window` 取尾部；manual → `window(offset)` 从 offset 起逐逻辑行换行填充可见高度；只换行可见切片 | `src/ui/transcript.rs:38-89`; `src/ui/layout.rs:87-93` | O(可见)，不每帧重排全史 |
| EC-017 | 键盘滚动 | `↑`/`↓`(1)、`PgUp`/`PgDn`(10)、`Home`、`End` | Up/Down 步 1，PageUp/Down 步 10，Home→顶部，End→`jump_bottom`（**重新开启 follow**）；Up/Down/Page 均置 follow=false | `src/ui/layout.rs:323-328`; `src/ui/scroll.rs:24-45` | 无「到底但保持 manual」键；End 即回到 FOLLOW |
| EC-018 | 鼠标滚动 | 鼠标滚轮/点击 | **未实现**：`handle_event` 只处理 `Paste` 与 `Key`；未调用 `EnableMouseCapture` | `src/ui/layout.rs:258-269`; `src/ui/layout.rs:182-190` | 无任何鼠标语义 |
| EC-019 | cluster 树构建 | session.created/updated 帧 | 按 (id,parent,label) 去重、父缺失/自指→root、子按 id 排序、pre-order 展平、成环从最小 id 进入、防死循环 | `src/ui/cluster_tree.rs:58-164`; `src/bridge/event_adapter.rs:87-113` | 数据仅来自 SSE session 帧；`session_children()` 定义但**未被调用** |
| EC-020 | cluster 面板渲染 | 每帧 | 每节点一行，按 depth 缩进 2 空格；label 空则回退 id；只读、无选择高亮、无独立滚动（Paragraph 直接裁剪超出高度） | `src/ui/cluster_tree.rs:116-128`; `src/ui/layout.rs:96-109` | 无选中态/无键盘进入树/无滚动条 |
| EC-021 | 状态栏字段 | 每帧（无 modal/pending 时） | `title \| mode_label \| permission_label \| FOLLOW/MANUAL off=offset lines=N cluster:N \| Ctrl-C quit` | `src/ui/layout.rs:126-138` | 无 token/成本/模型/连接状态字段 |
| EC-022 | 待裁决提示 | 存在 pending | 状态栏显示 `裁决待处理[<kind>]: <summary> \| a:allow、d:deny、r:dismiss` | `src/ui/layout.rs:121-126` | — |
| EC-023 | modal 消息显示方式 | modal.visible | **仅作为状态栏一行文本**（` <message> `），**无居中弹框渲染** | `src/ui/layout.rs:118-120`; `src/ui/modal.rs:34-39` | 与「问题框」不同：modal 无 Clear/Block 覆盖层 |
| EC-024 | 权限状态标签 | 无 | `permission_label` 初始为 `权限: 无需审批`，运行中**从不在事件路径更新** | `src/ui/layout.rs:39`; `src/ui/modal.rs:122-130` | 5 种权限文本已定义（NotRequired/Pending/Allowed/Denied/Unavailable），仅默认值被使用 |
| EC-025 | 等待 / spinner | 等待模型回复时 | **无 spinner、无「正在思考」指示**；状态栏格式固定字符串 | `src/ui/layout.rs:126-138` | 用户无法从 UI 区分「已发送在等」与「空闲」 |
| EC-026 | 字符输入 | 可打印键 | `on_char`→`composer.insert_char`，**仅在缓冲区尾部追加**（无光标概念） | `src/ui/layout.rs:333`; `src/app.rs:140-142`; `src/ui/composer.rs:33-35` | 无中间插入 |
| EC-027 | 退格 | `Backspace` | 仅 `buffer.pop()` 删除**最后一个字符**；不删 IME preedit | `src/ui/layout.rs:330-332`; `src/ui/composer.rs:43-45` | 无 Delete 键、无按词删除 |
| EC-028 | 多行粘贴 | `Event::Paste` | 粘贴文本换行归一（`\r\n`/`\r`→`\n`）后整段追加；不自动提交 | `src/ui/layout.rs:261`; `src/app.rs:148-150`; `src/ui/composer.rs:48-50`,`140-155` | 大文本完整保留（仅显示截断） |
| EC-029 | 提交输入 | `Enter` | `submit_current_line`→`composer.submit()`（trim，空则忽略并记历史）→ `/` 开头走命令，否则 `send_prompt` | `src/ui/layout.rs:329`; `src/app.rs:154-161`; `src/ui/composer.rs:65-74` | 提交即清空缓冲区；提交内容原样入历史 |
| EC-030 | 清空输入 | `/clear`(/cls) | `Intent::Clear`→`composer.clear()` | `src/ui/command.rs:128-132`,`150`; `src/app.rs:232` | — |
| EC-031 | 逻辑 IME 状态机 | 无（未接线） | composer 实现 ime_begin/push/commit/cancel 与 preedit 显示拼接，但**事件循环从不调用**这些方法 | `src/ui/composer.rs:100-136`; `src/ui/composer.rs:90-96` | 仅单测使用；真实终端 IME 无接线 |
| EC-032 | 提交历史 | 无（无召回） | 提交时 push 进 history；**但无上/下翻历史的 API 或键位**（Up/Down 被滚动占用） | `src/ui/composer.rs:72`,`86-88`; `src/ui/layout.rs:323-324` | history 仅测试读取 |
| EC-033 | 光标移动 / 删除 | `←`/`→`/`Delete` | **未实现**：这些键落入 `_ => {}` 被忽略；无光标位置状态 | `src/ui/layout.rs:321-335` | composer 无光标模型（append-only） |
| EC-034 | 手动插入换行 | 无 | **无换行键**：Enter 直接提交；多行只能靠粘贴带入 | `src/ui/layout.rs:329`; `src/ui/composer.rs:48-50` | 无法在正常输入中键入换行 |
| EC-035 | `/help` | 输入 `/help`（别名 `?`） | 打开 info modal，文本拼接自 `COMMAND_TABLE` 的 usage 列表 | `src/ui/command.rs:118-122`,`148`; `src/app.rs:227-230`,`266-275` | 内容是单行命令串，非布局化帮助 |
| EC-036 | `/quit` | `/quit`(/exit/q) | 置 `running=false` 退出循环 | `src/ui/command.rs:123-127`,`149`; `src/app.rs:231` | — |
| EC-037 | `/clear` | `/clear`(/cls) | 清空 composer | `src/ui/command.rs:150`; `src/app.rs:232` | — |
| EC-038 | `/mode <root\|spawned>` | `/mode root` / `/mode spawned` | 仅弹 modal 显示档位文案，**明确不改变实际 SurfaceMode** | `src/ui/command.rs:133-137`,`151-168`; `src/app.rs:233-238` | 纯显示切换 |
| EC-039 | `/retarget <url>` | `/retarget http://...` | 断开旧 SSE、改 `base_url`、置 disconnected、清旧队列；弹「已切换桥目标（旧桥任务保留）」 | `src/ui/command.rs:138-142`,`169-179`; `src/app.rs:239-247`; `src/surface/retarget.rs:20-42` | 不向旧桥发 close；进行中会话保留在旧桥侧 |
| EC-040 | 未知命令错误 | `/xxx` 未匹配 | 返回 `Intent::Error(UnknownCommand)`，弹 `未知命令: /xxx（输入 /help 查看命令）` | `src/ui/command.rs:180-183`,`85-99`; `src/app.rs:248` | 有 red-first 探针（`command.rs:296-307`） |
| EC-041 | Info 弹窗 | help/错误/mode/reveal 结果 | 写入 `Modal{visible,message,Info}`；渲染仅为状态栏一行 | `src/ui/modal.rs:34-39`; `src/ui/layout.rs:118-120` | 无独立弹框框体 |
| EC-042 | Confirm 弹窗状态机 | 无（未被生产代码使用） | `open_confirm/toggle_choice/confirm` 实现 Yes/No 状态机，但**生产路径从不 open_confirm**，仅单测使用 | `src/ui/modal.rs:42-47`,`65-84`; `src/ui/layout.rs:291` | 现有唯一 `confirm()` 调用对 Info 返回 None→close，等于「任意键关掉状态行」 |
| EC-043 | Ctrl-O 深链 reveal | `Ctrl-O` | 由 `EUREKA_REVEAL_PATH` 取绝对路径→构造 `eurekaagent://reveal?...`→OS ShellExecute（rundll32，失败退 explorer）打开；关闭时用 `EUREKA_REVEAL_OPEN=0` 抑制 | `src/ui/layout.rs:280-285`; `src/app.rs:86-117`; `src/ui/deep_link.rs:17-158` | 未设路径则弹提示；不验证 GUI 是否消费成功 |
| EC-044 | pending 裁决检测 | permission/question 帧 | 从 SSE 帧解析 session_id + request_id，写 `view.pending`；replied/resolved/answered/cancel 则清空 | `src/bridge/event_adapter.rs:61-63`,`116-148` | spawned 面在 tick 中强制清 pending（`app.rs:62-64`） |
| EC-045 | 居中裁决问题框 | pending 存在（root） | `Clear`+`Block` 居中框，宽 clamp(24,72)、高 7；标题 `裁决 [kind] #request_id`；正文 `summary` + `[1/a] allow  [2/d] deny   [r] dismiss` | `src/ui/layout.rs:142-167` | 唯一真正的覆盖层弹框；高度固定 7 行，长 summary 会被裁剪 |
| EC-046 | 裁决键 a/1·d/2·r | pending 且 root | `a`/`1`→提交 `once`；`d`/`2`→提交 `reject`；`r`→丢弃 pending；非 root 不注册这些键 | `src/ui/layout.rs:303-318`; `src/ui/layout.rs:242-244` | spawned 面按 a/d/r 仍作普通输入 |
| EC-047 | 权限 reply 通道 | 裁决 permission | `POST /api/session/:sid/permission/:rid/reply` body `{"reply":"once"\|"reject"}`；仅接受 once/always/reject，non-root 返回 E_NOT_ROOT | `src/app.rs:204-211`; `src/decision/reply.rs:21-38`; `src/bridge/client.rs:159-174` | a→once，d→reject；"always" 无键位映射 |
| EC-048 | 提问 reply 通道 | 裁决 question | `POST /api/session/:sid/question/:rid/reply` body `{"answers":[["<reply>"]]}`；reply 仍是按键产生的 `once`/`reject` 字面，**不映射到问题选项** | `src/app.rs:212-217`; `src/bridge/client.rs:177-188` | 半实现：问题选项未解析，问题框复用 allow/deny 文案 |
| EC-049 | 懒建会话 + 发送 prompt | 首条普通输入 | 无 session 时 `POST /api/session {"agent":"eureka"}` 取 id，再 `POST /api/session/:id/prompt {"prompt":{"text":..}}`；成功在 transcript 回显 `› <text>`，失败弹错误 | `src/app.rs:165-191`; `src/bridge/client.rs:139-154` | 全会话仅一个 `session_id` 字段 |
| EC-050 | 会话列表 / 切换 | 无 | **未实现**：无 `/sessions` 命令、无列表 UI、无切换入口；`session_children`/`set_cluster` 生产路径未调用 | `src/app.rs:15`; `src/bridge/client.rs:194-196`; `src/app.rs:252-254` | 集群面板只被动反映 SSE session 帧 |
| EC-051 | 错误可见性 | 发送/建会话/裁决失败等 | 错误同时弹 modal（状态行文本）并追加 `[prompt error]`/`[reveal open error]` 等 transcript 行 | `src/app.rs:174-190`; `src/app.rs:96`,`219-221` | 无错误持久栏、无分类配色 |
| EC-052 | 连接状态可见性 | 无 | `BridgeClient.connected`/`last_error` 被维护，但**状态栏不显示连接状态**，`last_error()` 生产路径未调用 | `src/bridge/client.rs:19-20`,`239-241`; `src/ui/layout.rs:126-138` | 断线只能从「发送失败」间接感知 |
| EC-053 | Surface 回传服务 | spawned(child) 面 | child 绑 `127.0.0.1:0` 非阻塞监听；tick 中 poll 帧；收到 `surface.observe` 回推 `surface.state{attached,cluster,mode,...}`；root 不绑 | `src/surface/server.rs:184-223`; `src/app.rs:39-58`; `src/surface/protocol.rs:275-318` | 双向 socket 已实现；跨进程完整联调未在此层宣称 |
| EC-054 | Surface 拒绝记录 | 收到非法/decision 类帧 | 拒绝原因写 transcript `[surface reject] ...`，可选 append 到 `EUREKA_SURFACE_REJECT_FILE` | `src/app.rs:119-135`; `src/surface/protocol.rs:76-101` | decision.* 命名空间在协议层被拒 |
| EC-055 | SurfaceMode 判定 | 启动 | 5 行矩阵：`--surface-parent`/机器 origin/非 tty → Spawned；`human:*`→RootGui；交互 tty→Root | `src/decision/mode.rs:28-92`; `src/app.rs:20-23` | 决定 a/d/r 是否注册、pending 是否保留 |
| EC-056 | 目标路径 reveal | `Ctrl-O` 且设 `EUREKA_REVEAL_PATH` | 读环境变量路径→reveal；未设则提示「当前选中项无文件路径」 | `src/app.rs:106-117` | 未做「选中项→路径」解析 |
| EC-057 | 门控 stub（未实现占位） | 调用即返回 Err | `canonical`/`init`/`spawn_tool`/`target_resolver` 全部返回 `stub ... gated` 错误 | `src/bridge/canonical.rs:1-4`; `src/glue/init.rs:1-3`; `src/glue/spawn_tool.rs:1-3`; `src/glue/target_resolver.rs:1-4` | 明确未实现，不可当已实现能力 |

## 测试覆盖线索（静态读，未执行 cargo）

- 纯逻辑单测覆盖：`composer`（粘贴归一/IME/take/submit 历史）、`command`（parse/dispatch/表项可派发）、`cjk`（宽字符换行）、`transcript`（window/tail_window）、`scroll`（follow/manual 边界）、`cluster_tree`（去重/孤儿/自环/成环/只读保护）、`modal`（info/confirm/文本）、`deep_link`（URL/绝对路径/命令选择）。
- 渲染快照（TestBackend）：`layout.rs` 的 CJK 快照、按显示宽度换行、虚拟滚动窗口、follow 贴尾、极小区域不 panic、问题框渲染、粘贴多行不提交、粘贴大文本不截断。
- 回传 socket 集成（进程内 loopback）：`surface/server.rs` 的 `child_binds_once_and_bidirectional_frames_flow`（child→parent state、parent→child navigate、decision.*/unknown 被拒）。
- Red-first 探针（同测两跑，env 武装反事实）：`P12_RED`、`P13_RED`、`P17_RED`、`P11_RED`、`F42_P1R_RED`、`F42_P13_PASTE_RED`、`F42_P14_RED`、`F42_P15_RED`、`F42_P16_RED`/`RED2`、`F42_P18_RED`/`CMD_RED`。
- **无**真实终端/桥/核的通道 B 活测证据在本模块内（server 集成是进程内 loopback）。

## 诚实边界

- 全部结论为**静态阅读**，未在真实终端运行，未接真实桥/核；流式「逐帧一行」是由 `push_text` 调用点与测试断言共同确认的代码事实，但真实桥 SSE 频率下的观感未活测。
- 未读：`target/`（编译产物）、根级非 `src/` 文档；不涉及。
- 未执行 `cargo test`（任务禁止），测试名称线索仅来自源码内 `#[test]` 名。
- 数据源未确认处：真实桥 `part.text.delta` 是否逐 token/逐块发送未在 TUI 侧验证；本基线只陈述「TUI 每收一帧就新增一行」。
