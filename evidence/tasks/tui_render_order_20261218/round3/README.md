# 叶 O · Round 3（event_adapter delta 语义纠偏）证据

来源：`test_reports/tui_render_order_20261218/verify_ORDER_round2.md` §2.2 / §3（FAIL 原因：内容启发式误伤合法 delta）。

## 1. 根因（确认）

`apply_stream_frame` 在 round 2 引入了三类内容猜测式丢弃：
1. `!has_frame_key && cur == d` 精确自重放 no-op（无 key 连续合法相同 chunk 被丢，如两次 `"ha"` → `"ha"`）；
2. hydrated `cur.starts_with(d) || cur.ends_with(d)` 丢弃（hydrated `"aba"` + 合法 `"a"` → `"aba"`；`"Hello world"` + 合法 `"Hello"` → 不追加）；
3. hydrated `d.starts_with(cur)` 前缀剥离（合法 chunk 被截短）。
这些启发式对带稳定 `frame_key` 的合法 Prokaryon 帧同样生效，且 `append_delta` 不清 `hydrated`，导致整个后续流持续丢字。

## 2. 改动

仅 `modules/模块16_TUI终端面/src/bridge/event_adapter.rs`（delta/settle 语义区 + 测试）：

- `stream_part_context`（约 `:805`）简化为只返回当前 part 文本（不再读 `hydrated`；`Part.hydrated` 仍仅供工具路径使用）。
- `apply_stream_frame`（约 `:838`）删除全部三类内容猜测启发式，冻结语义：
  - **带 `delta` 字段的帧**：
    - 若 `text` 存在且 `text != delta`：
      - `cur` 非空且 `text.starts_with(cur)` → 幂等 `settle_part(text)`（legacy cumulative 扩展/相等）；
      - `cur` 非空且 `cur.starts_with(text)`（更短）→ 忽略（legacy stale，不缩不追加）；
      - `cur` 为空且 `text.len() > delta.len()` → `settle_part(text)`（首帧 cumulative）；
      - 其余 → `append_delta(delta)`。
    - 否则（含 `text == delta` 的 Prokaryon chunk / `text` 缺失）→ `append_delta(delta)`。
  - **无 `delta` 字段的帧**（`text`/`part`/`ended`/`assistant`）→ `settle_part(text)`，保留 never-shrink（`cur.len() > t.len()` 忽略）。
  - 稳定 `frame_key` 重放幂等仍由 `apply_event` 顶部 `recent_frame_ids` 承担；本函数不做任何内容猜测。
- branch 7 reasoning / branch 8 text 调用改为 4 参数（去掉 `frame_key(&v).is_some()` 传参）。

### 既有测试更新（按新契约，记录理由）

- `text_delta_without_frame_key_replay_not_doubled_red_first` → 改名/改写为 `keyless_repeated_legit_chunk_appends_text_and_reasoning_red_first`：旧断言依赖被禁止的 `cur == delta` no-op；新契约要求无 key 两次 `"ha"` → `"haha"`（text + reasoning 两路）。
- `history_hydrated_text_delta_appends_and_replay_is_idempotent_red_first`：旧"hydrated suffix guard 忽略重复 chunk"断言改为新契约「合法重复 chunk 必须 append」→ `Hello world` + `"world"` → `Hello worldworld`。
- `text_legacy_cumulative_with_delta_does_not_duplicate_red_first` / `history_hydrated_reasoning_delta_appends_and_replay_is_idempotent_red_first` 的 stale 帧：改为 `text != delta` 的 legacy stale 形（`delta:"lo", text:"Hello"` / `delta:"k", text:"Think"`），符合「text 短于当前且 cur 以 text 为前缀 → 忽略」规则。
- `real_frame_set_renders_reply_once`：原 `text.delta` 帧 `delta == text == "OK42"` 依赖被删除的 keyless no-op 防重；按新契约改为 legacy cumulative 形 `delta:"2", text:"OK42"`（`text != delta` 且 `text.starts_with(cur)` → 幂等 settle），仍验证 `message.assistant/part.text/ended` 组合只渲染一次。未删除该测试覆盖。

### 新增测试（text + reasoning 双路）

- `hydrated_equal_edge_chunks_append_text_red_first`：hydrated `"aba"` + 帧 `delta/text="a"` → `"abaa"`；hydrated `"Hello world"` + `"Hello"` → `"Hello worldHello"`。
- `hydrated_equal_edge_chunks_append_reasoning_red_first`：reasoning 同 A/B。
- 既有覆盖保留/扩展：hydrated 正常流式（c）、legacy cumulative（d，含空 cur settle 与 stale 忽略）、稳定 frame_key 重放幂等（e）、无 delta settle + never-shrink（f）、delta-only 多帧（g）、reasoning delta-only/ended（h）。

## 3. 红→绿原始数字

- **RED**（`K2_STREAM_DELTA_RED=1`）：**658 passed / 8 failed / 1 ignored，exit=101** → `red_first_run.log`
  - 8 个反事实断言失败：history_hydrated_text / history_hydrated_reasoning / hydrated_equal_edge_text / hydrated_equal_edge_reasoning / keyless_repeated_legit_chunk / reasoning_delta_only / text_delta_only / text_legacy_cumulative。
- **GREEN** 全量 `cargo test --offline`：**666 passed / 0 failed / 1 ignored，exit=0** → `green_full_cargo_test.log`
  - 基线 664 passed → 新增 2 测试（并改写 2 个旧误伤期望）= 666；无测试删除。

## 4. frame_key 覆盖核查（只读桥/核源码）

- TUI `event_adapter.rs::frame_key`（约 `:789-794`）取顶层 `id` / `seq` / `event_id` / `eventId`，否则取 `data` 的 `seq` / `event_id` / `eventId`（注意不取 `data.id`）。
- 桥 `u0_http_bridge.py:12891-12899`：对源事件派生的所有下游帧统一补 additive 顶层 `"id": _src_event_id`（= `_bp2_event_id(event)`，取 raw event 的 `event_id` 或 `id`，见 `:6472-6478`），已有 id 的帧保持原 id。
- durable text/reasoning 源事件（`part.text.*` / `part.reasoning.*`）由核持久事件投影发出；fixtures/桥测试中 raw durable 事件携带 `id`/`event_id`/`seq`（如 `test_u0_bridge_b5g20_text_delivery.py:104-107, 244-247`），故生产路径下派生 delta/ended 帧通常携带稳定顶层 `id`，由 `recent_frame_ids` 幂等去重，无需内容猜测。
- 已知残余（非本轮修，按契约登记）：
  1. 若某些帧确实无顶层 `id`/`seq`/`data.seq`（synthetic/legacy 路径），无内容启发式后重放可能导致 delta 重复追加；不再用误伤合法 chunk 的启发式替代。
  2. `_DurableTextMapper`（`part.text` 单事件）与 `_DurableReasoningMapper`（`part.reasoning` 单事件）会展开 `started` / `delta` / `ended` 三帧，三帧共享同一源 `id`；TUI `apply_event` 在 `started` 分支丢弃前已写入 `recent_frame_ids`，随后 `delta`/`ended` 同 key 被判重复帧丢弃 → 非流式单事件 reasoning/text live 可能不显示（既有交互，verify_ORDER_round2 §2.2 次要观察；本轮不修）。
  3. 不读取 `Part.hydrated` 做内容判断；`Part.hydrated` 仅保留给工具输出路径（既有 `text.contains(output)` 子串启发式亦为既有残余）。

## 5. 复算命令

```powershell
# workdir: D:\eureka_agent\modules\模块16_TUI终端面
cargo test --offline
$env:K2_STREAM_DELTA_RED="1"; cargo test --offline
```
