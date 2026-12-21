# TUI 功能语义枚举基线（面 = TUI / module16 · f42-tui-surface）

> 叶：TUI 语义枚举叶（统一中层 F702 · 面-E）。组级契约：`SEM_BASELINE_CONTRACT.md`。
> 方法：只读代码 + 四锚 spec（`.eureka/.anchors/specs/f42-tui-surface/{spec,tasks,checklist}.md`）。不 cargo build / 不跑测试 / 不起进程 / 不连端口。
> 覆盖：slash 命令 + 键位/交互 + 决策模式 + surface 协议帧/op + 启动 CLI/env + 桥事件帧 + 渲染子面 + 剧本/工作包（spec 对标语义）。全量，不抽样。
> **状态口径**：`绿`=已实现且有（单测/红先证/MDLT）证据；`黄`=已实现但缺直接断言 / 平台受限 / 部分（Phase 1 未闭合残余）；`红`=有缺陷；`未实现`=stub 或 Phase 2 gated；`未测`=存在但本轮无验证（含 BLOCKED）。
> **与 136 案映射**：TUI = 新模块 16，136 案（f13/f24）为 GUI/桥侧探针，TUI 无对应条目 —— 除特别说明外一律 `无（TUI新模块）`。

## 汇总

- 条目总数：**193**
- 状态分布：**绿 105 / 黄 78 / 未实现 9 / 未测 1 / 红 0**
- slash 命令：**9 条 canonical**（`help quit clear mode retarget new sessions switch theme`）+ 别名（`? exit q cls ls list`）+ 裸词退出（`exit/quit/:q`）
- surface 协议帧：**8 类**（spawn/attach/navigate/resize/observe/close/state/human_notice）
- 关键缺口 Top 10：见文末 §九。

---

## 一、slash 命令（`ui/command.rs`）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| TUI-001 | TUI | slash 命令 | `/help`（别名 `?`） | 弹出命令/键位帮助（命令表 + leader + 输入/视图/退出提示；↑↓/PgUp/PgDn 可滚） | 绿 | `ui/command.rs:127,175`；`app.rs:1028`；测试 `app.rs:1194` | 无 | 无（键位表静态文本，未含新增键时需手改） |
| TUI-002 | TUI | slash 命令 | `/quit`（别名 `exit`/`q`） | 退出 TUI，但先弹确认框（默认安全侧 No，选 Yes 才退出） | 绿 | `ui/command.rs:131,177`；`app.rs:1000,1032`；测试 `app.rs:1205,1223` | 无 | 无 |
| TUI-003 | TUI | slash 命令 | `/clear`（别名 `cls`） | 清空当前输入缓冲（不提交、不退出） | 黄 | `ui/command.rs:136,178`；`app.rs:1033` | 无 | dispatch 有测（`command.rs:270`），app 侧 clear 效果无直接断言 |
| TUI-004 | TUI | slash 命令 | `/mode <root\|spawned>`（别名 `r`/`spawn`/`s`） | 仅切换「档位显示文案」并弹提示；**不改变真实 SurfaceMode**（安全模式与显示解耦） | 绿 | `ui/command.rs:32-53,142,179`；`app.rs:1034`；测试 `command.rs:294` | 无 | 无（设计上仅显示；用户可能误以为改了裁决权限） |
| TUI-005 | TUI | slash 命令 | `/retarget <bridge_url>` | 弹确认框（默认 No），Yes 则把桥客户端重新指向新 URL、强制重连、**保留旧桥任务** | 绿 | `ui/command.rs:146,197`；`app.rs:1007,1015`；`surface/retarget.rs:20`；测试 `retarget.rs:52,86` | 无 | 无 |
| TUI-006 | TUI | slash 命令 | `/new` | 回到 Home 空态（清空会话/转写/输入），下条消息懒创建新会话 | 绿 | `ui/command.rs:151,208`；`app.rs:710,1041`；测试 `app.rs:1282` | 无 | 无 |
| TUI-007 | TUI | slash 命令 | `/sessions`（别名 `ls`/`list`） | 列会话：优先桥列表，桥不可用回退本地 SSE 累积索引；空态显式提示；列表 Enter 可切 | 绿 | `ui/command.rs:156,209`；`app.rs:604,1042`；测试 `app.rs:1293` | 无 | 若两源都空 → 仅空态弹窗（无伪造条目） |
| TUI-008 | TUI | slash 命令 | `/switch <编号\|id>` | 按 1-based 编号或会话 id 切换；未知 id 报错并回 Home；切后异步水合历史 | 绿 | `ui/command.rs:161,210`；`app.rs:662,1043`；测试 `app.rs:1312,1381` | 无 | 无 |
| TUI-009 | TUI | slash 命令 | `/theme <dark\|light>`（别名 `d`/`l`/`ember`） | 切换配色主题（dark / light），非法值提示可用项 | 绿 | `ui/command.rs:166,221`；`ui/theme.rs:31`；`app.rs:1044`；测试 `command.rs:360` | 无 | 无 |
| TUI-010 | TUI | slash 命令 | 未知命令（如 `/nonesuch`） | 弹错误框「未知命令…（输入 /help 查看命令）」，不崩溃 | 绿 | `ui/command.rs:76,95,232`；测试 `command.rs:284,375`（红先证 P13_RED） | 无 | 无 |
| TUI-011 | TUI | 剧本 | 裸词 `exit`/`quit`/`:q` 直接提交 | 不经 slash 解析也触发退出 | 绿 | `app.rs:881` | 无 | 无 |
| TUI-012 | TUI | 剧本 | 普通输入（非 `/` 开头） | 懒建会话后 POST 提示词，追加用户消息、置 busy、开启流式；离线则报错并落错误框/横幅 | 绿 | `app.rs:878,894`；测试 `app.rs:1238` | 无 | 真实 provider 流式依赖桥/核（Phase 2 联调） |

---

## 二、键位 / 交互（`ui/layout.rs::handle_key` + `app.rs` + `composer.rs` + `modal.rs` + `palette.rs`）

> 入口分发：`handle_event`（`layout.rs:1021`）处理 Paste / Key(Press) / Mouse(Scroll) / Resize；模态层优先捕获全部输入（`layout.rs:1094`），其次 palette、leader。

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| TUI-013 | TUI | 键位 | `Ctrl+X` | 进入 leader 前缀态（下一键作为 leader 动作；Esc/非字符解除） | 黄 | `layout.rs:1200`；`app.rs:398,406` | 无 | leader 前缀路由无直接单测 |
| TUI-014 | TUI | 键位 | leader `h` / `?` | 打开帮助弹窗 | 黄 | `app.rs:414` | 无 | 无直接断言 |
| TUI-015 | TUI | 键位 | leader `s` | 刷新并列出会话 | 黄 | `app.rs:419` | 无 | 同上 |
| TUI-016 | TUI | 键位 | leader `n` | 新建会话（回 Home） | 黄 | `app.rs:423` | 无 | 同上 |
| TUI-017 | TUI | 键位 | leader `t` | 循环切换主题 | 黄 | `app.rs:427` | 无 | 同上 |
| TUI-018 | TUI | 键位 | leader `p` | 打开命令面板 | 黄 | `app.rs:431` | 无 | 同上 |
| TUI-019 | TUI | 键位 | leader `q` | 退出 | 黄 | `app.rs:435` | 无 | 同上 |
| TUI-020 | TUI | 键位 | leader `e` | 加载更多历史（按 next_cursor；无更多则 toast） | 黄 | `app.rs:439,861` | 无 | 无更多历史分支无直接断言 |
| TUI-021 | TUI | 键位 | leader `r` | 重试上一次历史加载（无错误则 toast 无需重试） | 黄 | `app.rs:443,867` | 无 | 无直接断言 |
| TUI-022 | TUI | 键位 | `Esc` | 逐层关闭：which-key > palette > modal > pending > （busy 两次中断）> 清输入；**永不退出** | 绿 | `layout.rs:1345`；`app.rs:480`；测试 `app.rs:1256` | 无 | 无 |
| TUI-023 | TUI | 键位 | `Ctrl+C` | 三态：生成中→请求中断；有输入→清空；空输入→两次（2s 内）退出 | 绿 | `layout.rs:1235`；`app.rs:457`；测试 `app.rs:1256` | 无 | 无 |
| TUI-024 | TUI | 键位 | `Ctrl+Q` | 直接退出 | 黄 | `layout.rs:1239` | 无 | 无直接断言 |
| TUI-025 | TUI | 键位 | `Ctrl+D`（仅空输入） | 空输入时退出；有输入时不丢内容 | 黄 | `layout.rs:1244` | 无 | 有输入分支无直接断言 |
| TUI-026 | TUI | 键位 | `Ctrl+O` | 对选中项做 IDE 深链 reveal（构建 eurekaagent://reveal 并 ShellExecute） | 黄 | `layout.rs:1250`；`app.rs:189` | 无 | 真实 IDE 跳转依赖 cherry 深链消费（P1.8 已闭合，器械自检） |
| TUI-027 | TUI | 键位 | `Ctrl+B` | 切换侧栏有效可见性（按当前有效态取反，宽终端首次即生效） | 黄 | `layout.rs:1254`；`app.rs:536` | 无 | sidebar_effective 无单测 |
| TUI-028 | TUI | 键位 | `Ctrl+P` | 打开命令面板（可搜索、↑↓、Enter 执行） | 黄 | `layout.rs:1258`；`app.rs:323` | 无 | 面板路由本身无单测（palette 逻辑有测） |
| TUI-029 | TUI | 键位 | `Ctrl+T` | 循环切换主题 | 黄 | `layout.rs:1262`；`app.rs:307` | 无 | 无直接断言 |
| TUI-030 | TUI | 键位 | `Ctrl+J` | 插入换行（不提交） | 绿 | `layout.rs:1266`；`composer.rs:75`；测试 `composer.rs:614`（F42_P14_RED） | 无 | 无 |
| TUI-031 | TUI | 键位 | `Ctrl+W` | 删除光标前一个词 | 绿 | `layout.rs:1270`；`composer.rs:245`；测试 `composer.rs:575` | 无 | 无 |
| TUI-032 | TUI | 键位 | `Ctrl+U` | 删除光标到本行首 | 绿 | `layout.rs:1274`；`composer.rs:258`；测试 `composer.rs:575` | 无 | 无 |
| TUI-033 | TUI | 键位 | `Ctrl+K` | 删除光标到本行尾 | 绿 | `layout.rs:1278`；`composer.rs:271`；测试 `composer.rs:575` | 无 | 无 |
| TUI-034 | TUI | 键位 | `Ctrl+A` | 光标到本逻辑行首 | 绿 | `layout.rs:1282`；`composer.rs:121`；测试 `composer.rs:485` | 无 | 无 |
| TUI-035 | TUI | 键位 | `Ctrl+E` | 光标到本逻辑行尾 | 绿 | `layout.rs:1286`；`composer.rs:137`；测试 `composer.rs:485` | 无 | 无 |
| TUI-036 | TUI | 键位 | `Ctrl/Alt+Left` | 光标左移一个词 | 绿 | `layout.rs:1291`；`composer.rs:210`；测试 `composer.rs:575` | 无 | 无 |
| TUI-037 | TUI | 键位 | `Ctrl/Alt+Right` | 光标右移一个词 | 绿 | `layout.rs:1295`；`composer.rs:215`；测试 `composer.rs:575` | 无 | 无 |
| TUI-038 | TUI | 键位 | `Alt+Up` | 浏览更早的输入历史（暂存当前草稿） | 绿 | `layout.rs:1300`；`composer.rs:333`；测试 `composer.rs:505` | 无 | 无 |
| TUI-039 | TUI | 键位 | `Alt+Down` | 浏览更新的输入历史（越过最新恢复草稿） | 绿 | `layout.rs:1304`；`composer.rs:351`；测试 `composer.rs:505` | 无 | 无 |
| TUI-040 | TUI | 键位 | `Ctrl+Up` | 侧栏上滚一行 | 黄 | `layout.rs:1308`；`app.rs:544` | 无 | 无直接断言 |
| TUI-041 | TUI | 键位 | `Ctrl+Down` | 侧栏下滚一行 | 黄 | `layout.rs:1312`；`app.rs:544` | 无 | 无直接断言 |
| TUI-042 | TUI | 键位 | `Ctrl+Home` | 转写滚到最顶（进入手动模式） | 绿 | `layout.rs:1316`；`scroll.rs:47`；测试 `scroll.rs:139` | 无 | 无 |
| TUI-043 | TUI | 键位 | `Ctrl+End` | 转写跳到底并恢复跟随 | 绿 | `layout.rs:1320`；`scroll.rs:53`；测试 `scroll.rs:128` | 无 | 无 |
| TUI-044 | TUI | 键位 | `Ctrl+Alt+K` | 独立 which-key 键位表面板固定/取消（与 leader 面板独立） | 黄 | `layout.rs:1206`；`app.rs:481` | 无 | 渲染无直接断言 |
| TUI-045 | TUI | 键位 | `Ctrl+Alt+Y` | 转写逐行上滚 1 行 | 黄 | `layout.rs:1214` | 无 | 无直接断言（SV-050） |
| TUI-046 | TUI | 键位 | `Ctrl+Alt+E` | 转写逐行下滚 1 行 | 黄 | `layout.rs:1218` | 无 | 无直接断言（SV-050） |
| TUI-047 | TUI | 键位 | `Ctrl+Alt+U` | 子会话→跳到父会话（仅当前有 parent） | 黄 | `layout.rs:1226`；`app.rs:554` | 无 | CH-024，无直接断言 |
| TUI-048 | TUI | 键位 | `Ctrl+Alt+O` | 子会话→上一个兄弟 | 黄 | `app.rs:568` | 无 | 同上 |
| TUI-049 | TUI | 键位 | `Ctrl+Alt+P` | 子会话→下一个兄弟 | 黄 | `app.rs:568` | 无 | 同上 |
| TUI-050 | TUI | 键位 | `Up` | 浏览历史（在输入区顶端/空输入）/多行上移/否则转写上滚 | 黄 | `layout.rs:1346` | 无 | 三态分支路由无直接断言（composer/scroll 底层有测） |
| TUI-051 | TUI | 键位 | `Down` | 历史下一条/多行下移/否则转写下滚 | 黄 | `layout.rs:1359` | 无 | 同上 |
| TUI-052 | TUI | 键位 | `PageUp` | 转写上翻 10 行 | 绿 | `layout.rs:1368`；测试 `layout.rs:1521` | 无 | 无 |
| TUI-053 | TUI | 键位 | `PageDown` | 转写下翻 10 行 | 绿 | `layout.rs:1369`；测试 `layout.rs:1521` | 无 | 无 |
| TUI-054 | TUI | 键位 | `Home` | 空输入→转写顶；有输入→行首 | 绿 | `layout.rs:1370`；测试 `layout.rs:1521` | 无 | 有输入分支由 composer 有测 |
| TUI-055 | TUI | 键位 | `End` | 空输入→跳底跟随；有输入→行尾 | 绿 | `layout.rs:1377`；测试 `layout.rs:1521` | 无 | 无 |
| TUI-056 | TUI | 键位 | `Left` / `Right` | 输入光标左右移一个字符 | 绿 | `layout.rs:1384`；`composer.rs:110,114`；测试 `composer.rs:470` | 无 | 无 |
| TUI-057 | TUI | 键位 | `Delete` | 删除光标处字符 | 绿 | `layout.rs:1386`；`composer.rs:100`；测试 `composer.rs:470` | 无 | 无 |
| TUI-058 | TUI | 键位 | `Enter` | 提交当前行（slash 解析或普通提示词） | 绿 | `layout.rs:1387`；`app.rs:878`；测试 `app.rs:1359` | 无 | 无 |
| TUI-059 | TUI | 键位 | `Shift/Ctrl/Alt+Enter` | 插入换行（ConPTY 下 Ctrl-J 落为 Enter+CONTROL 的兼容） | 绿 | `layout.rs:1392`；测试 `composer.rs:614` | 无 | 无 |
| TUI-060 | TUI | 键位 | `Backspace` | 删除光标前一个字符 | 绿 | `layout.rs:1398`；`composer.rs:87`；测试 `composer.rs:470` | 无 | 无 |
| TUI-061 | TUI | 键位 | 普通字符 | 插入输入缓冲（Ctrl 组合不插入） | 绿 | `layout.rs:1401`；`composer.rs:60`；测试 `composer.rs:438` | 无 | 无 |
| TUI-062 | TUI | 交互 | 鼠标滚轮上/下 | 转写滚动 3 行；滚到底自动恢复跟随 | 绿 | `layout.rs:1030-1038`；测试 `layout.rs:1521` | 无 | 需启用鼠标捕获（已 `EnableMouseCapture`，`layout.rs:919`） |
| TUI-063 | TUI | 交互 | 括号粘贴 `Event::Paste` | 粘贴文本，规范化 `\r\n`/`\r`→`\n`，保留多行/Unicode | 绿 | `layout.rs:1024`；`composer.rs:283,416`；测试 `app.rs:1427` | 无 | 真机终端粘贴历史曾 UNDECIDABLE（R3，平台受限） |
| TUI-064 | TUI | 交互 | `Event::Resize` | 终端尺寸变化后重算滚动 tick（侧栏/布局随宽度自适应） | 黄 | `layout.rs:1041` | 无 | 无直接断言 |
| TUI-065 | TUI | 模式 | IME 逻辑预编辑（begin/push/backspace/commit/cancel） | 组合中文本随光标显示、提交时并入缓冲，取消丢弃；**不调用系统 IME API** | 黄 | `composer.rs:375-412`；测试 `composer.rs:522,537,547` | 无 | IME 真机 BLOCKED(platform)（R3）；只有逻辑缓冲层 |
| TUI-066 | TUI | 交互 | 输入历史 prev/next | 提交行入历史；↑↓/Alt+↑↓ 浏览，草稿可恢复 | 绿 | `composer.rs:304,333,351`；测试 `composer.rs:505,557` | 无 | 历史不持久化到磁盘（仅会话内） |
| TUI-067 | TUI | 交互 | 空/纯空白提交 | 忽略（不入历史、不发送） | 绿 | `composer.rs:304`；测试 `composer.rs:566` | 无 | 无 |
| TUI-068 | TUI | 键位 | 模态内 `Esc` / `Ctrl+C` | 取消并关闭顶层模态，清除暂存动作（取消后不会误触发） | 黄 | `layout.rs:1097,1103`；`app.rs:982` | 无 | 无直接断言 |
| TUI-069 | TUI | 键位 | 模态内 `Up`/`Down` | 列表→移动选择（环绕）；信息→上下滚一行 | 绿 | `layout.rs:1107,1114`；`modal.rs:267`；测试 `modal.rs:447` | 无 | 无 |
| TUI-070 | TUI | 键位 | 模态内 `PageUp`/`PageDown` | 移动/滚动 5 步 | 黄 | `layout.rs:1121,1130` | 无 | 无直接断言 |
| TUI-071 | TUI | 键位 | 模态内 `Left`/`Right`/`Tab` | 确认框 Yes/No 切换 | 绿 | `layout.rs:1139`；`modal.rs:182`；测试 `modal.rs:373` | 无 | 无 |
| TUI-072 | TUI | 键位 | 模态内 `Enter` | 确认框→执行选择；列表→选中切换会话；信息→关闭 | 绿 | `layout.rs:1140`；`app.rs:971,988`；测试 `app.rs:1223` | 无 | 无 |
| TUI-073 | TUI | 键位 | 模态内 `Space` | 确认框→切换选择；列表→输入空格过滤；信息→关闭 | 黄 | `layout.rs:1153` | 无 | 无直接断言 |
| TUI-074 | TUI | 键位 | 模态内 `y`/`n` | 确认框直接置 Yes/No（不提交） | 黄 | `layout.rs:1165,1169` | 无 | 无直接断言 |
| TUI-075 | TUI | 交互 | 列表模态输入过滤 | 按 id/label 子串（大小写不敏感）过滤并夹紧选择 | 绿 | `modal.rs:228,244`；测试 `modal.rs:459` | 无 | 无 |
| TUI-076 | TUI | 键位 | 列表模态 `Backspace` | 删除过滤字符并重算匹配 | 绿 | `layout.rs:1148`；`modal.rs:235`；测试 `modal.rs:459` | 无 | 无 |
| TUI-077 | TUI | 模式 | 破坏动作确认默认安全 | 所有确认框默认 No（不选 Yes 不执行破坏动作） | 绿 | `modal.rs:20,117`；测试 `modal.rs:386`（F42_CONFIRM_RED） | 无 | 无 |
| TUI-078 | TUI | 模式 | 嵌套模态栈 | 叠开时保留下层、关闭顶层恢复下层、close_all 清空 | 绿 | `modal.rs:96,148,158`；测试 `modal.rs:413,426` | 无 | 无 |
| TUI-079 | TUI | 交互 | 命令面板（Ctrl+P） | 打开全部命令列表，输入过滤、↑↓ 环绕选择、Enter 执行 | 绿 | `palette.rs:48`；`layout.rs:1053`；测试 `palette.rs:141` | 无 | 无 |
| TUI-080 | TUI | 交互 | 输入 `/` 自动补全面板 | 输入以 `/` 开头时自动打开 slash 补全并按命令名/摘要过滤 | 绿 | `palette.rs:48,72`；`app.rs:376`；测试 `layout.rs:1551` | 无 | 无 |
| TUI-081 | TUI | 键位 | slash 补全 `Tab` | 补全选中命令到输入框 | 绿 | `layout.rs:1078`；`app.rs:356`；测试 `layout.rs:1551` | 无 | PR-057 补全 Phase2 项 blocked（@file/@agent 补全） |
| TUI-082 | TUI | 键位 | palette `Esc` | 关闭面板 | 黄 | `layout.rs:1055,1066`；`app.rs:331` | 无 | 无直接断言 |

---

## 三、决策模式（`decision/mode.rs|reply.rs|root_spawned.rs` + `app.rs` 裁决入口）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| TUI-083 | TUI | 模式 | SurfaceMode 判定矩阵 `decide()` | 父令牌或机器起源→Spawned；人类起源→RootGui；交互控制台→Root；否则（管道/SSH）→Spawned（父令牌覆盖人类起源） | 绿 | `decision/mode.rs:28-45`；测试 `mode.rs:117-152` | 无 | 无 |
| TUI-084 | TUI | 模式 | `SurfaceMode::detect()` | 从 argv（`--surface-parent`）/env/`--surface-origin`/stdin 是否控制台推导模式 | 黄 | `decision/mode.rs:48-64`；`parse_origin:95` | 无 | decide 矩阵有测；detect 读环境无直接单测 |
| TUI-085 | TUI | 模式 | `is_root` / `origin` / `as_surface_mode` | root 与 root_gui 可裁；origin 标签 terminal/gui/machine；surface_mode 标签 root/root_gui/spawned | 绿 | `mode.rs:67-91`；测试 `mode.rs:154` | 无 | 无 |
| TUI-086 | TUI | 模式 | RootGui（GUI 人点拉起） | 人类在 GUI 点击拉起 = 人类起源 root，可在 TUI 内本地 question 框裁决 | 绿 | `mode.rs:71-73`；测试 `mode.rs:124` | 无 | 无 |
| TUI-087 | TUI | 模式 | Spawned 无裁决路径 | spawned 不加载裁决代码路径（运行期拒绝启用，非仅隐藏） | 绿 | `mode.rs:67`；`root_spawned.rs:10`；测试 `root_spawned.rs:18` | 无 | 无 |
| TUI-088 | TUI | 模式 | 裁决键注册 root-only | 只有 root 面注册裁决按键 | 黄 | `layout.rs:1007,1326` | 无 | 函数简单但无单测 |
| TUI-089 | TUI | 键位 | pending 决策 `a`/`1` 允许、`d`/`2` 拒绝、`r` 忽略 | 有待决 permission/question 时按键提交/忽略 | 黄 | `layout.rs:1326-1342` | 无 | 路由无直接断言；真实上游 permission 生产者缺（R4） |
| TUI-090 | TUI | 模式 | `submit_permission_http` | root 才可；reply 仅 `once\|always\|reject`；需 session_id+request_id；POST 到桥 | 绿 | `decision/reply.rs:21-38`；测试 `reply.rs:60,69` | 无 | HTTP 成功路径依赖真实桥（live） |
| TUI-091 | TUI | 模式 | question 回复 | 有待决 question 时以 `answers: string[][]` POST 到桥 | 黄 | `app.rs:959-962`；`bridge/client.rs:185` | 无 | 无直接断言；上游 question 生产者缺 |
| TUI-092 | TUI | 模式 | `submit_reply`（策略门） | 非 root 一律 `E_NOT_ROOT`（路径被拒绝，而非仅隐藏） | 绿 | `reply.rs:12-17`；测试 `reply.rs:44` | 无 | 无 |
| TUI-093 | TUI | 模式 | `try_decide` 入口 | 先过 `can_decide`，非 root 返回 E_NOT_ROOT，否则走 reply | 绿 | `app.rs:1062`；测试 `app.rs:1419` | 无 | 无 |
| TUI-094 | TUI | 模式 | `submit_decision`（spawned） | spawned 面提交裁决→弹「spawned 面无裁决入口」并保留 pending | 绿 | `app.rs:940-948`；测试 `app.rs:1419` | 无 | 无 |
| TUI-095 | TUI | 模式 | 档位状态标签 | Root→「ROOT·可裁决」/RootGui→「ROOT·可裁决(GUI)」/Spawned→「SPAWNED·无裁决通道」 | 绿 | `app.rs:1097-1104`；`modal.rs:329`；测试 `modal.rs:497` | 无 | 无 |

---

## 四、surface 后端口协议帧 / op（`surface/protocol.rs|server.rs|client.rs|retarget.rs`）

> 线上格式：每行一个 JSON（newline-terminated UTF-8）。schema 权威本应落 `public/schema/`（[V5]/s0601）。

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| TUI-096 | TUI | 协议帧 | `surface.spawn` | 父→子：拉起/连接一个子表面（控制类，非裁决） | 绿 | `protocol.rs:22,91`；测试 `protocol.rs:344` | 无 | 跨进程父端接线 live 未证（server.rs 自述） |
| TUI-097 | TUI | 协议帧 | `surface.attach` | 父→子：子表面挂接到父（一次） | 绿 | `protocol.rs:23,92`；测试 `protocol.rs:344` | 无 | 同上 |
| TUI-098 | TUI | 协议帧 | `surface.navigate` | 父→子：导航子表面视图（如 view=transcript） | 绿 | `protocol.rs:24,93`；测试 `protocol.rs:381,448`；`server.rs:307` | 无 | 无 |
| TUI-099 | TUI | 协议帧 | `surface.resize` | 父→子：调整子表面尺寸 | 绿 | `protocol.rs:25,94` | 无 | 仅 allowlist/编解码；无尺寸应用逻辑断言 |
| TUI-100 | TUI | 协议帧 | `surface.observe` | 父→子：请求观测子表面状态 | 绿 | `protocol.rs:26,95` | 无 | 同上 |
| TUI-101 | TUI | 协议帧 | `surface.close` | 父→子：关闭子表面 | 绿 | `protocol.rs:27,96` | 无 | 同上 |
| TUI-102 | TUI | 协议帧 | `surface.state` | 子→父：上报自身状态（如 attached=true） | 绿 | `protocol.rs:28,69,97`；测试 `server.rs:299` | 无 | 无 |
| TUI-103 | TUI | 协议帧 | `surface.human_notice` | 子→父：仅通知（**非裁决**），可携带纯文本 | 绿 | `protocol.rs:29,70,98`；测试 `protocol.rs:395` | 无 | 无 |
| TUI-104 | TUI | 协议帧 | `decision.*`（任何） | 后端口 schema 层不存在裁决类；classify/decode 一律拒绝，永不投递 | 绿 | `protocol.rs:76,84`；测试 `protocol.rs:354,406`；`server.rs:321` | 无 | 无（红线 J2） |
| TUI-105 | TUI | 协议帧 | 保留载荷键（decision/permission/allow/deny/ec7/reply/reject/approved/human_decision…） | 合法类载荷也不得夹带裁决键，命中即拒 | 绿 | `protocol.rs:110-145`；测试 `protocol.rs:448` | 无 | 无 |
| TUI-106 | TUI | 协议 op | `classify` / `is_allowed` | 按 allowlist 分类；未知/decision 返回 Err | 绿 | `protocol.rs:84,103`；测试 `protocol.rs:370` | 无 | 无 |
| TUI-107 | TUI | 协议 op | `SurfaceMessage::new/from_payload_str/validate/encode_line/decode_line` | 构造前校验类与载荷；编解码单行 JSON 帧；解码拒绝未知/裁决类 | 绿 | `protocol.rs:160-222`；测试 `protocol.rs:380,405` | 无 | 无 |
| TUI-108 | TUI | 协议 op | `MsgClass::direction` | 方向元数据：state=子→父、human_notice=通知、其余父→子（仅元数据，解码不强制） | 黄 | `protocol.rs:67-73` | 无 | 方向未被断言/未在解码强制 |
| TUI-109 | TUI | 协议 op | `SurfaceContext::from_cli` / `new_root` / `with_parent` / `can_attach` / `mark_attached` / `backport_bound` | 由 argv/env 组装 surface 上下文；root 不连后端口；子表面仅可 attach 一次 | 黄 | `protocol.rs:249-336` | 无 | roles 有测（`protocol.rs:418`），from_cli 无直接断言 |
| TUI-110 | TUI | 协议 op | `server::maybe_start`（bind） | root→no-op(disabled)；child→绑 `127.0.0.1:0` 非阻塞监听；幂等不重绑 | 绿 | `server.rs:184-202`；测试 `server.rs:270,280` | 无 | 无 |
| TUI-111 | TUI | 协议 op | `server::poll` / `push` / `shutdown` | 非阻塞收帧并按换行切分；向所有 peer 推帧；关闭释放监听/peers | 绿 | `server.rs:98,122,204,226`；测试 `server.rs:280` | 无 | 无 |
| TUI-112 | TUI | 协议 op | 大帧/无换行防护（MAX_PEER_BUFFER 64KB） | 超限丢弃 peer 缓冲并报 reject，不乱序/不无界增长 | 黄 | `server.rs:21,173` | 无 | 无直接断言 |
| TUI-113 | TUI | 协议 op | `client::send` / `send_message` / `send_to_addr` | 发前先校验类（decision/unknown 本地拒，不联网）；带 500ms 连接/写超时 | 绿 | `client.rs:28-68`；测试 `client.rs:79-117` | 无 | 无 |
| TUI-114 | TUI | 协议 op | `retarget::retarget` | 改 base_url + 强制断连 + 清旧流队列；不发 close、旧桥任务保留 | 绿 | `retarget.rs:20-42`；测试 `retarget.rs:51,86,174` | 无 | 无 |
| TUI-115 | TUI | 协议 op | `canonical::project_canonical` | （Phase 2 P2.4）canonical 事件/终态/树对齐投影 | 未实现 | `bridge/canonical.rs:1-4`（stub 返回 gated） | 无 | 未实现（T4 门） |
| TUI-116 | TUI | 协议 op | `glue::target_resolver::resolve` / `glue::init::ensure_init` / `glue::spawn_tool::spawn_tui` | （Phase 2）workspace→bridge_url、无头 init、spawn_tui 库 | 未实现 | `glue/target_resolver.rs:1`；`glue/init.rs:1`；`glue/spawn_tool.rs:1`（均 stub） | 无 | 未实现（Phase 2 gated） |

---

## 五、启动 CLI / 环境变量（`app.rs::run/parse_bridge_url` + `surface/protocol.rs` + `ui/deep_link.rs`）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| TUI-117 | TUI | CLI | `--version` / `-V` | 打印 `包名 版本` 后退出（不启动 TUI） | 黄 | `main.rs:12` | 无 | 无单测 |
| TUI-118 | TUI | CLI | `--bridge <url>` / `--bridge=<url>` | 指定桥 endpoint（默认沿用内置），支持远程 | 黄 | `app.rs:1157-1172` | 无 | 无单测 |
| TUI-119 | TUI | CLI | `--surface-parent <id>` / `=id` | 标记机器起源子表面（→Spawned） | 黄 | `protocol.rs:282`；`mode.rs:51` | 无 | from_cli/detect 无直接单测 |
| TUI-120 | TUI | CLI | `--surface-id=<id>` | 指定 surface 标识（缺省 `surface-<pid>`） | 黄 | `protocol.rs:294,309` | 无 | 同上 |
| TUI-121 | TUI | CLI | `--parent-addr=<addr>` | 指定父后端口地址 | 黄 | `protocol.rs:297` | 无 | 同上 |
| TUI-122 | TUI | CLI | `--surface-origin <val>` / `=val` | 人类起源（`human:*`→RootGui）/机器起源（→Spawned） | 黄 | `mode.rs:94-110` | 无 | decide 矩阵有测，parse_origin 无直接单测 |
| TUI-123 | TUI | 环境变量 | `EUREKA_SURFACE_PARENT` / `EUREKA_SURFACE_ID` / `EUREKA_SURFACE_ORIGIN` | 与等价 CLI 令牌同义（env 兜底） | 黄 | `protocol.rs:303,310`；`mode.rs:53,107` | 无 | 无直接单测 |
| TUI-124 | TUI | 环境变量 | `EUREKA_SESSION_ID` | 启动/重开时绑定并水合指定会话（不清空已渲染内容） | 黄 | `app.rs:1140`；`app.rs:731` | 无 | 无直接单测 |
| TUI-125 | TUI | 环境变量 | `EUREKA_SURFACE_LISTEN_FILE` | 把子表面监听地址写文件，供编排器发现 | 黄 | `app.rs:1146` | 无 | 无单测 |
| TUI-126 | TUI | 环境变量 | `EUREKA_REVEAL_OPEN=0` | 抑制深链 OS 打开（不自旋进程） | 绿 | `deep_link.rs:117-125`；测试 `deep_link.rs:220` | 无 | 无 |

---

## 六、桥事件帧（SSE/REST 输入语义，`bridge/client.rs` + `bridge/event_adapter.rs`）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| TUI-127 | TUI | API | `GET /healthz`（回退 `GET /session`） | 连接桥探活；不可达给出明确错误 | 黄 | `bridge/client.rs:84-100` | 无 | 无直接单测 |
| TUI-128 | TUI | API | `POST /api/session`（body `{"agent":"eureka"}`） | 懒创建会话，取回 id | 黄 | `client.rs:147-150` | 无 | 无直接单测 |
| TUI-129 | TUI | API | `POST /api/session/:id/prompt` | 发送提示词（JSON 转义），触发流式回复 | 黄 | `client.rs:156-161` | 无 | 无直接单测 |
| TUI-130 | TUI | API | `POST /api/session/:id/permission/:rid/reply` | 提交权限裁决 `once/always/reject` | 黄 | `client.rs:167-179` | 无 | 上游 permission 生产者缺（R4） |
| TUI-131 | TUI | API | `POST /api/session/:id/question/:rid/reply` | 提交提问回答 `answers: string[][]` | 黄 | `client.rs:185-193`；`app.rs:959` | 无 | 同上 |
| TUI-132 | TUI | API | `GET /api/session/:id/children` | 只读派生子会话 | 黄 | `client.rs:202-203` | 无 | 无直接单测 |
| TUI-133 | TUI | API | `GET /api/session`（回退 `/session`） | 只读会话列表 | 黄 | `client.rs:209-210` | 无 | 无直接单测 |
| TUI-134 | TUI | API | `GET /api/session/:id/message?after_seq=&limit=` | 分页拉历史（旧桥 502 时回退无 cursor 拉取） | 黄 | `client.rs:543,594-620` | 无 | 无直接单测 |
| TUI-135 | TUI | 事件 | `GET /api/event`（SSE） | 订阅全局事件流，逐行解析为 RawEvent | 黄 | `client.rs:321-375` | 无 | 依赖真实桥/核 live |
| TUI-136 | TUI | 事件 | `message.part.delta`（文本 delta / 累积 text） | 流式追加到同一 part；累积快照幂等；过期短快照不缩小 | 绿 | `event_adapter.rs:363-399`；测试 W2 stream_sync 26 PASS | 无 | Phase 2 真实 delta 流联调 |
| TUI-137 | TUI | 事件 | reasoning/thinking 帧 | 思考段累积流式；busy 保持 | 绿 | `event_adapter.rs:332-361` | 无 | thinking 帧未在 Phase1 观测（R1，未测 live） |
| TUI-138 | TUI | 事件 | tool 帧（tool/name/state/callID/output） | 工具调用/结果按 callID 更新一条工具项 | 绿 | `event_adapter.rs:240,488-500` | 无 | 无 |
| TUI-139 | TUI | 事件 | `message.user` / user 帧 | 追加用户消息、重新武装流式 | 绿 | `event_adapter.rs:222,325-330` | 无 | 无 |
| TUI-140 | TUI | 事件 | assistant message 信封（text / parts[]） | 结算到同一助手块（不新开行，避免与 delta 双显） | 绿 | `event_adapter.rs:291-322` | 无 | 无 |
| TUI-141 | TUI | 事件 | permission / question 帧 | 置 pending 决策（session_id + request_id + kind + summary） | 绿 | `event_adapter.rs:246,563-596` | 无 | 真实生产者缺（R4） |
| TUI-142 | TUI | 事件 | permission/question `replied/resolved/answered/cancel` | 清除 pending | 绿 | `event_adapter.rs:565-572` | 无 | 无 |
| TUI-143 | TUI | 事件 | session.status busy/idle/retry | busy↔idle 切换、记时长、spinner 联动 | 绿 | `event_adapter.rs:251,502-519` | 无 | 无 |
| TUI-144 | TUI | 事件 | `session.created` / `session.updated` | 索引进只读集群树并重建 | 绿 | `event_adapter.rs:193-201,535-551` | 无 | W3 session_view 37 PASS |
| TUI-145 | TUI | 事件 | `session.deleted` | 从集群索引删除并重建 | 绿 | `event_adapter.rs:194,522-532` | 无 | 无 |
| TUI-146 | TUI | 事件 | session error 帧 | 转写错误行 + 错误横幅 + toast，清 busy | 绿 | `event_adapter.rs:259-269` | 无 | 无 |
| TUI-147 | TUI | 事件 | terminal / TX4 投影帧 | 诊断性事务投影（与会话无关）直接呈现 | 黄 | `event_adapter.rs:178-189,614-619` | 无 | 无直接断言 |
| TUI-148 | TUI | 事件 | `server.*` / `hsg_*` / heartbeat / step-start/finish | 传输级/控制级帧丢弃（不产生转写行） | 黄 | `event_adapter.rs:276-286` | 无 | 无直接断言 |
| TUI-149 | TUI | 事件 | 会话作用域过滤 | 全局流中仅当前会话内容入转写；无归属恒显示；有归属未选则暂丢 | 绿 | `event_adapter.rs:204-218` | 无 | 无 |
| TUI-150 | TUI | 事件 | 帧级幂等（id/seq） | 重放/重复帧只应用一次（增量 delta 不双加） | 绿 | `event_adapter.rs:162-176,449-457` | 无 | 无 |
| TUI-151 | TUI | 事件 | 中断后流抑制 | 中断后丢弃被取消流的内容帧，直到新用户轮 | 绿 | `event_adapter.rs:220-237`；`app.rs:531` | 无 | 无 |
| TUI-152 | TUI | 事件 | 历史水合合并（dedupe + 空覆盖守卫） | 历史前置合并、按 (message,part) 去重、空历史不清屏、保留 live 元数据 | 黄 | `event_adapter.rs:75-138` | 无 | SS-013 历史水合残余（CP5 挡用残余3之一） |

---

## 七、渲染 / 显示子面（`ui/{layout,markdown,cjk,cluster_tree,scroll,theme,deep_link}.rs`）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| TUI-153 | TUI | 交互 | Home 空态屏 | 显示 eureka 标题/连接态（已连 or spinner 加载）/入口提示，垂直居中 | 黄 | `layout.rs:184,254-296` | 无 | 渲染快照仅 F42_SNAPSHOT_DIR gated |
| TUI-154 | TUI | 交互 | 转写标题栏 | 显示 title · 短会话 id；busy 时追加省略号 | 黄 | `layout.rs:242-252` | 无 | 无直接断言 |
| TUI-155 | TUI | 交互 | 侧栏自动/最小/覆盖 | 宽≥100 自动显示；<48 硬隐藏；Ctrl+B 取反有效态；宽度 1/3 夹 20..42 | 黄 | `layout.rs:81-88,162-172`；`app.rs:536` | 无 | CH-003 修复，无单测 |
| TUI-156 | TUI | 交互 | 侧栏当前高亮/空态/滚动 | 当前会话 `▸` 高亮加粗；无会话显示「（无会话）」；offset 滚动 | 黄 | `layout.rs:298-342` | 无 | CH-005 侧栏滚动 P0 曾缺 |
| TUI-157 | TUI | 交互 | composer 渲染 + 光标 | 首行 `›` 前缀、多行续行缩进、按 CJK 宽度定位光标 | 黄 | `layout.rs:344-404` | 无 | 无直接断言 |
| TUI-158 | TUI | 交互 | hint 上下文提示行 | 随 leader/modal/palette/pending/busy/子会话/slash 状态切换提示 | 黄 | `layout.rs:406-460` | 无 | 无直接断言（W4 footer 部分） |
| TUI-159 | TUI | 交互 | status 状态栏 | spinner/耗时/连接/会话/档位/权限/cwd/分支等上下文 | 黄 | `layout.rs:462`（起） | 无 | CH-001/002/017 P0 部分 |
| TUI-160 | TUI | 交互 | busy spinner | 生成/等待期动态旋转，避免「看起来静止」 | 黄 | `layout.rs:130,278,469` | 无 | W4 SH-002 修复 |
| TUI-161 | TUI | 交互 | toast | 5s 内显示短暂提示（操作反馈） | 黄 | `layout.rs:235-239` | 无 | 无直接断言 |
| TUI-162 | TUI | 交互 | 错误横幅 error_banner | 错误态显式可见 | 黄 | `layout.rs:40`；`app.rs:781,910` | 无 | 无直接断言 |
| TUI-163 | TUI | 交互 | pending 裁决浮层 | 有待决裁决时显示选项提示（a/1 · d/2 · r） | 黄 | `layout.rs:224-226`；`app.rs:224` | 无 | 无直接断言 |
| TUI-164 | TUI | 交互 | which-key 浮层 | leader 激活或 pinned 时显示键位表 | 黄 | `layout.rs:229-231,853` | 无 | SH-031，无直接断言 |
| TUI-165 | TUI | 交互 | palette 浮层 | 命令面板/slash 补全浮层 | 黄 | `layout.rs:227-228` | 无 | 绘制无直接断言 |
| TUI-166 | TUI | 交互 | modal 浮层（绘制次序最高输入面） | 模态绘制在 palette/whichkey 之上、toast 之下 | 黄 | `layout.rs:221-234` | 无 | 无直接断言 |
| TUI-167 | TUI | 交互 | markdown：标题/列表/行内粗斜体/行内码 | 把助手文本解析为逻辑样式行（heading/list/strong/italic/code） | 绿 | `ui/markdown.rs:166-290`；测试 `markdown.rs:300,309` | 无 | 无 |
| TUI-168 | TUI | 交互 | 围栏代码 + diff 行（+/-/@@） | 代码块渲染标题/结束符；diff 加/删/hunk 分型着色 | 绿 | `markdown.rs:87-127,112-121`；测试 `markdown.rs:319`（F42_MD_RED） | 无 | 无 |
| TUI-169 | TUI | 交互 | 长代码折叠 | 围栏代码 >16 行折叠为保留 14 行 + 「… (+N 行已折叠)」 | 绿 | `markdown.rs:46,145-164`；测试 `markdown.rs:341` | 无 | 无 |
| TUI-170 | TUI | 交互 | diff 统计 | 统计代码块内 +/- 行数（忽略 +++/--- 与代码外列表） | 绿 | `markdown.rs:53-76`；测试 `markdown.rs:332,335` | 无 | 无 |
| TUI-171 | TUI | 交互 | CJK 显示宽度 + 换行 | CJK 计 2 列、组合符 0；按显示宽度换行，不切宽字、不丢超宽字 | 绿 | `ui/cjk.rs:1-60`；测试 `cjk.rs:66-92` | 无 | 无 |
| TUI-172 | TUI | 交互 | 只读集群树 | 扁平会话→层级树（去重/缺父转根/破环/确定序/前序展平/缩进渲染/宽字截断） | 绿 | `cluster_tree.rs:60-203`；测试 `cluster_tree.rs:234-380`；只读守卫 `:329` | 无 | 无（纯只读，无写/控制 API） |
| TUI-173 | TUI | 交互 | 滚动状态（跟随/手动/比例） | 默认跟随最新；上滚入手动；滚到底恢复跟随；ratio 0..1 | 绿 | `ui/scroll.rs:22-64,71-80`；测试 `scroll.rs:95-151` | 无 | 无 |
| TUI-174 | TUI | 交互 | 深链 URL 构建 `eurekaagent://reveal` | 绝对路径+可选 line/lineEnd+source，百分号编码；相对/空/控制字符拒绝 | 绿 | `deep_link.rs:17-84`；测试 `deep_link.rs:164-207`（F42_P18_RED） | 无 | 无 |
| TUI-175 | TUI | 交互 | 深链 OS 打开 | Windows 用 `rundll32 url.dll,FileProtocolHandler`（=ShellExecute），无窗自旋；禁用 `cmd /c start` | 绿 | `deep_link.rs:100-148`；测试 `deep_link.rs:210-243`（F42_P18_CMD_RED） | 无 | 器械自检依赖 cherry 深链消费（P1.8 已闭合） |
| TUI-176 | TUI | 交互 | 主题（dark/light） | 两套语义色角色（user/assistant/reasoning/tool/error/diff/heading…），不硬编码颜色 | 绿 | `ui/theme.rs:9-160`；测试 `theme.rs:166`（F42_THEME_RED） | 无 | 无 |

---

## 八、剧本 / 工作包（spec 对标功能语义；`spec.md|tasks.md|checklist.md`）

| id | 面 | 入口类型 | 具体入口 | 期望功能语义 | 当前实现状态 | 证据 | 与136案映射 | 差距 |
|---|---|---|---|---|---|---|---|---|
| TUI-177 | TUI | 剧本 | P1.0 骨架（Rust 单文件 + 冻结 Cargo/main） | 可构建单文件 TUI、版本可查、Cargo/main 冻结 | 绿 | `tasks.md:28`；`checklist.md:37`（已闭合） | 无 | 无 |
| TUI-178 | TUI | 剧本 | P1.1 BridgeClient + SSE + 事件适配 | 连桥、订阅事件、delta/TX4 适配流式上屏 | 黄 | `tasks.md:29`；`checklist.md:38`（未闭合 R1） | 无 | thinking 帧未观测（R1） |
| TUI-179 | TUI | 剧本 | P1.2 渲染核心（分区/流式/虚拟滚动/CJK） | 正确布局、增量流式、键盘+鼠标滚动跟随、CJK 宽度 | 黄 | `tasks.md:30`；`checklist.md:39`（未闭合 R2） | 无 | manual 追新 UNDECIDABLE（R2） |
| TUI-180 | TUI | 剧本 | P1.3 输入/命令（composer/IME/paste/斜杠/档位/权限显示） | 多行编辑、粘贴、slash 补全、档位与权限状态可见 | 黄 | `tasks.md:34`；`checklist.md:40`（未闭合 R3） | 无 | 真机粘贴 UNDECIDABLE / IME BLOCKED(platform) |
| TUI-181 | TUI | 剧本 | P1.4 裁决规则（起源判定 + root 可裁 / spawned 摘除） | root（终端/GUI）可裁、spawned 无裁决入口等 root | 未测 | `tasks.md:39`；`checklist.md:41`（未闭合 R4） | 无 | root 真实裁决 BLOCKED：上游无 permission 生产者 |
| TUI-182 | TUI | 剧本 | P1.5 后端口（双向 + 消息类 allowlist + 无 decision） | 父子双向收发、裁决类拒绝、契约落盘 | 绿 | `tasks.md:31`；`checklist.md:42`（已闭合） | 无 | 跨进程 live 父端接线仍自述未证（server.rs 头注） |
| TUI-183 | TUI | 剧本 | P1.6 retarget | 切桥重置连接、旧桥任务不终止 | 绿 | `tasks.md:35`；`checklist.md:43`（已闭合） | 无 | 无 |
| TUI-184 | TUI | 剧本 | P1.7 只读集群树 | 子会话→正确文本树、无写无控制 | 绿 | `tasks.md:36`；`checklist.md:44`（已闭合） | 无 | 无 |
| TUI-185 | TUI | 剧本 | P1.8 深链（cherry token） | Ctrl-O→构建 reveal URL→OS 打开→IDE 跳转 | 绿 | `tasks.md:40`；`checklist.md:45`（已闭合） | 无 | 依赖 cherry 深链消费端 |
| TUI-186 | TUI | 剧本 | P1.9 GUI 一键拉起 TUI（GUI 人点=root / 机器=spawned 标记） | 连已有实例、存活、args 正确；GUI 人点可裁、机器起源可见标记+裁决关闭 | 绿 | `tasks.md:41`；`checklist.md:46`（已闭合） | 无 | 机器起源可见标记/裁决关闭 live 依赖 cherry（已闭合登记） |
| TUI-187 | TUI | 剧本 | P2.0 Phase 2 入口门 | Phase1 收口 + T1∧T2∧T3 + [V2] + C1/C2/C3 记录 | 未实现 | `tasks.md:48`；`checklist.md:65`（gated） | 无 | 门未开（T1/T2/T3 未满足） |
| TUI-188 | TUI | 剧本 | P2.1 TargetResolver（workspace→bridge_url） | 解析 workspace 起/复用栈、过资源门 | 未实现 | `glue/target_resolver.rs:1`；`tasks.md:51` | 无 | Phase 2 gated |
| TUI-189 | TUI | 剧本 | P2.2 init（无头 init + root 人批） | 未 init→root 人批→init→madoka on；已 init 直开 | 未实现 | `glue/init.rs:1`；`tasks.md:52` | 无 | Phase 2 gated |
| TUI-190 | TUI | 剧本 | P2.3 spawn_tui 库（F702 面-C 注册） | agent 可拉起/观测 TUI（库+约定；注册由 F702 执行） | 未实现 | `glue/spawn_tool.rs:1`；`tasks.md:53` | 无 | Phase 2 gated |
| TUI-191 | TUI | 剧本 | P2.4 canonical 对齐（T4 门） | 事件/终态/树与 canonical 对齐，不写第二真相 | 未实现 | `bridge/canonical.rs:1`；`tasks.md:54` | 无 | Phase 2 gated（另 T4） |
| TUI-192 | TUI | 剧本 | P2.5 跨目录审计 + root 可见 | 记录谁/何时/目录/surface_id 并 root 可见 | 未实现 | `tasks.md:55` | 无 | Phase 2 gated |
| TUI-193 | TUI | 剧本 | G2 全局锚点同步（主线程） | closeout 时更新 current-note 七字段 | 未实现 | `tasks.md:45`；`checklist.md:53`（未开始） | 无 | 主线程职责，未开始 |

---

## 九、关键缺口 Top 10

1. **P1.4 真实裁决 BLOCKED（TUI-181/TUI-089/TUI-141）**：root 面裁决仅有规则与按键，上游无 permission 生产者，端到端裁决未证（`checklist.md:41` R4）。
2. **P1.1 thinking 帧未观测（TUI-137/TUI-178）**：reasoning/thinking 流式已实现，但真实帧未在 Phase1 观测（R1）。
3. **P1.2 manual 追新 UNDECIDABLE（TUI-173/TUI-179）**：手动模式下的追新行为无法机判（R2）。
4. **IME 仅逻辑层 / 平台 BLOCKED（TUI-065/TUI-180）**：不调系统 IME API，真机 IME 与粘贴留存 UNDECIDABLE/BLOCKED(platform)（R3）。
5. **后端口跨进程父端接线未证（TUI-096–102/TUI-182）**：协议帧 validate/编解码/loopback 均有测，但完整双向跨进程 live（recipe `f42_p15_surface`）在 `server.rs` 自述仍 UNDECIDABLE。
6. **历史水合残余 SS-013（TUI-152）**：合并/去重/空覆盖守卫已实现，仍属 CP5 挡用残余 3 之一，待人类试用。
7. **GUI 人点/live 联调依赖 cherry（TUI-186/TUI-175）**：P1.9/P1.8 登记已闭合，但真实 GUI 一键与 IDE 跳转依赖 cherry 消费端 token 面。
8. **Phase 2 全点未实现（TUI-115/TUI-116/TUI-187–192）**：TargetResolver / init / spawn_tui / canonical / 审计均 stub，入口门 BLOCKED。
9. **渲染层多为「已实现无直接断言」（TUI-153–166）**：布局/侧栏/footer/toast/浮层依赖 gated 快照或 MDLT，缺逐元素单测；chrome P0 覆盖 10/16。
10. **CLI/env 解析无单测（TUI-117–125）**：`--bridge`/`--surface-*`/`EUREKA_*` 解析与 detect 仅靠 decide 矩阵间接覆盖，边界（缺值、空值、优先级）未逐条断言。

---

## 十、交接（三段）

- **(1) 工程过程**：读组级契约 → 逐文件读 module16 源码（command/composer/modal/layout/cluster_tree/markdown/cjk/deep_link/scroll/theme/palette/transcript + decision/* + surface/* + bridge/* + glue/* + app/main）→ 读四锚 spec → 按 schema 逐条枚举 → 汇总状态分布与缺口。
- **(2) 交接状态**：TUI 面枚举**已完成**（193 条）；等待统一中层合成 `SEM_BASELINE.md` / `SEM_GAP_vs_136.md`。
- **(3) 最终结果**：193 条（绿 105 / 黄 78 / 未实现 9 / 未测 1 / 红 0）；slash 9 canonical、surface 协议帧 8 类；关键缺口 Top 10 在案。**诚实边界**：状态基于静态读码 + spec/checklist 登记，未跑 cargo build / 单测 / MDLT；"绿"指在案证据（单测/红先证/MDLT 登记）存在，非本轮复跑。
