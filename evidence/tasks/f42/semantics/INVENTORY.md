# f42 · opencode TUI 语义清单（INVENTORY）

> 生成者：f42 语义分析中层（analysis lead）。基线：`opencode/packages/tui`（`@opencode-ai/tui` v1.18.11，SolidJS + @opentui，**基线只读**）。
> 目的：把 opencode TUI 的**全部用户可见语义**枚举为可机读清单，供与 eureka-tui（`modules/模块16_TUI终端面`）逐条比对。
> 机读：`inventory.json`（511 项）；逐域原文：`domains/<PREFIX>.md` + `.json`。

## 一、方法

- 按 6 个语义域**逐文件完整读** opencode TUI 源码（185 个 TS/TSX，含 `test/` 作为行为佐证），非仅 grep。
- 组级契约：`_CONTRACT.md`（字段/优先级/完整性冻结）。每域由独立叶产出（SH/SV/SS/PR/DG/CH），中层整合、去重、定优先级。
- 证据：每条带 `opencode_evidence`（`file:line`，相对 `opencode/packages/tui/`）。中层已抽查（见 §五）。

## 二、域总览（511 项）

| 域 key | 前缀 | 语义域 | 条目 | P0 | P1 | P2 | 叶 | 原文 |
|---|---|---|---|---|---|---|---|---|
| shell | `SH` | app shell / 路由 / 键位系统 / 命令面板 / which-key / help / 启动 | 80 | 15 | 37 | 28 | L1 | `domains/SH.{md,json}` |
| session-view | `SV` | 会话视图 / 消息渲染 / 流式上屏 / 滚动 / diff / 复制 | 88 | 22 | 51 | 15 | L2 | `domains/SV.{md,json}` |
| stream-sync | `SS` | 事件流 / sync 数据模型 / 会话生命周期 / 增量 part / 取消中断 / 错误 | 74 | 22 | 35 | 17 | L3 | `domains/SS.{md,json}` |
| prompt | `PR` | 输入编辑器 / composer（光标/历史/粘贴/IME/附件/补全/stash） | 102 | 15 | 52 | 35 | L4 | `domains/PR.{md,json}` |
| dialog | `DG` | 对话框（权限/提问/模型/agent/会话/主题…）+ toast + 通知 | 93 | 8 | 47 | 38 | L5 | `domains/DG.{md,json}` |
| chrome | `CH` | 侧栏 / footer / 状态栏 / 遥测 / 主题 / 语法高亮 / 终端集成 / 插件 | 74 | 16 | 24 | 34 | L6 | `domains/CH.{md,json}` |
| **合计** | | | **511** | **98** | **246** | **167** | | |

eureka 现状基线（非 opencode item）：`domains/eureka_capability.{md,json}`（57 条 `EC-*`，供 GAP 对照）。

## 三、item 字段

```
id · domain · semantic · trigger · expected · data_source
opencode_evidence[] · priority(P0|P1|P2) · platform · source_leaf
```

## 四、域内语义子面（索引）

- **SH**：启动/Provider 树 · 路由(home/session/plugin) · keymap 模式栈与 leader · 命令面板/slash/别名 · which-key · help · 对话框框架 · spinner/加载态 · 鼠标捕获与选中复制 · exit/epilogue · 事件(tui.command/toast/session.select/session.error/update) · 全部默认键位 · 配置 schema。
- **SV**：消息列表与间距 · 用户消息(竖线/附件/queued/时间戳/actions) · 助手消息(part 顺序/摘要行/interrupted/错误框) · 流式 markdown/reasoning · 工具分派渲染(bash/read/glob/grep/edit diff/write/task/todo/question/skill/generic…) · 滚动(跟随/页/行/首末/滚轮/滚动条) · 选择与复制 · revert/undo · 子会话 footer · 空态 · diff viewer(三来源/文件树/split/hunk)。
- **SS**：事件总线/批合并/断线重连 · 两阶段引导 · 会话列表加载/更新/删除 · 打开会话拉历史+水合去重(不空覆盖/增量优先) · 会话状态(working/idle/compacting) · 消息/part 增量增改删 · part 结算 · reasoning 拆分 · tool 状态机 · 取消(Esc×2)/中断标记 · 错误框/retry · 权限/提问数据源 · agent/model/permission-mode 本地选择 · 路由三态 · epilogue · V2 数据投影。
- **PR**：多行增长 · 光标(左右/上下/行首尾/词/缓冲首尾)与选择 · 插入/退格/删除(前/后/行/词) · 撤销重做 · 换行 vs 提交 · 空提交 · 退出词 · Ctrl-C 清空 · shell 模式(!) · 历史(上下/持久化/去重) · 括号粘贴/大段摘要 · 剪贴板/图片/附件 · IME · slash 补全 · @file/@agent 补全 · 外部编辑器 · stash · composer footer(agent/model/token/cwd/键位/busy/中断) · 宽字符。
- **DG**：对话框框架(遮罩/size/Esc/栈/模式) · alert/confirm/prompt/select · 权限裁决(类型渲染/总是允许/反馈) · 提问(单选/多选/自定义/Confirm/拒绝) · toast · 系统通知与声音 · 会话列表(pin/搜索/删除/重命名) · 新建会话 · agent/模型/variant/provider/org/MCP/状态/调试/主题/stash/skill/文件补全/move/workspace/retry/fork/timeline/message/subagent。
- **CH**：侧栏容器/自动显示/开关/滚动/标题 · Context(token/花费)/MCP/LSP/Todo/Modified Files 面板 · footer(目录/分支/权限数/LSP/MCP) · subagent footer · composer 状态行 · home footer/tips · 主题库/解析/system 模式 · 语法高亮(filetype/解析器/运行时 wasm) · 宽字符/数字格式化/截断 · 终端标题/suspend/win32 Ctrl-C/resize · 复制/OSC52 · 系统通知/声音 · 插件体系(slot/管理器/安装/路由) · kv/错误呈现/路径缩写/滚动速度。

## 五、证据与验证

- 511/511 项均带 `opencode_evidence`（无空）；id 唯一（511 unique）。
- 中层抽查（真实命中源行）：`app.tsx:245` render、`session/index.tsx:1685` markdown streaming、`session/index.tsx:1184` scrollAcceleration、`sync.tsx:392` `message.part.delta`、`prompt/index.tsx:391` Interrupt session、`keybind.ts:164` input_newline、`permission.tsx:385`、`sidebar.tsx:28`、`footer.tsx:52`。
- 叶诚实边界：见各 `domains/*.md` 末尾；典型——`@opentui` 内部（stickyScroll/textarea 核心）未展开、theme assets 仅抽样、V1(sync)/V2(data) 双模型主路径未确认。

## 六、读法

- 要「某域有哪些功能」→ 读本表 + `domains/<PREFIX>.md` 子面清单。
- 要机读/比对 → `inventory.json`；与 eureka 的状态见 `GAP_ANALYSIS.md` / `gaps.json`。
- 注意跨域重叠：`DG-250~253`（fork/timeline/message/subagent 对话框）与 `SV-058/059/064` 语义相邻；`SH-037/038`（对话框框架）与 `DG-001/002` 互补。GAP 已按「对话框行为 vs 渲染行为」区分，不重复计缺口。
