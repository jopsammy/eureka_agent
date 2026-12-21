# SS · stream-sync 语义域（事件流 / sync 数据模型 / 会话生命周期 / 消息 part 增量 / 取消中断 / 错误）

> 基线：`opencode/packages/tui/`（SolidJS + @opentui，只读）。叶 L3 产出。证据 `file:line` 相对 `opencode/packages/tui/`。
> 目的：为中层判断 eureka-tui「无流式 / 不刷新」根因提供对标基准。**opencode 有 ≠ eureka 有**，本清单纯 opencode 侧。

## 一、关键结论（流式/取消/错误骨架）

1. **流式文本经两事件归约**：`message.part.delta`（字段 `text`/`reasoning`，增量 `+=`）负责**逐字上屏**；`message.part.updated`（携带完整 part）负责**整段 reconcile 替换（结算）**。part 不存在时 delta 直接丢弃（`src/context/sync.tsx:392-409,376-380`）。
2. **事件总线是同一 `GlobalEvent` 流**：`sdk.global.event()` SSE → `emitter` → 消费者；`event.ts` 过滤 `payload.type==="sync"` 信封并派发 `payload + {directory,workspace}`（`src/context/event.ts:12-19`）。SSE 有 16ms 批量合并 + 指数退避重连（`src/context/sdk.tsx:54-117`）。
3. **取消**:`escape`（键位 `session_interrupt`）→ `session.interrupt` 命令；5s 内**按第二次**才调 `session.abort`，第一次把 footer 文案从 `interrupt` 改为 `again to interrupt`（`src/component/prompt/index.tsx:391-421,1584-1589`；`src/config/keybind.ts:97`）。中断后助手消息 `error.name==="MessageAbortedError"` → 行尾显示 `· interrupted`（`src/routes/session/index.tsx:1535-1555`）。
4. **错误可见**：非中断错误在消息下方渲染左侧红框 + `errorMessage`（`src/routes/session/index.tsx:1519-1533`）；`session.status.type==="retry"` 提供 attempt/message 并在多处弹 "Retry Error"（`src/routes/session/index.tsx:350-368,430-431,2302-2303`）；`session.error` 走系统通知插件（`src/feature-plugins/system/notifications.ts:80-86`）。
5. **两套并行模型**：主会话视图（`routes/session`）消费 **`useSync`（sync.tsx）** 的 V1 事件（`message.*`/`session.*`/`*.part.*`）；**`useData`（data.tsx）** 消费 V2 事件（`session.next.*`），**当前仅 autocomplete 使用**（`src/component/prompt/autocomplete.tsx:90`）。两条路径的上屏归约不同（V2 用 `text.ended` 全量替换）。

## 二、子面清单

1. **事件订阅总线**：`GlobalEvent` 过滤 `sync` 信封、目录/工作区元数据、订阅取消。
2. **SSE 连接与断线重连**：16ms 批合并、指数退避（1s→30s）、实例 disposed 重引导、卸载清理。
3. **sync 数据模型**：provider/agent/config/session/session_status/session_diff/todo/message/part/permission/question/lsp/mcp/vcs 等分桶 store。
4. **bootstrap 与 ready**：阻塞批 + 非阻塞批，`loading→partial→complete`；fatal 失败退出。
5. **会话生命周期**：列表加载（30d+目录过滤）、updated 有序插入、deleted、moved、status 落库、计算态 working/idle/compacting。
6. **历史水合**：并发去重、实时增量优先、非空文本保护、100 条窗口、删除不复活、接口报错兜底、孤儿 delta 丢弃。
7. **消息生命周期**：updated 有序插入、>100 裁剪并清 part、removed、按 id 稳定排序。
8. **消息 part 增量**：part.updated 整段 reconcile、part.delta 增量拼接、part.removed、多 part 有序并存。
9. **reasoning / thinking**：可见性 kv 持久化与迁移、标题/正文拆分、V2 reasoning 流式。
10. **tool part 状态机**：V1 由 part.updated 全量驱动；V2 由 `session.next.tool.*` 驱动 pending→running→completed/error；失败可见可展开。
11. **取消/中断**：Esc 两次 abort、中断文案、interrupted 标记、undo 前 abort、中断通知。
12. **错误上报**：助手错误框、retry 状态与弹窗、会话级通知、SSE 超时文案、V2 step 失败。
13. **权限与提问数据源**：asked 有序插入、replied/rejected 移除、auto 模式自动放行、未决请求阻塞输入。
14. **本地选择态**：agent/model 选择与回退、收藏/最近、会话 pin 与快捷切换、permission mode、MCP 启停、thinking mode。
15. **路由**：home/session/plugin 三态与初始路由校验。
16. **工具函数**：默认标题、防抖/淡入、模型解析索引、退出 epilogue、record 守卫。
17. **V2 数据投影（session.next.*）**：消息投影、prompted 才可见、catalog/integration/reference 刷新、compaction、shell。

## 三、条目表

| id | semantic | trigger | expected | data_source | priority | platform | evidence |
|---|---|---|---|---|---|---|---|
| SS-001 | 订阅全局事件总线并过滤 `sync` 信封 | `sdk.event.on("event")` / 任意 SSE 事件 | 派发 `payload + {directory,workspace}`；`payload.type==="sync"` 直接跳过 | sdk SSE `GlobalEvent` | P0 | none | src/context/event.ts:12-19 |
| SS-002 | SSE 突发事件 16ms 批量合并 | SSE 事件密集到达 | 16ms 内合并为单次 batch 渲染；流结束时 flush 残留队列 | sdk SSE 事件流 + `batch()` | P1 | none | src/context/sdk.tsx:54-80 |
| SS-003 | SSE 断线自动重连（指数退避） | stream 结束/异常 | backoff=min(1000·2^(n-1),30000) 持续重连直到 abort；退出前清 timer/队列 | sdk SSE `global.event` 流 | P0 | none | src/context/sdk.tsx:82-117 |
| SS-004 | 核实例 disposed 触发全量重引导 | `server.instance.disposed` | 调 `bootstrap()` 重拉全部数据 | sync store 事件分支 | P1 | none | src/context/sync.tsx:172-174 |
| SS-005 | 卸载清理 SSE 与订阅 | `onCleanup` | abort 全部 AbortController、清空 handlers，防泄漏 | local state | P2 | none | src/context/sdk.tsx:134-139 |
| SS-006 | 启动两阶段引导 loading→partial→complete | `onMount` | 阻塞拉 providers/config/agents/项目；非阻塞拉 session/command/lsp/mcp/formatter/vcs/auth；就绪置 complete | bridge HTTP 多端点 | P0 | none | src/context/sync.tsx:445-546 |
| SS-007 | ready 门（skipInitialLoading 例外） | 读取 `sync.ready` | skipInitialLoading 时立即 true；否则 `status!=="loading"` | sync store | P1 | none | src/context/sync.tsx:558-561 |
| SS-008 | 引导失败 fatal 退出 / 非 fatal 抛出 | bootstrap throw | `console.error` + `exit(e)`；`fatal:false` 抛给调用方 toast | sync store | P1 | none | src/context/sync.tsx:534-545 |
| SS-009 | 会话列表加载（默认 30 天 + 目录过滤） | bootstrap / `session.refresh()` | 按 worktree 相对 path 或 `scope:project` 拉取，按 id 排序 | bridge HTTP `GET /session` | P1 | none | src/context/sync.tsx:154-168 |
| SS-010 | 会话 updated 有序插入/就地更新 | `session.updated` | 已存在 reconcile 更新；否则按 id 二分有序插入 | sdk SSE `session.updated` → sync store | P1 | none | src/context/sync.tsx:279-292 |
| SS-011 | 会话删除 | `session.deleted` | 从会话列表移除（pin 清理联动） | sdk SSE `session.deleted` | P0 | none | src/context/sync.tsx:267-278 |
| SS-012 | 会话移动（目录/工作区变更） | `session.next.moved` | 更新 directory/path/workspaceID/time.updated | sdk SSE `session.next.moved` | P2 | none | src/context/sync.tsx:294-308 |
| SS-013 | 进入会话拉全量历史并滚到底 | navigate session / createEffect | session.get 校验→必要时切工作区 bootstrap→`session.sync`→滚到底 | bridge HTTP `GET /session/:id`、`/message` | P0 | none | src/routes/session/index.tsx:279-317 |
| SS-014 | 会话不存在提示并返回 home | session.get 返回空 | toast "Session not found" + navigate home | bridge HTTP | P1 | none | src/routes/session/index.tsx:284-292 |
| SS-015 | 会话状态事件落库 | `session.status` | 存 `session_status[sid]=busy/retry/idle` | sdk SSE `session.status` | P0 | none | src/context/sync.tsx:310-313 |
| SS-016 | 计算态 working / idle / compacting | 读取 `session.status(id)` | compacting 优先；末条 user→working；末条 assistant 未 completed→working 否则 idle | sync store 派生 | P0 | none | src/context/sync.tsx:578-587 |
| SS-017 | todo / diff 事件落库 | `todo.updated` / `session.diff` | 更新 `todo[sid]` / `session_diff[sid]` | sdk SSE | P1 | none | src/context/sync.tsx:259-265 |
| SS-018 | 会话目录过滤开关 | kv `session_directory_filter_enabled` | 开→按 path 过滤；关→scope=project 全量 | kv + bridge HTTP | P2 | none | src/context/sync.tsx:154-162; test/cli/cmd/tui/sync.test.tsx:21-41 |
| SS-019 | vcs 分支更新仅作用于当前工作区 | `vcs.branch.updated` | 仅当事件 workspace === 当前 workspace 才更新 `vcs.branch` | sdk SSE | P2 | none | src/context/sync.tsx:433-438; test/cli/cmd/tui/sync.test.tsx:43-64 |
| SS-020 | LSP 状态刷新 | `lsp.updated` | 重新拉取 `lsp.status` 写 store | bridge HTTP `GET /lsp/status` | P2 | none | src/context/sync.tsx:427-431 |
| SS-021 | 历史水合去重与并发合并 | `sync.session.sync(sid)` | 已 fullSynced 跳过；同会话并发复用同一 Promise；完成后标 fullSynced | bridge HTTP + sync store | P0 | none | src/context/sync.tsx:144-152,588-593 |
| SS-022 | 水合不覆盖已流出的非空文本 | 水合返回空 text 而当前已有文本 | 保留当前非空 text（text/reasoning 且历史长度 0） | sync store 水合合并 | P0 | none | src/context/sync.tsx:630-638; test/cli/cmd/tui/sync-live-hydration.test.tsx:36-86 |
| SS-023 | 水合期间实时增量优先保留 | 水合进行中收到 message/part 实时事件 | tracker 记录的消息/part 以实时副本为准，不被历史覆盖 | sync store 水合合并 | P0 | none | src/context/sync.tsx:147-152,608-645 |
| SS-024 | 水合窗口裁剪为最近 100 条 | 水合返回 >100 条消息 | 仅保留最近 100 条，被移除消息的 part 一并删除 | sync store 水合合并 | P1 | none | src/context/sync.tsx:618-648; test .../sync-live-hydration.test.tsx:179-224 |
| SS-025 | 水合期间被删消息不复活 | 水合中收到 `message.removed` | 已删消息不因历史回填而重现 | sync store 水合合并 | P1 | none | src/context/sync.tsx:613-617; test .../sync-live-hydration.test.tsx:226-262 |
| SS-026 | messages 接口报错不崩溃（#26560） | `GET /session/:id/message` 非 2xx | `messages.data ?? []` 兜底，sync resolve 不抛、UI 不崩 | bridge HTTP | P1 | none | src/context/sync.tsx:608; test/cli/cmd/tui/sync-undefined-messages.test.tsx:16-42 |
| SS-027 | 孤儿 delta 在水合前被丢弃 | `message.part.delta` 但 part 不存在 | 直接 break，待水合后 part 正常显示 | sdk SSE `message.part.delta` | P1 | none | src/context/sync.tsx:392-397; test .../sync-live-hydration.test.tsx:88-126 |
| SS-028 | 消息 updated 有序插入/就地更新 | `message.updated` | 已存在 reconcile 更新；否则按 id 有序插入 | sdk SSE `message.updated` | P0 | none | src/context/sync.tsx:315-334 |
| SS-029 | 消息超 100 条裁剪最旧并清其 part | message 数 >100 | shift 最旧消息并删除其 part（batch 原子） | sync store 派生 | P1 | none | src/context/sync.tsx:334-352 |
| SS-030 | 消息移除 | `message.removed` | 从消息列表删除 | sdk SSE `message.removed` | P1 | none | src/context/sync.tsx:355-369 |
| SS-031 | 消息按 id 字典序稳定排序 | 任意插入 | 二分查找按 id 比较，保持时间一致顺序 | sync store 派生 | P1 | none | src/context/sync.tsx:41-52 |
| SS-032 | part 新增/整体更新 | `message.part.updated` | 已存在 reconcile 整段更新；否则按 part.id 有序插入 | sdk SSE `message.part.updated` | P0 | none | src/context/sync.tsx:370-390 |
| SS-033 | 流式文本增量拼接（逐字上屏） | `message.part.delta`（field=text/reasoning） | 对 `part[field]` 执行 `existing + delta`；无 part 丢弃 | sdk SSE `message.part.delta` → sync store | P0 | none | src/context/sync.tsx:392-409 |
| SS-034 | part 结算（整段替换累积文本） | `message.part.updated`（含完整 text）/ V2 `text.ended` | reconcile/V2 全量替换服务端最终文本，作为流式结算 | sdk SSE `message.part.updated` / `session.next.text.ended` | P0 | none | src/context/sync.tsx:376-380; src/context/data.tsx:260-265 |
| SS-035 | part 移除 | `message.part.removed` | 删除对应 part | sdk SSE `message.part.removed` | P1 | none | src/context/sync.tsx:411-425 |
| SS-036 | 多 part 有序并存（text/reasoning/tool） | 多 part 连续更新 | 按 part.id 有序，支持同一消息内交错渲染 | sync store | P1 | none | src/context/sync.tsx:96-98,377-388 |
| SS-037 | thinking 可见性持久化与迁移 | `useThinkingMode()`（kv `thinking_mode`） | show/hide，默认 hide；legacy `thinking_visibility` 迁移；`minimal`→hide | local kv | P1 | none | src/context/thinking.ts:34-61 |
| SS-038 | thinking 标题/正文拆分 | reasoning 文本首块 `**title**\n\n` | 提取 title 作 header、余下作 body；流式未完 title-only 也可识别 | local 派生 | P1 | none | src/context/thinking.ts:12-17; test/cli/tui/thinking.test.ts:1-36 |
| SS-039 | reasoning 流式拼接（V2 路径） | `session.next.reasoning.delta` / `.ended` | delta `+=`；ended 全量替换并更新 providerMetadata | sdk SSE → data store | P1 | none | src/context/data.tsx:345-375 |
| SS-040 | V1 tool part 状态由整段更新驱动 | `message.part.updated`（tool state） | pending/running/completed/error 以服务端整段 part 为准替换 | sdk SSE `message.part.updated` | P1 | none | src/context/sync.tsx:370-390 |
| SS-041 | V2 tool 调用状态机 pending→running→completed/error | `session.next.tool.input.started/called/progress/success/failed` | input 累积→running(input/structured/content)→completed(result) 或 error(input→{}) | sdk SSE → data store | P1 | none | src/context/data.tsx:266-344; test/cli/tui/data.test.tsx:244-371 |
| SS-042 | tool 失败错误可见可展开 | `part.state.status==="error"` | 显示 error 文本、可展开/折叠、error 配色；权限拒绝类不标失败 | sync store part | P0 | mouse | src/routes/session/index.tsx:1844-1997 |
| SS-043 | Esc 两次中断运行中会话 | `escape`（`session_interrupt`）→ `session.interrupt`（5s 内二次） | 第一次计数；第二次 `session.abort`，计数清零 | local state + bridge HTTP `session.abort` | P0 | none | src/component/prompt/index.tsx:391-421; src/config/keybind.ts:97 |
| SS-044 | 中断提示文案 | `store.interrupt>0` | footer 从 `interrupt` 变 `again to interrupt` 并高亮 primary | local state | P0 | none | src/component/prompt/index.tsx:1584-1589 |
| SS-045 | 中断后消息标记 interrupted | `message.error.name==="MessageAbortedError"` | 末行显示 `· interrupted`，图标转 muted，不弹错误框 | sdk SSE message error | P0 | none | src/routes/session/index.tsx:1519,1535-1555 |
| SS-046 | undo 前先 abort 运行中会话 | `session.undo` | 若 status!=idle 先 `session.abort` 再 revert | bridge HTTP | P1 | none | src/routes/session/index.tsx:610-612 |
| SS-047 | 中断系统通知 | `session.error` 且 MessageAbortedError | 通知 "Session aborted"（音频） | sdk SSE `session.error` | P2 | none | src/feature-plugins/system/notifications.ts:20-21,80-86 |
| SS-048 | 助手消息错误框（非中断） | `message.error` 且 name!=="MessageAbortedError" | 左侧 error 边框 + `errorMessage` 文本 | sdk SSE message error | P0 | none | src/routes/session/index.tsx:1519-1533 |
| SS-049 | 重试状态与 Retry Error 弹窗 | `session.status.type==="retry"` | 状态含 attempt/message；进入子会话/子任务点击弹 "Retry Error"；prompt 显示 retrying 文案 | sdk SSE `session.status` | P0 | none | src/routes/session/index.tsx:350-368,430-431,2302-2303 |
| SS-050 | 会话级错误系统通知 | `session.error`（活跃会话） | 通知 "Session error"/"Model stopped responding"；idle 后不重复 "done" | sdk SSE `session.error` | P2 | none | src/feature-plugins/system/notifications.ts:80-86 |
| SS-051 | SSE 读超时错误文案 | `session.error.data.message==="SSE read timed out"` | 通知 "Model stopped responding" | sdk SSE `session.error` | P2 | none | src/feature-plugins/system/notifications.ts:22-26 |
| SS-052 | V2 step 失败落 finish=error + error | `session.next.step.failed` | 助手 time.completed 置位、finish="error"、记录 error | sdk SSE → data store | P1 | none | src/context/data.tsx:236-244 |
| SS-053 | 权限请求数据源与排序 | `permission.asked` | 按 id 有序插入/更新；auto 模式自动 reply once | sdk SSE `permission.asked` | P0 | none | src/context/sync.tsx:190-219 |
| SS-054 | 权限回复后移除 | `permission.replied` | 从 `permission[sid]` 删除 | sdk SSE `permission.replied` | P1 | none | src/context/sync.tsx:175-188 |
| SS-055 | 提问请求数据源与排序 | `question.asked` | 按 id 有序插入/更新 | sdk SSE `question.asked` | P0 | none | src/context/sync.tsx:237-257 |
| SS-056 | 提问回复/拒绝后移除 | `question.replied` / `question.rejected` | 删除对应请求 | sdk SSE | P1 | none | src/context/sync.tsx:221-235 |
| SS-057 | 未决权限/提问阻塞输入 | 存在 permission/question | 父会话汇总子会话请求；有未决请求时隐藏/禁用 prompt | sync store 派生 | P1 | none | src/routes/session/index.tsx:227-236 |
| SS-058 | 当前 agent 选择与循环 | `agent.set/move` | 过滤 subagent/hidden；无效名 toast warning；move 首尾循环 | local state + sync.agent | P1 | none | src/context/local.tsx:77-135 |
| SS-059 | 当前 model 选择/回退/循环/收藏 | `model.set/cycle/cycleFavorite/variant` | 校验有效性、无效 toast、recent/favorite/variant 持久化 model.json | local state + kv 文件 | P1 | none | src/context/local.tsx:137-406 |
| SS-060 | 模型展示名与 reasoning 能力 | `model.parsed` | 显示 provider/model 名；无 provider 显示 "Connect a provider"/"No provider selected" | sync.provider | P1 | none | src/context/local.tsx:258-274 |
| SS-061 | 会话 pin 与快捷切换 | `togglePin` / `quickSwitch(slot)` | 最多 9 个 pinned 顶级会话；`session.deleted` 自动清理；持久化 session.json | local state + kv 文件 | P1 | none | src/context/local.tsx:411-503 |
| SS-062 | 权限模式（auto/normal）切换 | `permission.toggle` / `--auto` | auto 时权限请求自动放行 | local state | P1 | none | src/context/permission.tsx:11-24 |
| SS-063 | MCP 启停 | `mcp.toggle(name)` | connected→disconnect，否则 connect/retry | bridge HTTP `mcp.*` | P2 | none | src/context/local.tsx:505-520 |
| SS-064 | 路由三态 home/session/plugin | `route.navigate` | reconcile 切换；初始路由由 startup 注入并校验 | local state | P1 | none | src/context/route.tsx:25-53 |
| SS-065 | 默认会话标题识别 | `isDefaultTitle(title)` | 匹配 "New session - <ISO>"/"Child session - <ISO>" 视为默认标题 | local util | P2 | none | src/util/session.ts:1-3 |
| SS-066 | 防抖信号与淡入动画 | `createDebouncedSignal` / `createFadeIn` | 防抖 set；160ms smoothstep 淡入 | local util | P2 | none | src/util/signal.ts:3-51 |
| SS-067 | 模型字符串解析与索引 | `Model.parse/index/get/name` | `provider/family/model` 解析、Map 索引、名称回退 modelID | local util | P2 | none | src/util/model.ts:3-28 |
| SS-068 | 退出 epilogue 续接命令 | 离开会话 `setEpilogue`/onCleanup | 显示 session 标题与 `opencode -s <id>` 续接命令 | local util | P2 | none | src/util/presentation.ts:29-37; src/routes/session/index.tsx:202-206 |
| SS-069 | record 守卫 | `isRecord(value)` | 对象且非数组判定 | local util | P2 | none | src/util/record.ts:1-3 |
| SS-070 | V2 数据模型投影（session.next.*） | 订阅全部 V2 事件 | 维护 session.info/message/permission/question + location catalogs | sdk SSE → data store | P1 | none | src/context/data.tsx:124-403 |
| SS-071 | 用户提示仅在 model-visible 后呈现 | `session.next.prompt.admitted` vs `session.next.prompted` | admitted 不渲染；prompted 才 prepend user 消息 | sdk SSE → data store | P1 | none | src/context/data.tsx:152-166; test/cli/tui/data.test.tsx:373-435 |
| SS-072 | V2 catalog/integration/reference 刷新 | `catalog.updated` / `integration.updated` / `reference.updated` | 刷新 model/provider/integration/reference | sdk SSE → data store | P2 | none | src/context/data.tsx:126-131,392-401; test/cli/tui/data.test.tsx:95-242 |
| SS-073 | V2 compaction 摘要消息 | `session.next.compaction.ended` | prepend `type:"compaction"` 摘要消息 | sdk SSE → data store | P2 | none | src/context/data.tsx:376-391 |
| SS-074 | V2 shell 命令消息生命周期 | `session.next.shell.started/ended` | started prepend（output=""），ended 填 output + completed | sdk SSE → data store | P2 | none | src/context/data.tsx:188-207 |

## 四、平台/终端依赖

- **取消** 依赖 Esc 键正常送达（ConPTY 下 Esc 属普通键，单项未发现特殊处理）。
- **错误展开**（SS-042）依赖鼠标点击。
- 其余为纯数据/状态语义，无平台特化。

## 五、诚实边界

- 未读：`src/context/sync.tsx` 之外的 `kv.tsx`/`project.tsx`/`runtime.tsx` 内部实现（仅按调用面引用），`test/cli/cmd/tui/sync-fixture.tsx` 未逐行读（仅据测试用例推定）。
- 数据源不确定：`session.status` 的 `busy/retry/idle` 枚举取自 `notifications.ts:61-67` 与 `sync.tsx:310-313`；未在 `@opencode-ai/sdk` 类型定义中逐一核对（**未确认**其完整取值域，仅记录代码实际使用项）。
- 单/双 store 并行（sync.tsx V1 与 data.tsx V2）是当前代码事实；何者将成为主路径**未确认**（主会话视图当前只用 V1，autocomplete 用 V2）。
- 服务端产生 `message.part.delta` 与 `message.part.updated` 的确切先后/去重契约在 TUI 侧不可见（属核/server 语义，**未确认**），本清单只记录 TUI 归约行为。
