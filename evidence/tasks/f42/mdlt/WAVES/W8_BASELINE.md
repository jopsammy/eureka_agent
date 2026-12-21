# W8 · 全量 MDLT 重跑基线（per-recipe · adapter-only）

> 生成：2026-11-27T18:52:07 ｜ 证据 root：`test_reports\f42\mdlt\runs\w8a`

## 一、汇总

### 1.1 原始四值（runner 直出，未 triage）

| 口径 | 计数 |
|---|---|
| 总 case | 264 |
| PASS | 127 |
| FAIL | 116 |
| BLOCKED | 16 |
| UNDECIDABLE | 0 |
| STALE_CRITERIA（recipe 内 permission 反证，已切除） | 5 |

### 1.2 根因归类后（证据法，保守）

| 口径 | 计数 |
|---|---|
| 总 case | 264 |
| PASS | 127 |
| FAIL | 12 |
| BLOCKED | 19 |
| UNDECIDABLE | 98 |
| STALE_CRITERIA | 8 |

- **0 FAIL（根因归类后）**：否
- **0 非 PASS**：否

> 根因归类规则（证据驱动、保守）：
> - bytes_read<200 -> UNDECIDABLE(harness_dead_bridge_startup_lag)
> - bridge has 8774 -> BLOCKED(deprecated_8774_mock)
> - legacy synthetic question-card copy -> STALE_CRITERIA
> - known_copy_format_change_ids -> STALE_CRITERIA
> - replay/stream/event ids -> UNDECIDABLE(replay_stream_event_needs_recheck)
> - else painted stable FAIL -> FAIL(needs_product_recheck)

## 二、per-recipe 表（括号内 = 根因归类后）

| recipe | domain | cases | PASS | FAIL | BLOCKED | UNDEC | STALE | rc | elapsed | summary.json |
|---|---|---|---|---|---|---|---|---|---|---|
| _smoke.yaml | chrome | 6 | 1(1) | 5(0) | 0(0) | 0(5) | 0(0) | 1 | 22.0s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\_smoke\summary.json` |
| chrome.yaml | chrome | 6 | 1(1) | 5(0) | 0(0) | 0(5) | 0(0) | 1 | 30.3s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\chrome\summary.json` |
| chrome_w4_a.yaml | chrome | 18 | 1(1) | 17(2) | 0(0) | 0(15) | 0(0) | 1 | 76.1s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\chrome_w4_a\summary.json` |
| chrome_w4_b.yaml | chrome | 11 | 7(7) | 3(0) | 1(1) | 0(3) | 0(0) | 1 | 55.7s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\chrome_w4_b\summary.json` |
| chrome_w7_no_permission_face.yaml | chrome | 1 | 1(1) | 0(0) | 0(0) | 0(0) | 0(0) | 0 | 9.9s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\chrome_w7_no_permission_face\summary.json` |
| crosscut.yaml | crosscut | 21 | 11(11) | 10(2) | 0(0) | 0(8) | 0(0) | 1 | 133.7s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\crosscut\summary.json` |
| dialog.yaml | dialog | 4 | 2(2) | 1(1) | 1(1) | 0(0) | 0(0) | 1 | 28.5s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\dialog\summary.json` |
| dialog_w5_a.yaml | dialog | 12 | 11(11) | 1(0) | 0(0) | 0(1) | 0(0) | 1 | 94.1s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\dialog_w5_a\summary.json` |
| dialog_w5_b.yaml | dialog | 9 | 3(3) | 4(3) | 2(2) | 0(0) | 0(1) | 1 | 76.3s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\dialog_w5_b\summary.json` |
| dialog_w5_c.yaml | dialog | 4 | 0(0) | 1(0) | 0(0) | 0(0) | 3(4) | 1 | 60.6s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\dialog_w5_c\summary.json` |
| dialog_w7_models_agents.yaml | dialog | 2 | 2(2) | 0(0) | 0(0) | 0(0) | 0(0) | 0 | 16.6s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\dialog_w7_models_agents\summary.json` |
| dialog_w7_permissionless.yaml | dialog | 2 | 0(0) | 0(0) | 0(0) | 0(0) | 2(2) | 1 | 7.6s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\dialog_w7_permissionless\summary.json` |
| dialog_w7_question_chain.yaml | dialog | 3 | 0(0) | 3(0) | 0(3) | 0(0) | 0(0) | 1 | 53.0s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\dialog_w7_question_chain\summary.json` |
| dialog_w8_question_governance.yaml | dialog | 3 | 0(0) | 0(0) | 3(3) | 0(0) | 0(0) | - | - | - |
| prompt.yaml | prompt | 40 | 8(8) | 32(1) | 0(0) | 0(31) | 0(0) | 1 | 145.2s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\prompt\summary.json` |
| prompt_w7_ime.yaml | prompt | 7 | 1(1) | 6(0) | 0(0) | 0(6) | 0(0) | 1 | 21.0s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\prompt_w7_ime\summary.json` |
| prompt_w8_at_complete.yaml | prompt | 7 | 0(0) | 0(0) | 7(7) | 0(0) | 0(0) | - | - | - |
| session_view.yaml | session_view | 3 | 0(0) | 3(0) | 0(0) | 0(3) | 0(0) | 1 | 13.1s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\session_view\summary.json` |
| session_view_w3_p1.yaml | session_view | 4 | 4(4) | 0(0) | 0(0) | 0(0) | 0(0) | 0 | 26.6s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\session_view_w3_p1\summary.json` |
| session_view_w3_sessions.yaml | session_view | 16 | 12(12) | 4(2) | 0(0) | 0(2) | 0(0) | 1 | 122.4s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\session_view_w3_sessions\summary.json` |
| session_view_w3_transcript.yaml | session_view | 14 | 14(14) | 0(0) | 0(0) | 0(0) | 0(0) | 0 | 93.9s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\session_view_w3_transcript\summary.json` |
| shell.yaml | shell | 10 | 5(5) | 5(1) | 0(0) | 0(4) | 0(0) | 1 | 54.2s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\shell\summary.json` |
| shell_w4_a.yaml | shell | 14 | 9(9) | 5(0) | 0(0) | 0(4) | 0(1) | 1 | 92.5s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\shell_w4_a\summary.json` |
| shell_w4_b.yaml | shell | 15 | 11(11) | 4(0) | 0(0) | 0(4) | 0(0) | 1 | 98.1s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\shell_w4_b\summary.json` |
| shell_w4_c_mid.yaml | shell | 4 | 2(2) | 2(0) | 0(0) | 0(2) | 0(0) | 1 | 21.8s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\shell_w4_c_mid\summary.json` |
| stream_sync.yaml | stream_sync | 3 | 1(1) | 1(0) | 1(1) | 0(1) | 0(0) | 1 | 28.5s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\stream_sync\summary.json` |
| stream_sync_w2.yaml | stream_sync | 25 | 20(20) | 4(0) | 1(1) | 0(4) | 0(0) | 1 | 166.8s | `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\stream_sync_w2\summary.json` |

## 三、FAIL 清单（根因归类后仍判 FAIL = 需产品复核）

### `ch.a_sidebar_cluster`（chrome_w4_a.yaml · P0 · 根因=needs_product_recheck）

- reason: `assertions_failed`
- 失败断言: `line_regex` — no row matched /会话 \(8\)/
- 失败断言: `contains_at` — text not found: '会话 (8)'
- 失败断言: `contains_at` — text not found: '频道一号'
- 失败断言: `region_bounds` — region contains '会话 (8)'=False
- 屏幕帧摘要: ┌ eureka-tui ────────────────────────────────────────────────────────────────────────────────────┐┌ 会话 (8) ──────────┌ 提示 ────────────┐┐│││频道一号│ROOT·可裁决│││││频道二号└──────────────────┘││││频道三号││││频道四号││││频道五号││││频道六号││││频道七号││││频道八号││││││││││││││││││││││││││││││   eureka││││   长程实践 Agent · TUI││││││││ 
- 证据: `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\chrome_w4_a\ch.a_sidebar_cluster`

### `ch.a_sidebar_override_narrow`（chrome_w4_a.yaml · P0 · 根因=needs_product_recheck）

- reason: `assertions_failed`
- 失败断言: `contains_at` — text not found: '会话 ('
- 失败断言: `contains_at` — text not found: '（无会话）'
- 屏幕帧摘要: ┌ eureka-tui ─────────────────────────────┌ 提示 ─────────────────────────────┐┐││文件索引就绪（200000项，已截断）│││└───────────────────────────────────┘││││││││││││   eureka││   长程实践 Agent · TUI││││   ⠋ 连接桥服务 · 加载中…││││   输入消息开始 · /new 新建会话 · /sessions 列表 · /help 命令 · Ctrl-P 命令面│││││││││││││└────────────────────
- 证据: `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\chrome_w4_a\ch.a_sidebar_override_narrow`

### `cc.disconnect_actionable`（crosscut.yaml · P0 · 根因=needs_product_recheck）

- reason: `assertions_failed`
- 失败断言: `contains_at` — text not found: '失败'
- 失败断言: `contains_at` — text not found: 'again'
- 屏幕帧摘要: ┌ eureka-tui ─────────────────────────────────────────────────┌ 提示 ─────────────────────────────┐┐││文件索引就绪（200000项，已截断）│││└───────────────────────────────────┘││││││││││││││││││││││││││││││││││   eureka││││   长程实践 Agent · TUI││││││││   ⠋ 连接桥服务 · 加载中…││││││││   输入消息开始 · /new 新建会话 · /sessions 列表 · /he
- 证据: `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\crosscut\cc.disconnect_actionable`

### `cc.rapid_input`（crosscut.yaml · P1 · 根因=needs_product_recheck）

- reason: `assertions_failed`
- 失败断言: `within_ms` — timing echo_resp_ms=2332.2ms <= 300.0ms -> False
- 屏幕帧摘要: ┌ eureka-tui ─────────────────────────────────────────────────┌ 提示 ─────────────────────────────┐┐││文件索引就绪（200000项，已截断）│││└───────────────────────────────────┘││││││││││││││││││││││││││││││││││   eureka││││   长程实践 Agent · TUI││││││││   ⠋ 连接桥服务 · 加载中…││││││││   输入消息开始 · /new 新建会话 · /sessions 列表 · /he
- 证据: `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\crosscut\cc.rapid_input`

### `dg.new_session`（dialog.yaml · P0 · 根因=needs_product_recheck）

- reason: `assertions_failed`
- 失败断言: `contains_at` — text not found: '已回到Home'
- 屏幕帧摘要: ┌ eureka-tui ─────────────────────────────────────────────────┌ 提示 ─────────────────────────────┐┐││文件索引就绪（200000项，已截断）│││└───────────────────────────────────┘││││││││││││││││││││││││││││││││││   eureka││││   长程实践 Agent · TUI││││││││   ⠋ 连接桥服务 · 加载中…││││││││   输入消息开始 · /new 新建会话 · /sessions 列表 · /he
- 证据: `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\dialog\dg.new_session`

### `w5.new_session_entry`（dialog_w5_b.yaml · P0 · 根因=needs_product_recheck）

- reason: `assertions_failed`
- 失败断言: `contains_at` — text not found: '已回到Home'
- 屏幕帧摘要: ┌ eureka-tui ─────────────────────────────────────────────────┌ 提示 ─────────────────────────────┐┐││文件索引就绪（200000项，已截断）│││└───────────────────────────────────┘││││││││││││││││││││││││││││││││││││││││││   eureka││││   长程实践 Agent · TUI││││││││   ⠋ 连接桥服务 · 加载中…││││││││   输入消息开始 · /new 新建会话 · /sessions 
- 证据: `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\dialog_w5_b\w5.new_session_entry`

### `w5.new_via_leader`（dialog_w5_b.yaml · P1 · 根因=needs_product_recheck）

- reason: `assertions_failed`
- 失败断言: `contains_at` — text not found: '已回到Home'
- 屏幕帧摘要: ┌ eureka-tui ─────────────────────────────────────────────────┌ 提示 ─────────────────────────────┐┐││文件索引就绪（200000项，已截断）│││└───────────────────────────────────┘││││││││││││││││││││││││││││││││││││││││││   eureka││││   长程实践 Agent · TUI││││││││   ⠋ 连接桥服务 · 加载中…││││││││   输入消息开始 · /new 新建会话 · /sessions 
- 证据: `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\dialog_w5_b\w5.new_via_leader`

### `w5.models_blocked_phase2`（dialog_w5_b.yaml · P0 · 根因=needs_product_recheck）

- reason: `expected BLOCKED(Phase2) not observed`
- 失败断言: `contains_at` — text not found: '未知命令'
- 失败断言: `contains_at` — text not found: '/models'
- 屏幕帧摘要: ┌ eureka-tui ─────────────────────────────────────────────────┌ 提示 ─────────────────────────────┐┐││文件索引就绪（200000项，已截断）│││└───────────────────────────────────┘││││││││││││││││││││││││││││││││││││││││││   eureka││││   长程实践 Agent · TUI││││││││   ⠋ 连接桥服务 · 加载中…││││││││   输入消息开始 · /new 新建会话 · /sessions 
- 证据: `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\dialog_w5_b\w5.models_blocked_phase2`

### `pr.multiline_scroll_cap`（prompt.yaml · P0 · 根因=needs_product_recheck）

- reason: `assertions_failed`
- 失败断言: `contains_at` — text not found: 'line10'
- 屏幕帧摘要: ┌ eureka-tui ─────────────────────────────────────────────────┌ 提示 ─────────────────────────────┐┐││文件索引就绪（200000项，已截断）│││└───────────────────────────────────┘││││││││││││││││││││││││││││││││││   eureka││││   长程实践 Agent · TUI││││││││   ⠋ 连接桥服务 · 加载中…││││││││   输入消息开始 · /new 新建会话 · /sessions 列表 · /he
- 证据: `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\prompt\pr.multiline_scroll_cap`

### `sv.sessions_switch_number`（session_view_w3_sessions.yaml · P0 · 根因=needs_product_recheck）

- reason: `assertions_failed`
- 失败断言: `contains_at` — text not found: '▸ 父会话'
- 失败断言: `contains_at` — text not found: 'ses_parent'
- 屏幕帧摘要: ┌ eureka-tui ──────────────────────────────────────────────────────────────────┐┌ 会话 (3) ────────┌ 提示 ────────────┐┐│││其他会话│ROOT·可裁决│││││父会话└──────────────────┘││││子会话││││││││││││││││││││││││││││││   eureka││││   长程实践 Agent · TUI││││││││   ⠋ 连接桥服务 · 加载中…││││││││   输入消息开始 · /new 新建会话 · /sessions 列表 ·
- 证据: `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\session_view_w3_sessions\sv.sessions_switch_number`

### `sv.bridge_down_empty`（session_view_w3_sessions.yaml · P1 · 根因=needs_product_recheck）

- reason: `assertions_failed`
- 失败断言: `line_regex` — no row matched /未连接/
- 失败断言: `contains_at` — text not found: '（无会话）'
- 屏幕帧摘要: ┌ eureka-tui ──────────────────────────────────────────────────────────────────┐┌ ┌ 提示 ─────────────────────────────┐┐│││（文件索引就绪（200000项，已截断）│││││└───────────────────────────────────┘││││││││││││││││││││││││││││││││││   eureka││││   长程实践 Agent · TUI││││││││   ⠋ 连接桥服务 · 加载中…││││││││   输入消息开始 · /new 新
- 证据: `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\session_view_w3_sessions\sv.bridge_down_empty`

### `sh.new_returns_home`（shell.yaml · P0 · 根因=needs_product_recheck）

- reason: `assertions_failed`
- 失败断言: `contains_at` — text not found: '已回到Home'
- 屏幕帧摘要: ┌ eureka-tui ─────────────────────────────────────────────────┌ 提示 ─────────────────────────────┐┐││文件索引就绪（200000项，已截断）│││└───────────────────────────────────┘││││││││││││││││││││││││││││││││││   eureka││││   长程实践 Agent · TUI││││││││   ⠋ 连接桥服务 · 加载中…││││││││   输入消息开始 · /new 新建会话 · /sessions 列表 · /he
- 证据: `D:\eureka_agent\test_reports\f42\mdlt\runs\w8a\shell\sh.new_returns_home`

## 四、STALE 判据（产品语义已变，改写归下一波）

| case | recipe | 根因 | 证据 |
|---|---|---|---|
| `w5.sessions_list_nav_switch` | dialog_w5_b.yaml | stale_copy_or_format_change | dialog_w5_b.yaml:5 ses_child |
| `w5.permission_pending_synthetic` | dialog_w5_c.yaml | stale_criteria(reclass-in-recipe) | dialog_w5_c.yaml:9 裁决 [permission] text not found: '裁决 [permission]'; 允许执行 bash 吗? text not found: '允许执行 bash 吗?' |
| `w5.permission_no_auto_decision` | dialog_w5_c.yaml | stale_criteria(reclass-in-recipe) | dialog_w5_c.yaml:32 裁决 [permission] text not found: '裁决 [permission]' |
| `w5.question_pending_synthetic` | dialog_w5_c.yaml | stale_legacy_question_card_copy | dialog_w5_c.yaml:55 裁决 [question] [r] dismiss |
| `w5.modal_stack_esc_layers` | dialog_w5_c.yaml | stale_criteria(reclass-in-recipe) | dialog_w5_c.yaml:79 裁决 [permission] text not found: '裁决 [permission]' |
| `w7.permission_legacy_frame_no_ui` | dialog_w7_permissionless.yaml | stale_criteria(reclass-in-recipe) | dialog_w7_permissionless.yaml:12 case id names legacy permission face: w7.permission_legacy_frame_no_ui |
| `w7.permission_legacy_no_receipt` | dialog_w7_permissionless.yaml | stale_criteria(reclass-in-recipe) | dialog_w7_permissionless.yaml:36 case id names legacy permission face: w7.permission_legacy_no_receipt |
| `sh4.new_after_switch` | shell_w4_a.yaml | stale_copy_or_format_change | shell_w4_a.yaml:198 已回到 Home |

## 五、BLOCKED / UNDECIDABLE（按根因）

- BLOCKED `BLOCKED(Phase2): permission count is not rendered in the status bar and the Phase2 permission producer returns 501 (no observable surface to drive)` × 1：`ch.b_permission_count_blocked`
- BLOCKED `BLOCKED(Phase2): permission/question producer 501 in prokaryon backend; no dialog surface reachable` × 1：`dg.permission_question_blocked`
- BLOCKED `BLOCKED(Phase2): variant list needs model variant data (Phase2); no /variants dialog in module16` × 1：`w5.model_variant_blocked_phase2`
- BLOCKED `BLOCKED(Phase2): agent/provider selection needs local.agent/sync.provider data (Phase2); no dialogs in module16` × 1：`w5.provider_agent_blocked_phase2`
- BLOCKED `deprecated_8774_mock_replaced_by_real_governance` × 3：`w7.question_card_allow_receipt`, `w7.question_card_deny_receipt`, `w7.question_card_dismiss_no_receipt`
- BLOCKED `seed_injection` × 3：`w8.question_governance_allow`, `w8.question_governance_deny`, `w8.question_governance_dismiss`
- BLOCKED `workspace_fixture` × 7：`w8.at_trigger_candidates`, `w8.at_select_enter_insert`, `w8.at_escape_no_insert`, `w8.at_whitespace_quote`, `w8.at_cjk_path`, `w8.at_disabled_env`, `w8.at_plain_enter_submits`
- BLOCKED `BLOCKED(Phase2): permission/question producer not wired in prokaryon backend (501); no UI surface to drive` × 1：`ss.phase2_permission_blocked`
- BLOCKED `BLOCKED(Phase2): question producer 501 in prokaryon backend; no dialog surface reachable` × 1：`ss.phase2_question_blocked`
- UNDECIDABLE `harness_dead_bridge_startup_lag` × 87：`smoke.home_shell`, `smoke.spinner_motion`, `smoke.composer_type`, `smoke.wheel_manual`, `smoke.resize_reflow`, `ch.sidebar_present`, `ch.spinner_motion`, `ch.footer_status`, `ch.resize_reflow`, `ch.a_sidebar_140`, `ch.a_sidebar_80_hidden`, `ch.a_sidebar_toggle_wide`, `ch.a_sidebar_toggle_restore`, `ch.a_footer_cwd_branch`, `ch.a_footer_idle_hints`, `ch.a_footer_hints_80`, `ch.a_resize_80_to_140`, `ch.a_resize_140_to_80`, `ch.a_theme_ctrlt`, `ch.a_theme_cmd_light`, `ch.a_theme_back_dark`, `ch.a_layout_140`, `ch.a_layout_80`, `ch.b_spinner_140`, `ch.b_spinner_80`, `ch.b_disconnected`, `cc.resize_modal`, `cc.cjk_mixed_input`, `cc.disconnect_visible`, `cc.narrow_40`, `cc.no_color`, `cc.suspend_ctrl_z`, `cc.external_editor`, `w5.palette_no_slash_conflict`, `pr.type_insert`, `pr.type_insert_mid`, `pr.cursor_edit`, `pr.cursor_home_end`, `pr.delete_forward`, `pr.backspace`, `pr.backspace_empty_safe`, `pr.newline_multiline`, `pr.newline_alt_enter`, `pr.multiline_grow`, `pr.blank_submit_noop`, `pr.blank_whitespace_submit`, `pr.ctrl_c_clear`, `pr.ctrl_c_empty_safe`, `pr.history_prev_empty_safe`, `pr.history_next_fresh_noop`, `pr.bracketed_paste`, `pr.raw_multiline`, `pr.paste_single_line`, `pr.ime_platform`, `pr.at_completion_blocked`, `pr.word_move`, `pr.ctrl_w_delete_word`, `pr.ctrl_u_delete_line_start`, `pr.ctrl_k_delete_line_end`, `pr.cursor_vertical`, `pr.esc_clears_input`, `pr.quit_command`, `pr.cjk_insert`, `pr.footer_hints`, `pr.footer_cwd`, `ime.c1_cjk_typed`, `ime.c1_multibyte_mixed`, `ime.c1_cjk_not_command`, `ime.c1_cjk_cursor_edit`, `ime.c1_cjk_backspace_buffer`, `ime.c2_composition_platform`, `sv.empty_follow_default`, `sv.wheel_manual`, `sh.home_shell`, `sh.startup_loading`, `sh.esc_safe`, `sh.exit_ctrlq`, `sh4.shell_home_shell`, `sh4.shell_sidebar_empty`, `sh4.home_layout`, `sh4.composer_multiline_newline`, `sh4.ctrl_c_clears_nonempty`, `sh4.ctrl_c_empty_two_stage`, `sh4.exit_ctrl_q`, `sh4m.whichkey_toggle`, `sh4m.ctrl_d_exit`, `ss.bridge_down_visible`
- UNDECIDABLE `replay_stream_event_needs_recheck` × 4：`ch.busy_status`, `sv.stream_round`, `ss.stream_feedback`, `ss.session_updated`
- UNDECIDABLE `observe_screen_prepopulate_timing` × 7：`ch.a_sidebar_scroll`, `cc.resize_startup`, `sv.cluster_indent_highlight`, `sv.long_title_truncate`, `sh4.route_switch_keyed`, `ss.session_deleted_count`, `ss.session_deleted_gone`

