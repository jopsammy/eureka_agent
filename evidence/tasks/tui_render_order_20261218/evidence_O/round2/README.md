# 叶 O · Round 3 证据：live text/reasoning delta 语义 + navigate_session 工具计数清理（2026-12-18）

来源：顺序侧独立复核 `test_reports/tui_render_order_20261218/verify_ORDER.md` §4.1-2 / §4.1-4。

## 1. 根因确认

1. **live text delta 被当累计快照覆盖**：`event_adapter.rs` 原 branch 8 先取 `text/content` 并 `settle_part`；Prokaryon 桥 `session.next.text.delta` 的 `text` 就是 chunk（与 `delta` 同值，`u0_http_bridge.py:3424-3428`），history 已 hydrate `Hello` 后收到 `delta=" world", text=" world"` → 覆盖为 `" world"`（前缀丢失）。
2. **live reasoning 同构缺陷**：原 branch 7 同样 `text/content` 优先于 `delta`；带 `text+delta` 的推理 chunk 会覆盖已 hydrate 推理前缀。
3. **delta-only 与历史边界**：历史 hydrate `你好` 后 delta-only `好` 会重复追加；无 `frame_key` 的精确重放会重复追加。
4. **`navigate_session` 未清工具计数/去重集合**：与 `create_new_session` 不对称，切会话后 `tool_counts/tool_seen_calls/tool_running/tool_completed/tool_failed` 残留上一会话值。

## 2. 改动

仅两文件（不动 `transcript.rs` 及其他区段）：

- `modules/模块16_TUI终端面/src/bridge/event_adapter.rs`
  - 新增 `stream_part_context`（约 `:805`）：只读解析目标 part 的当前文本与 `hydrated` 标记（镜像 `append_delta`/`settle_part` 解析规则；匿名帧仅折叠到 synthetic assistant 尾部）。
  - 新增 `apply_stream_frame`（约 `:848`）：统一 text/reasoning 帧语义：
    - **带 `delta` 字段 → append 语义**（`delta` 为空 no-op）；
    - **legacy cumulative 兼容**：`delta` 存在但 `text != delta` 且 `text` 以当前 part 文本为前缀（或空 part 上 `text.len() > delta.len()`）→ 按累计快照 `settle_part`（幂等）；`cur` 以 `text` 为前缀（更短迟帧）→ 忽略（不缩不追加）；
    - **无 `delta` 字段 → settle 全文**（`text`/`part.updated`/`text.ended`/`message.assistant`），保留 never-shrink 守卫；
    - **防重**：稳定 `frame_key` 重放由 `apply_event::recent_frame_ids` 拦截；无 `frame_key` 时精确自重放（`cur == delta`）no-op；
    - **hydrated 防护**：已 hydrate 的文本/推理 part 收到 delta 时，若 `cur` 以 `delta` 开头/以 `delta` 结尾则忽略（重复前缀/后缀不追加），若 `delta` 以 `cur` 开头则仅追加剩余部分（`Hello` + `Hello world` → `Hello world`）。
  - branch 7（reasoning，约 `:533-548`）与 branch 8（text，约 `:551-570`）改调 `apply_stream_frame`，其余分支未改。
- `modules/模块16_TUI终端面/src/app.rs`
  - `navigate_session`（约 `:1558-1562`）新增：`tool_counts.clear()` / `tool_seen_calls.clear()` / `tool_running=0` / `tool_completed=0` / `tool_failed=0`（与 `create_new_session` 对齐）。
  - 测试：`switch_session_clears_tool_counters_and_seen_calls_red_first`（覆盖 `switch_session` 与 `navigate_session` 两条路径）。

## 3. 新增测试（`event_adapter.rs` `#[cfg(test)]`，共 6 个；`app.rs` 1 个）

- `history_hydrated_text_delta_appends_and_replay_is_idempotent_red_first`：① history `Hello` + chunk `" world"` → `Hello world`；③ 同 `frame_key` 重放幂等；hydrated 后缀重复 guard；delta-only 中文追加。
- `text_delta_only_stream_and_ended_settle_red_first`：② delta-only 多帧拼接 `Hello world`；④ `text.ended` 全文 `Hello world!` settle。
- `text_legacy_cumulative_with_delta_does_not_duplicate_red_first`：⑤ legacy cumulative（`delta`+更长 `text`）settle 不重复；stale 短快照忽略；首帧 cumulative settle。
- `text_delta_without_frame_key_replay_not_doubled_red_first`：无 `frame_key` 精确重放不双倍。
- `history_hydrated_reasoning_delta_appends_and_replay_is_idempotent_red_first`：reasoning ①③⑤（hydrate + chunk append、replay 幂等、cumulative settle、stale 忽略）。
- `reasoning_delta_only_stream_and_ended_settle_red_first`：reasoning ②④（delta-only 拼接 + `reasoning.ended` 全文 settle）。
- `switch_session_clears_tool_counters_and_seen_calls_red_first`：切换会话 / `navigate_session` 后工具计数与去重集合清零。

## 4. 红→绿原始数字

- RED（`K2_STREAM_DELTA_RED=1` + `K2_NAV_TOOL_CLEAR_RED=1`）：
  **641 passed / 7 failed / 1 ignored，exit=101** → `red_first_run.log`
  （7 个反事实断言失败：6 个 stream delta 测试 + 1 个 navigate 清理测试）
- GREEN 全量 `cargo test --offline`：
  **648 passed / 0 failed / 1 ignored，exit=0** → `green_full_cargo_test.log`
- 基线 `641 passed` → 新增 7 个测试 = `648`；未删/未放宽既有测试。

## 5. 复算命令

```powershell
# 目录：D:\eureka_agent\modules\模块16_TUI终端面
cargo test --offline
# RED（PowerShell）：
$env:K2_STREAM_DELTA_RED="1"; $env:K2_NAV_TOOL_CLEAR_RED="1"; cargo test --offline
```

## 6. 残余 / 边界

- 未做真实 GUI/TUI 活测与 release 构建（由 lead/主线程负责）。
- 无 `frame_key` 的非 hydrate part 仅防「整段完全相等」精确重放；无 key 时无法区分合法连续相同 chunk（真实桥帧带 event id，正常路径由 `frame_key` 去重）。
- hydrated 重叠防护覆盖「整段重复/前后缀重复/前缀重复」；非前缀的任意部分重叠（如 `你好` + `好世界`）按追加处理，不做通用串合并。
- 不动 `transcript.rs`；`Part.hydrated` 通过只读字段访问。
