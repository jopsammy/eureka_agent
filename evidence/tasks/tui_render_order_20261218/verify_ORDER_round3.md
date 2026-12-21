# independent verify round3 — TUI 历史/工具顺序修复第三轮复验（verify_ORDER_round3）

- 复核角色：同一独立复核叶（fresh context；不参与实现；仅独立复核）
- 日期：2026-12-18
- 工程根：`D:\eureka_agent`
- 对象：`.trae/documents/20261218_模块16_TUI渲染错位与历史顺序修复.md` 第八章（第三轮变更）
- 边界：只读源码/测试/产物；临时测试仅写 `%TEMP%\opencode`；未改仓库源码/配置；未重启/终止 live 进程；未写 live DB；未改 `current-note.md`；仅新增本报告。

## 结论

**PASS（第三轮修复范围内；上一轮 FAIL 的三个误判已消除，无阻断/重要问题）**

- `event_adapter.rs::apply_stream_frame` 已删除全部内容猜测式防重（hydrated `starts_with/ends_with`、前缀剥离、无 key `cur == d` no-op）；带 `delta` 帧无条件 `append_delta`；legacy cumulative/stale、delta-less settle+never-shrink 语义成立；`message.assistant` 与工具路径不受影响。
- 上轮 3 个失败反例（A/B 与无 key 重复 chunk，text/reasoning 两路）独立复验均通过；自建额外边界（legacy cumulative、stale、stable frame_key 重放、hydrated `Hello`+` world`、ended settle/never-shrink、`message.assistant`、工具输出、history+live 新回合、重复换行/重复字符 chunk）全部通过。
- 全量 `cargo test --offline` **666 passed / 0 failed / 1 ignored**；`K2_STREAM_DELTA_RED=1` **658 passed / 8 failed / 1 ignored**（8 条反事实，非恒真）；readmodel/桥目标 pytest 未回退。
- 残余为既登记/低风险项（无 key replay、桥单事件多派生帧共享 id 的既有交互、旧库消息 seq、`u0_kernel_adapter` tie、工具 contains 启发式、未做真实屏幕活测），不构成第三轮缺陷。

---

## 1. 测试与复跑数字

| 命令/目标 | 结果 |
|---|---|
| 模块16 `cargo test --offline`（单独跑） | **666 passed / 0 failed / 1 ignored（4.61s）**（与声称一致） |
| 模块16 `K2_STREAM_DELTA_RED=1 cargo test --offline` | **658 passed / 8 failed / 1 ignored**（exit 101；8 条均为 counterfactual：hydrated text/reasoning、hydrated_equal_edge text/reasoning、keyless repeated、reasoning/text delta-only、legacy cumulative） |
| `pytest readmodel/test_part_order.py + test_20261218_compat_order_tiebreak.py -q` | **7 passed in 1.03s** |
| `pytest readmodel/test_readmodel.py + readmodel/test_part_order.py -q` | **27 passed in 5.23s** |
| 自建临时测试 `%TEMP%\opencode\tui_verify_order_r3`（`cargo test --offline verify_tests3::`） | **8 passed / 0 failed**（见 §2） |

- 注：一次与 pytest 并行跑 `cargo test --offline` 时既有性能测试 `app::completion::tests::portsel_query_budget_large_index_red_first` 出现 1 失败（665 passed/1 failed，CPU 竞争时序抖动，非本轮改动）；随后单独复跑全量绿 **666/0/1**（4.61s），与变更档既有注记一致。
- 写面/产物核对：
  - 第三轮窗口（2026-12-18 04:00–04:12）仅改 `modules/模块16_TUI终端面/src/bridge/event_adapter.rs`（159,575B / 04:09:44）与变更档（04:11:51）；`event_adapter.rs` 在变更档 `related_files` 内；无其它源码/Cherry 改动。
  - TUI release：`target/release/eureka-tui.exe` size **2,937,344 bytes**，mtime **2026-12-18 04:11:40**（与声称一致）。
  - Cherry `out/` 未变：`out/renderer/assets/tuiTerminal-CogJeKV5.js` 29,802B / `2026-12-18T03:59:22.1227140` / SHA256 `57EE44A6E89D8A394E5FAE60713CA8DB9AA46005F53A3BA9CF707DA8CA166144`；旧 `tuiTerminal-DgtEBYVZ.js` 不存在；`out/main/index.js` SHA256 `F0807E88212C3AD37FF3B117266A48E1C6335A0E67B4FCF889F9FE585B93F757`。
  - 保护面未越界：`AGENTS.md` 2026-12-10、`current-note.md` 2026-12-18 01:46、`.eureka/rules` 最新 12-15、`public/**`/`.trae/rules/**` 无窗口内修改；`git log` 仍 `main` 无任何 commit。

---

## 2. 独立场景复验（临时副本 `tui_verify_order_r3`，不改仓库）

复验函数 `apply_stream_frame`（`event_adapter.rs:843-888`）与 `stream_part_context`（:803-824）当前实现；8 个自建测试全部通过：

1. **上轮失败反例 A/B（text + reasoning 两路）**：
   - hydrated `"aba"` + 带 `id` 帧 `delta="a", text="a"` → **`"abaa"`**（text 与 reasoning 均通过）。
   - hydrated `"Hello world"` + 带 `id` 帧 `delta="Hello", text="Hello"` → **`"Hello worldHello"`**（两路通过）。
2. **无 frame_key 连续两次合法 `"ha"`**（text + reasoning）→ **`"haha"`**（不再误吞）。
3. **hydrated 持续多 chunk 不丢字**：hydrate `"Hi"` 后依次 chunk `"H","i","H","i","\n","\n"` → **`"HiHiHi\n\n"`**（证明删除前缀/后缀/重复启发式后无丢换行/重复字符）。
4. **stable frame_key 重放幂等 + 不同 id 同 chunk 合法追加**：同 `id:"same"` 两次 → `"Hello"`；不同 `id:"other"` 同 chunk → `"HelloHello"`。
5. **legacy cumulative / stale / 首帧**（text 与 reasoning）：hydrated `"Hello"` + `delta="lo world", text="Hello world"` → `"Hello world"`；另一 `id` 的相同 full snapshot → 幂等不变；`delta="XXX", text="Hello"`（cur 更长）→ 忽略不变；空 part 首帧 `delta="lo", text="Hello"` → `"Hello"`。
6. **delta-less ended settle 与 never-shrink**：流式 `"Hello"` 后 `text.ended` 全文 `"Hello world!"` → 正确；随后更短 `"Hello"` 被忽略（保留 `"Hello world!"`）。
7. **`message.assistant` 与工具路径不受影响**：流式 `"partial"` 后 `message.assistant` 全文 `"full answer"` → settle 为 `"full answer"`；工具 called+success → 1 个 tool part、输出 `"ok"` 仅一次。
8. **history + live 新回合顺序**：hydrate `m1` 后 live `m2` 文本+工具 → 消息顺序 `[m1,m2]`、m2 parts `[text, tool]`。

**实现审查**：
- `apply_stream_frame`（:854-887）：带 `delta` → 仅当 `text != delta` 且满足 legacy 证据（`cur` 非空 `text.starts_with(cur)`；或 `cur` 空且 `text.len() > delta.len()`）sattle；`cur.starts_with(text)` stale 忽略；其余（含 `text == delta` 的 Prokaryon chunk、`text` 缺省）一律 `append_delta(delta)`。无 `delta` → `cur.len() > t.len()` 忽略否则 `settle_part(text)`。
- 已无 `hydrated` 前缀/后缀判断、无 `d.starts_with(cur)` 切片、无 `cur == d` no-op、无 UTF-8 切片风险；`stream_part_context` 只读文本，消息/part 解析与 `Transcript::append_delta/settle_part` 一致。
- 旧误判测试已按新契约更新且未覆盖削减（`hydrated_equal_edge_chunks_append_{text,reasoning}_red_first`、`keyless_repeated_legit_chunk_appends_text_and_reasoning_red_first`）。

---

## 3. 桥 `frame_key` 覆盖独立核查（`u0_http_bridge.py` + adapter 模拟）

- 读源码：`u0_http_bridge.py:12891-12899` 取 `_src_event_id = _bp2_event_id(event)`（`:6472-6478` 接受顶层 `event_id`/`id`），对派生帧缺 id 时统一补顶层 `"id": _src_event_id`；TUI `event_adapter.rs::frame_key` 取顶层 `id/seq/event_id/eventId` 或 `data.seq/event_id/eventId`。
- 独立 Python 模拟（`%TEMP%\opencode\verify_bridge_frame_key.py`，用真实 `map_native_event_row` + `_DurableTextMapper/_DurableReasoningMapper` + 桥补 id 逻辑）：
  - 生命周期 `part.text.delta`（带 `event_id:"evt_delta_1"`，已先见 started 的正常流）→ 帧顶层 `id="evt_delta_1"`；`part.text.ended` → 顶层 `id="evt_ended_1"`；TUI `frame_key` 均可取到（`k:evt_delta_1` / `k:evt_ended_1`）→ 生产 lifecycle delta/ended 具备稳定 key，重复由 `recent_frame_ids` 去重。
- **边界观察（既有交互，非第三轮引入；建议保留残余登记）**：
  - 模拟发现单条 `part.text`/`part.reasoning` 事件被 mapper 展开为 `started/delta/ended` 三帧且共享同一源 id（变更档 §8.5-2 已登记；TUI `started` 帧先占 key 后，同 id 的 `delta/ended` 会被当重复丢弃 → 非流式 reasoning live 可能不显示）。
  - 若 mapper 未见 `started`（如中途接入/重连后首个事件就是 `part.text.delta`），mapper 会同时产出 `started+delta` 两帧并共享源 id；TUI `started` 占 key 后该 `delta` 帧被丢（后续 delta 因状态已 started 不再带 started，正常处理）。属既有 frame_key/bridge 交互残余，正常从 `part.text.started` 开始的完整流不受影响。

---

## 4. 残余清单（第三轮结束）

1. 无稳定 `frame_key` 的 synthetic/legacy 路径重放可重复追加（我复验 `aa`,`bb`,重放`aa` → `"aabbaa"`；本轮按契约换取不误伤合法重复 chunk，已登记，可接受）。
2. 桥单事件多派生帧共享源 id 与 TUI `frame_key` 交互（`part.text`/`part.reasoning` 单事件非流式 reasoning live 可能不显示；中途接入首 delta 丢一帧的既有边界；变更档 §8.5-2 已登记单事件项，建议补登中途接入边界）。
3. `Part.hydrated` 工具输出 `text.contains(output)` 子串启发式（既有残余）。
4. 上轮其它残余不变：旧库存量 `rm_message.seq` 覆盖、`u0_kernel_adapter._project_prokaryon_messages` 毫秒 tie、未做真实屏幕/重启后 GUI 活测；readmodel 改动需共享核重启生效、Cherry out 需重启生效。

---

## 5. 实际命令摘要

- `cargo test --offline`（`modules/模块16_TUI终端面`，单独）→ `666 passed; 0 failed; 1 ignored; finished in 4.61s`
- `$env:K2_STREAM_DELTA_RED='1'; cargo test --offline` → `658 passed; 8 failed; 1 ignored; finished in 4.65s`（exit 101）
- `python -m pytest modules/模块i_EurekaProkaryon/readmodel/test_part_order.py modules/模块0_核适配层/test_20261218_compat_order_tiebreak.py -q` → `7 passed`
- `python -m pytest modules/模块i_EurekaProkaryon/readmodel/test_readmodel.py modules/模块i_EurekaProkaryon/readmodel/test_part_order.py -q` → `27 passed`
- 临时副本 `CARGO_TARGET_DIR=%TEMP%\opencode\tui_verify_target cargo test --offline verify_tests3:: -- --nocapture` → `8 passed`
- `python %TEMP%\opencode\verify_bridge_frame_key.py` → 生命周期 delta/ended 顶层 id 均存在且 TUI `frame_key` 可取（`k:evt_delta_1`/`k:evt_ended_1`）；单事件三帧共享 id 现象已记录。

## 6. 报告路径 / task_id

- 报告：`D:\eureka_agent\test_reports\tui_render_order_20261218\verify_ORDER_round3.md`
- task_id：本叶上下文不可见自身 task_id（由拉起方从 `task` 工具返回捕获登记）。
