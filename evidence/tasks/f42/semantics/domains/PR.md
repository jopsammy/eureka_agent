# f42 语义 · 域 PR：输入编辑器 / composer

> 叶 L4 产出。只读基线 `opencode/packages/tui/`（零改动）。本文件只枚举 opencode 用户可见语义，**不与 eureka 比对**（比对归中层）。
> 机器可读同源：`domains/PR.json`（102 条，字段同 `_CONTRACT.md §四`）。

## 一、语义子面清单（冻结顺序，逐面覆盖）

1. **多行编辑 / 输入**：纵向增长、插入字符、宽字符。
2. **光标移动**：左右、上下（与历史交界）、行首尾、视觉行、缓冲首尾、按词。
3. **选择**：shift 方向、行/视觉行/缓冲首尾、按词、全选、鼠标拖拽。
4. **删除**：退格、向后删、删行、删到行首尾、删词。
5. **撤销 / 重做**。
6. **换行 vs 提交**：Enter 提交、多种换行键、补全可见时 Enter 语义。
7. **提交与竞态**：空输入、exit/quit/:q、重复 Enter、提交中再输入、禁用态、ctrl+c 清空。
8. **输入历史**：上/下翻、持久化、去重、上限、与补全互斥、恢复 mode/parts、草稿暂存。
9. **粘贴**：bracket paste、CR 归一化、大段摘要、图片/PDF/SVG 路径、剪贴板图片/文本、空粘贴回退、复制占位展开。
10. **IME**：组合字符提交落盘。
11. **附件（attachment/local-attachment）**：虚拟标记、按类型计数、提交载荷、不可读回退。
12. **补全 autocomplete**：`/`、`@`、模糊排序、导航、选择、Tab 展开目录、隐藏、开合规则、文件/agent/MCP/行范围插入、命令执行、空态、鼠标、定位。
13. **编辑器上下文（IDE/Zed）**：选区标签、synthetic 上下文、清除、状态机、`at_mentioned`。
14. **外部编辑器**：`$EDITOR` 打开、内容归一化、失败处理。
15. **stash**：push / pop / list 对话框 / 持久化。
16. **workspace / move（prompt 内入口）**：`/warp`、`/move`、进度提示。
17. **占位符 / footer / 状态**：占位示例、agent/model/provider/variant、token·cost、键位提示、cwd、busy spinner/retry。
18. **中断 / 取消**：esc 双击中断、shell 模式 esc、补全互斥。
19. **事件 / extmark / 持久化 / 复制**：`tui.prompt.append`、extmark 同步、展示宽度展开、frecency、剪贴板写、jsonl 落盘。

## 二、item 表

| id | semantic | trigger | expected | data_source | priority | platform | evidence |
|---|---|---|---|---|---|---|---|
| PR-001 | 多行输入框随内容纵向增长，超出上限后框内滚动 | 输入换行或长文本 | 从 1 行增长到 maxHeight（config prompt.max_height，缺省 max(6,高/3)）后内部滚动 | local state | P0 | none | src/component/prompt/index.tsx:1344 |
| PR-002 | 在光标处插入字符并同步内部状态 | 可打印字符键 | 字符插入；store/extmark/自动补全同步；空态消失 | local state | P0 | IME | src/component/prompt/index.tsx:1376 |
| PR-003 | 光标左右移动 | `left`/`right`/`ctrl+b`/`ctrl+f` | 按 grapheme 位置左/右移动一格 | local state | P0 | none | src/config/keybind.ts:165 |
| PR-004 | 光标上下移动；到首/末视觉行转历史 | `up`/`down` | 缓冲内按视觉行移动；边界才触发历史 | local state | P1 | none | src/component/prompt/index.tsx:874 |
| PR-005 | 退格删除光标前一字符 | `backspace`/`shift+backspace` | 删前一个 grapheme；shell 光标 0 时退格退出 shell | local state | P0 | none | src/config/keybind.ts:188 |
| PR-006 | 删除光标后一字符 | `ctrl+d`/`delete`/`shift+delete` | 删光标处一字符 | local state | P0 | none | src/config/keybind.ts:189 |
| PR-007 | 插入换行（不提交） | `shift+return`/`ctrl+return`/`alt+return`/`ctrl+j` | 光标处换行，框增高 | local state | P0 | none | src/config/keybind.ts:164 |
| PR-008 | Enter 提交输入 | `return` | 提交非空输入；双 setTimeout 等 IME 落盘；提交后清空 | sdk HTTP | P0 | IME | src/component/prompt/index.tsx:1390 |
| PR-009 | 补全可见时 Enter 选择补全项 | 补全可见 + `return` | traits 捕获 submit，Enter 交给补全 | local state | P1 | none | src/prompt/traits.ts:16 |
| PR-010 | 双 Enter/并发提交被抑制 | 快速两次 `return` | submitting 互斥，仅一次携带文本提交 | local state | P1 | none | src/component/prompt/index.tsx:929 |
| PR-011 | 空输入提交为无操作 | 空输入 + `return` | 不调接口、不建会话 | local state | P0 | none | src/component/prompt/index.tsx:959 |
| PR-012 | 输入 exit/quit/:q 提交退出 | trim 等于三者之一并提交 | 触发退出，不发送 prompt | local state | P1 | none | src/component/prompt/index.tsx:963 |
| PR-013 | 提交中再输入/提交的处理 | 提交未返回时键入或 Enter | 已捕获文本；框已清空；并发被互斥；创建中禁提交 | local state | P1 | none | src/component/prompt/index.tsx:937 |
| PR-014 | 禁用态阻止输入并隐藏光标 | props.disabled=true | keydown/paste 阻止；光标不可见 | local state | P1 | none | src/component/prompt/index.tsx:1384 |
| PR-015 | ctrl+c 清空非空输入 | 非空输入 `ctrl+c` | 清空输入/附件；空输入回退 app_exit | local state | P0 | none | src/config/keybind.ts:161 |
| PR-016 | 空输入行首 `!` 进入 shell 模式 | 光标 0 且空输入按 `!` | 切 shell，换占位与高亮；`!` 不入文本 | local state | P1 | none | src/component/prompt/index.tsx:815 |
| PR-017 | shell 模式退出 | shell 下 `escape` 或光标 0 `backspace` | 切回 normal，不提交 | local state | P1 | none | src/component/prompt/index.tsx:842 |
| PR-018 | shell 模式状态标识 | 进入 shell | status=SHELL；显示 Shell / esc exit shell mode | local state | P1 | none | src/prompt/traits.ts:25 |
| PR-019 | shell 模式提交执行命令 | shell 下提交 | 调 session.shell；模式复位 normal | sdk HTTP | P1 | none | src/component/prompt/index.tsx:1058 |
| PR-020 | 移动到逻辑行首/尾 | `ctrl+a`/`ctrl+e` | 光标到行首/行尾 | local state | P1 | none | src/config/keybind.ts:173 |
| PR-021 | 选择到行首/尾 | `ctrl+shift+a`/`ctrl+shift+e` | 到行首/尾形成选区 | local state | P1 | none | src/config/keybind.ts:175 |
| PR-022 | 移动/选择到视觉行首尾 | `alt+a`/`alt+e` 及 shift 变体 | 按自动换行视觉行计算 | local state | P1 | none | src/config/keybind.ts:177 |
| PR-023 | 移动/选择到缓冲首尾 | `home`/`end`；`shift+home`/`shift+end` | 跳到缓冲最前/最后或选区 | local state | P1 | none | src/config/keybind.ts:181 |
| PR-024 | 按词前后移动 | `alt+f`/`alt+right`/`ctrl+right`；`alt+b`/`alt+left`/`ctrl+left` | 跳到相邻词边界 | local state | P1 | none | src/config/keybind.ts:192 |
| PR-025 | 按词选择 | `alt+shift+f`/`alt+shift+right`；反向同理 | 按词扩展选区 | local state | P2 | none | src/config/keybind.ts:194 |
| PR-026 | 全选输入 | `super+a` | 选中整个缓冲区 | local state | P1 | win32(super=Win) | src/config/keybind.ts:198 |
| PR-027 | 方向键扩展选择 | `shift+left/right/up/down` | 向对应方向扩展选区 | local state | P1 | none | src/config/keybind.ts:169 |
| PR-028 | 鼠标点击聚焦并定位光标 | 输入区鼠标按下 | 聚焦并把光标定位到点击处 | local state | P1 | mouse | src/component/prompt/index.tsx:1436 |
| PR-029 | 鼠标拖拽选择并复制/取消 | 拖选 + `ctrl+c`；或 `escape` | 复制写剪贴板并 toast；escape 清除选择 | local state + OS clipboard | P1 | mouse,clipboard | src/util/selection.ts:26 |
| PR-030 | 删除当前行 | `ctrl+shift+d` | 删除光标所在逻辑行 | local state | P1 | none | src/config/keybind.ts:185 |
| PR-031 | 删除到行尾 | `ctrl+k` | 删除光标到行尾 | local state | P1 | none | src/config/keybind.ts:186 |
| PR-032 | 删除到行首 | `ctrl+u` | 删除光标到行首 | local state | P1 | none | src/config/keybind.ts:187 |
| PR-033 | 向后删除一个词 | `alt+d`/`alt+delete`/`ctrl+delete` | 删除光标后一个词 | local state | P1 | none | src/config/keybind.ts:196 |
| PR-034 | 向前删除一个词 | `ctrl+w`/`ctrl+backspace`/`alt+backspace` | 删除光标前一个词 | local state | P1 | none | src/config/keybind.ts:197 |
| PR-035 | 撤销编辑 | `ctrl+-`/`super+z` | 回退最近编辑 | local state | P1 | win32(super=Win) | src/config/keybind.ts:190 |
| PR-036 | 重做编辑 | `ctrl+.`/`super+shift+z` | 恢复被撤销编辑 | local state | P1 | win32(super=Win) | src/config/keybind.ts:191 |
| PR-037 | 上翻输入历史 | `up`（第 0 视觉行） | 替换为上一条历史（含 mode/parts），光标置首 | local state (prompt-history.jsonl) | P0 | none | src/component/prompt/index.tsx:861 |
| PR-038 | 下翻输入历史 | `down`（末视觉行） | 替换为下一条，越过最新回落空输入，光标置尾 | local state | P0 | none | src/component/prompt/index.tsx:893 |
| PR-039 | 历史持久化/去重/上限 | 提交或清空长草稿；启动加载 | 写 jsonl；保留最近 50；仅合并完全相同的连续条目；损坏自愈 | local state (prompt-history.jsonl) | P1 | none | src/prompt/history.tsx:27 |
| PR-040 | 补全可见时禁用历史上下翻 | 补全可见 + `up`/`down` | 交给补全导航 | local state | P1 | none | src/component/prompt/index.tsx:866 |
| PR-041 | 历史恢复模式与附件 | 命中历史条目 | 恢复 shell/normal 与附件 extmark | local state | P2 | none | src/component/prompt/index.tsx:881 |
| PR-042 | 未提交草稿卸载时保留 | 输入非空时切路由/会话或清空 | 暂存草稿+光标，下次挂载恢复；清空 >=20 字符草稿入历史 | local state | P2 | none | src/component/prompt/index.tsx:614 |
| PR-043 | 括号粘贴并归一化换行 | bracketed paste / onPaste | CRLF、CR 统一 LF；异步前 preventDefault | local state | P0 | win32(ConPTY CR) | src/component/prompt/index.tsx:1395 |
| PR-044 | 大段粘贴折叠为占位摘要 | 粘贴 >=3 行或 >150 字符 | 显示 `[Pasted ~N lines]`，提交时展开 | local state | P1 | none | src/component/prompt/index.tsx:1205 |
| PR-045 | 可关闭粘贴摘要 | config/kv 关闭 | 直接内联全文 | config store | P2 | none | src/component/prompt/index.tsx:1208 |
| PR-046 | 粘贴本地图片/PDF 路径生成附件 | 粘贴本地 .png/.jpg/.pdf 路径 | 插入 `[Image N]`/`[PDF N]`，提交为 base64 file part | local fs + local state | P1 | fs | src/component/prompt/index.tsx:1223 |
| PR-047 | 粘贴本地 SVG 路径按文本内联 | 粘贴本机 .svg | 插入 `[SVG: filename]` 并提交时展开源码 | local fs + local state | P2 | fs | src/component/prompt/index.tsx:1190 |
| PR-048 | 从剪贴板粘贴图片 | `ctrl+v`/`prompt.paste` 且 image/* | 读位图，插入 `[Image N]` 附件 | OS clipboard | P1 | clipboard,win32,darwin,linux | src/clipboard.ts:29 |
| PR-049 | 空的括号粘贴回退为剪贴板粘贴 | 粘贴内容为空（旧 Windows Terminal） | 派发 prompt.paste 读剪贴板 | local state + OS clipboard | P2 | win32(WT<1.25) | src/component/prompt/index.tsx:1407 |
| PR-050 | 从剪贴板粘贴纯文本 | `ctrl+v`/`prompt.paste` 且 text/plain | 按粘贴规则插入（CR 归一/摘要） | OS clipboard + local state | P1 | clipboard | src/config/keybind.ts:162 |
| PR-051 | 复制输入框选中文本时展开占位 | 选中含粘贴占位并复制 | 剪贴板写入真实全文 | local state | P2 | none | src/prompt/part.ts:8 |
| PR-052 | IME 组合字符在提交前落盘 | 组合中（如韩文）按 Enter | 双延迟提交 + 先以 plainText 同步 store | local state | P0 | IME | src/component/prompt/index.tsx:1390 |
| PR-053 | 附件虚拟标记并在提交时作文件 part | 插入图片/PDF | extmark 虚拟文本；提交带 base64 file part | local state | P1 | none | src/component/prompt/index.tsx:1246 |
| PR-054 | 附件序号按类型递增 | 连续粘贴多图/多 PDF | `[Image 1]`…与 `[PDF 1]`… 独立计数 | local state | P2 | none | src/component/prompt/index.tsx:1227 |
| PR-055 | 不支持/不可读本地文件退化为纯文本 | 本地路径 MIME 不支持或读失败 | 按普通文本插入，不报错 | local fs + local state | P2 | fs | src/component/prompt/local-attachment.ts:44 |
| PR-056 | 行首 `/` 触发斜杠命令补全 | 输入以 `/` 开头且前无空白 | 弹出命令补全；退格到 `/` 可重开 | local state + sync command | P0 | none | src/component/prompt/autocomplete.tsx:696 |
| PR-057 | 空白后 `@` 触发文件/agent/引用补全 | `@` 前为行首/空白且后无空白 | 弹出候选；宽字符前缀正确定位 | local state + SDK fs.find | P0 | none | src/component/prompt/autocomplete.tsx:702 |
| PR-058 | 补全模糊匹配与排序 | 输入查询词 | 文件 fff 排序；非文件 fuzzysort+前缀/frecency 加权；最多 10 | SDK fs.find + local state | P1 | none | src/component/prompt/autocomplete.tsx:476 |
| PR-059 | 补全上下导航（循环） | `up`/`ctrl+p`、`down`/`ctrl+n` | 高亮移动并循环，滚动跟随 | local state | P1 | none | src/component/prompt/autocomplete.tsx:532 |
| PR-060 | 选择当前补全项 | 补全可见 `return` | 关闭并插入 | local state | P1 | none | src/component/prompt/autocomplete.tsx:553 |
| PR-061 | Tab 补全/展开目录 | 补全可见 `tab` | 目录替换为 `@path/`；普通项等同选择 | local state | P1 | none | src/component/prompt/autocomplete.tsx:619 |
| PR-062 | 关闭自动补全弹窗 | 补全可见 `escape` | 关闭；未完成 `/命令` 且无尾空格则清空 | local state | P1 | none | src/component/prompt/autocomplete.tsx:650 |
| PR-063 | 补全弹窗自动关闭/重开 | 继续输入空白/多余词或退格删空白 | 违反触发条件关闭，满足时重开 | local state | P2 | none | src/component/prompt/autocomplete.tsx:676 |
| PR-064 | 选择文件生成 `@路径` 引用并去重 | `@` 补全选文件 | 删查询插入 `@path `；建 extmark/part；同 url 复用 | local state | P1 | none | src/component/prompt/autocomplete.tsx:172 |
| PR-065 | 文件引用带行范围 `@file#12-20` | `@` 查询后追写 `#起[-止]` | 选取片段，url 带 start/end，显示 `path#12-20` | local state | P2 | none | src/component/prompt/autocomplete.tsx:32 |
| PR-066 | 选择 agent 生成 `@agent` 引用 | `@` 补全选子 agent | 插入 agent 虚拟文本与 agent part | local state + sync agent | P1 | none | src/component/prompt/autocomplete.tsx:402 |
| PR-067 | 选择 MCP 资源生成引用 | `@` 补全选 MCP resource | 插入资源名与 resource 源 file part | sync mcp_resource | P2 | none | src/component/prompt/autocomplete.tsx:366 |
| PR-068 | 选择斜杠命令并执行 | `/` 补全选服务端命令并提交 | 首行命中命令表则 session.command（保留多行参数） | sdk HTTP | P1 | none | src/component/prompt/index.tsx:1070 |
| PR-069 | 补全无匹配项提示 | 查询无候选 | 显示 "No matching items" | local state | P2 | none | src/component/prompt/autocomplete.tsx:742 |
| PR-070 | 鼠标悬停/点击补全项 | 鼠标移入/按下/松开候选 | 悬停选中、按下定位、松开选择 | local state | P2 | mouse | src/component/prompt/autocomplete.tsx:748 |
| PR-071 | 补全弹窗定位与高度 | 弹窗可见 | 锚上方，宽度随输入，最高 min(10,数,上方空间)，50ms 跟随 | local state | P2 | none | src/component/prompt/autocomplete.tsx:712 |
| PR-072 | 外部 IDE at_mentioned 插入文件引用 | 编辑器推送 `at_mentioned` | 光标处插入文件（可带行范围），更新 frecency | editor websocket | P2 | IDE | src/context/editor.ts:242 |
| PR-073 | 编辑器选区在输入框底部显示标签 | 上报 selection_changed 且非空 | footer 显示 `文件名#行范围`，状态色区分待发/已发 | editor websocket/Zed db | P2 | IDE,Zed | src/component/prompt/index.tsx:1654 |
| PR-074 | 编辑器选区作为 synthetic 上下文发送 | 提交时存在待发选区 | 追加 synthetic text part，发送后标 sent | local state | P2 | IDE | src/component/prompt/index.tsx:1040 |
| PR-075 | 手动清除编辑器上下文 | `prompt.editor_context.clear` | 忽略当前选区并清空，不再随提交发送 | local state | P2 | IDE | src/component/prompt/index.tsx:359 |
| PR-076 | 编辑器上下文标签状态机 | 选区变化/发送/断连 | none/pending/sent；重连清除（新会话保留一次） | editor websocket | P2 | IDE | src/context/editor.ts:343 |
| PR-077 | 用外部编辑器编辑输入 | `/editor` 斜杠命令 | 挂起渲染，打开 $VISUAL/$EDITOR，回填并恢复 | local fs + child_process | P1 | env:EDITOR,win32 | src/editor.ts:26 |
| PR-078 | 外部编辑器内容归一化与附件重定位 | 编辑器保存退出 | 单行去单尾换行；多行保留；附件重定位/移除 | local state | P2 | env:EDITOR | src/editor.ts:12 |
| PR-079 | 外部编辑器启动失败处理 | $EDITOR 不存在或非零退出 | 抛错；finally 恢复渲染并清理临时文件 | child_process | P2 | env:EDITOR | src/editor.ts:48 |
| PR-080 | 暂存当前输入 | `prompt.stash` 且非空 | 保存 input+parts，清空，持久化 | local state (prompt-stash.jsonl) | P2 | none | src/prompt/stash.tsx:50 |
| PR-081 | 弹出最近一次暂存 | `prompt.stash.pop` 且非空 | 取回最近一条并移除 | local state | P2 | none | src/prompt/stash.tsx:69 |
| PR-082 | 暂存列表对话框 | `prompt.stash.list` 且非空 | 预览/相对时间/行数；选择恢复；ctrl+d 两次删 | local state | P2 | none | src/component/dialog-stash.tsx:37 |
| PR-083 | 暂存持久化（损坏容忍/上限） | 启动加载与增删 | 保留最近 50；损坏跳过自愈 | local state | P2 | none | src/prompt/stash.tsx:17 |
| PR-084 | 切换/新建 workspace（warp） | `/warp`（需 experimental） | 选择/创建 workspace，提示 Warped to X | sdk HTTP | P2 | flag:workspaces | src/component/prompt/workspace.tsx:61 |
| PR-085 | 将会话移动到另一目录 | `/move` | 选目标/新建副本，有改动先询问，显示进度，追加提醒 | sdk HTTP | P2 | git worktree | src/component/prompt/move.tsx:117 |
| PR-086 | workspace/move 进度提示行 | 创建/移动中 | 输入框下方 spinner 与状态文本 | local state | P2 | none | src/component/prompt/index.tsx:1627 |
| PR-087 | 输入框占位示例轮换 | 输入为空 | `Ask anything...`/`Run a command...` 随机示例 | local state | P2 | none | src/component/prompt/index.tsx:1310 |
| PR-088 | 底部显示 agent/模型/供应商/变体 | 输入框渲染 | normal 显示 agent（含 auto）、模型、供应商、变体；shell 显示 Shell | local state | P1 | none | src/component/prompt/index.tsx:1441 |
| PR-089 | 底部显示 token 占比与会话花费 | 最近 assistant 有输出 token | `tokens (pct) · $cost`；无数据回退快捷键提示 | sync store | P2 | none | src/component/prompt/index.tsx:263 |
| PR-090 | 底部显示键位提示 | 非 busy/retry | normal 显示 agent/命令面板快捷键；shell 显示 esc 退出 | config keybinds | P1 | none | src/component/prompt/index.tsx:1660 |
| PR-091 | 底部显示当前工作目录 | 有会话且非其他状态行 | 显示 location 目录或启动 cwd | local state | P1 | none | src/component/prompt/index.tsx:1642 |
| PR-092 | 忙碌时 spinner 与 retry/中断提示 | session_status 非 idle | spinner；retry 文本（可点开）与倒计时；esc 中断提示 | sync store | P1 | none | src/component/prompt/index.tsx:1511 |
| PR-093 | esc 中断会话（双击确认） | 运行中 `escape` 两次（<5s） | 首次提示 again，二次 session.abort；5s 复位；补全时不触发 | sdk HTTP | P1 | none | src/component/prompt/index.tsx:391 |
| PR-094 | shell 模式 esc 仅退出 shell | shell 下 `escape` | 切回 normal，不中断会话 | local state | P1 | none | src/component/prompt/index.tsx:401 |
| PR-095 | 补全可见时 esc 不触发中断 | 补全可见 `escape` | escape 先隐藏弹窗 | local state | P2 | none | src/component/prompt/index.tsx:398 |
| PR-096 | 外部事件向输入框追加文本 | `tui.prompt.append`（同 workspace） | 插入并跳缓冲末尾、标记重绘 | event bus | P2 | none | src/component/prompt/index.tsx:237 |
| PR-097 | 附件/粘贴标记随编辑同步位置 | 内容变化或外部返回 | 按 extmark 重建 parts；删除则移除 part | local state | P1 | none | src/component/prompt/index.tsx:701 |
| PR-098 | 提交时按显示宽度展开粘贴占位 | 提交含粘贴占位 | 按 extmark 以显示宽度切片替换 | local state | P1 | none | src/prompt/part.ts:24 |
| PR-099 | 宽字符/emoji/换行的显示宽度处理 | 含 CJK/emoji/换行并触发补全/切片 | grapheme 分段，换行计 1，其余按显示宽度 | local state | P1 | Unicode | src/prompt/display.ts:1 |
| PR-100 | 文件引用更新 frecency | 选择/提及文件后 | 记录频率/时间（上限 1000）供排序加权 | local state | P2 | none | src/prompt/frecency.tsx:57 |
| PR-101 | 复制选区写系统剪贴板并提示 | 有选区 `ctrl+c` | 写剪贴板（含 OSC52/平台命令），toast，清选区 | OS clipboard | P1 | clipboard,darwin,linux,win32 | src/util/selection.ts:26 |
| PR-102 | 历史/暂存/频率持久化落盘 | 启动加载与增删 | state/ 下 jsonl；自动建目录；超限重写否则追加；损坏自愈 | local fs | P2 | fs | src/util/persistence.ts:1 |

## 三、优先级说明（与契约对齐）

- 契约 §五 冻结：P0=「看上去可以用」最低集；P1=完整复刻必需；P2=锦上添花/平台相关。
- 本叶按上游重点把「**基本**历史上下翻（PR-037/038）」「**基本**补全触发（PR-056/057）」列入 P0（否则 composer 不可用）；其**完整子系统**（持久化/去重/排序/插入细节）仍归 P1/P2。特此标注便于中层复核。

## 四、诚实边界

- `src/component/prompt/index.tsx` 实际 **1713 行**（任务书标 1597），已完整分段读完；`context/editor.ts` 实际 408 行；`editor-zed.ts` 实际 286 行——均为「标称 vs 实际」差异，不影响覆盖。
- `src/component/prompt/cwd.ts` **为空文件（0 行）**，无语义可枚举。
- `input.*` 键位的最终执行在 `@opentui/core` 的 `TextareaRenderable`/managed textarea keymap（`registerManagedTextareaLayer`），本仓只声明绑定与 capture traits；其底层行为细节属核心库，未在本域逐行展开。
- `session.interrupt` 与 `app_exit`/`prompt.clear` 在 `ctrl+c`/`escape` 上存在多绑定，最终优先级由 keymap 模式栈 + enabled 条件决定；已按源码 enabled 条件描述，未做运行期实测。
- 未运行任何测试（纪律：不跑 dev/核/桥）；测试文件仅作语义佐证引用，不代表已执行通过。
- 剪贴板/IME/mouse/编辑器集成均为平台依赖，具体行为受终端（Windows Terminal/ConPTY、Zed、Wayland/X11）影响，未在 win32 实机复核。
