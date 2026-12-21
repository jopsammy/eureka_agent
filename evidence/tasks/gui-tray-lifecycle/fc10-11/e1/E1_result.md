# f48 E1 · TUI 退出二选一 · 单测（通道 A）结果

- 支线：f48-gui-tray-lifecycle · W3 · E1（module16 Rust TUI）
- 日期：2026-12-04
- 三值：**E1 = 未闭合**（本报告仅通道 A 单测；FC10/FC11/FC12 的 MDLT live TUI 属后续通道 B，单测完成 ≠ 端到端闭合）
- 工作目录：`D:\eureka_agent\modules\模块16_TUI终端面`

## 1. 执行命令与 rc

| 命令 | rc | 结果摘要 | 日志 |
|---|---|---|---|
| `cargo test --quiet` | 101 | 459 passed / 1 failed（**pre-existing** `ui::cjk::tests::layout_chrome_avoids_ambiguous_width_glyphs`，`src/ui/cjk.rs:186`）/ 1 ignored（共 461） | `E1_GREEN.log` |
| `cargo test --quiet -- --skip layout_chrome_avoids_ambiguous_width_glyphs` | 0 | 459 passed / 0 failed / 1 ignored / 1 filtered（共 460） | `E1_GREEN_no_cjk.log` |
| `cargo test --quiet ui::command` | 0 | 28 passed | 控制台（见下方定向摘要） |
| `cargo test --quiet ui::modal` | 0 | 16 passed | — |
| `cargo test --quiet root_quit` | 0 | 4 passed | — |
| `cargo test --quiet root_gui_quit` | 0 | 1 passed | — |
| `cargo test --quiet spawned_` | 0 | 15 passed | — |
| `cargo test --quiet red_first_spawned_must_not`（GREEN） | 0 | 1 passed | — |
| `cargo test --quiet ctrl_q` | 0 | 3 passed | — |
| `cargo test --quiet ctrl_d` | 0 | 2 passed | — |
| `cargo test --quiet leader_s_t_p_q` | 0 | 1 passed | — |
| `cargo test --quiet modal_y_n` | 0 | 1 passed | — |
| `cargo test --quiet confirm_modal_renders` | 0 | 2 passed | — |
| `cargo test --quiet yn_shortcuts` | 0 | 1 passed | — |
| `cargo test --quiet root_quit_system_failure` | 0 | 1 passed | `..\..\fc12\e1\FC12_E1_failure.log` |

## 2. 红先证两跑（RED / GREEN 非恒真）

| 跑 | 测试 | rc | 关键输出 |
|---|---|---|---|
| RED（`EUREKA_E1_RED=1`） | `app::tests::red_first_spawned_must_not_have_system_quit_option` | 101 | `panicked ... RED counterfactual: spawned must expose a system-quit option (must fail)` → 反事实按预期失败 |
| RED（`EUREKA_E1_RED=1`） | `ui::layout::tests::red_first_ctrl_q_spawned_must_not_have_system_option` | 101 | `panicked ... RED counterfactual: spawned Ctrl-Q must expose system quit (must fail)` → 反事实按预期失败 |
| GREEN（未设 env） | 上述两测试 | 0 | 均通过，spawned 不暴露系统退出项 |

RED 日志：`E1_RED.log`（两段，均 `test result: FAILED. 0 passed; 1 failed`，`RC_RED_APP=101` / `RC_RED_LAYOUT=101`）。
判读：反事实断言确能红，GREEN 的正向断言非恒真。

## 3. 判读（对 E1 判据）

- **Intent 二选一映射**：`/quit | /exit | /q → Intent::QuitCurrent`；`Intent::QuitSystem` 存在且可构造（`ui/command.rs` 单测）。PASS（单测层）。
- **root / root_gui**：`/quit`（及 Ctrl-Q）→ 弹 Confirm，含 `QuitCurrent + QuitSystem + No`，默认 `No`（安全侧）；root 与 root_gui 均覆盖。PASS（单测层）。
- **spawned**：`/quit`、Ctrl-Q、Ctrl-D(空)、leader q → 直接 `running=false`；**不含 QuitSystem 选项**；注入系统退出 spy **0 调用**。PASS（单测层）。
- **QuitSystem 成功**：注入 handler 返回 Ok → `running=false`，handler 1 次。PASS（单测层）。
- **QuitSystem 失败（FC12 app 层）**：注入 handler 返回 Err → 仅关闭当前 TUI（`running=false`），设置诚实 toast（含「系统退出未完成」「仅关闭当前 TUI」），本 crate 无 kill、进程/后端未触碰。PASS（单测层；E2 客户端本体单测见 E2 证据）。
- **红先证**：RED 两测试按预期失败，GREEN 全绿。PASS。

## 4. 既有 cjk 存量失败说明

`ui::cjk::tests::layout_chrome_avoids_ambiguous_width_glyphs`（`src/ui/cjk.rs:186`）失败，原因是 `layout.rs` 既有注释内含 U+2192 `→`（约 L2868/L2884/L2894 的中文注释，非本波引入）。本波 E1 只改 `command.rs / app.rs / modal.rs / layout.rs` 的退出与确认逻辑，未新增任何 ambiguous-width 字形（新增文本仅 ASCII 与中文标签）。该失败为**非本波引入的存量失败**；`--skip` 后整 crate 459 passed / 0 failed。以目标模块定向测试（全部 rc=0）为准。

## 5. 残余 / 未闭合

- 通道 B / MDLT live TUI 未做：`/quit` 两路真实注入 + 控制端点收件日志 + 后端进程快照（FC10）、`--surface-parent` spawned 真实 TUI 无系统项（FC11）、停控制端点后的真实故障注入（FC12 端到端）。
- 故 E1 三值 = **未闭合**；本报告只声明通道 A 单测通过，不宣称端到端闭合。
