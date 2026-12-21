# DG · dialog 域语义清单（opencode TUI）

> 域 key：`dialog`｜前缀：`DG`｜负责叶：L5｜基线：`opencode/packages/tui/`（只读，证据相对该目录）
> 语义：权限裁决 / 提问回答 / 模型选择 / agent 选择 / 会话列表·新建·切换·重命名 / fork·timeline·message / 主题 / 状态 / 调试 / MCP / provider·org / stash / skill / tag / workspace / retry / toast / 系统通知，以及对话框框架与通用件。

## 语义子面清单（子面 → 条目段）

- **A 对话框框架（modal 遮罩 / size / Esc·Ctrl+C / 点遮罩关闭 / copy-on-select / 栈 / modal 键位）**：DG-001～DG-007
- **B 通用件 Alert / Confirm / Prompt**：DG-010～DG-012
- **C 选择列表 DialogSelect（模糊过滤 / 键位 / 鼠标 / 动作栏 / 当前项 / 截断 / 滚动 / locked / flat）**：DG-020～DG-028
- **D 导出选项**：DG-030
- **E 权限裁决（对话框 / 选项 / 全屏 / 各工具正文 / always 子确认 / reject 反馈 / 队列 / 窄屏 / 自动批准）**：DG-040～DG-048
- **F 提问（对话框 / 选项 / 键位 / 单选 / 多选 / 自定义答案 / Confirm 复核 / 鼠标 / 多选标记 / 拒绝 / 提示）**：DG-050～DG-060
- **G Toast 与系统通知**：DG-070～DG-072、DG-080～DG-084
- **H 会话列表 / 新建·切换 / 重命名 / 删除失败恢复**：DG-090～DG-101
- **I agent 选择**：DG-110
- **J 模型选择 / variant**：DG-120～DG-125、DG-130
- **K Provider 连接 / 自定义 / OAuth / API key / console 托管**：DG-140～DG-144
- **L 组织切换**：DG-150
- **M MCP 管理**：DG-160
- **N 状态总览 / 调试信息 / 主题列表**：DG-170、DG-180、DG-190
- **O Stash / Skill / 文件补全（tag）**：DG-200、DG-210、DG-215
- **P 移动会话 / 项目目录**：DG-220～DG-222
- **Q Workspace（Warp 选择 / 已有列表 / 管理 / 不可用 / 文件变更确认）**：DG-230～DG-234
- **R 重试动作**：DG-240
- **S Fork / Timeline / Message / Subagent 动作（routes/session 内对话框）**：DG-250～DG-253

## 条目表

| id | semantic | trigger | expected | data_source | priority | platform | evidence |
|---|---|---|---|---|---|---|---|
| DG-001 | 模态对话框：居中面板叠加全屏暗化遮罩，按 size 宽 60/88/116 列 | 任意 `dialog.replace(...)` 打开 | 遮罩全屏压暗；面板顶部留 height/4 居中；宽=medium60/large88/xlarge116，≤终端宽-2；窄终端收窄不溢出 | local state（dialog stack） | P1 | 终端宽度依赖 | src/ui/dialog.tsx:22, :40, :58 |
| DG-002 | Esc 关闭栈顶并回焦打开前焦点 | escape（modal） | 先清选择→栈顶 onClose→出栈→refocus；无对话框不动作 | local state + renderer | P1 | none | src/ui/dialog.tsx:105, :109, :116, :87 |
| DG-003 | Ctrl+C 等效 Esc 关闭栈顶 | ctrl+c | 清选择→onClose→出栈→回焦 | local state | P2 | none | src/ui/dialog.tsx:122, :126 |
| DG-004 | 点遮罩空白关闭，点面板内不关闭 | mouse 面板外/内 | 外 mouseup 关闭；内阻止冒泡；按下时有文本选择则该次释放不关闭 | local state + selection | P2 | mouse | src/ui/dialog.tsx:30, :51 |
| DG-005 | 对话框内选中文本松手即复制并 toast | mouse 选择后释放 | 写剪贴板 + toast 'Copied to clipboard'；清选择；选中态点击不关闭；不可写不复制 | clipboard + toast | P1 | mouse | src/ui/dialog.tsx:188, :191, :213 |
| DG-006 | 对话框栈 replace/clear 语义 | `dialog.replace` / `dialog.clear` | replace 先调旧 onClose 再置单条新栈；clear 依次 onClose 并清空；空栈恢复焦点 | local state | P2 | none | src/ui/dialog.tsx:139, :150, :158 |
| DG-007 | 栈非空压入 modal 键位模式屏蔽下层 | stack 非空（自动） | push 'modal'，清空 pop，期间 base 键位不抢占 | keymap mode stack | P2 | none | src/ui/dialog.tsx:81, :83 |
| DG-010 | Alert：标题+消息+ok，回车或点 ok 关闭 | `DialogAlert.show` / return / mouse | 标题粗体+消息；return 确认关闭；点 ok/esc 关闭；resolve | local state + Promise | P1 | none | src/ui/dialog-alert.tsx:16, :30, :59 |
| DG-011 | Confirm：cancel/confirm 两选项，左右切换回车执行 | `DialogConfirm.show` / left / right / return | 默认 confirm；左右切换；return 执行并关闭；Esc resolve undefined；cancel 可自定义标签 | local state + Promise | P1 | none | src/ui/dialog-confirm.tsx:26, :70, :93 |
| DG-012 | Prompt：单 textarea，回车提交 Esc 取消 null，busy 禁用 | `DialogPrompt.show` / return / escape / busy | 自动聚焦到末尾；回车 resolve plainText；Esc resolve null；busy 失焦变灰+spinner+禁提交 | local state + Promise | P1 | IME/宽字符（textarea） | src/ui/dialog-prompt.tsx:28, :33, :59, :100 |
| DG-020 | Select：标题/分类模糊过滤、分组、空态 'No results found' | 过滤框输入 | fuzzy（标题权重2/分类1）；按 category 分组；无结果空视图；disabled 排除 | fuzzysort + options | P1 | none | src/ui/dialog-select.tsx:154, :186, :599 |
| DG-021 | Select 键位导航：上下/翻页/首尾/回车/Esc | up/down/ctrl+p/ctrl+n、pageup/pagedown、home/end、return、escape | 上下循环；翻页10；home/end 首尾；return onSelect；Esc 关闭；移动调 onMove | local state + keymap | P1 | none | src/ui/dialog-select.tsx:290, :369, :451; src/config/keybind.ts:202 |
| DG-022 | Select 鼠标：悬停/按下选中，点击确认，选择文本时跳过 | mouse over/down/up | 进入 mouse 模式才 hover 改选中；按下定位；松开 onSelect；有文本选择跳过 | local state + selection | P2 | mouse | src/ui/dialog-select.tsx:639, :647, :659 |
| DG-023 | Select 动作栏：Tab/Shift+Tab 聚焦、快捷键触发、禁用项 | tab / shift+tab / 动作键 / mouse | 动作左右排列带键位标签；Tab 循环；回车/键/点击执行 onTrigger；disabled 变灰不可用 | local state + keymap | P1 | none | src/ui/dialog-select.tsx:143, :358, :512, :716 |
| DG-024 | Select 用 ● 与主色标记当前项 | props.current 命中 | 当前项 '●' + primary 色，与高亮选中区分 | props.current | P1 | none | src/ui/dialog-select.tsx:755, :749 |
| DG-025 | Select 长标题/描述/详情截断策略 | 超宽 | 标题约61列截断（可选左截断/关闭）；详情按宽-12 中截断；描述附标题后；footer 右对齐 | terminal dimensions | P2 | 终端宽度/宽字符 | src/ui/dialog-select.tsx:697, :774, :783 |
| DG-026 | Select 自动滚动并限高（约半屏-6） | 移动/过滤变化 | 视口高度=min(行数, 高/2-6)；选中项滚入可视；居中移动；到顶贴顶 | terminal + local state | P1 | 终端尺寸依赖 | src/ui/dialog-select.tsx:213, :311, :325 |
| DG-027 | Select locked：加载/错误锁定全部交互 | `locked=true` | 移动/提交/动作/鼠标均不生效；常配隐藏过滤与错误视图 | props.locked | P2 | none | src/ui/dialog-select.tsx:291, :345, :504, :643 |
| DG-028 | Select flat：过滤时取消分组扁平展示 | `flat` 且过滤非空 | grouped 退化为无标题单组，footer 回退显示 category | local state | P2 | none | src/ui/dialog-select.tsx:184, :687 |
| DG-030 | 导出选项：文件名 + 四项包含开关，Tab/空格/回车 | session 命令 'Export session transcript'（/export） | Filename 预填；Tab 循环5项；非 filename 时 space 切换；回车交导出；Esc 取消 null；底部提示随焦点 | local state + 调用方 | P2 | IME/宽字符（filename） | src/ui/dialog-export-options.tsx:36, :58, :99; src/routes/session/index.tsx:944 |
| DG-040 | 权限裁决：'Permission required' + 工具相关标题/正文 | `permission.asked`（首条，composer 上方） | 权限优先于提问显示；△+标题行、图标+工具标题、按类型正文；无请求不显示 | SSE permission.asked + sync | P0 | none | src/routes/session/permission.tsx:385, :194; src/routes/session/index.tsx:1283 |
| DG-041 | 权限选项：Allow once/always/Reject，左右切换回车 Esc 拒绝鼠标点选 | left/h、right/l、return、escape、mouse | 三选项默认 Allow once；左右循环、鼠标悬停/点击；回车执行；Esc=Reject；经 permission.reply 回核 | REST permission.reply + local | P0 | mouse（可点选） | src/routes/session/permission.tsx:405, :408, :426, :683 |
| DG-042 | 权限全屏切换（看长 diff） | ctrl+f（permission.prompt.fullscreen） | 受限高度(maxHeight15) ↔ 近全屏 Portal 浮层；提示 fullscreen/minimize 随状态 | local state + keymap | P1 | 终端尺寸依赖 | src/routes/session/permission.tsx:542, :557, :628, :637 |
| DG-043 | 权限正文按类型渲染（edit diff/read/glob/grep/list/bash/task/webfetch/websearch/external_directory/doom_loop/兜底） | permission 字段 | edit 宽>120 分屏否则 unified（stacked 强制 unified；无 diff 显示 'No diff provided' 可滚动）；其余显示路径/pattern/命令/子代理/URL/query/目录/告警/'Call tool X' | metadata + part input | P1 | 终端宽度依赖（>120 分屏） | src/routes/session/permission.tsx:199, :271, :332, :372 |
| DG-044 | always 二次确认：列 pattern 或通配说明，确认/取消 | 选 'Allow always' | 进入 'Always allow'；['*'] 说明允许至重启；否则逐条列 pattern；Confirm 发 reply=always；Cancel/Esc 回退不发裁决 | permission.always + REST | P1 | none | src/routes/session/permission.tsx:138, :143, :163, :168 |
| DG-045 | 子会话拒绝可填反馈理由回传模型 | 子会话选 Reject→RejectPrompt；return/escape | 'Reject permission'+'Tell OpenCode what to do differently'；回车 reply=reject 带 message；Esc 返回；非子会话直接 reject 不带 message | REST permission.reply(message) | P1 | IME/宽字符（textarea） | src/routes/session/permission.tsx:413, :443, :468, :179 |
| DG-046 | 权限/提问显示优先级：有权限先权限，清零后提问 | 队列变化 | permissions>0 渲染首条权限；否则 questions>0 渲染提问；一次仅队列头一条 | sync 队列 | P1 | none | src/routes/session/index.tsx:1283, :1289 |
| DG-047 | 权限对话框窄终端（<80）选项竖排 | 终端宽<80 | 选项/提示从横向改纵向，避免挤压；宽终端横排 | terminal dimensions | P2 | 终端宽度依赖 | src/routes/session/permission.tsx:541, :665 |
| DG-048 | 自动批准权限模式开关 | 命令 'permission.mode' | 切换 local.permission.mode 并清空对话框；开启后权限自动放行 | local state | P2 | none | src/app.tsx:946, :951 |
| DG-050 | 提问对话框：单问题或多问题（带 Confirm 标签） | `question.asked`（无权限时） | 单选无标签栏选中即提交；多问题 header 标签+Confirm；正文 question（多选加 '(select all that apply)'）+编号选项/描述；answered 标签正文色 | SSE question.asked + REST | P0 | none | src/routes/session/question.tsx:21, :296, :353, :358 |
| DG-051 | 提问选项渲染：编号/标签/描述 + 自定义项 | options 与 custom!==false | 每项 'N. 标签'+description；多选 '[✓]/[ ]'；单选选中 '✓'；custom 末尾追加输入项（编号=选项数+1） | 请求体 + local | P1 | none | src/routes/session/question.tsx:364, :384, :400, :417 |
| DG-052 | 提问键位：左右/Tab 切题、上下移动、1-9 直选、回车、Esc 拒绝 | left/h、right/l、tab、shift+tab、up/k、down/j、1-9、return、escape | 左右/Tab 循环问题(含 Confirm)；上下/j/k 循环选项；1-9 直选并执行；回车执行；Confirm 回车提交、Esc 拒绝 | local + keymap（question 模式） | P1 | none | src/routes/session/question.tsx:209, :227, :250, :128 |
| DG-053 | 单选提问选中即回复并关闭 | 单问题且非 multiple | 立即 question.reply([[answer]])，无 Confirm；自定义路径先编辑再提交 | REST question.reply | P1 | none | src/routes/session/question.tsx:73, :64 |
| DG-054 | 多选提问：切换勾选，收集后 Confirm 提交 | multiple=true | 已选取消/未选加入；不自动提交；切 Confirm 统一提交；自定义答案可多选累积 | local + REST | P1 | none | src/routes/session/question.tsx:85, :121, :250 |
| DG-055 | 自定义答案编辑：内联 textarea，回车提交 Esc 取消、清空命令 | 选自定义→editing；return/escape/prompt.clear | 展开 textarea(占位'Type your own answer',1–6行,自动聚焦末尾)；回车提交(单选回复/多选加入)；Esc 退出保留预览；空回车清除退出；prompt.clear 先清空再退出 | local + REST | P1 | IME/宽字符（textarea） | src/routes/session/question.tsx:105, :133, :151, :427 |
| DG-056 | Confirm 复核页：逐题显示答案，未答标红，回车提交全部 | 多问题切 Confirm | 'Review'；每行 'header: 答案'，未答 '(not answered)' 错误色；return 提交全量 answers；Esc 拒绝 | local + REST | P1 | none | src/routes/session/question.tsx:458, :251 |
| DG-057 | 提问鼠标：点标签切换、点选项选择，选择文本时跳过 | mouse hover/down/up | hover 高亮；点标签 selectTab；点选项 moveTo+selectOption；有选中文本不触发 | local + selection | P2 | mouse | src/routes/session/question.tsx:315, :369, :401 |
| DG-058 | 多选标记与已答视觉区分 | multiple=true / 已有答案 | 多选 '[✓]'/'[ ]'；已选 success 色；标签 answered 正文色；单选尾随 '✓' | local state | P1 | 宽字符（✓） | src/routes/session/question.tsx:384, :58, :327 |
| DG-059 | 拒绝/关闭提问 | Esc / app.exit（question 模式） | 调 question.reject 取消，不提交答案 | REST question.reject | P1 | none | src/routes/session/question.tsx:57, :219 |
| DG-060 | 提问底部键位提示随模式变化 | 标签/多选/单选/Confirm 变化 | 非单选 '⇆ tab'；非 Confirm '↑↓ select'；enter 提示 submit/toggle/confirm；恒显 'esc dismiss' | local state | P2 | none | src/routes/session/question.tsx:480, :503, :508 |
| DG-070 | Toast：右上浮层，variant 着色，自动消失，新替换旧 | `toast.show(...)` | 右上(top/right=2)，最大宽 min(60,宽-6)；左右边框按 variant；可选粗体标题；按词换行；默认5000ms；重复只留一条并重置计时 | local + setTimeout | P0 | 终端宽度依赖 | src/ui/toast.tsx:20, :35, :61, :65 |
| DG-071 | toast.error 归一化消息 | `toast.error(err)` | Error 显其 message；非 Error 显 'An unknown error has occurred'；error variant | local state | P1 | none | src/ui/toast.tsx:69, :76 |
| DG-072 | 插件经 tui.toast.show 事件弹 toast（按 workspace 过滤） | event tui.toast.show | 用负载 title/message/variant/duration 调 show；非当前 workspace 忽略 | event tui.toast.show | P1 | none | src/app.tsx:990, :992 |
| DG-080 | 提问到达系统通知+提示音（去重到答复/拒绝） | question.asked / replied / rejected | 未处理则 notify：标题=会话名、'Question needs input'、失焦弹通知、sound=question；同 id 去重，答复/拒绝后解除 | event question.* + attention | P1 | none（宿主通知/声音） | src/feature-plugins/system/notifications.ts:9, :35, :41 |
| DG-081 | 权限请求系统通知+提示音（去重到答复） | permission.asked / replied | 未处理则 notify：'Permission needs input'、失焦弹通知、sound=permission；同 id 去重，replied 解除 | event permission.* + attention | P1 | none（宿主通知/声音） | src/feature-plugins/system/notifications.ts:49, :55 |
| DG-082 | 会话忙碌转空闲通知完成（子代理 subagent_done） | session.status busy/retry→idle | busy 记 active；idle 且曾 active 则 'Session done'（普通 done / 子代理 subagent_done）；未 active 不通知；期间报错则抑制 done | event session.status + state.session | P1 | none（宿主通知/声音） | src/feature-plugins/system/notifications.ts:59, :71, :77 |
| DG-083 | 会话错误通知（一次，抑制随后完成） | session.error（active 时） | 标记 errored+notify：Aborted→'Session aborted'；SSE timeout→'Model stopped responding'；其他→'Session error'，sound=error；随后 idle done 被抑制 | event session.error | P1 | none（宿主通知/声音） | src/feature-plugins/system/notifications.ts:20, :80 |
| DG-084 | 子会话通知仅发声不弹系统通知 | parentID 存在（子代理） | notification=false，sound 仍 always 播放 | state.session.parentID | P2 | none（声音） | src/feature-plugins/system/notifications.ts:11, :15 |
| DG-090 | 会话列表：Pinned/Today/日期分组，当前标记、忙碌 spinner、快捷槽号 | 命令 'session.list'（<leader>l）/ /sessions | large；Pinned 置顶余按更新时间分组；当前高亮；busy/retry 显示 spinner；快捷槽显示槽号 | REST session.list + sync + local | P0 | none | src/component/dialog-session-list.tsx:208, :236, :268; src/app.tsx:570 |
| DG-091 | 会话搜索：防抖远端检索+本地标题过滤，空查询回退浏览 | 过滤框输入（防抖150ms） | 有查询请求 search/limit30；无查询 roots/limit100；再本地标题包含；保留当前/置顶 | REST session.list(search) | P1 | none | src/component/dialog-session-list.tsx:62, :89, :24 |
| DG-092 | 选择会话即路由跳转并关闭 | 回车/点击某会话 | route.navigate(session,id) 切换并 dialog.clear() | local route + sync | P0 | none | src/component/dialog-session-list.tsx:283, :284 |
| DG-093 | 会话动作：pin/unpin、删除（二次确认）、重命名 | session.pin.toggle / session.delete / session.rename | pin 切换置顶；delete 首改 'Press <hint> again to confirm' 红底，再触发才删；rename 开重命名；移动清除待删 | REST session.delete + local + sync | P1 | none | src/component/dialog-session-list.tsx:290, :298, :347, :246 |
| DG-094 | 删除失败：工作区会话进恢复流程，普通会话错误 toast | session.delete 失败/异常 | workspace 会话→DialogSessionDeleteFailed；否则 toast 'Failed to delete session'；成功刷新，workspace 非 connected 刷新会话 | REST + toast + dialog | P1 | none | src/component/dialog-session-list.tsx:101, :310, :314 |
| DG-095 | 会话列表底部快捷切换范围提示 | 有快捷槽且配置 quick_switch.1/9 | 有槽显示 'switch <leader>1-9' 或 '<first> through <last>' | local.session.slots + keymap | P2 | none | src/component/dialog-session-list.tsx:197, :203, :360 |
| DG-096 | 会话列表 preserveSelection + skipFilter + large | 打开/刷新 | skipFilter 用 onFilter 走远端；preserveSelection 刷新保留选中；进入设 large | local state | P2 | none | src/component/dialog-session-list.tsx:276, :277, :269 |
| DG-097 | 会话列表数据回退：请求失败回退已同步会话 | session.list 失败/pending | search→browse→sync.data.session 逐级回退；错误不崩溃；session.deleted 移除 | REST + sync + event | P1 | none | src/component/dialog-session-list.tsx:79, :95, :34 |
| DG-098 | 新建会话入口：/new（别名 clear）回 home 并关闭对话框 | 命令 'session.new' / slash | route.navigate(home) + dialog.clear() | local route + dialog | P0 | none | src/app.tsx:581, :588 |
| DG-100 | 重命名会话：预填标题，回车保存 Esc 取消 | session.rename 动作/命令 | Prompt 'Rename Session' value=当前标题；回车 session.update(title) 关闭；Esc 取消 | REST session.update + sync | P1 | IME/宽字符（textarea） | src/component/dialog-session-rename.tsx:11, :20; src/routes/session/index.tsx:507 |
| DG-101 | 删除失败恢复：删工作区 / 恢复到新工作区，左右切换回车 | 会话删除因工作区不可用失败 | 显示会话名/工作区名；'Delete workspace' 与 'Restore to new workspace'；←/↑ 删、→/↓ 恢复；回车执行，false 停留，成功 onDone 回列表；Esc 关闭 | REST workspace.remove + dialog | P2 | none | src/component/dialog-session-delete-failed.tsx:21, :43, :53 |
| DG-110 | 切换 agent：列表+native/描述说明，当前标记，选中生效 | 命令 'agent.list'（<leader>a）/ /agents | 'Select agent'；description=native/描述；current=当前；选择 local.agent.set 并关闭 | local.agent + dialog | P1 | none | src/component/dialog-agent.tsx:10, :21; src/app.tsx:677 |
| DG-120 | 模型选择：Favorites/Recent 分区 + 按 provider 分组，显示 Free | 命令 'model.list'（<leader>m）/ /models | 已连接显 Favorites/Recent（去重）；其余按 provider 分组排除 deprecated；cost.input=0 且 opencode 标 'Free'；-nano disabled；current | sync.provider + local.model | P0 | none | src/component/dialog-model.tsx:23, :53, :82; src/app.tsx:629 |
| DG-121 | 模型搜索：标题/分类模糊，扁平结果 | 过滤框输入 | 非空对 providerOptions+popular 做 fuzzy(title,category)，扁平；空查询显示分区 | fuzzysort + sync | P1 | none | src/component/dialog-model.tsx:119, :177, :178 |
| DG-122 | 未连接显示热门 provider 入口（≤6） | !connected 且无过滤 | 追加 'Popular providers' 前6项；已连接不显示 | createDialogProviderOptions + useConnected | P1 | none | src/component/dialog-model.tsx:108, :21 |
| DG-123 | 选择模型后按 variant 支持决定关闭或续开 variant | 选择模型 | local.model.set(...,recent)；variant 有效/default→关闭；有 variant 列表→替换 variant 对话框；无→关闭 | local.model + dialog | P1 | none | src/component/dialog-model.tsx:142, :147, :150 |
| DG-124 | 模型动作：连接/查看 provider、收藏 | ctrl+a（model.dialog.provider）、ctrl+f（model.dialog.favorite） | provider 动作按连接状态显示 'Connect provider'/'View all providers' 并替换；favorite 仅已连接显示，切换收藏 | keymap + local.model | P1 | none | src/component/dialog-model.tsx:160, :169; src/config/keybind.ts:119 |
| DG-125 | 指定 provider 打开模型对话框：标题=provider 名，仅列该 provider | `DialogModel(providerID=...)` | 标题=provider.name（缺省 'Select model'）；仅该 provider 模型；禁用分区与热门 | sync + props | P2 | none | src/component/dialog-model.tsx:132, :72, :136 |
| DG-130 | variant 选择：Default + 可用变体，选中生效 | 命令 'variant.list'（/variants）/ 模型切换后跳转 | 'Select variant'；首项 Default（清空），其余变体；current=已选；选择设置并关闭；无变体命令改 toast 'No variants available' | local.model.variant + dialog | P1 | none | src/component/dialog-variant.tsx:10, :32; src/app.tsx:712 |
| DG-140 | 连接 provider：热门优先+名称排序，已连接 ✓，含 Other 自定义 | 命令 'provider.connect'（/connect）/无 provider 自动弹 | 'Connect a provider'；热门置前分类 Popular/Providers；已连接✓ gutter；console 托管显 activeOrgName；末尾 'Other' | sync.provider_next + console + useConnected | P1 | none | src/component/dialog-provider.tsx:47, :138, :228; src/app.tsx:738 |
| DG-141 | 自定义 provider id 输入与校验（Other→API key） | 选 'Other' | Prompt 输入 id；去空格/去 @ai-sdk/；合法（小写字母数字开头含 -_）进 API key；非法错误 toast 重输；取消返回 | DialogPrompt + normalize + toast | P2 | IME/宽字符（textarea） | src/component/dialog-provider.tsx:80, :94, :105 |
| DG-142 | OAuth：选认证方式→逐项 prompt→代码/自动回调 | 选择 OAuth provider | 多方式先选 method；prompts 按 select/text 收集(when 条件)；code 弹授权码(错误 'Invalid code')；auto 开 URL+'Waiting for authorization...'+c 复制码，成功 dispose+bootstrap 跳模型；失败 toast 关闭 | REST oauth.authorize/callback | P2 | mouse（链接）/剪贴板 | src/component/dialog-provider.tsx:148, :185, :265, :425 |
| DG-143 | API key 连接：输入密钥，按 provider 显说明，保存后跳模型 | 选 API 类/自定义 provider | Prompt 占位 'API key'；opencode/opencode-go 显说明与链接；非空 auth.set(api,key,metadata)+dispose+bootstrap；自定义未配置提示需 opencode.json 并关闭；否则跳模型 | REST auth.set + sync | P2 | IME/宽字符（密钥） | src/component/dialog-provider.tsx:358, :395, :407 |
| DG-144 | console 托管 provider 选中不进入本地 auth | 选 console 托管 provider | onSelect 直接 return，不弹 auth/不改凭据 | isConsoleManagedProvider | P2 | none | src/component/dialog-provider.tsx:135, :146 |
| DG-150 | 切换组织：加载/空/错误态，按账号分组，选中切换并 toast | 命令 'console.org.switch'（/org，可切组织>1） | 'Switch org'；加载 'Loading orgs...'、空 'No orgs found'、失败锁定 'Could not load orgs'+错误；按 email/host 分组、active 置前 current；切换 switchOrg→dispose→toast 'Switched to <name>' 关闭；选 active 关闭 | REST console.listOrgs/switchOrg | P2 | none | src/component/dialog-console-org.tsx:32, :61, :92; src/app.tsx:748 |
| DG-160 | MCP 管理：列表状态，空格切换启用，选中不关闭 | 命令 'mcp.list'（/mcps） | 'MCPs'；description=状态、footer '✓ Enabled'/'○ Disabled'/'⋯ Loading'；空格切换并刷新状态；进行中禁再切；选中不关闭，仅 Esc 关闭 | sync.mcp + local.mcp + REST | P1 | none | src/component/dialog-mcp.tsx:28, :51, :80; src/app.tsx:686 |
| DG-170 | 状态总览：MCP/LSP/Formatter/Plugin 计数与逐项 | 命令 'opencode.status'（<leader>s）/ /status | MCP 各状态（Connected/failed/Disabled/Needs auth+命令/client registration）；LSP+root；Formatters；Plugins+版本；空态 'No MCP Servers'/'No Formatters'/'No Plugins'；Esc 关闭 | sync.mcp/lsp/formatter/config | P1 | none | src/component/dialog-status.tsx:53, :96, :121; src/app.tsx:763 |
| DG-180 | 调试信息：版本/日期/OS/终端/会话/模型，回车或点 copy 复制 | 命令 'opencode.debug'（/debug） | large；列出各字段；回车/点 copy 复制并 toast 'Debug info copied to clipboard'，按钮 '✓ copied'；提示分享；Esc 关闭 | version + system + local + route | P2 | none | src/component/dialog-debug.tsx:24, :36, :79; src/app.tsx:772 |
| DG-190 | 主题列表：移动即时预览，确认保存，取消/过滤回退 | 命令 'theme.switch'（<leader>t）/ /themes | 'Themes' 排序；移动即时 theme.set 预览；回车确认关闭；Esc 未确认恢复初始；过滤空恢复初始、有过滤预览首个 | useTheme 注册表 | P1 | none（终端配色） | src/component/dialog-theme-list.tsx:6, :19, :28; src/app.tsx:781 |
| DG-200 | Stash 列表：最近优先，预览/相对时间/行数，选择恢复删除二次确认 | 命令 'prompt.stash.list'（有草稿） | 'Stash'；最新在前；title=首行截断约50、description=相对时间、footer=~N lines；选择恢复并移除关闭；delete 二次确认 'Press <hint> again to confirm' | usePromptStash 本地 | P1 | none | src/component/dialog-stash.tsx:37, :62, :71; src/component/prompt/index.tsx:771 |
| DG-210 | Skill 列表：技能名+描述，选择插入 /技能 | 命令 'prompt.skills'（/skills） | 'Skills'，large；title 对齐名、description 去空白、分类 Skills；过滤 'Search skills...'；失败锁定 'Could not load skills'+错误；选择填入 '/<skill> ' 并关闭 | REST app.skills + prompt | P1 | none | src/component/dialog-skill.tsx:21, :35, :52; src/component/prompt/index.tsx:514 |
| DG-215 | 文件自动补全：按查询列≤5文件，选择回填 | DialogTag（title 'Autocomplete'）；源码内未找到活动挂载点 | find.files 取前5作选项；选择 onSelect 并关闭；请求错误空列表 | REST find.files | P2 | none | src/component/dialog-tag.tsx:17, :30, :41 |
| DG-220 | 移动会话：列项目目录/子目录，新建/删除(二次确认)/刷新 | 命令 'session.move'（/move） | xlarge；'Move session'（操作时附 spinner）；Current/Other 分组根目录+子目录（左截断）；选择回调；new(ctrl+m)/delete(ctrl+d 二次确认)/refresh(ctrl+r)；移动清待删；可过滤 | REST project.directories/projectCopy + sync | P2 | none（路径宽字符/截断） | src/component/dialog-move-session.tsx:112, :286, :318; src/component/prompt/move.tsx:73 |
| DG-221 | 删除项目目录：有改动先确认，删当前目录回 home/主目录 | 删除目录（二次确认后） | 仅 strategy 根目录；需 force 时查 vcs.status 弹文件变更确认，确认后 force，否则重开；失败错误 toast；删当前目录导航 home 或 mainDir | REST projectCopy.remove + vcs.status | P2 | none | src/component/dialog-move-session.tsx:210, :235, :193 |
| DG-222 | 移动会话目录加载失败视图 | 首次加载失败且无缓存 | 锁定并显示 'Could not load project directories'+错误；刷新失败但已有列表保持可用；重开重试 | REST project.directories 错误 | P2 | none | src/component/dialog-move-session.tsx:96, :302, :84 |
| DG-230 | Warp 工作区选择：新建适配器 / None / 最近连接 / 查看全部 | 命令 'workspace.set'（/warp，实验开关） | 'Warp' 无过滤；'New workspace' 列适配器；'Choose workspace' 含 None、最近3 connected、>3 时 'View all workspaces'；选择 None/新建/已有回传；查看全部替换 Existing 列表 | REST workspace.adapter.list + project | P2 | none | src/component/dialog-workspace-create.tsx:178, :209, :72; src/component/prompt/index.tsx:535 |
| DG-231 | 已有工作区列表（Warp 内查看全部） | 选 'View all workspaces' | 'Existing Workspace'；仅 connected 且排除当前；选择回传 id/type/name | project.workspace | P2 | none | src/component/dialog-workspace-create.tsx:276, :282, :298 |
| DG-232 | 工作区管理：列工作区+连接状态，展开详情，删除二次确认 | 命令 'workspace.list'（/workspaces，实验开关） | large；按名排序，status 点 success/error；选中切换详情(directory)；delete 首改 'Delete <name>? Press delete again'、删中 'Deleting...'；失败错误 toast；删当前清空回 home；Esc 关闭 | project.workspace + REST workspace.remove | P2 | none | src/component/dialog-workspace-list.tsx:33, :58, :95; src/app.tsx:610 |
| DG-233 | 工作区不可用：询问是否恢复到新工作区 | 会话工作区不可用 | 'Workspace Unavailable'+说明；cancel/restore，←cancel →restore；回车执行；cancel 关闭；restore false 停留；Esc 关闭 | dialog + 恢复回调 | P2 | none | src/component/dialog-workspace-unavailable.tsx:15, :26, :34 |
| DG-234 | 文件变更确认：列 A/M/D+增删行，选 yes/no 是否带走 | 移动/Warp/删工作区时有未提交改动 | 标题默认 'File Changes Found'；≤8 行文件、A/M/D 与 +add/-del；左右选 yes/no，回车确认，Esc undefined；确认 onSelect 并关闭 | REST vcs.status + 调用方 | P2 | none（文件名左截断） | src/component/dialog-workspace-file-changes.tsx:27, :46, :133 |
| DG-240 | 重试动作：标题+消息+可选链接，don't show again 与主操作二选一 | DialogRetryAction.show | 默认 action；左/右/Tab 切换；回车执行（action 开链接关闭 / dismiss 关闭回 true）；Esc/点 esc 关闭回 false；opencode.ai/go 叠加 BgPulse | local + open() | P2 | mouse（链接） | src/component/dialog-retry-action.tsx:43, :47, :81, :150 |
| DG-250 | 从时间线 Fork：Full session 或某用户消息为分叉点 | 打开 fork-from-timeline | large；首项 'Full session'，其后用户消息（单行文本/时间 footer/倒序）；移动 onMove；选择 session.fork（可带 messageID）导航新会话并回填 prompt | sync + REST session.fork | P2 | none | src/routes/session/dialog-fork-from-timeline.tsx:22, :47, :75 |
| DG-251 | 时间线：列用户消息（倒序），选择跳消息详情 | 打开 timeline | large；仅用户消息（非 synthetic/ignored），title 单行、footer 时间、倒序；移动 onMove；选择替换 Message Actions | sync message/part | P2 | none | src/routes/session/dialog-timeline.tsx:22, :35, :46 |
| DG-252 | 消息操作：Revert / Copy / Fork | 在时间线/用户消息打开 Message Actions | 'Message Actions'；Revert 撤销并回填 prompt；Copy 复制非 synthetic 文本；Fork 以该消息分叉新建并导航（回填 prompt）；执行后关闭 | REST revert/fork + clipboard | P2 | none | src/routes/session/dialog-message.tsx:22, :33, :81 |
| DG-253 | 子代理操作：打开子代理会话 | 打开 Subagent Actions | 'Subagent Actions'；唯一 'Open'（'the subagent's session'）；选择导航到子会话并关闭 | local route | P2 | none | src/routes/session/dialog-subagent.tsx:7, :16 |
