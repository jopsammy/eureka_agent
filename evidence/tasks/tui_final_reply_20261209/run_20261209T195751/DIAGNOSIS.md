# TUI 同构诊断：最终汇报文本漏吐 / 需下次输入才显示

- 任务：判定 TUI（`modules/模块16_TUI终端面/`，Rust ratatui）是否存在与 GUI 同构的「回合结束后最后一段汇报文本不显示、下一次输入才弹出」缺陷。
- 日期：2026-12-09
- 角色：诊断叶（不自闭合）
- 运行目录：`test_reports/tui_final_reply_20261209/run_20261209T195751/`
- 代码改动：仅新增 1 个红先证回归测试（`src/bridge/event_adapter.rs` tests），未改任何产品行为。

---

## 一、裁决

**IMMUNE（就「GUI 同类缺陷」而言免疫）。**

精确口径：

- **对「turn-terminal settle 早于迟到文本 → 迟到文本被冻结/丢弃」这一类（= GUI 侧当前根因类别）：TUI 免疫**。`close_turn` 只锁 `busy`/spinner 与 `turn_closed` 标志，**不冻结、不清空、不丢弃转录**；terminal 之后到达的文本帧仍走同一 `apply_event` 文本分支，直接写入实时转录并在下一 tick（50ms）渲染。
- **存在独立残差（非 GUI 同类，属传输源）**：若最终文本帧**根本没到达 TUI**（SSE 断连 / 桥重启期间丢帧，且全局流不重放），TUI 会**停在截断文本**；且**不会在「下次输入」时自愈**（TUI 发送不触发历史重取），需切会话/重启才 `merge_history` 补齐。这与 GUI「下次输入就弹出」的症状机制不同（GUI 是渲层已缓存但未提交；TUI 是无缓存可弹）。

触发条件与机制证据见下。

---

## 二、关键机制与 file:line

### 2.1 事件管线（SSE → 转录）

| 环节 | 位置 | 事实 |
|---|---|---|
| SSE 读取 | `src/bridge/client.rs:430-521`（`sse_worker`） | 全局 `GET /api/event` 实时流；读行→`parse_line`→入队 `shared.events`；仅当队列 > `MAX_QUEUE=8192`（`client.rs:25`）时**丢最旧帧**（`client.rs:500-503`），最终帧是最新帧，不在此丢弃路径。 |
| 拉取 | `src/bridge/client.rs:367-381`（`poll_events`） | 非阻塞地**取出全部已入队帧**（`std::mem::take`），一 tick 一次。 |
| drain | `src/bridge/event_adapter.rs:44-51`（`drain`） | 对每帧 `apply_event`，**不因 busy/turn_closed 提前 return**。 |
| tick | `src/app.rs:253-260` | 渲染循环每轮先 `drain`，**无论是否 busy**。 |
| 渲染循环 | `src/ui/layout.rs:1497-1527` | 每轮 `app.tick()` → `terminal.draw(render_ui)`；busy 时 16ms、空闲 50ms。 |

### 2.2 terminal 关闭 vs 文本写入（核心反证）

`apply_event` 的 terminal 处理（`event_adapter.rs:340-347`）：

```rust
if turn_terminal {
    close_turn(view);
    return;
}
```

`close_turn`（`event_adapter.rs:562-572`）只做：记录 duration、`busy=false`、`busy_since=None`、`turn_closed=true`、`stalled=false`。**没有**清空/冻结 `transcript`，也没有设置任何「拒收后续文本」标志。

terminal 之后到达的文本帧，`apply_event` 从头再走一遍；关键分支（`event_adapter.rs:476-527`）：

- 文本 delta 分支：优先用**累计 `text` 快照** `settle_part`（幂等），仅在只带 `delta` 时 `append_delta`；`touch_busy(view)` 被 `turn_closed` 门控（只挡 spinner，不挡写入）。
- part settlement 分支（`event_adapter.rs:514-527`）：`part.updated` / `part.text` / `text` 带全文 → `settle_part(...full...)` 覆盖为权威全文。
- assistant envelope（`event_adapter.rs:404-435`）：`message.*` 携带全文/parts → `settle_part` 写入同一 block。

**关键：这些文本写入分支前面没有 `if view.turn_closed { return; }`。** 唯一的 `turn_closed` 门控在 `touch_busy`（`event_adapter.rs:546-558`），且仅用于「不重新点亮 spinner」。

---

## 三、逐问回答（(i)–(iv)）

### (i) terminal 先于最后文本帧到达时，TUI 是否仍应用迟到文本？（是否 `close_turn` 后 `return` 阻断后续）

**仍应用，不阻断。** 证据：`event_adapter.rs:344-347` 的 `return` 只作用于**当前**（terminal）帧本身；terminal 之后的下一帧是**新的** `apply_event` 调用，不受该 `return` 影响。文本分支（`476-527`）无 `turn_closed` 守卫。已有测试 `late_delta_after_idle_does_not_rearm_busy_red_first`（`event_adapter.rs:1837-1869`）确认迟到 delta 不点亮 spinner（而本 run 新增测试确认迟到文本**被写入转录**，见 §五）。

### (ii) 若最终文本帧根本没到达（桥漏发/晚发），TUI 是否截断直到下次输入/重连才 `merge_history` 补齐？

- **若「晚发」（帧最终到达）**：TUI 收到即写入并渲染（§三-(i)），**不需要**等下次输入。→ 不中招。
- **若「漏发 / 断连丢帧」（帧永不到达）**：转录停在上一次已到的文本。`merge_history` 调用时机 = `apply_history_page`（`app.rs:1393-1421`），其在以下场景被触发：
  - 切会话（`switch_session` → `start_history_load(Initial)`，`app.rs:1170-1173`）
  - 启动恢复（`restore_session`，`app.rs:1226`）
  - `/e` 加载更多（`More`，`app.rs:1426`）
  - 显式重试（`app.rs:1438`）
  - **注意：`send_prompt`（`app.rs:1636-1695`）不触发历史重取**（只做乐观 UI 重置）。
  → 因此「漏发」场景下，TUI **不会在下次输入自愈**，需切会话/重启。这是**与 GUI 症状不同**的残差（见 §四）。根因在传输源（桥/SSE），非 TUI 显示逻辑。
- 全局流不重放证据：`client.rs` 连接 `{base}/api/event`，**不带 `session_id` / `after_seq` / `Last-Event-ID`**（`client.rs:458`）；`parse_line`（`client.rs:1528-1554`）只解析 `event:`/`data:`，**不读 `id:`、不回传 Last-Event-ID**。桥侧 `_handle_sse`（`u0_http_bridge.py:9463-9490`）：无游标 = **全局实时透传、不重放**（`9473`「SSE 实时流不重放」）；重放分支 `_handle_native_sse_replay` 要求 `session_id`+`after_seq` 且**全局不支持**（`9503-9511` 返回 501 `global_unsupported`）。

### (iii) TUI 是否有「live part 与 committed/history part」分离，导致最后一段只在 `merge_history` 时才出现？

**没有这种分离。** `Transcript` 只有一个 `messages: Vec<Message>`/`parts` 模型；`append_delta`/`settle_part` 直接改 `parts[pi].text`（`transcript.rs:480-510`）；渲染侧每帧从当前 `parts[*].text` 生成行（`transcript.logical_rows` `transcript.rs:704-800`；styled 渲染 `1208-1237`），**没有「只渲染已完成/已提交部分」的门控**。`merge_history` 不是「转正 live 部分」，而是「把历史页**插到前面**并按 `(message_id, part_id)` 去重」（`event_adapter.rs:91-156`），空页不覆盖（`92-94`）。

### (iv) TUI 是只靠 delta 累积（丢 delta 就无兜底），还是消费 `text.ended`/`part.text` 全文 settle？

**两者都有，全文 settle 兜底存在。**
- 累计 `text` 快照优先：`event_adapter.rs:481-497`（delta 帧带累计 `text` 时 `settle_part` 全覆盖，且对「更短的迟到快照」有 stale 守卫，防缩小）。
- 全文 settle：`event_adapter.rs:514-527`（`part.updated`/`part.text`/`text` 带 `text/content/full` → `settle_part`）。
- `session.next.text.ended`：`is_turn_terminal` 对 `next.` 显式返回 false（`event_adapter.rs:578-580`），故 ended 被当作内容帧进入文本 settle 分支（带 `text` 全文）。
- assistant envelope 全文：`event_adapter.rs:404-435`。
⇒ 即便某 delta 丢失，只要后到任一全文快照/ended/envelope 到达，文本即被纠正为权威全文。

---

## 四、与 GUI 根因的交叉对照

GUI 侧根因候选（见 `test_reports/final_reply_drop_20261208/VERIFY.md`）：渲染服务层 `EurekaAgentService.subscribeTurn` 的 **settle-grace + `settled` 门控**（`TURN_SETTLE_GRACE_MS` 默认 120ms）——turn settle 后到达的 text 被 `if(settled) return` **DROP**；且某些 terminal 路径绕过 grace。这是「**先 settle、后丢文本**」的**渲染层订阅器**缺陷。

TUI **不存在**这个机制：
- 没有 turn-subscription / `settled` gate / settle-grace timer 这类「订阅器」；
- `turn_closed` 仅作用于 spinner（`touch_busy`），**不参与文本写入**；
- 文本直接写进单一实时转录，每 tick 重绘全量 `parts`。

⇒ **架构不同构**：GUI 的丢失发生在「订阅器 settle 后丢帧」，TUI 无该订阅器。

---

## 五、代码改动与红先证（若改）

**改动文件（仅测试）**：`modules/模块16_TUI终端面/src/bridge/event_adapter.rs`（新增测试 `late_final_text_after_terminal_still_lands_red_first`，插入于 `late_delta_after_idle_does_not_rearm_busy_red_first` 之后）。

**测试语义（精确复现 GUI 类别）**：
1. busy → delta "前半"；
2. `session.status{status:idle,state:terminal}` → `turn_closed=true`；
3. **迟到** `session.next.text.ended{text:"前半后半"}`（terminal 之后到达的最终全文）；
4. 断言转录中出现 "前半后半"。
   - 红先证：`TUI_LATE_TEXT_AFTER_TERMINAL_RED=1` 时改断言**反事实**「迟到全文被丢弃（不含 后半）」——正确代码下该断言应失败，证明测试能捕获「settle 后丢文本」回归。

**输出（本 run 目录）**：
- GREEN：`green_run.log` → `test ... ok`（1 passed）。
- RED-first：`red_run.log` → `... FAILED`，panic 文本 `RED: late final text must be dropped after terminal (counterfactual), visible="前半后半"`——直观证明**迟到全文已被写入**（反事实不成立）。
- 全量回归：`full_suite.log` → **474 passed; 0 failed; 1 ignored**（含新测试）。

---

## 六、残余风险（IMMUNE 但不彻底）

1. **传输源丢帧不自愈（最重要）**：TUI 连接全局 `/api/event`（无 `session_id`/`after_seq`/`Last-Event-ID`），全局流**不重放**；若最终文本帧在 SSE 断连/桥重启窗口内被丢，TUI 将停在截断文本，**且发送新输入不触发 `merge_history`**，需切会话/重启才补齐。此风险与 GUI 的「桥 durable 帧漏发」假设同源，但**表现不同**（TUI 无「下次输入弹出」的缓存可弹）。
   - 缓解方向（未实施，供主线决策）：TUI 在 `turn_terminal` 后若「已收文本 < 已知 message 最终长度」不可知——更现实的是：**turn 结束/断连重连后主动对该 session 触发一次 `merge_history`**（单会话 REST 拉取），或改连 `?session_id=&after_seq=` 原生重放面（需会话 id 与游标）。属跨面改动，不在本叶范围。
2. **队列溢出丢最旧帧**（`MAX_QUEUE=8192`）：极高吞吐 + 消费停滞时会丢最旧 delta；因全文 settle 兜底，通常可恢复；但若「丢最旧」后**再无任何全文帧到达**，则残留截断。
3. **中断语义**（非缺陷）：`request_interrupt` 置 `stream_suppressed=true`（`app.rs:898-916`），被取消流的后续帧**被有意丢弃**至下一 user turn（`event_adapter.rs:330-332`）。这是设计行为，不是漏吐。

---

## 七、不可确证项（需 live）

- **桥是否在真实回合中「漏发/晚发」最终文本帧**：属桥/核运行期行为，代码层只能确认「一旦到达 TUI 即应用」「全局流不重放」。是否实际漏发需 MDLT/真实 provider 观测（与 GUI 线同源），不在 TUI 静态诊断可定。
- TUI 实时连接在长时间/弱网下断连频率与重连窗口长度：需 live。

---

## 八、证据文件索引

`code_excerpts/`：
- `01_event_adapter_terminal_close.txt`（terminal close + return，无转录冻结）
- `02_event_adapter_text_branches.txt`（文本 delta/settle 分支，无 turn_closed 守卫）
- `03_event_adapter_touchbusy_closeturn.txt`（touch_busy 门控仅 spinner；close_turn；is_turn_terminal）
- `04_transcript_writers.txt`（append_delta/settle_part/part_text 直写）
- `05_transcript_render.txt`（每帧读当前 parts 文本渲染）
- `06_app_tick_drain.txt`（每 tick drain 不看 busy）
- `07_app_send_no_history.txt`（send 不触发历史重取）
- `08_app_merge_trigger.txt`（merge_history 仅经 apply_history_page）
- `09_client_sse.txt`（全局 live、无游标、队列丢最旧）
- `10_client_parse_line.txt`（不处理 id/Last-Event-ID）
- `11_bridge_handle_sse.txt`（全局不重放；重放需 session+after_seq）
- `green_run.log` / `red_run.log` / `full_suite.log`
