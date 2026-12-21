# f42 TUI MDLT · 基线结果（BASELINE_RESULTS）

> W0 验证基建中层 · 2026-11-26 · 只测不改（module16 只读）。
> 正式入口 = `test_reports/_harness/test_entry_adapter.py`（`--mdlt-gate hard`，逐域 manifest）；
> 用例执行体 = `harness/runner.py`（脚本内部 headless ConPTY）；证据目录 run-scoped。
> 证据根：`test_reports/f42/mdlt/runs/adapter_baseline_20261126_203703`

## 一、总览（四值）

| PASS | FAIL | BLOCKED | UNDECIDABLE | 合计 |
|---|---|---|---|---|
| 28 | 4 | 2 | 0 | 34 |

> 说明：BLOCKED 两项 = Phase2 数据依赖（permission/question 生产 501），按预期阻塞，**未伪绿**。

## 二、逐域

| 域 | recipe | adapter rc | PASS | FAIL | BLOCKED | UNDECIDABLE |
|---|---|---|---|---|---|---|
| shell | `f42_tui_shell` | 0 | 10 | 0 | 0 | 0 |
| session_view | `f42_tui_session_view` | 0 | 3 | 0 | 0 | 0 |
| stream_sync | `f42_tui_stream_sync` | 1 | 2 | 0 | 1 | 0 |
| prompt | `f42_tui_prompt` | 1 | 6 | 2 | 0 | 0 |
| dialog | `f42_tui_dialog` | 1 | 3 | 0 | 1 | 0 |
| chrome | `f42_tui_chrome` | 1 | 4 | 2 | 0 | 0 |

## 三、逐案

| case | 域 | 优先级 | semantic_ids | 四值 | 断言 |
|---|---|---|---|---|---|
| `sh.home_shell` | shell | P0 | SH-001,SH-007 | **PASS** | 6/6 |
| `sh.startup_loading` | shell | P0 | SH-002 | **PASS** | 2/2 |
| `sh.help_dialog` | shell | P0 | SH-036,SH-028 | **PASS** | 5/5 |
| `sh.new_returns_home` | shell | P0 | SH-010,DG-098 | **PASS** | 2/2 |
| `sh.command_palette` | shell | P0 | SH-027 | **PASS** | 3/3 |
| `sh.leader_sequence` | shell | P0 | SH-020 | **PASS** | 3/3 |
| `sh.slash_completion` | shell | P0 | SH-028,PR-056 | **PASS** | 2/2 |
| `sh.esc_safe` | shell | P0 | SH-026,SH-024 | **PASS** | 2/2 |
| `sh.exit_ctrlq` | shell | P0 | SH-049 | **PASS** | 1/1 |
| `sh.error_toast` | shell | P0 | SH-056 | **PASS** | 2/2 |
| `sv.empty_follow_default` | session_view | P0 | SV-072,SV-003,SV-047 | **PASS** | 2/2 |
| `sv.wheel_manual` | session_view | P0 | SV-055,SV-060 | **PASS** | 2/2 |
| `sv.stream_round` | session_view | P0 | SV-018,SV-019,SV-020,SV-006,SV-048 | **PASS** | 4/4 |
| `ss.connected` | stream_sync | P0 | SS-001,SS-003 | **PASS** | 2/2 |
| `ss.stream_feedback` | stream_sync | P0 | SS-028,SS-032,SS-033,SS-034 | **PASS** | 3/3 |
| `ss.phase2_permission_blocked` | stream_sync | P0 | SS-053,SS-055,DG-040,DG-041,DG-050 | **BLOCKED** | 1/1 |
| `pr.type_insert` | prompt | P0 | PR-002,PR-001,SH-024 | **PASS** | 2/2 |
| `pr.cursor_edit` | prompt | P0 | PR-003,PR-006 | **PASS** | 1/1 |
| `pr.backspace` | prompt | P0 | PR-005 | **PASS** | 2/2 |
| `pr.ctrl_c_clear` | prompt | P0 | PR-015 | **PASS** | 2/2 |
| `pr.ctrl_c_empty_safe` | prompt | P0 | PR-015,SH-026 | **PASS** | 2/2 |
| `pr.blank_submit_noop` | prompt | P0 | PR-011,PR-008 | **PASS** | 2/2 |
| `pr.newline_multiline` | prompt | P0 | PR-007,PR-001 | **FAIL** | 2/3 |
| `pr.bracketed_paste` | prompt | P0 | PR-043 | **FAIL** | 2/3 |
| `dg.err_toast` | dialog | P0 | DG-070,SH-056 | **PASS** | 2/2 |
| `dg.new_session` | dialog | P0 | DG-098 | **PASS** | 1/1 |
| `dg.sessions_list` | dialog | P0 | DG-090,DG-092 | **PASS** | 2/2 |
| `dg.permission_question_blocked` | dialog | P0 | DG-040,DG-041,DG-050 | **BLOCKED** | 1/1 |
| `ch.sidebar_present` | chrome | P0 | CH-001,CH-002,CH-006 | **PASS** | 4/4 |
| `ch.spinner_motion` | chrome | P0 | EC-025,SH-002 | **FAIL** | 1/2 |
| `ch.footer_status` | chrome | P0 | CH-017,CH-025 | **PASS** | 4/4 |
| `ch.sidebar_toggle` | chrome | P0 | CH-003 | **FAIL** | 0/1 |
| `ch.resize_reflow` | chrome | P0 | CH-057 | **PASS** | 3/3 |
| `ch.busy_status` | chrome | P0 | CH-026 | **PASS** | 3/3 |

## 四、FAIL / BLOCKED 最小复现

### `ss.phase2_permission_blocked` — BLOCKED

- 域：stream_sync｜semantic_ids：SS-053, SS-055, DG-040, DG-041, DG-050
- 失败断言：(预期阻塞)
- 最小复现：
  - 当前 prokaryon 后端 permission/question 生产者 501
  - 无 UI 面可驱动 → BLOCKED(Phase2)，不得判 PASS
- 复算命令：`python test_reports/f42/mdlt/harness/runner.py --cases test_reports/f42/mdlt/recipes/stream_sync.yaml --case-id ss.phase2_permission_blocked --out test_reports/f42/mdlt/runs/dbg_ss_phase2_permission_blocked --deadline-s 80`
- 截屏：`test_reports/f42/mdlt/runs/adapter_baseline_20261126_203703/stream_sync/ss.phase2_permission_blocked/screen`

### `pr.newline_multiline` — FAIL

- 域：prompt｜semantic_ids：PR-007, PR-001
- 失败断言：contains_at :: text not found: 'line2'
- 最小复现：
  - spawn dead bridge 100x30
  - send_text 'line1'
  - send_key Ctrl-J
  - send_text 'line2'
  - 期望 composer 出现 line1+line2（换行）；实际 composer 仅 'line1' 且 line2 被吞
- 复算命令：`python test_reports/f42/mdlt/harness/runner.py --cases test_reports/f42/mdlt/recipes/prompt.yaml --case-id pr.newline_multiline --out test_reports/f42/mdlt/runs/dbg_pr_newline_multiline --deadline-s 80`
- 候选归属（**候选**，只读静态定位）：`modules/模块16_TUI终端面/src/ui/layout.rs / composer.rs` `Ctrl-J = 0x0a(LF) 与 Enter 同族；composer 未换行且后续键入被吞`
- 归因说明：真实 FAIL（真终端也发 0x0a）；但归因落 LF/Enter 混叠，不能直接断言源码换行处理器有 bug
- 截屏：`test_reports/f42/mdlt/runs/adapter_baseline_20261126_203703/prompt/pr.newline_multiline/screen`

### `pr.bracketed_paste` — FAIL

- 域：prompt｜semantic_ids：PR-043
- 失败断言：contains_at :: text not found: 'PASTE2'
- 最小复现：
  - spawn dead bridge
  - send_bracketed_paste 'PASTE1\nPASTE2'
  - 期望两行均进 composer；实际仅 PASTE1，第二行丢失（未 EnableBracketedPaste，run_loop 只处理 Key）
- 复算命令：`python test_reports/f42/mdlt/harness/runner.py --cases test_reports/f42/mdlt/recipes/prompt.yaml --case-id pr.bracketed_paste --out test_reports/f42/mdlt/runs/dbg_pr_bracketed_paste --deadline-s 80`
- 候选归属（**候选**，只读静态定位）：`modules/模块16_TUI终端面/src/ui/layout.rs` `layout.rs:726/812-817 EnableBracketedPaste + Event::Paste→on_paste；疑 ConPTY 内嵌 LF 翻译截断`
- 归因说明：源码已接 bracketed paste；端到端丢第二行疑为 ConPTY LF 刺激保真，需追加判别（单行 paste vs 含 \n）
- 截屏：`test_reports/f42/mdlt/runs/adapter_baseline_20261126_203703/prompt/pr.bracketed_paste/screen`

### `dg.permission_question_blocked` — BLOCKED

- 域：dialog｜semantic_ids：DG-040, DG-041, DG-050
- 失败断言：(预期阻塞)
- 最小复现：
  - 同上：permission/question 数据面未接线（Phase2）
  - 无对话框可触发 → BLOCKED(Phase2)
- 复算命令：`python test_reports/f42/mdlt/harness/runner.py --cases test_reports/f42/mdlt/recipes/dialog.yaml --case-id dg.permission_question_blocked --out test_reports/f42/mdlt/runs/dbg_dg_permission_question_blocked --deadline-s 80`
- 截屏：`test_reports/f42/mdlt/runs/adapter_baseline_20261126_203703/dialog/dg.permission_question_blocked/screen`

### `ch.spinner_motion` — FAIL

- 域：chrome｜semantic_ids：EC-025, SH-002
- 失败断言：sampled_change :: change_count=0 (min 2) over 13 samples
- 最小复现：
  - spawn dead bridge，startup 600ms
  - observe sample_ms=1600 interval=120
  - 期望加载 spinner 帧推进（change_count>=2）；实际 13 帧唯一 hash=1，change_count=0
- 复算命令：`python test_reports/f42/mdlt/harness/runner.py --cases test_reports/f42/mdlt/recipes/chrome.yaml --case-id ch.spinner_motion --out test_reports/f42/mdlt/runs/dbg_ch_spinner_motion --deadline-s 80`
- 候选归属（**候选**，只读静态定位）：`modules/模块16_TUI终端面/src/ui/layout.rs` `layout.rs:240 spinner(view.busy_since); layout.rs:481-484 spinner(None)=⠋; 主循环 773-800`
- 归因说明：初始连接 busy_since=None → spinner 恒 ⠋ 静态（已独立复核确证）
- 截屏：`test_reports/f42/mdlt/runs/adapter_baseline_20261126_203703/chrome/ch.spinner_motion/screen`

### `ch.sidebar_toggle` — FAIL

- 域：chrome｜semantic_ids：CH-003
- 失败断言：not_contains :: unexpected text '会话 ('
- 最小复现：
  - spawn dead bridge（侧栏在）
  - send_key Ctrl-B
  - 期望一次 Ctrl-B 即隐藏侧栏；实际第一次无效，第二次才隐藏
- 复算命令：`python test_reports/f42/mdlt/harness/runner.py --cases test_reports/f42/mdlt/recipes/chrome.yaml --case-id ch.sidebar_toggle --out test_reports/f42/mdlt/runs/dbg_ch_sidebar_toggle --deadline-s 80`
- 候选归属（**候选**，只读静态定位）：`modules/模块16_TUI终端面/src/app.rs + ui/layout.rs` `app.rs:439-445 toggle_sidebar(None→Some(true)→Some(false)); layout.rs:125-128 默认 width>=100 显示`
- 归因说明：默认态按一次 = Some(true) 仍显示 → 单次 Ctrl-B no-op（已独立复核确证）
- 截屏：`test_reports/f42/mdlt/runs/adapter_baseline_20261126_203703/chrome/ch.sidebar_toggle/screen`
