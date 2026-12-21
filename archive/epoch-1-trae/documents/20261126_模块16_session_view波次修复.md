---
timestamp: "2026-11-26 23:30:00"
issue_id: "模块16-20261126-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块16_TUI终端面/src/bridge/event_adapter.rs"
  - "d:/eureka_agent/modules/模块16_TUI终端面/src/app.rs"
  - "d:/eureka_agent/modules/模块16_TUI终端面/src/ui/transcript.rs"
  - "d:/eureka_agent/modules/模块16_TUI终端面/src/ui/layout.rs"
affected_modules: ["模块16"]
---

# 模块16 · f42 W3 session_view 波次就地修复

> 波次 = f42 W3 session_view 中层（新开）。写面仅 `modules/模块16_TUI终端面/**` + `test_reports/f42/mdlt/**` + 本变更档。
> `Cargo.toml` / `main.rs` 冻结；不新增 crate。仅修 session_view 域相关行为。

## 第一章：问题分析

### 问题现象（MDLT 语义缺口 + 静态复核）

| # | 语义 | 现状 | 判定 |
|---|---|---|---|
| F1 | SV-013 助手消息按 part 顺序渲染，**未知 part 类型不渲染** | `apply_event` 对未知 `part.*`（如 `part.snapshot`）落到兜底 `adapt_value`，渲染出 `[part.snapshot]` 占位行 | 有缺陷 |
| F2 | SV-015 被中断的助手消息**摘要行追加 interrupted** | `request_interrupt` 只 `mark_interrupted`，未写 duration，摘要行（需 model/duration/mode）不出现；只多一行 `■ interrupted` | 部分 |
| F3 | SV-016 助手消息错误以**红色左边框块**展示 | Error part 以 `✗ 文本` 内联前缀渲染，无左边框块 | 部分 |
| F4 | SV-025 未完成工具显示 **~ <pending 文案>** | `tool_state_glyph` 对 running/pending 返回 `…` 而非 `~` | 部分 |
| F5 | SV-048 提交 prompt **立即回到底部** | `send_prompt` 不重置 scroll；MANUAL 态提交后仍停留 | 部分 |
| F6 | SV-070 打开不存在的会话时**弹错误 toast 并返回 home** | `switch_session` 对任意非空 id 直接切走；仅数字越界报 modal，且不回 home | 有缺陷 |

### 影响范围

session_view 域（模块16 TUI 终端面）转写渲染 / 会话切换路由 / 工具行。

### 根因分析

- F1：`event_adapter::apply_event` 第 9 步只处理带 `text/content/full` 的 part，未知 part 落到第 10 步兜底。
- F2：`app::request_interrupt` 未在中断前落 duration。
- F3：`transcript::push_styled_part(PartKind::Error)` 前缀为 `✗ `。
- F4：`transcript::tool_state_glyph` 的 running 分支返回 `…`。
- F5：`app::send_prompt` 未 `scroll.jump_bottom()`。
- F6：`app::switch_session` 无「已知会话集合」存在性校验，且错误分支不返回 Home。

## 第二章：修复方案

- F1：在兜底前加守卫——`part.*` 且无 `text/content/delta/full` 的未知 part 直接丢弃（不渲染占位）。
- F2：`request_interrupt` 先按 `busy_since` 写 `set_last_duration`，再 `mark_interrupted`，使摘要行渲染 `▣ … · interrupted`（灰）。
- F3：Error part 渲染前缀改为 `▌ `（左侧红框块），保留 error 前景色与加粗。
- F4：running/pending/start 的工具状态字形改为 `~`。
- F5：`send_prompt` 入口 `scroll.jump_bottom()`（提交即回到底部；切换会话本已重置 scroll）。
- F6：`switch_session` 在「已知会话集合非空」时校验目标存在；不存在（或数字越界）→ 错误 modal + toast + 返回 Home。已知集合为空时保持宽松（无法判定，避免误伤 W2 的 `/switch <id>` 回归）。

### 替代方案与否决理由

- F1 用「白名单保留部分类型」：否决，会误伤未来合法带文本的 part 帧；改为「无文本才丢」。
- F6 用「一律拒绝未知 id」：否决，会在会话索引尚未加载时误拒真实会话（W2 `ss.switch_no_leak` 即此形态）。

### 风险评估

- F2/F3/F4 为显示态变更：现有断言（`interrupted` / `BOOMERR` / `⚠` / 工具 `✗`/`✓`）不受影响（已核对 recipes）。
- F5 只改 scroll 状态，无渲染副作用。
- F6 仅在已知集合非空时生效，避免回归。

## 第三章：实现步骤

- [x] F1 `event_adapter.rs`：未知 part 守卫 + 红先证单测 `unknown_part_is_not_rendered`。
- [x] F2 `app.rs`：`request_interrupt` 写 duration + 红先证 `interrupt_summary_shows_interrupted_meta`。
- [x] F3 `transcript.rs`：Error 前缀 `▌ ` + 红先证 `error_part_renders_left_border`。
- [x] F4 `transcript.rs`：pending 字形 `~` + 红先证 `pending_tool_shows_tilde`。
- [x] F5 `app.rs`：`send_prompt` 回底 + 红先证 `submit_jumps_to_bottom`。
- [x] F6 `app.rs`：`switch_session` 存在性校验 + 红先证 `switch_unknown_session_returns_home`。
- [x] F7（覆盖）`layout.rs`：`desired_title` 单测（OS title 路由/忙碌/清空）。

## 第四章：预期效果

- 验证方式：`cargo test` 全绿（含新增 7 个单测）；MDLT session_view 剧本复跑；正式 adapter 分批跑。
- 回滚方案：单文件回退对应函数（无 schema/crate 变更）。

## 第五章：实际结果（已完成）

- `cargo test`：**189 → 196 passed / 0 failed**（+7 单测）；`cargo build --release` 成功。
- 红先证：6 组两跑成立（`F42_UNKP_RED` / `F42_INTSUM_RED` / `F42_ERRBORDER_RED` / `F42_PENDTILDE_RED` / `F42_JUMPBOTTOM_RED` / `F42_SWITCHGUARD_RED` → RED rc=101 失败、GREEN 通过）。
- 正式 MDLT（adapter `--mdlt-gate hard`）：**37 案 PASS 37 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0**，5 批 rc 全 0；证据 `test_reports/f42/mdlt/runs/w3_session_view_adapter_20261126_234535/session_view`。
- 覆盖：session_view P0 **10/22 → 20/22（91%）**；P0 剩余 SV-035/SV-050 未实现（GAP，不伪绿）；部分项已逐条登记。
- 回归：W1/W2 关键案 5/5 PASS（独立复核）。
- 过程处置：live `sv.stream_round` 改为“提交即采样”（仍断言真实帧运动）；资源门中途触发案在内存恢复后经正式 adapter 复跑通过。最终 coherent run 全绿。
- 独立复核：`ses_de7842ff6ffeogGJl3LVI6Ct2u`（36 案时点）确认聚合↔证据 36/36、红先证 6/6、`cargo test` 196/0、regression 5/5；其 4 项收尾建议（F5 通道 B case、SV-025 gaps 回填、SV-060 口径、SV-014 Mode 披露）已全部处理。
