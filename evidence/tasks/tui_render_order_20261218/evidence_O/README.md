# 叶 O 证据 · K2 TUI 历史/顺序/身份修复（2026-12-18）

## 1. 范围与写面

- 角色：叶 O（general，单叶攻坚，未拉起下级 subagent）。
- 写面（仅以下生产文件 + 测试同文件）：
  - `modules/模块16_TUI终端面/src/bridge/client.rs`
  - `modules/模块16_TUI终端面/src/bridge/event_adapter.rs`
  - `modules/模块16_TUI终端面/src/app.rs`（仅历史加载/合并区段与测试）
  - `modules/模块16_TUI终端面/src/ui/transcript.rs`（仅身份/索引/insert/upsert 区段与测试）
- 未改动：`public/**`、`.eureka/**`、`.trae/**`、根 `AGENTS.md`、`current-note.md`、模块8/Cherry/readmodel/桥/R 的宽度渲染函数（`cjk.rs`、`markdown.rs`、`layout.rs`、`scroll.rs`、transcript 中 wrap/styled_len_at/truncate_chars/search、app 中 search/scroll clamp/transcript_len 宽度上下文均保留）。
- 未启动/终止任何 live 进程；未执行真实 GUI/TUI 手工活测；未 git commit。
- 无下拉子代理：task_id 台账 = 无（N/A）。

## 2. 根因确认（逐条）

已确认（勘察假设全部成立，并补充 tool 身份跨路径差异）：

1. **初始历史只取最旧一页**：`client.rs::history_path` 固定 `after_seq=-1&limit=100`，`app.rs::start_history_load(Initial)` worker 仅调用一次 `fetch_messages_at(None)`，>100 条消息的长会话丢失最新内容。
2. **分页/合并方向错误**：`event_adapter.rs::merge_history` 把传入历史插到现有 timeline 之前；`LoadMore`（前向更新页）被 prepend 到旧内容前；`merge_history` 永远 history-first。
3. **实时/历史 part 身份不一致**：
   - `event_adapter.rs::handle_tool` 只用 `callID` 构造 `tool:{call_id}`，忽略帧里的 `messageID`/`partID`；
   - `transcript.rs::upsert_tool` 用 `ensure_message(None, Assistant, true)` 挂到「最后一条 assistant」，不归属帧消息；
   - `Transcript::part_index` 仅按 `part_id` 全局键（跨消息同 id 碰撞）；
   - 历史 native 回退 part id（`hp{pi}` / `c{pi}`）未带消息作用域；
   - Prokaryon 真实路径：历史 readmodel tool part_id = `{message_id}:tool_call:{tool_call_id}`，live 桥帧 `partID` 可能 = `callID`（durable tool mapper）或 kernel part id（V1 map）；仅按 `(message_id, part_id)` 仍无法收敛同一 tool → 需 `(message_id, call_id)` 别名。
4. **message.assistant envelope 的 `parts` 聚合**：此前忽略各 part 的 `part_id` 合并成单 part，可能无法与流式/历史同一 part 收敛；已改为带 id 时按 part 分别 settle。
5. **`parse_legacy_page` reverse 假设**：legacy 投影仍为 newest-first（`u0_kernel_adapter::fetch_session_messages` / 既有测试契约），保留反转；native 路径为 seq 升序前向分页，不做 reverse。

## 3. 修复摘要（K2 契约逐条）

1. **初始历史有界前向翻页**（`client.rs::fetch_initial_history_at` + `fetch_initial_history_with`）：
   - 在 worker 线程内按 `after_seq`（上一页 `next_cursor`）前向分页拉完所有页；
   - 单页 `limit=200`（≤200 上限；`HISTORY_PAGE_LIMIT` 100→200）；
   - 上限：`HISTORY_INITIAL_MAX_PAGES=25` / `HISTORY_INITIAL_MAX_MESSAGES=5000`；
   - 触顶或后续页失败：返回已收集前缀，`next_cursor` 保留为继续游标（可显式 `e` LoadMore 续取），并在 `app.rs` 记 `log_info("历史超过单次加载上限，已加载前缀（可按 e 继续加载）")`，不伪装完整；
   - 游标不前进时也停止并保留 continuation，不无限循环。
2. **合并方向/时间序**（`event_adapter.rs::merge_history`）：
   - 已 hydrate 的 history 消息保持原顺序；
   - 传入历史（前向页，旧→新）追加到 history 区（新页在旧页之后，永不 prepend）；
   - live-only 内容在 history 区之后，按 `(message_id, part_id)` 与 `(message_id, call_id)` 双重去重；
   - 迟到 Initial 历史仍在 live 新回合之前；LoadMore 更新页不再覆盖到旧内容之前；
   - `Message.from_history` 区分历史/实时区（live re-insert 不再被错误标记为 history）。
3. **去重与身份**：
   - 去重键 = `(message_id, part_id)`；`Transcript::part_index` 改为 `HashMap<(message_id, part_id),(mi,pi)>`；
   - 新增 `(message_id, call_id)` 工具别名索引 `tool_call_index`；历史 native tool part 携带 `call_id`（`HistoryPart.call_id`），live tool 帧提取 `messageID`/`partID`/`callID`；
   - 工具 part 归属：`upsert_tool_identified(message_id, part_id, call_id, ...)` 挂到帧消息（`ensure_message(Some(message_id), ...)`），不再无条件挂最后一条 assistant；`upsert_tool` 旧签名保留为兼容委托；
   - 回退键：live 无 part_id 时用 `tool:{call_id}`，但仍按 `(message_id, part_id)` 索引带消息作用域；历史缺 id 回退改为 `{message_id}:hp{pi}` / `{message_id}:c{pi}`；
   - 历史快照 `Part.hydrated=true`：迟到 live 重放同一工具 part 不重复追加输出，且不把已终态状态回退为 running；
   - 同 part 去重后不重复、不乱序。
4. **既有测试更新（不删覆盖）**：
   - `history_cursor_builds_paging_query`：`limit=100`→`limit=200`（K2 允许 ≤200，25 页×200=5000 与参考上限对齐）；
   - `history_legacy_parse_is_chronological_and_typed`：缺 id 回退 `c0`→`m1:c0`（K2 要求回退键带消息作用域）；
   - `history_native_parse_merges_tool_and_keeps_cursor`：补断言 `tool.call_id == Some("c1")`。

## 4. 测试与红先证（原始日志同目录）

- **RED 跑**（反事实断言，期望失败）：`red_first_run.log`
  - `K2_INITIAL_PAGES_RED / K2_INITIAL_CAP_RED / K2_LONG_SESSION_RED / K2_PART_INDEX_RED / K2_TOOL_OWNER_RED / K2_MERGE_APPEND_RED / K2_APP_LOADMORE_RED / K2_TOOL_DEDUPE_RED` 全开；
  - 结果：`625 passed; 10 failed; 1 ignored`，exit=101（10 个红先证用例均因反事实断言失败，证明判据非恒真）。
- **GREEN 跑**（正常全量 `cargo test --offline`）：`green_full_cargo_test.log`
  - 结果：`635 passed; 0 failed; 1 ignored`，exit=0。
- 基线（叶 R 后）：622 passed / 0 failed / 1 ignored；新增 13 个测试（622→635）。
- 新增测试覆盖：
  - `initial_history_paginates_forward_all_pages_red_first`（>100 条、3 页、工具交错、中文/emoji、顺序）
  - `initial_history_cap_keeps_next_cursor_continuable_red_first`（25 页/消息数上限、后续页失败前缀+游标）
  - `initial_history_local_http_walks_after_seq_forward_red_first`（真实本地 HTTP：`after_seq=-1&limit=200` → `after_seq=42&limit=200`、顺序、tool_result 合并、call_id）
  - `history_native_missing_part_ids_are_message_scoped`
  - `k2_restart_switch_long_session_events_and_history_order_red_first`（140 条=2 页、工具交错、重启/切换 hydrate、live tool replay 去重、中文/emoji）
  - `merge_history_appends_newer_page_not_prepends_red_first`
  - `late_initial_history_still_precedes_live_and_keeps_live_tail`
  - `tool_frame_with_message_id_part_id_attaches_to_owning_message_red_first`
  - `tool_history_and_live_dedupe_by_call_alias_red_first`
  - `part_index_scoped_by_message_same_part_id_no_collision_red_first`
  - `upsert_tool_identified_attaches_to_owning_message_red_first`
  - `tool_identity_converges_live_part_id_and_history_native_id`
  - `load_more_history_appends_newer_page_after_existing_red_first`（app 层 LoadMore）

## 5. 残余 / 未闭合项

- 未做真实 TUI GUI 活测与 `cargo build --release`（按契约留给组级 lead/主线程）。
- 触顶截断的「可见」当前为 `log_info` + 可继续 `next_cursor`（未新增专用 UI 徽标/状态字段）；如需更强 UI 提示由 lead 决定。
- `Part.hydrated` 的 live 重复输出防护用 `text.contains(output)` 启发式（覆盖相同/包含型重放；非完整 diff 语义）；历史与 live 输出不一致时仍按追加处理。
- legacy history 反转假设保持原契约（未改 `parse_legacy_page` 的 reverse 语义）。
- 未做旧存量 readmodel 库的真实端到端验证（叶 K 范围；TUI 单测使用 native JSON 形状）。

## 6. 复算命令

```powershell
# 目录：D:\eureka_agent\modules\模块16_TUI终端面
cargo test --offline
# RED（PowerShell）：
$env:K2_INITIAL_PAGES_RED="1"; $env:K2_INITIAL_CAP_RED="1"; $env:K2_LONG_SESSION_RED="1"; $env:K2_PART_INDEX_RED="1"; $env:K2_TOOL_OWNER_RED="1"; $env:K2_MERGE_APPEND_RED="1"; $env:K2_APP_LOADMORE_RED="1"; $env:K2_TOOL_DEDUPE_RED="1"; cargo test --offline
```

---

## 7. Round 2（续接叶 O，2026-12-18）：子代理 fallback 标签 grapheme-safe

### 改动
- 文件：`modules/模块16_TUI终端面/src/bridge/event_adapter.rs`（仅此文件）
  - 新增 helper `child_fallback_label(child: &str) -> String`（约 :696）：`unicode_segmentation::UnicodeSegmentation::graphemes(child, true).take(12).collect()`，保持「最多 12 个可见单位」语义，不切开 ZWJ/VS16/combining/emoji modifier/keycap/flag。
  - `surface_child_done_with` fallback（约 :721）原 `child.chars().take(12).collect()` → `child_fallback_label(child)`。
  - `handle_subagent_lifecycle` 启动行 fallback（约 :804）原 `child.chars().take(12).collect()` → `child_fallback_label(&child)`。
  - 正常 `label_hint` / 索引标题分支未改。
  - 未改其他文件（R 第二轮 `cluster_tree.rs`/`layout.rs`/`app.rs` 等不在本轮写面）。

### 新增测试（同文件 `#[cfg(test)]`）
- `child_fallback_label_is_grapheme_safe_red_first`（family ZWJ、VS16、combining、flag、keycap、skin-tone）
- `subagent_finish_fallback_label_is_grapheme_safe_red_first`（`surface_child_done_with` fallback 完成行）
- `subagent_start_fallback_label_is_grapheme_safe_red_first`（`handle_subagent_lifecycle` 启动行，VS16/combining）

### 红→绿数字
- RED（`K2_CHILD_LABEL_RED=1`）：**638 passed / 3 failed / 1 ignored，exit=101** → `round2_red_first_run.log`
- GREEN 全量 `cargo test --offline`：**641 passed / 0 failed / 1 ignored，exit=0** → `round2_green_full_cargo_test.log`
- 基线（R 第二轮后）638 passed → 新增 3 测试 = 641；无既有测试删除/放宽。

### 残余
- 未做真实 GUI/TUI 活测与 release 构建（组级 lead / 主线程负责）。

---

## 8. Round 3（续接叶 O，2026-12-18）：verify_ORDER §4.1-2 / §4.1-4 收口

- 完整证据与复算命令见 `round2/README.md`（目录 `test_reports/tui_render_order_20261218/evidence_O/round2/`）。
- 改动：`src/bridge/event_adapter.rs`（`stream_part_context` / `apply_stream_frame`，branch 7/8 接入；live `delta` 帧 append，无 `delta` 帧 settle 全文，含 legacy cumulative / hydrated / 重放防重）；`src/app.rs`（`navigate_session` 清 `tool_counts`/`tool_seen_calls`/`tool_running`/`tool_completed`/`tool_failed`）。
- RED（`K2_STREAM_DELTA_RED=1` + `K2_NAV_TOOL_CLEAR_RED=1`）：**641 passed / 7 failed / 1 ignored，exit=101** → `round2/red_first_run.log`
- GREEN 全量 `cargo test --offline`：**648 passed / 0 failed / 1 ignored，exit=0** → `round2/green_full_cargo_test.log`
- 未改 `transcript.rs`；未删/未放宽既有测试。
