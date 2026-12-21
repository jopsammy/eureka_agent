---
timestamp: "2026-11-27 01:20:00"
issue_id: "模块16-20261127-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块16_TUI终端面/src/ui/layout.rs"
  - "d:/eureka_agent/modules/模块16_TUI终端面/src/ui/modal.rs"
  - "d:/eureka_agent/modules/模块16_TUI终端面/src/app.rs"
affected_modules: ["模块16"]
---

# 20261127_模块16_chrome_shell修复

## 第一章：问题分析

- **问题现象**：f42 W4 波（chrome+shell 两域 MDLT）暴露/沿袭以下问题：
  1. `ch.spinner_motion`（W0 遗留）：启动加载态 braille spinner 静态不推进（1.6s 内帧 0 变化）。
  2. `ch.sidebar_toggle`（W0 遗留）：宽终端下 Ctrl-B 第一次无效，第二次才隐藏侧栏。
  3. `/help` 内容仅列命令，缺 leader/键位，且高内容不可滚动（人类 W4 重点#7）。
  4. 无 Ctrl+Alt+K 全局键位表开关（SH-031）。
  5. Ctrl-D 空输入退出未绑定（SH-049）。
- **影响范围**：模块16 TUI 的启动反馈、侧栏交互、帮助/键位表、退出键位。
- **根因分析**：
  1. `layout.rs render_home` 用 `busy_since`；启动未流式时 `busy_since=None` → `spinner(None)` 恒 `⠋`。
  2. `app.rs toggle_sidebar` 三元 `None→Some(true)→Some(false)`；`layout.rs` 默认 `width>=100` 自动显示 → 首按 no-op。
  3. `app.rs help_text` 仅拼 `COMMAND_TABLE`；`layout.rs render_modal` 只 `take(inner.height)` 无滚动。
  4/5. `layout.rs handle_key` 无对应键位分支。

## 第二章：修复方案

- 方案：在模块16 内最小就地修复，均附 red-first 单测；不改 `Cargo.toml`/`main.rs`，不新增 crate。
  1. `ViewState.started_at`（默认 `Instant::now()`），`render_home` 加载分支 `spinner(Some(started_at))`。
  2. `ViewState::sidebar_effective(width)`（override 或自动阈值 + 硬下限 48）；`toggle_sidebar = Some(!effective)`；`run_loop` 每帧记录 `last_width`。
  3. `help_text` 增 leader/输入/视图/退出段；`Modal.scroll` + `render_modal` `skip(off).take(page)`；modal 打开时 ↑↓/PgUp/PgDn 滚动。
  4. `ViewState.whichkey_pinned`；`handle_key` 在 Ctrl-K 前拦截 Ctrl+Alt+K 切换；`render_whichkey` 按状态标题；Esc 关闭。
  5. `handle_key` Ctrl-D：仅 composer 空时 `quit()`。
- 替代方案：尝试 `terminal.clear()` 在浮层关闭时全屏重绘以修 whichkey 关闭后的 CJK 边框残留——**回归** `sh.new_returns_home`（SH-010 旧 palette 残留 / toast 竞态），已回退；该残留改为 accepted cosmetic residual。
- 风险评估：均为低风险局部改动；red-first 单测 + 全量 `cargo test` 与 MDLT 复跑兜底。

## 第三章：实现步骤

- [x] `src/ui/layout.rs`：`ViewState` 增 `started_at` / `last_width` / `whichkey_pinned` + `sidebar_effective`；`render_home` spinner；`render_modal` 滚动；`render_whichkey` 标题；`run_loop` 记录宽度；`handle_key` Ctrl+Alt+K / Ctrl-D / modal 滚动。
- [x] `src/ui/modal.rs`：`Modal.scroll` + `scroll_up/down`（open/close 归零）。
- [x] `src/app.rs`：`toggle_sidebar` 用 `sidebar_effective`；`help_text` 多段；`on_escape` 关闭 pinned whichkey。
- [x] 新增 6 个 red-first 单测（spinner / sidebar / help / modal-scroll / whichkey / ctrl-d）。

## 第四章：预期效果

- **验证方式**：
  - `cargo test` = 202 passed / 0 failed（W3 196 → +6）；`cargo build --release` 成功。
  - 六组红先证：RED（设 `F42_*_RED`）失败、GREEN 通过。
  - 正式 MDLT（`test_entry_adapter.py --mdlt-gate hard`）：chrome 28 PASS / 1 BLOCKED（CH-018 Phase2）；shell 43 PASS。
- **回滚方案**：改动集中在 `layout.rs`/`modal.rs`/`app.rs`，可按文件回退到 W3 收口状态；whichkey 关闭残留已单独登记，不影响功能。
- 详细收口：`test_reports/f42/mdlt/WAVES/W4_chrome_shell.md`。
