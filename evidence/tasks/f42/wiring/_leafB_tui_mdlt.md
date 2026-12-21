# f42 · 叶B · TUI 消费面 + MDLT 需求面 事实行

> 叶 B（f42 支线 7A 审计中层）· 只读代码 + MDLT 报告 · 只写 `test_reports/f42/wiring/_leafB_*`。
> 本叶**不宣称整体闭合**；产出 = 接线矩阵的 TUI/用例侧事实行。
> 代码根：`modules/模块16_TUI终端面/src/`。真桥：`modules/模块0_核适配层/u0_http_bridge.py`。
> MDLT：`test_reports/f42/mdlt/`（FINAL_REPORT / recipes / replay_server.py / W6_p0_gap_audit.json / COVERAGE.md）。

---

## 〇、三句核心结论（先看这个）

1. **TUI 只有一条真连接通路 = SSE `GET /api/event`**（`bridge/client.rs:271-362`）。`BridgeClient::connect()`（`/healthz` 回退 `/session`，`client.rs:84-103`）**在运行时从未被调用**；`view.connected` 完全由 SSE worker 的 2xx 与否推导（`client.rs:305,317,332,351` → `app.rs:77`）。即「connect=/healthz 回退 /session」是**死代码**（仅单测覆盖）。
2. **TUI 直连 HTTP 只有 5 条（+1 条已定义未调用）**：`POST /api/session`、`POST /api/session/:id/prompt`、`POST .../permission/:rid/reply`、`POST .../question/:rid/reply`、`GET /api/session`（回退 `/session`）；另有 `GET /api/session/:id/children` **已定义但从未被调用**（`client.rs:194`，全仓无 caller）。
3. **历史水合（`/message`）TUI 不调用**——但**真桥已有该端点**（`u0_http_bridge.py:5990,7126`）。SS-013 是 **TUI 侧接线缺口**，不是后端缺口；同理 `/children`、`/interrupt`、`/state`、`/active` 真桥均有，TUI 未接。**511 处 501 的真实语义**见 §三。

---

## 一、功能 → 端点/事件 真值表

> 列义：`source_kind ∈ {http, sse, static, replay, missing}`。`http`=运行时直连 REST；`sse`=来自 `/api/event`；`static`=本地硬编码/内存/env/fs；`replay`=仅 `replay_server.py` 合成帧可驱动（真后端无 producer）；`missing`=无实现/无端点。

| # | UI 功能 | 真实来源 | 具体端点/事件 | tui_ref (file:line) | source_kind |
|---|---|---|---|---|---|
| 1 | 新建会话（lazy） | 桥 HTTP | `POST /api/session` body `{"agent":"eureka"}` | `bridge/client.rs:139-143`；`app.rs:696-717` | http |
| 2 | `/new` 回 Home | 本地 | 无网络，仅清状态 | `app.rs:661-676` | static |
| 3 | 发送 prompt | 桥 HTTP | `POST /api/session/:id/prompt` body `{"prompt":{"text":…}}` | `client.rs:148-154`；`app.rs:718-739` | http |
| 4 | 流式文本/reasoning | 桥 SSE | `/api/event` 帧 `session.next.text.delta` / `.reasoning.delta` / `part.text` | `event_adapter.rs:230-311` | sse |
| 5 | 工具调用/结果 | 桥 SSE | `…tool.called/success/failed` / `tool.*` | `event_adapter.rs:137-140,385-397` | sse |
| 6 | 助手消息结算（去重） | 桥 SSE | `message.assistant` / `part.updated` 全量替换 | `event_adapter.rs:188-219,299-311` | sse |
| 7 | 忙/闲/重试 | 桥 SSE | `session.status` busy/idle/retry | `event_adapter.rs:149-154,399-416` | sse |
| 8 | 错误横幅 + toast | 桥 SSE | `*error*`（取 message/error/text） | `event_adapter.rs:157-166`；`app.rs:77` | sse |
| 9 | 会话索引/侧栏树 | 桥 SSE | `session.created/updated/deleted` → `view.sessions` → `ClusterTree::build` | `event_adapter.rs:90-99,419-458`；`cluster_tree.rs:60` | sse |
| 10 | `/sessions` 列表 | 桥 HTTP（回退本地 SSE 索引） | `GET /api/session` 回退 `/session`；失败用 `view.sessions` | `client.rs:201-204`；`app.rs:559-613` | http（回退 sse） |
| 11 | `/switch` 切换 | 本地（无历史拉取） | 仅清 transcript/scroll/composer | `app.rs:617-657` | static |
| 12 | 进入会话历史水合 | **缺** | 无 `GET …/message` 调用 | `client.rs`（无此方法）；`app.rs:646` | missing |
| 13 | 权限弹窗（展示） | SSE 事件类型（真后端无 producer） | `permission.*` → `update_pending` → `view.pending` → `render_pending` | `event_adapter.rs:143-146,461-493`；`layout.rs:224-226,575-597` | replay（见注） |
| 14 | 权限裁决回复 | 桥 HTTP | `POST /api/session/:id/permission/:rid/reply` `{"reply":once\|always\|reject}` | `client.rs:159-174`；`reply.rs:21-38`；`app.rs:752-759` | http |
| 15 | 提问弹窗（展示） | SSE 事件类型（真后端无 producer） | `question.*` → `update_pending` | `event_adapter.rs:143-146,461-493`；`layout.rs:575-597` | replay（见注） |
| 16 | 提问回复 | 桥 HTTP | `POST /api/session/:id/question/:rid/reply` `{"answers":[["…"]]}` | `client.rs:177-188`；`app.rs:761-764` | http |
| 17 | 模型选择对话框 | **缺** | 无 `/models`、无模型列表 | `command.rs:125-171` 无；`layout.rs:586+` 无 | missing |
| 18 | 末条消息模型名（摘要行） | 桥 SSE（字段） | delta 帧 `modelID`/`model` 字段 | `event_adapter.rs:291-293`；`transcript.rs:521-541` | sse |
| 19 | 主题切换 | 本地硬编码 | `Theme::Dark/Light` | `app.rs:265-273`；`ui/theme.rs` | static |
| 20 | 命令面板 | 本地硬编码 | `COMMAND_TABLE` | `command.rs:125-171`；`app.rs:275-291` | static |
| 21 | help | 本地硬编码 | `help_text()` | `app.rs:871-890` | static |
| 22 | 确认框（/quit /retarget） | 本地 | `Modal::open_confirm`，默认 No | `modal.rs:118-133`；`app.rs:801-815` | static |
| 23 | toast（本地动作） | 本地 | `view.toast` 计时消失 | `app.rs:79-83`；`layout.rs:235-239` | static |
| 24 | 滚动（键/滚轮/跟随） | 本地 | `ScrollState` | `layout.rs:1021-1043,1344-1383`；`ui/scroll.rs` | static |
| 25 | footer cwd·branch | 本地 env/fs | `current_dir()` / 读 `.git/HEAD` | `app.rs:910-930`；`layout.rs:515-525` | static |
| 26 | footer 连接指示 | 桥 SSE | SSE worker 2xx 置 `connected=true` | `client.rs:305,317`；`layout.rs:497-502` | sse |
| 27 | Context 遥测（token/%/花费） | **缺** | 无 token/cost/context-limit 源 | `layout.rs:462-534` 无此段 | missing |
| 28 | Modified Files 面板 | **缺** | 无 `session_diff` 源 | `layout.rs:298-342` 无；`layout.rs:23-75` | missing |
| 29 | 权限计数（footer） | **缺** | 单值 `pending Option`，无列表/计数 | `layout.rs:462-534` 无；`event_adapter.rs:461-493` | missing |
| 30 | LSP 状态 | **缺** | 无 `/lsp`、无该概念 | `client.rs`（无）；`layout.rs:462-534` 无 | missing |
| 31 | MCP 状态 | **缺** | 无 `/mcp`、无该概念 | `client.rs`（无）；`layout.rs:462-534` 无 | missing |
| 32 | 中断（Esc×2 / Ctrl-C） | **本地 only** | 只置 `interrupt_requested`/`stream_suppressed`，**不发取消请求** | `app.rs:473-489`；`event_adapter.rs:113-133` | static |
| 33 | 子会话 children 端点 | 桥 HTTP（**已定义未调用**） | `GET /api/session/:id/children` | `client.rs:194-196`（无 caller） | http（未用） |
| 34 | 输入历史上/下翻 | 本地内存 | `Composer` history | `ui/composer.rs`；`layout.rs:1300-1307` | static |
| 35 | 终端标题 | 本地（平台不可观测） | `SetTitle` 每帧比较 | `layout.rs:944-986` | static |
| 36 | reveal 文件 | 本地 env + OS | `EUREKA_REVEAL_PATH` → deep-link | `app.rs:132-163`；`ui/deep_link.rs` | static |
| 37 | /retarget 换桥 | 本地 | 改 `base_url` + 断 SSE 重连，不发关闭 | `surface/retarget.rs:20-42`；`app.rs:817-825` | static |

**计数**：`http` 直连 **6**（#1/#3/#10/#14/#16 实际调用 + #33 已定义未调用）；`sse` **8**（#4/#5/#6/#7/#8/#9/#18/#26）；`static` **14**（#2/#11/#19/#20/#21/#22/#23/#24/#25/#32/#34/#35/#36/#37）；`replay` **2**（#13/#15）；`missing` **7**（#12/#17/#27/#28/#29/#30/#31）。

> **注（#13/#15）**：TUI 侧**确实**按 SSE 消费——`event_adapter.rs:461-493` 对任何 lowercased type 含 `permission`/`question` 的帧设置 `view.pending`；真桥 `_handle_sse` 是**全局原始透传**（`u0_http_bridge.py:8010+`）。但 strict prokaryon 后端不产 `permission.v2.asked`/`question.v2.asked`，且 reply 返回 501（`EUREKA_CAPABILITY_MISSING`，`u0_http_bridge.py:3592-3603`）；MDLT 用 `replay_server.py` 合成 `permission.asked`/`question.asked`（`recipes/scenarios/dg_permission.json` / `dg_question.json`）才可驱动。故「真实运行」口径归 `replay`。另：Cherry 文本流用的 `sse_mapper.py` **显式**把这两类事件分到 U3 控制通道、不入文本流（`sse_mapper.py:11-13,49-51`）——但 TUI 走的是 `/api/event` 原始透传，不经 sse_mapper。

---

## 二、数据源分类小结

### 2.1 硬编码 / 静态（无桥、无端点）
- **模型列表 / provider / agent 选择**：**不存在**（无 `/models` `/variants` `/agents` `/connect`；`command.rs:125-171` 仅 9 条命令）。唯一「模型」痕迹 = 摘要行末条消息 `model`，来源是 SSE delta 帧字段（`event_adapter.rs:291`），非列表/可选项。
- **主题**：`Theme::Dark/Light`（`app.rs:265-273`）。
- **命令面板 / help / 确认 / toast（本地）**：`COMMAND_TABLE`、`help_text`、`Modal`、`view.toast`。
- **滚动 / 输入历史**：纯内存状态。
- **cwd / branch / mode_label**：`current_dir()`、读 `.git/HEAD`、argv/env `SurfaceMode::detect`。
- **中断**：本地状态机，**不发任何取消端点**（`app.rs:473-489`）。

### 2.2 来自 SSE（`/api/event`）
流式 text/reasoning/tool、助手结算、`session.status`、`*error*`、`session.created/updated/deleted`（侧栏树）、末条 `model`、连接指示。

### 2.3 只在 replay_server 里存在
- `permission.asked` / `question.asked` 合成帧（真后端无 producer）。
- 任意 `/prompt` 后门控放帧（真桥无此门控语义）。

### 2.4 缺失（产品和/或后端无源）
历史水合（TUI 未接，**桥有**）、模型选择、context 遥测、modified files、权限计数、LSP、MCP、@ 补全、IME 接线。

---

## 三、replay_server.py vs 真桥（`u0_http_bridge.py`）差异

| 能力 | replay_server.py | 真桥 u0_http_bridge.py | 差异影响 |
|---|---|---|---|
| `/healthz` | `{"ok":true}`（`replay_server.py:103-105`） | 有（`_handle_healthz`） | 无（且 TUI 运行时不调用 connect） |
| `GET /api/session`、`/session` | 有（`:106-108`） | 有 | — |
| `POST /api/session` | 返回固定 `primary`（`:121-123`） | 有（`:6375`） | replay 不能验证多会话新建 |
| `POST …/prompt` | 开门控 + `{"ok"}`（`:124-127`） | 有 | replay 无真实模型流，靠 scenario 帧 |
| `GET /api/event` | 一次性 canned 帧 + keepalive（`:134-184`） | **全局原始透传**（`:8010+`） | replay 只能重放预设，无真实 kernel 帧 |
| `POST …/permission/:rid/reply` | 落入「其它 POST → `{"ok"}`」（`:128`） | 有（`:5992,7103`），strict 后端 501 | replay 假成功，掩盖 501 |
| `POST …/question/:rid/reply` | 同上假成功 | 有（`:5997`），strict 501 | 同上 |
| `GET …/message`（历史） | **无**（404） | **有**（`:5990,7126`，返回 `{"data":[…]}` 或 `{session_id,messages,next_cursor}`） | replay 无法验证 SS-013；真桥可 |
| `GET …/children` | **无**（404） | **有**（`:6117,7277`） | replay 不能验证子会话树；真桥可 |
| `POST …/interrupt` | **无**（落入其它 POST→ok） | **有**（`:5989,7103`） | replay 不能验证真实取消；TUI 也未调用 |
| `/state` `/active` | 无 | 有（`_BP2_NATIVE_ROUTES`，`:6107+`） | TUI 未消费 |
| permission/question **producer** | 合成（scenario frames） | strict prokaryon **不产**（501） | 真桥跑不出对话框 |
| model/provider/agent/lsp/mcp | 无 | **无该等路由**（grep 确认） | 真后端也无源 → DG-120/110/140、CH-010/014/019/020 均需后端新增 |

> **关键背离**：MDLT 的 `permission/question`、`dialog`、`chrome` 权限计数类 BLOCKED（8 条）全部依赖 replay 合成或 strict 后端 501，**真桥未验证**。历史水合/子会话/中断三条则是**桥有、TUI 没接**——属 TUI 侧缺口，可 TUI 修复转 PASS。

---

## 四、8 BLOCKED + 1 UNDECIDABLE 逐条（case → 依赖 → 接哪个源转 PASS）

| case id | 域 | 依赖 data/endpoint/event | 接哪个源能转 PASS | 产品该做? |
|---|---|---|---|---|
| `ss.phase2_permission_blocked` | stream_sync | SSE `permission.v2.asked`（strict 后端不产）+ reply 501（`u0_http_bridge.py:3592-3603`） | prokaryon/后端产 `permission.v2.asked` 并支持 reply（非 501）；TUI 侧 `event_adapter.rs:461` 与 `reply.rs:21` 已就绪 | 是（核心审批 UX） |
| `ss.phase2_question_blocked` | stream_sync | SSE `question.v2.asked` + reply。（SS-055 另需按选项解析、有序维护） | 后端产 `question.v2.asked` + reply 非 501；TUI 补选项解析（现 `app.rs:761` 直接塞 `[[reply]]`） | 是 |
| `dg.permission_question_blocked` | dialog | 同 `ss.phase2_*`（DG-040/041/050） | 同「真实 permission+question producer + reply」 | 是 |
| `ch.b_permission_count_blocked` | chrome | permission producer + 有序 pending 列表（CH-018） | 产 permission 帧 + `view.pending` 改有序列表 + `status_line` 加计数（`layout.rs:462-534`） | 是（但非核心阻断，单 pending 框可用） |
| `pr.at_completion_blocked` | prompt | 服务器文件/agent/reference/MCP 补全源（PR-057） | 后端/桥新增 `@` 候选源（fs.find/agent/reference/MCP）+ `layout.rs:1401` 接 `@` 触发弹窗 | 是（编辑器补全） |
| `w5.models_blocked_phase2` | dialog | 模型列表源（DG-120）；真桥无 `/model` 路由 | 后端新增模型列表端点 + `/models` 对话框 | 是 |
| `w5.model_variant_blocked_phase2` | dialog | 模型变体源（DG-130）；真桥无 | 后端新增 variant 端点 + UI | 是 |
| `w5.provider_agent_blocked_phase2` | dialog | agent/provider 源（DG-110/140）；真桥无 `/agent` `/provider` | 后端新增 agent/provider 端点 + `/agents` `/connect` UI | 是 |
| `pr.ime_platform` (UNDECIDABLE) | prompt | crossterm Composition/IME 事件在 ConPTY 不投递（PR-052） | 平台不可观测：`composer.rs:373-410` 已有 IME 状态机，需 `layout.rs:1021-1046` 接 `Event::Composition`；即便接线 ConPTY 仍不可判——只能在真实 IME 宿主判 | 接线 yes；本平台不可判 |

> **能转 PASS 的判定**：permission/question 4 条 + models/variant/provider-agent 3 条 = 需**后端新增 producer/端点**（TUI 消费端多数已就绪）；`pr.ime_platform` 无法在本环境转 PASS（平台边界）。

---

## 五、17 个 P0 缺口逐条（id → 需要什么 → 是否挡用）

> 源 = FINAL §二（19 项剔 SV-050/CH-024 两项已修）。挡用仅 SS-013/SS-053/SS-055。

| id | 语义 | 需要的数据/端点/事件 | tui/桥证据 | 挡用? |
|---|---|---|---|---|
| SS-006 | 两阶段引导 loading→partial→complete | provider/capabilities/config/lsp/mcp 端点 + 分阶段 | `app.rs:32-111`；`client.rs` 无 | 否 |
| **SS-013** | 进会话拉全量历史并滚到底 | **`GET /api/session/:id/message`（桥已有 `u0_http_bridge.py:5990,7126`）+ TUI 水合** | `client.rs` 无方法；`app.rs:646` 清空 | **是** |
| SS-021 | 历史水合去重/并发合并 | 同 `/message` + TUI 去重追踪 | `event_adapter.rs:42-328` 仅实时帧 | 否（SS-013 子项） |
| SS-022 | 水合不以空覆盖非空 | `/message` + 合并守卫 | 无（仅 `:266-289` 短快照守卫） | 否 |
| SS-023 | 水合期间增量优先 | `/message` + touched 追踪 | 无 | 否 |
| **SS-053** | 权限数据源 + 有序维护 | 真 permission producer + 有序 pending | `event_adapter.rs:461-493` 单值；后端 501 | **是** |
| **SS-055** | 提问数据源 + 有序维护 | 真 question producer + 选项解析 | `app.rs:761` 未解析选项；后端 501 | **是** |
| PR-057 | `@` 补全弹窗 | fs/agent/reference/MCP 候选源 | `layout.rs:1401` 无 `@` 触发；无端点 | 否 |
| DG-120 | 模型选择对话框 | 模型列表端点（真桥无） | `command.rs:125-171` 无 | 否 |
| CH-010 | Context 遥测 | token/cost/context-limit 源 | `layout.rs:462-534` 无 | 否 |
| CH-014 | Modified Files | `session_diff` 源 | `layout.rs:23-75,298-342` 无 | 否 |
| CH-018 | 权限计数 | permission producer + 有序列表 + footer 计数 | `layout.rs:462-534` 无；单 pending | 否 |
| CH-019 | LSP 状态 | `/lsp` 源（真桥无） | `client.rs` 无 | 否 |
| CH-020 | MCP 状态 | `/mcp` 源（真桥无） | `client.rs` 无 | 否 |
| SV-035 | edit split/unified diff | tool part `metadata.diff`（`event_adapter.rs:385-397` 忽略）+ transcript edit 渲染（`transcript.rs:648-673` 仅 generic） | TUI + 可能需内核携带 diff | 否 |
| PR-052 | IME 提交前落盘 | crossterm Composition 事件接线（`layout.rs:1021-1046`） | `composer.rs:373-410` 有状态机，未接事件 | 否（平台边界） |
| CH-052 | 终端标题变化+退出清空 | 平台（ConPTY 不暴露 VT 标题）+ spec 格式 | `layout.rs:944-986` 已 SetTitle | 否 |

---

## 六、通道 A（机械化测试）接线后应新增的单测清单（供 7C）

> 目标：按「端点/事件」列，每项含测试对象 + 断言点 + `file:line`。已有同名测试不重复（标注「扩展」）。

### 6.1 HTTP 端点（Rust 单测，`#[cfg(test)]`，可离线用死地址/回环 mock）

| # | 端点 | 测试对象 | 断言点 | 目标 file:line |
|---|---|---|---|---|
| A1 | `POST /api/session` | `BridgeClient::create_session` / `parse_session_id` | 解析 `{"data":{"id"}}`、`{"id"}`；无 id/空串 → Err | `client.rs:139-143,364-370`（扩展 `:527`） |
| A2 | `POST …/prompt` | `post_prompt` | session_id 空 → Err；body 为 `{"prompt":{"text":…}}`；`send_prompt` Ok 后 push_user+busy | `client.rs:148-154`；`app.rs:718-729`（扩展 `:1032`） |
| A3 | `POST …/permission/:rid/reply` | `reply_permission` / `submit_permission_http` | reply 仅 `once\|always\|reject`；spawned → E_NOT_ROOT；空 sid/rid → Err | `client.rs:159-174`；`reply.rs:21-38`（已有 `:44-76` 可扩展） |
| A4 | `POST …/question/:rid/reply` | `reply_question` | body `{"answers":[["…"]]}`；`submit_decision` kind=question 走此路 | `client.rs:177-188`；`app.rs:761-764`（新增） |
| A5 | `GET /api/session`(/session 回退) | `list_sessions` / `parse_sessions` | `data[]`/`data.sessions[]`/bare/`sessions[]` 四形；空 id 过滤；失败回退本地 SSE 索引 | `client.rs:201-204,380-415`；`app.rs:559-613`（扩展 `:1087`） |
| A6 | `GET …/children`（已定义未调用） | `session_children` | 断言当前**无 caller**（guard）**或**接线后断言子会话树来源 | `client.rs:194-196`（新增 guard/接线测试） |
| A7 | `connect()`（/healthz 回退 /session，运行时不调用） | `BridgeClient::connect` | healthz 失败→/session 成功→connected；两者失败→Err；**并断言 app 运行路径不调用 connect**（防回归） | `client.rs:84-103`；`app.rs:52-111`（新增 guard） |

### 6.2 SSE 事件（`event_adapter.rs` 单测，可 `enqueue_for_test` 注入）

| # | 事件 | 测试对象 | 断言点 | 目标 file:line |
|---|---|---|---|---|
| B1 | `session.status` busy/idle/retry | `apply_event`/`update_status` | busy→`view.busy`；idle→清 busy 并记 duration；retry→busy | `event_adapter.rs:149-154,399-416`（扩展 `:808`） |
| B2 | `*error*` | `apply_event` | transcript 加 Error 行 + `error_banner` + toast + busy=false | `event_adapter.rs:157-166`（新增） |
| B3 | `session.created/updated/deleted` | `index_session`/`delete_session`/`rebuild_cluster` | created 入 `view.sessions` 并建树；deleted 移除并重建 | `event_adapter.rs:90-99,418-458`（新增；replay 有 `:417-429`） |
| B4 | `permission.asked` → pending；`permission.replied` → 清 | `update_pending` | 设 `PendingDecision{kind:"permission"}`；replied/cancel 清空 | `event_adapter.rs:461-493`（新增；replay `dg_permission.json`） |
| B5 | `question.asked` → pending(kind=question) | `update_pending` | `kind=="question"`；summary 取 question/title | `event_adapter.rs:461-493`（新增） |
| B6 | delta 携带 `modelID` | `apply_event` | `transcript.set_last_model` 生效，摘要行显示 model | `event_adapter.rs:291-293`；`transcript.rs:521-541`（新增） |
| B7 | tool 状态（含 failed） | `handle_tool` | `upsert_tool` 记 name/state/output；failed 可见 | `event_adapter.rs:137-140,385-397`（扩展 `:777`） |
| B8 | 已有流式不变量（dedup/stale/settle/filter/suppress）回归 | `apply_event` | 维持 RED/GREEN 两跑 | `event_adapter.rs:883-955`（保持） |

### 6.3 静态/本地（Rust 单测）

| # | 功能 | 测试对象 | 断言点 | 目标 file:line |
|---|---|---|---|---|
| C1 | 主题切换/解析 | `set_theme`/`cycle_theme`/`Theme::parse` | Ctrl-T 轮换、`/theme light` 生效、未知主题报错 | `app.rs:265-273,846-852`（新增） |
| C2 | 命令面板/help 静态表 | `COMMAND_TABLE`/`dispatch`/`help_text` | 9 命令可达；help 含各 usage | `command.rs:125-171`（已有）；`app.rs:871`（扩展） |
| C3 | 确认默认安全 No | `Modal::open_confirm` | 默认 `ConfirmChoice::No`；Yes 才执行 | `modal.rs:118-133`（已有 `:372`） |
| C4 | 中断本地语义 | `request_interrupt` | 置 `interrupt_requested`+`stream_suppressed`+`mark_interrupted`，**无网络** | `app.rs:473-489`（已有 `:1050,1122`；补「无 HTTP」断言） |
| C5 | 切换会话清态/未知守卫 | `switch_session` | 清 transcript/scroll/composer；未知 id（非空已知集）回 Home+toast | `app.rs:617-657`（已有 `:1106,1174`） |
| C6 | footer cwd/branch 本地源 | `dir_label`/`read_branch` | cwd=basename；branch 取 `.git/HEAD` ref | `app.rs:910-930`（新增 guard） |
| C7 | 输入历史内存 | `Composer` history | 上/下翻；不跨进程持久 | `ui/composer.rs`（已有） |

> 分布：HTTP 7 条（A1-A7，含 2 条 guard）、SSE 8 条（B1-B8，其中 B8 为回归保持）、静态 7 条（C1-C7）。合计 **22 条**新增/扩展建议。

---

## 七、未闭合 / 当前不可判定（取证路径）

1. **「真桥是否真产 `permission/.question` SSE」= 当前不可判定**：需真桥运行 + strict prokaryon 后端发一轮工具审批；取证：`curl -N <bridge>/api/event` 同时触发需审批工具，观察是否出现 `permission.v2.asked`。MDLT 真实跑未出现（FINAL §一），故以 501/replay 记。
2. **「/api/event 是否原样透传 kernel 帧」**：源码 `_handle_sse` 声明全局透传（`u0_http_bridge.py:8010+`），但未做运行期抓帧；取证同上。
3. **`connect()` 死代码**：`BridgeClient::connect` 全仓无 caller（仅单测）；已断言 `app.rs:52-111` 只用 SSE。若后续接线 healthz，需同步新增 A7 守卫。
4. **`children` 端点零 caller**：`client.rs:194` 定义但未用；子会话树实际来自 SSE `session.created` + `list_sessions` 的 parent 字段。若要做权威子会话，接 `GET …/children`（桥已有）。
5. **`sse_mapper.py` 分流 vs TUI 原始流**：`sse_mapper` 把 permission/question 分流到 U3（`sse_mapper.py:11-13`），但 TUI 走 `/api/event` 原始透传，不经 mapper——两条通道语义需在真桥运行期确认是否同一 `/api/event`。
6. **u0_http_bridge.py 中文注释在 shell 下显示为 mojibake**：行号证据可用，逐字中文释义以文件本身 UTF-8 为准；不影响端点/路由结论。

---

*叶 B 闭合：本文件 = TUI/MDLT 侧事实行（不含修复、不改产品代码）。机器可读镜像见 `_leafB_rows.json`。不越级宣称整体闭合。*
