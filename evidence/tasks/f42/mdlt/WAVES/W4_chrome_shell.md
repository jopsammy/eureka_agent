# W4 · chrome + shell 波次收口（2026-11-27）

> 角色：W4 **chrome+shell 波次中层**（新开；人类 2026-11-27 指派两域合一波）。职责 = 补全两域 MDLT 剧本 → 跑 → **原地修** → 复跑，直到「功能可运作 + 显示与反馈正常」，未实现显式登记 GAP。
> 写面：`modules/模块16_TUI终端面/**` + `test_reports/f42/mdlt/**` + 变更档；**未改** `opencode/**`、`public/**`、`.eureka/**`、cherry、F702、其他 modules、`current-note.md`；未 git；`Cargo.toml`/`main.rs` 冻结；未新增 crate。
> 正式入口：`test_reports/_harness/test_entry_adapter.py --mdlt-gate hard`（manifest `f42_tui_chrome` / `f42_tui_shell` v1.0.0，**未改 manifest**）。
> 正式证据：chrome `test_reports/f42/mdlt/runs/w4_chrome_leaf_20261127_011159/chrome`（29 案）；shell `test_reports/f42/mdlt/runs/w4_shell_final_20261127_010742/shell`（43 案）。基线回归：`runs/w4_calib_chrome`、`runs/w4_calib_shell`。
> 独立复核：`ses_de73c54ddffeA3wwZ33aZCkpvu`（六项对抗核对全通过：cargo test 202/0、6 组红先证 RED/GREEN、聚合↔磁盘 72/72 一致、两 W0 遗留独立复跑、新增 4 案复验、GAP 无伪绿；发现 1 非阻塞残留 + 1 口径，均已处置/登记）。
> 元纪律：本节点与两个叶节点均显式召回 `G0-zero-mask-meta-discipline-ritual`（叶 prompt 逐字含召回块）。

## 一、四值（修复前 / 修复后）

| 域 | 修复前（W0 基线） | 修复后（W4 正式 adapter） | 证据 |
|---|---|---|---|
| chrome | 6 案：6 PASS（但 spinner/sidebar 两案在 W0 原为 FAIL，本波中层先修后转 PASS） | **29 案：PASS 28 / FAIL 0 / BLOCKED 1 / UNDECIDABLE 0**（BLOCKED=CH-018 Phase2） | `runs/w4_chrome_leaf_20261127_011159/chrome` |
| shell | 10 案：10 PASS | **43 案：PASS 43 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0** | `runs/w4_shell_final_20261127_010742/shell` |

- chrome BLOCKED 1 = `ch.b_permission_count_blocked`（CH-018：状态栏无权限计数 + Phase2 权限生产者 501），按 BLOCKED(Phase2) 记录，**非 PASS、未伪绿**。
- 全部 case 走真实 `eureka-tui.exe`（headless ConPTY / VT 网格），每案含**功能 + 显示（位置/文本/颜色）+ 反馈**三类断言。

## 二、覆盖

- **chrome P0：验证覆盖 9/16（56%）**（真实 PASS 覆盖）；另有 CH-018 = BLOCKED(Phase2)、6 项 missing/platform GAP，逐项显式登记 → `WAVES/W4_chrome_gaps.json`（14 条：7 partial + 5 missing + 1 partial_phase2 + 1 platform_boundary）。
  - 有 case 的 P0：CH-001/002/003/005/006/017/018(blocked)/025/026/057。
  - 显式 GAP（未造伪绿）：CH-010（Context token/花费）、CH-014（Modified Files）、CH-019（LSP）、CH-020（MCP）、CH-024（subagent footer）= missing；CH-052（终端标题，ConPTY 不可观测）= platform_boundary；CH-018 = partial_phase2。
- **shell P0：15/15（100%）**。逐项 → case：
  - SH-001 `sh4.shell_home_shell, sh4.shell_sidebar_empty`｜SH-002 `sh4.startup_spinner_motion, sh4.startup_connected_real`｜SH-007 `sh4.home_layout, sh4.home_toast`｜SH-009 `sh4.route_switch_keyed, sh4.route_stream_render`｜SH-010 `sh4.new_returns_home, sh4.new_after_switch`｜SH-019 `sh4.modal_captures_input, sh4.palette_captures_input`｜SH-020 `sh4.leader_enter_hint, sh4.leader_timeout_disarm`｜SH-024 `sh4.composer_edit_ops, sh4.composer_multiline_newline`｜SH-026 `sh4.ctrl_c_clears_nonempty, sh4.ctrl_c_empty_two_stage`｜SH-027 `sh4.palette_list, sh4.palette_filter_select`｜SH-028 `sh4.slash_filter, sh4.slash_tab_complete`｜SH-031 `sh4m.whichkey_toggle`（+ 邻近 `sh4.whichkey_leader`）｜SH-036 `sh4.help_open_close, sh4.help_via_leader, sh4m.help_content, sh4m.help_scroll`｜SH-049 `sh4.exit_ctrl_q, sh4.exit_leader_q, sh4m.ctrl_d_exit`｜SH-056 `sh4.error_event_toast, sh4.error_toast_expires`。
  - 部分/缺失子条款逐一登记 → `WAVES/W4_shell_gaps.json`（14 项，SH-026/031/036/049 已按修复后状态更新）。
- **P1/P2**：chrome/shell 的 P1 多为未实现（遥测/LSP/MCP/语法高亮/主题库/插件等），本波按人类要求以 P0「功能 + 显示 + 反馈」为主，P1 不伪造。
- 全局口径：`build_coverage.py` 现**分离 BLOCKED/UNDECIDABLE 不再计入 covered**（口径修正，见 §六）。当前 P0 验证覆盖 **76/98**；shell 43 案、chrome 38 案（含基线）。

## 三、逐缺陷：根因(file:line) + 修法 + 红先证 + 证据

### F1 `ch.spinner_motion`（W0 遗留 #1：启动 spinner 静态）— RESOLVED

- 现象：启动加载态 `⠋ 连接桥服务 · 加载中…` 字形存在，1.6s 内帧 0 变化。
- 根因（修前）：`src/ui/layout.rs` `render_home` 调 `spinner(view.busy_since)`；启动未流式时 `busy_since=None` → `spinner(None)` 固定 `SPINNER[0]=⠋`。
- 修法：`ViewState` 增 `started_at: Instant`（默认 `Instant::now()`）；`render_home` 加载分支改 `spinner(Some(view.started_at))`，相位随 app 运行时间推进。
- 红先证：`cargo test loading_spinner_advances_red_first` —— `F42_SPINNER_RED=1` → 断言「必须仍是 ⠋」（反事实）失败；GREEN 通过。
- 证据：`.../w4_chrome_leaf_20261127_011159/chrome/b2/ch.spinner_motion/screen`（PASS；独立复核逐 100ms 采样得 `⠙→⠹→⠸→⠼→⠴→⠦`，非恒 ⠋）。

### F2 `ch.sidebar_toggle`（W0 遗留 #2：Ctrl-B 首次无效）— RESOLVED

- 现象：宽终端（默认自动显示侧栏）下第一次 Ctrl-B 无效，第二次才隐藏。
- 根因（修前）：`src/app.rs` `toggle_sidebar` 三元循环 `None→Some(true)→Some(false)`；`src/ui/layout.rs` 默认 `width>=100` 自动显示 → 首按 `Some(true)` 仍显示（no-op）。
- 修法：`ViewState::sidebar_effective(width)` 统一「override 或自动阈值且硬下限」；`toggle_sidebar` = `Some(!effective)`；`run_loop` 每帧记录 `last_width`。
- 红先证：`cargo test ctrl_b_toggles_sidebar_once_red_first` —— `F42_SIDEBAR_RED=1` → 「首按必须 no-op」失败；GREEN 通过（首按隐藏、再按显示）。
- 证据：`.../chrome/b2/ch.sidebar_toggle/screen`（PASS；独立复核终态 `会话 (` 消失）。

### F3 `/help` 内容补全 + 可滚动（SH-036 / 人类重点#7）— RESOLVED

- 现象（修前）：`/help` 仅列命令 usage，缺 leader/键位；高内容无滚动，超出截断。
- 根因：`src/app.rs help_text()` 只拼 `COMMAND_TABLE`；`src/ui/layout.rs render_modal` 只 `take(inner.height)` 无偏移。
- 修法：`help_text()` 增 leader/输入/视图/退出四段；`src/ui/modal.rs` 增 `scroll` + `scroll_up/down`；`render_modal` 按 `scroll` `skip(off).take(page)`（尾部夹取）；modal 打开时 Up/Down/PgUp/PgDn 滚动（Enter/Esc/空格仍关闭）。
- 红先证：`help_lists_leader_and_keys_red_first`（`F42_HELP_RED`）+ `modal_body_scrolls_red_first`（`F42_MODALSCROLL_RED`）—— RED 均失败，GREEN 通过。
- 证据：`.../shell/b6/sh4m.help_content`（5/5，含 `leader (Ctrl+X)`/`Ctrl-J`/`/retarget`；Esc 后消失）、`.../b6/sh4m.help_scroll`（3/3，PageDown 后见 `退出:`、`命令:` 滚出）。

### F4 Ctrl+Alt+K 全局键位表（SH-031）— RESOLVED（分组仍 GAP）

- 现象（修前）：无 Ctrl+Alt+K；仅 leader 前缀后的 which-key 面板。
- 根因：`src/ui/layout.rs handle_key` 无 Ctrl+Alt+K 分支；面板仅在 `leader_armed`.
- 修法：`ViewState.whichkey_pinned`；handle_key 在 Ctrl-K（删到行尾）**之前**拦截 Ctrl+Alt+K 切换；渲染条件 `leader_armed || whichkey_pinned`，标题按状态 `leader (Ctrl+X)` / `键位表 (Ctrl+Alt+K)`；Esc 关闭。
- 红先证：`ctrl_alt_k_toggles_whichkey_red_first`（`F42_WHICHKEY_RED`）—— RED 失败、GREEN 通过；MDLT 以 `send_raw ESC+0x0b`（ConPTY 上 Alt+Ctrl-K 的真实现）注入。
- 证据：`.../shell/b6/sh4m.whichkey_toggle`（4/4，`键位表 (Ctrl+Alt+K)`/`帮助`/`会话列表` 出现，再按消失）。
- 剩余：无按分类分组、未列全部可达键（复用 leader 条目）→ GAP。

### F5 Ctrl-D 空输入退出（SH-049）— RESOLVED（epilogue 仍 GAP）

- 修前：Ctrl-D 未绑定。
- 修法：`handle_key` `Ctrl-D` 仅当 composer 空时 `app.quit()`；有输入不退出、不吞字。
- 红先证：`ctrl_d_exits_when_empty_red_first`（`F42_CTRLD_RED`）—— RED 失败、GREEN 通过。
- 证据：`.../shell/b6/sh4m.ctrl_d_exit`（process_exited exit 0）。

### F6（非阻塞残留）Ctrl+Alt+K 关闭后 CJK 边框重绘残留 — 已登记，延后

- 现象：关闭键位表后，transcript/侧栏边框在 18–25 行左移 1–3 列（仅外观，不影响断言/功能）。
- 根因：ratatui `Clear` 覆盖含 CJK 宽字符的单元格后，增量 diff 留下 continuation-cell 偏移。
- 处置：尝试 `terminal.clear()` 全屏重绘——**回归** `sh.new_returns_home`（SH-010，`/new` 后残留旧 slash palette + toast 过期竞态），已**回退**。为避免 P0 回归，本波延后，登记为 accepted cosmetic residual（见 `defects.json` w4.whichkey_ctrl_alt_k.residual）。

## 四、`cargo test` 与回归

- 修前（W3 收口）：**196 passed / 0 failed**。
- 修后（W4）：**202 passed / 0 failed**（+6 单测：spinner / sidebar / help / modal-scroll / whichkey / ctrl-d），`cargo build --release` 成功；独立复核复跑一致。
- 六组红先证两跑：RED 均因反事实断言本身失败（非编译/噪声），GREEN 全通过（独立复核逐组复算一致）。
- 回归：chrome 基线 6/6、shell 基线 10/10、W1/W2/W3 关键案未破（chrome/shell 全量 formal 全绿）。

## 五、剩余项（诚实边界）

1. **chrome P0 未实现/部分（7）**：CH-010/014/019/020/024（missing，未造伪绿）、CH-052（platform_boundary，有 `desired_title` 单测）、CH-018（BLOCKED Phase2）。详见 `WAVES/W4_chrome_gaps.json`。
2. **shell P0 部分/缺失子条款（14）**：见 `WAVES/W4_shell_gaps.json`（SH-001 Provider 树、SH-002 500ms/3s 时序、SH-007 居中/宽 75、SH-009 路由表、SH-010 session.deleted 回 Home、SH-019 question mode、SH-024 undo/redo/选区、SH-026 Ctrl-Q/leader+q 守卫、SH-027 分类/键位 footer、SH-028 slashName/别名、SH-031 分组、SH-036 标题「Help」、SH-049 epilogue、SH-056 toast 去重/排队/忽略 aborted）。
3. **cosmetic residual**：F6 whichkey 关闭 CJK 边框重移（延后，见上）。
4. **平台边界**：ConPTY 不暴露 OS 窗口标题（CH-052 只能单测）；Ctrl+Alt+K 需 `send_raw ESC+0x0b` 注入（已实证可送达）。
5. **P1/P2**：chrome/shell 遥测/LSP/MCP/语法高亮/主题库/插件体系等未实现，未伪造。

## 六、方法/基建与口径修正（本波新增）

- 新增剧本：`recipes/chrome_w4_a.yaml`（18）、`chrome_w4_b.yaml`（11）、`shell_w4_a.yaml`（14）、`shell_w4_b.yaml`（15）、`shell_w4_c_mid.yaml`（4，中层修复后新增）；新增回放场景 `recipes/scenarios/ch_*.json`、`sh_*.json`（确定性 SSE 回放，不碰共享核/桥）。
- 正式跑器：`w4_chrome_adapter.py` / `w4_shell_adapter.py`（分批 ≤300s/批，唯一入口 adapter，`--mdlt-gate hard`，`--parallel 1 --no-window`）。
- **口径修正**：`build_coverage.py` 现把 `expected.status` 为 `BLOCKED*/UNDECIDABLE` 的 case **排除出 covered** 并单列脚注——修复「引用即计覆盖」的虚高（如 CH-018），使 chrome 真实验证覆盖 = 9/16。

## 七、下游 task_id（逐字）

| 节点 | 角色 | task_id | 产物 |
|---|---|---|---|
| W4 chrome 叶 | 叶 | `ses_de7643701ffedabrmEBlymjy6i` | `chrome_w4_a/b.yaml` + `scenarios/ch_*` + `W4_chrome_cases.json` + `W4_chrome_gaps.json` |
| W4 shell 叶 | 叶 | `ses_de763fc72ffeVxCncc3bgdOWBk` | `shell_w4_a/b.yaml` + `scenarios/sh_*` + `W4_shell_cases.json` + `W4_shell_gaps.json` |
| shell 叶内独立复核 | 叶 | `ses_de7579b82ffeLIBvYuyardy0ko` | 29/29 三方一致 + 5 候选 file:line 复核 |
| W4 独立复核 | 叶 | `ses_de73c54ddffeA3wwZ33aZCkpvu` | 六项对抗核对（cargo/红先证/聚合一致/W0 遗留/新增案/GAP 诚实） |

## 八、复算命令

```powershell
# cargo 单测（202）
cargo test                       # workdir: modules\模块16_TUI终端面
# 六组红先证（RED 应失败）
$env:F42_SPINNER_RED='1';        cargo test loading_spinner_advances_red_first
$env:F42_SIDEBAR_RED='1';        cargo test ctrl_b_toggles_sidebar_once_red_first
$env:F42_HELP_RED='1';           cargo test help_lists_leader_and_keys_red_first
$env:F42_MODALSCROLL_RED='1';    cargo test modal_body_scrolls_red_first
$env:F42_WHICHKEY_RED='1';       cargo test ctrl_alt_k_toggles_whichkey_red_first
$env:F42_CTRLD_RED='1';          cargo test ctrl_d_exits_when_empty_red_first
# 正式串（经 adapter；需 avail>=6144MB）
python test_reports\f42\mdlt\w4_chrome_adapter.py
python test_reports\f42\mdlt\w4_shell_adapter.py
# 覆盖矩阵
python test_reports\f42\mdlt\build_coverage.py
```

> 不越级宣称整体闭合：本波仅交付 chrome+shell 两域；最终验收归上级/人类。
