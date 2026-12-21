# P1.1 VERDICT — BridgeClient + SSE + 事件适配器（固定帧回放）

- 判据：**FC1**（本叶承载 FC1 的「固定帧回放」一项；FC1 整体还须 P1.2 CJK 快照）
- 时间：2026-11-26
- 角色：f42-tui-surface Phase1 · 叶（P1.1）
- 写面：仅 `src/bridge/client.rs`、`src/bridge/event_adapter.rs`、本证据目录

## 1. 三值状态

| 对象 | 三值 | 依据 |
|---|---|---|
| **本叶 P1.1 通道 A（固定帧回放）** | **已闭合** | 3 类固定帧（V2 delta / tool / TX4 14 字段）经 `adapt_frame`+`apply_event` 断言通过；RED/GREEN 两跑成立 |
| **FC1 整体** | **未闭合** | 仍待 P1.2 CJK 快照（且 FC1 的通道 B 未执行） |
| **通道 B（连桥活测 `f42.p11`）** | **当前不可判定** | 8770 桥未运行 + `f42.p11` manifest 未登记（无装置，不冒充实测） |

## 2. 实现要点（对照任务要求）

- `BridgeClient { pub base_url, pub connected }`（签名/字段保持；新增私有字段：REST/SSE 双 `ureq::Agent`、增量 SSE 流、部分帧缓冲、重连节流、`#[cfg(test)]` 队列）。
- `BridgeClient::new(&str)`、`get(path)`、`post_json(path, body)`、`connect()`、`poll_events() -> Vec<RawEvent>` 均实现；失败返回 `Result::Err`/空，不 panic。
- SSE：`ureq` 阻塞读流；按行解析 `event:` / `data:`（多行 data 以 `\n` 拼接）/ 空行 flush；注释 `:` 心跳忽略；读超时→本 tick 空返且保留流；EOF/传输错误→丢弃流并置 `connected=false`。
- `RawEvent { pub event, pub data }` 保持。
- `event_adapter`：`adapt_frame(json) -> Result<AdaptedEvent, String>` 用 `serde_json::Value` 宽容取字段；
  - (a) V2/G07 delta：`part.text.delta` / `data.delta` → assistant 文本；
  - tool 事件：`[tool] <name> <state>` 前缀；
  - thinking/reasoning：`[thinking] ...` 前缀；
  - (b) TX4 14 字段终端帧：识别 `terminal` / `transaction_id`+`state` → `[terminal] state=.. cause=.. txn=..`；
  - 非 JSON → `apply_event` 降级为 `[<event>] <raw>`，不 panic。
- `apply_event(RawEvent, &mut ViewState)`：只调用 `view.transcript.push_text(&str)` 写入（读 `view.title` 一次，不依赖其它新字段），符合跨叶契约。
- `drain(client, &mut ViewState) -> usize`：逐帧 `apply_event`，返回追加的 transcript 行数（= 实际应用帧数）。
- 未改动 `src/main.rs`、`src/app.rs`、`Cargo.toml`、`src/bridge/mod.rs`（冻结 sha256 见 §6）。

## 3. 实际命令（构建隔离；dev profile，非 release）

```
$env:CARGO_TARGET_DIR="target\leaf_p11"
$env:P11_RED="0"; cargo build          # BUILD_EXIT=0
$env:P11_RED="0"; cargo test           # 全量：44 tests, 41 passed, 3 failed（均在 ui::layout，兄弟叶 P1.2 半成品）
$env:P11_RED="0"; cargo test bridge::  # 本叶范围：11 passed, 0 failed（GREEN）
$env:P11_RED="1"; cargo test bridge::event_adapter::tests::v2_delta_frame_yields_assistant_text  # 反事实：FAILED（RED）
```

> 兄弟叶半成品处置（按 brief）：全量 `cargo test` 首次 3 failed 后，等待约 10s 重试一次，仍失败于 `ui::layout` 的 `cjk_wraps_by_display_width` / `cjk_snapshot_renders_wide_text` / `snapshot_red_first`（P1.2 未收敛），与 `src/bridge/**` 无关；本叶改用 `cargo test bridge::` 取干净 GREEN 证据，并保留全量两跑日志备查。

## 4. 红先证（两跑制）

- **RED**（反事实，`P11_RED=1`）：同一判据断言错误期望值 `"__WRONG_TEXT__"` →
  `assertion left == right failed: left: "你好", right: "__WRONG_TEXT__"`，`RED_EXIT=101`（见 `red_run.log`）。
- **GREEN**（正向，`P11_RED=0`）：`cargo test bridge::` → `test result: ok. 11 passed; 0 failed`，`GREEN_EXIT=0`（见 `green_run.log`）。
- 结论：判据非恒真（能红能绿），两跑成立。

## 5. 通道 A 固定帧回放（FC1「固定帧回放」项）

| 类 | Fixture | 断言 |
|---|---|---|
| V2 delta | `{"type":"part.text.delta","data":{"text":"你好",...}}` | `kind=delta`、`text="你好"`、transcript 追加 1 行 |
| G07 版本差 | `{"type":"G07","data":{"delta":"world"}}` | `kind=delta`、`text="world"`（容忍 `delta` 字段） |
| tool 事件 | `{"type":"tool.call","data":{"tool":"bash","state":"running"}}` | `kind=tool`、`text="[tool] bash running"` |
| TX4 14 字段 | 14 键终端事务投影（见 §7 假设） | `kind=terminal`、文本含 `state=confirmed`/`cause=user_cancel`/`txn=txn_01` |
| 容错 | 仅 `{transaction_id,state}` / `{"foo":1}` / 非法 JSON | 不 panic；未知对象降级为非空标记；非法 JSON 返 `Err` |
| drain | 队列 2 帧 | 返回 2，transcript 2 行，内容正确 |

## 6. 冻结完整性（写后复核）

| 文件 | sha256 | 与 FREEZE.json |
|---|---|---|
| `Cargo.toml` | `35AC5808963DC4CE1137208FC82B08B841B4E11F8B795F59CFD87769836D5AB8` | 一致 |
| `src/main.rs` | `4BC703B484E43BFC49712E6BB03500056DA7A73EC7CA2513F1F8EB8E8D013F6A` | 一致 |
| `src/app.rs` | `47417E7EEC098136B7C5FA8A9E58DB5C30F07FE1D4A3CBB89ED6A6B51DC81A9C` | 一致 |

`src/bridge/mod.rs`（150 bytes canonical / 58 bytes mod）未改动。

## 7. 诚实边界（没做 / 没验证 / 猜测，分开列）

**没做（本叶范围外，按契约不做）**
- 未实现渲染循环、CJK 宽度、滚动（P1.2 所有）。
- 未实现后端口 / retarget / 只读树 / 裁决（P1.5/P1.6/P1.7/P1.4）。
- 未改 `main.rs` / `app.rs` / `Cargo.toml` / `bridge/mod.rs`；未引入新依赖（仅用既有 serde_json / ureq）。
- 未 git 提交；未启停共享核/桥；未按进程名清场。

**没验证（无装置）**
- 通道 B（真实连桥 `f42.p11`）：8770 桥未运行、manifest 未登记 → **当前不可判定**，未做实测。
- SSE 活流路径（`poll_events` 真实增量读）未对真实桥跑通；仅以 `parse_line` 纯函数单测覆盖帧组装与心跳/多行 data。REST `get`/`post_json`/`connect` 未对真实桥验证。
- 读超时（500ms）在真实 SSE 上对 BufReader 部分行的影响未实测；属实现假设（见下）。

**猜测 / 假设（未坐实，需下游对表）**
- **「TX4 14 字段帧」口径**：仓内未找到名为「TX4 14 字段」的冻结正本；本叶将之解释为「14 键终端事务投影」（字段取自 `terminal_transaction.schema.json` 的 `transaction_id/session_id/state/cause/...` 14 键）。适配器本身对任意终端帧宽容（靠 `transaction_id`+`state` 或 `type` 含 `terminal` 识别），故口径偏差不应导致 panic，但**字段展示子集可能与 P2.4 canonical 定稿不一致**，需 P2.4/T4 冻结后对表。
- SSE 读超时后保留流的可续读性：依赖 ureq reader 在超时后仍可继续读的假设，未在真实长连接验证。

## 8. 证据文件清单（本目录）

- `VERDICT.md`（本文件）
- `green_run.log`（`cargo test bridge::`，11 passed）
- `red_run.log`（`P11_RED=1` 反事实，FAILED）
- `build_dev.log`（`cargo build`，exit 0，证明非 test cfg 亦可编译）
- `full_suite_retry.log`（全量 `cargo test` 重试：3 failed 均在 `ui::layout`，兄弟叶 P1.2，非本叶）
- 首次全量 `green_run.log` 的失败版本已被干净的桥域 run 覆盖；全量两跑失败留痕见 `full_suite_retry.log` 与本节说明。
## Round update (2026-11-26 live-fix)
- D2 (background SSE thread) + D6 (create_session+post_prompt) implemented in client.rs; live PASS: d2fix_retarget_1..3 (modal <=3s window), d6_prompt (assistant OK42 on screen).
- FC1 still NOT closed (channel-B not fully green); see _GROUP/round_live_fixes.md.

## FINAL closure-package block (2026-11-26)
- judgement: FC1
- three_value: NOT_CLOSED
- key_command: cargo test bridge::
- red_first: P11_RED counterfactual => fail; GREEN pass (p1_1/red_run.log, p1_1/green_run.log)
- evidence: p1_1/VERDICT.md ; p1_1/green_run.log ; p1_1/red_run.log ; _LIVE/evidence/V1_tool.json ; _LIVE/evidence/b1_bridge_stream.json ; _LIVE/evidence/d6_prompt.json
- residual/unproven: R1 thinking frame 0 observed (model did not emit; NOT a defect, but unproven)
- NOTE: closure = human ruling + G2; NOT a closure declaration.
