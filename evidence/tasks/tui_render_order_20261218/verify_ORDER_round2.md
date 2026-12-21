# independent verify round2 — TUI 历史/工具顺序修复第二轮复验（verify_ORDER_round2）

- 复核角色：同一独立复核叶（fresh context；不参与实现；仅独立复核）
- 日期：2026-12-18
- 工程根：`D:\eureka_agent`
- 对象：`.trae/documents/20261218_模块16_TUI渲染错位与历史顺序修复.md` 第六章/第七章（第二轮变更）
- 边界：只读源码/测试/产物；临时测试仅写 `%TEMP%\opencode`；未改仓库源码/配置；未重启/终止 live 进程；未写 live DB；未改 `current-note.md`；仅新增本报告。

## 结论

**FAIL（局部重要缺陷：第二轮新增的 hydrated/无 frame_key 防重启发式会误判并丢弃合法 delta chunk；其余第二轮声称项复验通过）**

- 第二轮核心修复（Prokaryon `delta==text==chunk` 不再覆盖 hydrated 前缀、reasoning 同路径、legacy cumulative、delta-less settle、`navigate_session` 清工具计数）经独立测试**成立**；全量 664/0/1、K2 RED env 7 failed（非恒真）、readmodel/桥 pytest、构建产物、写面/保护面均核对一致。
- 但 `event_adapter.rs::apply_stream_frame` 的两处内容启发式存在**确定性可复现误判**（带稳定 frame_key 的合法 Prokaryon 帧也能触发）：hydrated 前缀/后缀 guard 会把「合法新 chunk 恰好等于当前文本前缀/后缀」当作重放丢弃；无 frame_key 的 exact-self guard 会把「合法重复的相同 chunk」丢弃。违反本轮冻结契约「带 `delta` 字段 → append 语义」与「不丢字」要求。详见 §2.2 问题清单（含临时测试复现）。
- 影响界定：正常回合结束收到 `text.ended` / `message.assistant` 全文快照时会 settle 修正最终文本；但**流式进行中（切换会话后 history 已 hydrate 的同一 part 后续流）会显示缺字/截断**，若结算帧缺失/连接中断则保留错误文本；属本轮修改直接引入的契约偏差，故未给 PASS。

---

## 1. 测试与产物复跑（真实数字）

| 命令/目标 | 结果 |
|---|---|
| `cargo test --offline`（`modules/模块16_TUI终端面`） | **664 passed / 0 failed / 1 ignored（4.61s）**（与声称一致） |
| `K2_STREAM_DELTA_RED=1; K2_NAV_TOOL_CLEAR_RED=1; cargo test --offline` | **657 passed / 7 failed / 1 ignored**（exit 101；7 条均 counterfactual 断言失败：6 条 stream delta + 1 条 navigate，非恒真） |
| `pytest readmodel/test_part_order.py + test_20261218_compat_order_tiebreak.py -q` | **7 passed in 1.21s** |
| `pytest readmodel/test_readmodel.py -q` | **22 passed in 4.91s** |
| `pytest readmodel/ -q`（全目录） | **129 passed, 2 warnings in 28.64s** |
| 自建临时测试（`%TEMP%\opencode\tui_verify_order_r2`，`cargo test --offline verify_tests2::`） | **6 passed / 3 failed**（3 个失败均为下述合法输入防重误判反例；6 个通过覆盖 hydrated text/reasoning chunk、ended/stale settle、legacy cumulative、normal delta-only、history+live 顺序/工具不变） |

- 构建产物核对（与变更档 §7.4 一致）：
  - TUI release：`modules/模块16_TUI终端面/target/release/eureka-tui.exe` size **2,937,856**，mtime **2026-12-18 03:59:01**。
  - Cherry `out/`：`out/main/index.js` size 27,255,656、mtime `2026-12-18T03:59:14.5026449`、SHA256 `F0807E88212C3AD37FF3B117266A48E1C6335A0E67B4FCF889F9FE585B93F757`；`out/renderer/assets/tuiTerminal-CogJeKV5.js` size **29,802**、mtime `2026-12-18T03:59:22.1227140`、SHA256 `57EE44A6E89D8A394E5FAE60713CA8DB9AA46005F53A3BA9CF707DA8CA166144`；旧 `tuiTerminal-DgtEBYVZ.js` 已不在 assets。
- 写面/保护面核对（mtime 窗口 2026-12-18 03:21–03:59）：
  - 第二轮实际改动仅：`event_adapter.rs`、`app.rs`、`ui/{transcript.rs,markdown.rs,cjk.rs,layout.rs}`、`cherry .../tuiTerminal/{xtermUnicodeProvider.ts,__tests__/xtermUnicodeProvider.test.ts}`、变更档；均命中变更档 `related_files`（20 项）与 §6.3 写面；未发现额外源码改动。
  - `public/**`、`.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md` 无改动（`AGENTS.md` 2026-12-10；`current-note.md` 2026-12-18 01:46；`.eureka/rules` 最新 12-15；`.trae/rules` 最新 10-15）。
  - `git log` 仍为 `your current branch 'main' does not have any commits yet`（无 commit）。

---

## 2. 独立审查与场景验证

### 2.1 新逻辑审查（`event_adapter.rs`）

- branch 7 reasoning（:535-548）/ branch 8 text（:553-569）统一调用 `apply_stream_frame`；`frame_key(&v).is_some()` 传入。`message.assistant`（:460-519）与无 delta settlement 分支（:572-585）路径保留。
- `apply_stream_frame`（:848-911）：
  - 带 `delta` 且 `text == delta`（Prokaryon 桥帧 `u0_http_bridge.py:3424-3428` 的 chunk 形）：跳过 cumulative 分支 → append `delta`。**修复成立**（临时测试 `r2_hydrated_text_prok_chunk_and_ended`：hydrated `Hello` + `delta/text=" world"` → `Hello world`；ended 全文 → `Hello world!`；重复同一 frame id 被丢弃）。
  - legacy cumulative（`delta != text` 且 `text` 扩展 `cur`）：`settle_part` 幂等；stale 较短 snapshot 忽略；空 part 首帧 `text.len() > delta.len()` settle 全文。临时测试 `r2_legacy_cumulative_delta_text_variants` 通过。
  - 无 `delta` 的 `text.ended` / settlement：never-shrink（`cur.len() > t.len()` 忽略）后 settle。临时测试 reasoning stale ended 忽略、长全文 settle 通过。
  - reasoning 路径：delta-only 追加 + ended settle 通过（`r2_hydrated_reasoning_prok_chunk_and_stale_ended`）。
  - 工具路径未改：history+live 新回合同测试中 tool 仍 1 个、文本顺序 `[text, tool]` 正确（`r2_history_plus_live_new_turn_order_and_tool_unchanged`）。
- `stream_part_context`（:805-829）：消息/part 解析与 `Transcript::append_delta`/`settle_part`（:552-592）解析口径一致（mid None 仅末条 synthetic assistant；pid None 取同 kind 最后一个）；未发现解析错配导致的重复追加。

### 2.2 **重要问题（FAIL 依据）**：防重启发式误判合法 chunk

**问题 1 — hydrated 前缀/后缀 guard 丢弃合法新 chunk（`event_adapter.rs:889-901`）**

```rust
if hydrated && !cur.is_empty() {
    if cur.starts_with(d.as_str()) || cur.ends_with(d.as_str()) {
        return; // 误把合法新 chunk 当重放
    }
    if d.starts_with(cur.as_str()) { chunk = &d[cur.len()..]; ... }
}
```

- **复现 A（后缀，含稳定 frame_key，合法 Prokaryon 形）**：
  - 先 `merge_history` hydrate `(m1,p1)` 文本 `"aba"`；
  - 再送帧 `{"id":"f1","type":"session.next.text.delta","data":{"sessionID":"s","messageID":"m1","partID":"p1","delta":"a","text":"a"}}`；
  - 期望 append → `"abaa"`；**实际 `"aba"`**（`R2_EDGE_GUARD_SUFFIX_GOT="aba"`；临时测试 `r2_hydrated_edge_guard_false_positive_legit_chunk` 失败）。真实等价场景：hydrated 文本以换行结尾，下一个合法 chunk 是换行 `"\n"`，或重复字符/标点 chunk，被丢弃。
- **复现 B（前缀重复词，含稳定 frame_key）**：
  - hydrate `Hello world`；送 `delta="Hello", text="Hello"`（合法新 chunk 重复开头词）；
  - 期望 `Hello worldHello`；**实际 `Hello world`**（`R2_EDGE_GUARD_PREFIX_GOT="Hello world"`；`r2_hydrated_edge_guard_false_positive_repeated_word` 失败）。
- **放大效应**：`append_delta` 不会清除该 part 的 `hydrated` 标志，`stream_part_context` 每次仍读到 `hydrated=true`；因此整个后续流中所有等于当前前缀/后缀的合法 chunk 都会被持续丢弃（并非仅首帧边界一次）。
- **影响**：切换会话后 history 已 hydrate、同一 part 仍在流式时，用户会看到缺字/丢换行/重复词丢失；正常回合结束 `text.ended`/`message.assistant` 全文 settle 后最终文本可恢复，但流式期间违反 K2 round2「带 `delta` → append」契约；若结算帧缺失/流中断则错误保留。直接违反本轮 §6.3 冻结契约中的 delta append 语义。

**问题 2 — 无 frame_key 的 `cur == delta` no-op 误伤合法重复 chunk（`event_adapter.rs:883-887`）**

- **复现**：无 `id` 帧连续两次 `{"type":"session.next.text.delta","data":{"sessionID":"s","messageID":"m1","partID":"p1","delta":"ha"}}`（合法文本应为 `"haha"`）；
- 实际：第一帧后 `cur="ha"`，第二帧命中 `!has_frame_key && cur == d` → return → **实际 `"ha"`**（`R2_KEYLESS_REPEAT_GOT="ha"`；临时测试 `r2_keyless_repeated_legit_chunk_dropped` 失败）。
- 另确认：无 key 的**较早 chunk 重放**未防住——`"aa"`,`"bb"` 后重放 `"aa"` → `"aabbaa"`（`R2_KEYLESS_EARLIER_REPLAY_GOT="aabbaa"`），即该 heuristic 既误伤合法重复、又覆盖不了较早 chunk 重放；仅对单 chunk 精确自重放有效（实现者 §7.5-5 已承认其范围，但未登记误伤面）。

**次要观察（非本轮新引入）**：`apply_event` 的 `frame_key` 在 bridge 对单条 `part.reasoning` 事件展开成 `started/delta/ended` 三帧共享同一 `id` 时，`started` 帧会先占用 key（且被 `tl.contains("started")` 丢弃），导致后续 `delta/ended` 被当重复帧丢弃——非流式 reasoning 路径的 live reasoning 可能不显示。该行为为既有 frame_key/bridge 交互，不属本轮 delta 改动，记入残余供后续评估。

### 2.3 `navigate_session` 工具计数清理

- `app.rs:1558-1562` 新增 `tool_counts.clear()` / `tool_seen_calls.clear()` / `tool_running=0` / `tool_completed=0` / `tool_failed=0`，与 `create_new_session`（:1598-1602）对齐；位置在重置 transcript/scroll/busy 等状态之间，切会话（`switch_session` 与 `/fork` 共用 `navigate_session`）无状态依赖遗漏。
- 测试 `switch_session_clears_tool_counters_and_seen_calls_red_first`（:4870-4905）同时覆盖 `switch_session` 与直接 `navigate_session`；RED env 下反事实失败；全量 664 passed（含既有 `navigate_session_resets_state_and_bumps_epoch`、`navigate_session_clears_persistent_fork_active`）→ 未破坏既有状态；未发现新副作用。`restore_session` 启动路径仍不清计数（与原行为一致，非本轮要求）。

---

## 3. 残余清单（第二轮仍存）

1. **本轮新引入（需修，FAIL 原因）**：`event_adapter.rs:889-901` hydrated 前缀/后缀防重启发式误杀合法 chunk；`:883-887` 无 key `cur==d` 误杀合法重复 chunk。建议：不要仅凭内容前缀/后缀/相等判断重放；优先依赖稳定 frame_key/event seq（或引入 history 快照水位），至少 clear `hydrated` 于首次 live append 后 / 将 guard 限缩到精确匹配且不误伤新 chunk 的判据，并补反例测试（重复换行、重复词、单字符 chunk、无 key 重复 chunk）。
2. `u0_kernel_adapter._project_prokaryon_messages` 等毫秒 tie 排序未修（上轮残余，未改）。
3. 存量旧库被覆盖 `rm_message.seq` 的消息顺序无法无损还原（上轮残余，未改；parts 已由 rowid 修复）。
4. 无 frame_key 的较早 chunk 重放仍会重复追加（证据 `"aabbaa"`）；正文/推理仅有 content heuristic，无 history 水位。
5. `Part.hydrated` 工具输出 `text.contains(output)` 仍是子串启发式（既有残余，非本轮改动）；`apply_event` frame_key 与 bridge 单事件多派生帧共享 id 的既有交互（见 §2.2 次要观察）可致非流式 reasoning live 不显示。
6. 未做真实屏幕/重启切换 GUI 活测；readmodel 改动需共享核重启生效、Cherry out 需重启生效。

---

## 4. 报告路径 / 说明

- 报告：`D:\eureka_agent\test_reports\tui_render_order_20261218\verify_ORDER_round2.md`
- 上轮报告保留：`verify_ORDER.md`（未修改结论，仅追加本轮独立报告）
- task_id：本叶上下文不可见自身 task_id（由拉起方从 `task` 工具返回捕获登记）。
