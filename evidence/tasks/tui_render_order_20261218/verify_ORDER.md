# independent verify — TUI 历史/工具顺序修复（verify_ORDER）

- 复核角色：独立复核叶（fresh context，不参与实现）
- 日期：2026-12-18
- 工程根：`D:\eureka_agent`
- 对象：`.trae/documents/20261218_模块16_TUI渲染错位与历史顺序修复.md`（§二 K2、§五）
- 边界：只读源码/测试、独立复跑、临时测试仅写 `%TEMP%\opencode`；未改仓库源码/配置、未重启/终止任何 live 进程、未写 live DB、未改 `current-note.md`；仅写本报告。

## 结论

**PASS（K2 顺序/身份修复范围内；无阻断问题）**。历史加载方向/分页/合并、`(message_id, part_id)` / `(message_id, call_id)` 身份、工具归属、readmodel parts/message 创建序、桥 compat tie-break 均与 K2 契约一致，红先证非恒真；已复跑验证的数字与实现者声称一致。残留若干**非阻断**边界（见 §4），其中「旧库消息 seq 已覆盖」「文本/推理实时帧与 history 并发」不属本次顺序修复的阻断项，但后续可跟进。

> 注意：本轮未重启共享核/桥/Cherry/TUI，未做真实屏幕/重启切换活测（按边界要求）。内核 readmodel 改动需共享核重启才在 live 生效；TUI release exe 已重建但需新拉起使用。

---

## 1. TUI 历史加载 / 分页 / 合并独立验证（叶 O 写面）

### 1.1 原文审查结论

- **`client.rs::history_path`**（:1667-1670）：初始 `after_seq=-1&limit=200`（`HISTORY_PAGE_LIMIT=200`，与桥 `_BP2_MESSAGE_LIMIT_MAX=200` 对齐）。
- **`fetch_initial_history_with`**（:1766-1824）：初始在 worker 内按 `next_cursor` 前向翻页（`cursor=None→after_seq=-1`，后续 `after_seq=next_cursor`），`HISTORY_INITIAL_MAX_PAGES=25` / `HISTORY_INITIAL_MAX_MESSAGES=5000` 有界；trip 时保留 `pending_cursor`（显式可续），后续页失败保留已收集前缀 + 当前 continuation cursor；游标不前进（`next == cursor`）即停，不无限循环；空页/`next_cursor=None` 正常终止。无倒序、无页间重复（`seq > after_seq` 严格大于），顺序按页拼接（旧→新）。
  - 小边界：`seen_messages.len()` 以「有可渲染 part 的 distinct message_id」计上限，整页超出可超 5000 最多约 200 条；仅计数上界偏差，非顺序缺陷。
- **`parse_native_page`**（:1906-2023）：message 取 `message_id/role/parts`；part_id 缺失回退 `{message_id}:hp{pi}`（消息作用域）；`tool_result` 先收集再按 `tool_call_id` 合并进对应 `tool_call`（tool_call 出现在原位置，输出/状态取 result）；其余 step/unknown 跳过；顺序保持 readmodel 数组顺序（消息 seq 升序、part rowid 升序）。
- **`parse_legacy_page`**（:2025-2121）：保持 legacy newest-first 假设做 `rev()` 反转；缺 id 回退 `{message_id}:c{pi}` / `{message_id}:c0`；不返回 next_cursor。
- **`app.rs` 历史流程**：
  - `navigate_session`（:1535-1566）：切会话重置 transcript/scroll/history 后 `start_history_load(Initial)`；in-flight 旧 load 随 `history=default()` 被丢弃。
  - `start_history_load`（:1630-1688）：`Initial` 调 `fetch_initial_history_at`，`More` 用已存 `next_cursor` 调 `fetch_messages_at`；已有 load 在途则 no-op（不重叠）；spawn 失败记录错误。
  - `poll_history`（:1692-1725）：按 `load.session_id == current_session` 丢弃 stale 结果（切走/切回时旧 rx 也已 drop）。
  - `apply_history_page`（:1908-1941）：先更新 `next_cursor`，Initial 命中上限时 `log_info` 提示可 `e` 续；统一 `merge_history`；`merged==0` 空覆盖保护不删已有时间线；`was_follow` 才 `jump_bottom`（`ScrollState::default().follow=true`）。
  - `restore_session`（:1612-1624）：不清时间线、重置 history、启动 Initial；启动时 transcript 仅空（`push_banner` 只写 info log 不入 transcript），live 新回合与 history 并发时由 `merge_history` 归位。
- **`event_adapter.rs::merge_history`**（:94-202）：
  - 空入参 no-op；重建顺序 = 已有 `from_history` 消息（保持原序）→ 传入新页（按传入顺序追加到 history 区，不 prepend）→ 已有 live-only 消息（history 区之后）。
  - 去重：history keys `(mid,pid)` + tool alias `(mid,call_id)`；live region 对 real id 消息按双键跳过；随后用 `insert_*_with_call` 重建并保留 live 元数据（model/mode/duration_ms/interrupted/error，按 `id` 匹配 target）。
  - `from_history` 标记与 `hydrated` 在重建时按区设置（history=true、live=false）。
- **`ui/transcript.rs` 身份/索引**（:344-357、:630-928）：
  - `part_index: HashMap<(message_id, part_id),(mi,pi)>` 消息作用域；`tool_call_index: HashMap<(message_id, call_id),(mi,pi)>` 工具别名。
  - `insert_part_impl` 先 part_index，未命中按 call alias 把已有 live fallback key 重键为 native part id；`hydrated` 按真值设置；`tool_call_index` 同步写入。
  - `upsert_tool_identified`：有 `message_id` 时挂到所属消息（不再无条件最后 assistant）；`part_id` 优先、缺失才用 `tool:{call_id}` 回退键（仍按 `(message_id, part_id)` 作用域）；同 `(mid,call)` 别名收敛；`hydrated` 终态不回退、`p.text.contains(delta)` 防工具输出重复；`upsert_tool` 旧签名保留委托。
  - `Part.hydrated`（:312）当前仅用于工具 `upsert_tool_identified`（:912-923）。

### 1.2 自建场景推演 / 临时测试（`%TEMP%\opencode\tui_verify_order`，不改仓库）

用模块源码临时副本 + 独立测试（`verify_a..verify_e`，均通过）验证：

- **A) live user→assistant(text+tool)→tool result，随后 Initial history 到达**：消息顺序 `m1,m2`；m2 parts 顺序 `[Assistant, Tool]`；工具合并成 1 个且收敛到 history native id `m2:tool_call:c1`；state=`completed`、输出不重复。通过。
- **B) history 已 hydrate 后 live 重放同 `(mid,pid)`**：
  - 工具：`hydrated` 防重复输出/终态回退（现有测试 `tool_identity_converges_live_part_id_and_history_native_id` + 自身推演 A 通过）。
  - 文本（Prokaryon 实际桥帧 `delta`+`text`=chunk）：history `Hello` 后收到 chunk `" world"` 时 `settle_part` 把文本暂时变成 `" world"`（前缀丢失）；随后 `ended` 全文 `Hello world` 恢复正确。**临时实测打印 `B_AFTER_CHUNK=" world"` / `B_AFTER_END="Hello world"`**。→ 非顺序问题，记入 §4 残余/并发内容边界。
  - 文本（delta-only 帧/legacy V1）：history `你好` 后 delta `好` 走 `append_delta` 追加成重复文本（无 hydrated 防护）。→ 同记 §4。
- **C) 两个不同消息含相同 synthetic part id (`m1/p1`, `m2/p1`)**：两消息并存、文本互不覆盖（`part_index` 消息作用域）。通过。
- **D) `restore_session` 后 live 新回合**：`restore_session` 不清时间线且启动 Initial；`merge_history` 将 history 区放到 live-only 之前并按双键去重；测试 `late_initial_history_still_precedes_live_and_keeps_live_tail` + 原有 restore test 通过（我未改仓库测试，仅复跑）。
- **E) 长会话分页 + 边界恰好 limit 整倍/空页/`next_cursor=None`**：独立本地 HTTP 测试模拟第 1 页恰好 2 条且 `next_cursor="20"`、第 2 页空 `next_cursor=null`；请求序列恰为 `after_seq=-1&limit=200` → `after_seq=20&limit=200` 共 2 次，顺序 `m1,m2`，最终 cursor None、不循环。通过。另现有测试覆盖 250 条三页、25 页 cap 可续、消息 cap 5000、后续页失败保留前缀 + cursor。

### 1.3 K2 红先证非恒真验证

- 同时置 9 个 RED/env 开关：
  `K2_INITIAL_PAGES_RED K2_INITIAL_CAP_RED K2_LONG_SESSION_RED K2_PART_INDEX_RED K2_TOOL_OWNER_RED K2_MERGE_APPEND_RED K2_APP_LOADMORE_RED K2_TOOL_DEDUPE_RED K2_CHILD_LABEL_RED`
- 结果：**628 passed / 13 failed / 1 ignored**（exit 101；13 = 10 个原 K2 反事实 + 3 个 round2 fallback label 反事实；失败信息均为 `counterfactual` 断言），证明判据非恒真。
- 复跑全量 `cargo test --offline`：**641 passed / 0 failed / 1 ignored（4.62s）**，与声称一致。

---

## 2. 内核 readmodel / 桥顺序独立验证（叶 K 写面）

### 2.1 `projector.py` 改动审查

- `_on_message_created`（:1523-1529）：冲突更新只保留 `session_id/role`，不再覆盖 `seq`/`created_at_ms`（首义胜）。
- `_on_conversation_message`（:1595-1612）：冲突更新只保留 `session_id/role/content/data`，保留首次 `seq`/`created_at_ms`；新插入路径的 `UNIQUE(session_id, seq)` 约束与错误映射保持不变。
- `_upsert_part`（:2049-2064）：冲突更新保留 `message_id/session_id/type/data`，移除 `seq` 覆盖；`part_id` PK 行为不变。
- `_ensure_message_stub`（:1686-1715）：骨架仍写 `(message_id, session_id, role, seq=event.seq, created=event.appended_at_ms)`；后续 `message.assistant` 合并保留 stub 首次 seq/created、更新 content/data → 流式期间插入的排队的 `message.user` 不再把 assistant 排到其后（`test_streaming_message_stub_upsert_keeps_creation_seq_and_order` 通过）。
- 影响面：读面 `list_messages` 仍按 `seq ASC` + `after_seq` 严格大于、`next_cursor=末条seq`（如实保留既有分页契约）；`search_min` 仍按 `seq,part_id`（最小检索非顺序主路径）；`event/rewind.py::_repair_readmodel` 按 `seq >= before_seq` 删除，首义胜后不会因流式后更新把边界前创建项误删（`test_rewind` 4 passed）。重建一致性：readmodel 全量含 `rebuild_all` 对比测试通过。

### 2.2 `query.py::list_parts ORDER BY rowid ASC`

- DDL 实查（新库生成后 `sqlite_master`）：`rm_part` 为普通 rowid 表（`part_id TEXT PRIMARY KEY` 不等于 INT PK，**不是 WITHOUT ROWID**；`UNIQUE(message_id, part_id)` 仅为唯一约束）。
- 产品写路径无 `INSERT OR REPLACE INTO rm_part`（仅 `INSERT ... ON CONFLICT(part_id) DO UPDATE`，`:2050`；以及 `UPDATE rm_part SET data` 终端收口 `:2180`），冲突 UPDATE / UPDATE 不改 rowid。若用 `INSERT OR REPLACE` 才会改 rowid，本仓读模型未使用。
- 临时验证脚本输出：
  - `RM_PART_DDL_HAS_WITHOUT_ROWID=False`
  - 插入 `(p1 seq30, p2 seq10)` → `rowid [(1,p1),(2,p2)]`；更新 p1 data/seq=40 后仍 `[(1,p1),(2,p2)]`
  - `list_parts(a1)` 返回 `['p1','p2']`（首次插入序），`seq` 字段如实透出存储值 `[40,10]`（旧库非单调边界已写清）。
- 存量旧库兼容：parts 用 rowid 恢复首次创建序成立。**消息层面**仍按 seq 排序（保持 after_seq 分页契约）；我构造旧库覆盖 `u1=1, u2=4, a1=5`（模拟旧版 assistant stub seq 被 `message.assistant` 覆盖到 user 后）→ `list_messages` 返回 `['u1','u2','a1']`（期望 `u1,a1,u2`）。这正是变更档已登记的「旧库被覆盖消息 seq 无法无损还原、无迁移/可 `rebuild_all()`」边界；仅影响「流式期间排队 user 落在 stub 与 message.assistant 之间」的旧数据，普通串行轮次不受影响。非阻断，记入 §4。

### 2.3 桥 `u0_http_bridge.py` 与 compat tie-break

- `_bp2_compat_messages_with_seq`（:6408-6469）：只对 `{session_id,messages,next_cursor}` 单页（`next_cursor` 假）走 native 投影；排序 key 由 `created_ms` 改为 `(_message_created_ms(message), seq)`、`reverse=True`；`seq` 缺失/非 int 视为 -1（旧行为 stable 保留输入）；多页/旧数组仍返回 None 回落旧路径。
  - 正确性：降序 `created_ms` 下等毫秒按 `seq` 降序（新→旧），修复原先等毫秒 tie 保留读面 seq 升序（旧→新）的语义反转；`_rewind_fetch_last_user_message_id` 依赖首个 user=最新 user。无回归：`seq` 缺失时 key 与旧实现等价（稳定排序）；测试 2 passed。
- 桥 native 消息端点（:11184-11237）：`after_seq/limit` 校验、`_bp2_native_messages_problem` 逐条要求 seq 严格大于/无重复/升序/类型合法；内核 router `_normalize_messages_view`（router.py:3533-3569）已将 readmodel int `next_cursor` 规范成 str，与桥要求一致；`next_cursor` 透传自核（readmodel len==limit 返回末 seq，shard/replay 有更才返回）。
- 未改的相邻点：`u0_kernel_adapter._project_prokaryon_messages`（:2657）仍只按 `_message_created_ms` 降序 stable tie（实现者已登记残余，写面外）；仅影响 legacy 无 native 单页/非 TUI native 历史路径，不影响 TUI 初始分页。

### 2.4 复跑 pytest 真实数字

| 目标 | 结果 |
|---|---|
| `readmodel/test_part_order.py` | **5 passed** |
| `模块0_核适配层/test_20261218_compat_order_tiebreak.py` | **2 passed** |
| 两文件合并 | **7 passed** |
| `readmodel/` 全量（含 `test_readmodel.py`） | **129 passed, 2 warnings**（37.29s） |
| `event/test_rewind.py` + `session/test_20261208_history_readmodel_priority.py` | **12 passed**（4+8） |
| 桥 regression 三文件（`test_u0_bridge_rewind.py` + `test_20261210_p1_projection_seq.py` + `test_20261208_history_user_content_recall.py`） | **30 passed** |
| `test_20261208_history_model_mapping.py` | **7 passed** |

- 额外对照：`test_u0_bridge_terminal_routes.py` 中 `test_green_no_bridge_aggregation_or_aep` 失败（1 failed / 39 passed 混合跑；单跑亦失败）：断言 `/api/session` 应 404，但当前桥已有 GET `/api/session` 返回 200 `source=kernel:/session`。属于既有测试与桥现状漂移，与本次 tie-break/readmodel 顺序改动无关（未改该路由/该测试），不纳入本次 K2 判定，记入观察。

---

## 3. 写面 / 保护面核查

仓库无 git 提交（`git log` 报 no commits），无法用 git diff 基线；采用修改时间窗口（2026-12-18 02:45–03:21，对应本次写面活动）遍历核对：

- 窗口内实际改动文件：`.trae/documents/20261218_模块16_TUI渲染错位与历史顺序修复.md`、`.trae/specs/s5-finalization/cherry-write-surface.md`、`modules/模块16_TUI终端面/{Cargo.toml,Cargo.lock,src/ui/cjk.rs,src/ui/transcript.rs,src/ui/markdown.rs,src/ui/layout.rs,src/ui/scroll.rs,src/ui/cluster_tree.rs,src/app.rs,src/bridge/client.rs,src/bridge/event_adapter.rs}`、`cherry-studio-v1.9/src/renderer/src/tuiTerminal/{main.ts,xtermUnicodeProvider.ts,__tests__/xtermUnicodeProvider.test.ts}`、`modules/模块i_EurekaProkaryon/readmodel/{projector.py,query.py,test_part_order.py}`、`modules/模块0_核适配层/{u0_http_bridge.py,test_20261218_compat_order_tiebreak.py}`。与变更档 `related_files`（20 项）逐项一致，无额外源码改动；`test_readmodel.py` 未被改动（与 mtime 一致）。
- 保护面：`public/**`、`.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、根 `current-note.md` 在窗口内**无修改**。`current-note.md` mtime `2026-12-18 01:46`（早于本次窗口）；`AGENTS.md` `2026-12-10`；`.trae/rules` 最新 `2026-12-15`；`.eureka/rules` 最新 `2026-12-15`。无关的其它 12-18 早间文件（如其它模块0 文档/锚点，≤02:45）非本次改动。
- 未重启/未杀 live 进程；未写 live DB。

---

## 4. 残余评估与建议

### 4.1 不造成本次「顺序/工具顺序」症状的残余（非阻断）

1. **旧库存量消息 seq 已覆盖**：parts 已由 rowid 恢复；消息仍按旧（可能被覆盖）seq 排序。仅「流式期间排队 user 落在 stub 与 message.assistant 之间」的旧数据会把 assistant 排到该 user 后（我构造 `u1,u2,a1` 复现）。无迁移时无法无损还原；可 `rebuild_all()` 重放恢复。普通串行会话不受影响。
2. **live 文本/推理 part 的 `hydrated` 防护只覆盖工具**（`event_adapter.rs:571-596` + `transcript.rs:578-592`）：`settle_part` 把 `text` 当累计快照，而 Prokaryon 桥 `session.next.text.delta` 的 `text` 实际是 chunk（`u0_http_bridge.py:3424-3428`）；history 快照在流式中途到达后，后续 live chunk 可**暂时**用 chunk 覆盖已 hydrate 前缀（我的临时实测 `"Hello"` → chunk `" world"` 后变 `" world"`；`text.ended` 全文又恢复 `Hello world`）。delta-only 帧（legacy V1 / reasoning）走 `append_delta`，若同片段重放可能重复。**不改消息/工具顺序**，但属并发归位内容边界；建议后续为文本/推理加上「hydrated 基线 + 增量/快照版本」判定，或明确桥侧 `text` 在下一事件版本中统一为累计快照。
3. **缺失消息/part id 的页级 fallback**：native 缺 message_id 时回退 `hm{mi}`（每页 mi 从 0 起）跨页可能碰撞；生产 readmodel 始终带 message_id/part_id，仅畸形兜底。
4. **`navigate_session` 未清工具计数/去重集合**（`app.rs:1535-1566` 对比 `create_new_session:1593-1597`）：切换会话后 status 行的 `tool_counts/tool_seen_calls/tool_running...` 会残留上一会话值（顺序/工具块不受影响）。
5. **桥 compat/session 其他路径**：`u0_kernel_adapter._project_prokaryon_messages` 等毫秒 tie 未修（写面外）；`test_u0_bridge_terminal_routes.py::test_green_no_bridge_aggregation_or_aep` 既有 404 预期漂移（与本次改动无关）。
6. **生效边界**：内核 readmodel 修复需重启共享核，Cherry `out/` 需重启 Cherry；TUI exe 已重建但需新拉起。未做真实 GUI/TUI 重启切换/长会话界面活测（按边界未执行）。

### 4.2 仍可能导致「切换后顺序/工具顺序错乱」的缺口评估

未发现 K2 写面内可复现的残留顺序/工具归属缺陷。唯二需关注（但非本次代码回归）：
- 旧库存量消息 seq 被覆盖的 steered 旧会话在重启后仍可能 `u1,u2,a1`；可用 `rebuild_all()` 重建缓解。
- 实时流式文本在「切换/恢复时刚好 history 先到、live chunk 后到」下存在内容暂时错乱（§4.1-2），但最终 `ended`/`message.assistant` 会收敛，顺序不变。

---

## 5. 实际运行命令与关键输出

1. `cargo test --offline`（workdir `modules/模块16_TUI终端面`，300s timeout）
   - `test result: ok. 641 passed; 0 failed; 1 ignored; ... finished in 4.62s`
2. 9 个 K2 RED env 同开 + `cargo test --offline`
   - `FAILED. 628 passed; 13 failed; 1 ignored; finished in 4.61s`（exit 101；13 条均 counterfactual）
3. 临时副本（`%TEMP%\opencode\tui_verify_order`，独立 `CARGO_TARGET_DIR=%TEMP%\opencode\tui_verify_target`）`cargo test --offline verify_ -- --nocapture`
   - 12 passed（含自建 5 个 verify tests）；场景 A/C/E 断言通过；B 打印 `B_AFTER_CHUNK=" world"` / `B_AFTER_END="Hello world"`。
4. `python -m pytest modules/模块i_EurekaProkaryon/readmodel/test_part_order.py -q` → `5 passed in 0.71s`
5. `python -m pytest modules/模块0_核适配层/test_20261218_compat_order_tiebreak.py -q` → `2 passed in 1.11s`
6. `python -m pytest modules/模块i_EurekaProkaryon/readmodel -q` → `129 passed, 2 warnings in 37.29s`
7. `python -m pytest modules/模块i_EurekaProkaryon/event/test_rewind.py modules/模块i_EurekaProkaryon/session/test_20261208_history_readmodel_priority.py -q` → `12 passed in 1.68s`
8. `python -m pytest modules/模块0_核适配层/test_u0_bridge_rewind.py modules/模块0_核适配层/test_20261210_p1_projection_seq.py modules/模块0_核适配层/test_20261208_history_user_content_recall.py -q` → `30 passed in 14.46s`
9. `python -m pytest modules/模块0_核适配层/test_20261208_history_model_mapping.py -q` → `7 passed in 0.65s`
10. `python -m pytest modules/模块0_核适配层/test_20261208_history_model_mapping.py modules/模块0_核适配层/test_u0_bridge_terminal_routes.py -q` → `1 failed, 39 passed`（失败项为上述既有 `/api/session` 404 漂移；单跑同失败）
11. `python %TEMP%\opencode\verify_order_model.py`（临时脚本：新库 DDL/rowid 稳定性 + 旧库 seq 覆盖模拟）
    - `RM_PART_DDL_HAS_WITHOUT_ROWID=False`
    - `ROWS_BEFORE_UPDATE=[(1,'p1'),(2,'p2')]` / `ROWS_AFTER_UPDATE=[(1,'p1'),(2,'p2')]`
    - `OLD_DB_MESSAGE_ORDER=['u1','u2','a1']`；`OLD_DB_PART_ORDER=['p1','p2']`；`OLD_DB_PART_SEQ_RAW=[40,10]`
12. 写面核查（PowerShell `Get-ChildItem` mtime 窗口 02:45–03:21 + `Get-Item` 保护文件）：窗口文件与 `related_files` 一致；保护面未变。

## 6. 报告路径 / task_id

- 报告：`D:\eureka_agent\test_reports\tui_render_order_20261218\verify_ORDER.md`
- task_id：本叶上下文不可见自身 task_id（应由拉起方从 `task` 工具返回值捕获并登记）。
