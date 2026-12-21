# f42 TUI MDLT · 覆盖矩阵（COVERAGE）

> 自动生成：`test_reports/f42/mdlt/build_coverage.py`（源 = inventory.json + recipes/*.yaml）。
> 覆盖判据：case 的 `semantic_ids[]` 含该 item。缺口**显式列出**，不静默。

## 一、逐域统计（item 覆盖 / case 数）

| 域 | 条目 | P0 | P1 | P2 | P0 已覆盖 | P0 覆盖% | case 数 |
|---|---|---|---|---|---|---|---|
| shell | 80 | 15 | 37 | 28 | 15 | 100% | 43 |
| session-view | 88 | 22 | 51 | 15 | 21 | 95% | 38 |
| stream-sync | 74 | 22 | 35 | 17 | 15 | 68% | 28 |
| prompt | 102 | 15 | 52 | 35 | 13 | 87% | 41 |
| dialog | 93 | 8 | 47 | 38 | 7 | 88% | 30 |
| chrome | 74 | 16 | 24 | 34 | 10 | 62% | 39 |
| **合计** | **511** | **98** | | | **81** | **83%** | **239** |

> **BLOCKED/UNDECIDABLE cases (NOT counted as covered)**:
> - `CH-018` -> `ch.b_permission_count_blocked`
> - `DG-040` -> `dg.permission_question_blocked, ss.phase2_permission_blocked`
> - `DG-041` -> `dg.permission_question_blocked, ss.phase2_permission_blocked`
> - `DG-050` -> `dg.permission_question_blocked, ss.phase2_permission_blocked`
> - `DG-110` -> `w5.provider_agent_blocked_phase2`
> - `DG-120` -> `w5.model_variant_blocked_phase2, w5.models_blocked_phase2`
> - `DG-130` -> `w5.model_variant_blocked_phase2`
> - `DG-140` -> `w5.provider_agent_blocked_phase2`
> - `PR-052` -> `pr.ime_platform`
> - `PR-057` -> `pr.at_completion_blocked`
> - `SS-053` -> `ss.phase2_permission_blocked, ss.phase2_question_blocked`
> - `SS-055` -> `ss.phase2_permission_blocked, ss.phase2_question_blocked`

## 二、P0 逐项 → case（已覆盖）

### shell

- **已覆盖 (15/15)**：
  - `SH-001` — 启动挂载完整 Provider 树并渲染 App 外壳 → `sh.home_shell, sh4.shell_home_shell, sh4.shell_sidebar_empty, smoke.home_shell`
  - `SH-002` — 启动加载态：底部居中 spinner + 文案；未就绪 500ms 后才出现，就绪后最多保持 3 → `ch.b_spinner_140, ch.b_spinner_80, ch.spinner_motion, sh.startup_loading, sh4.startup_connected_real, sh4.startup_spinner_motion`
  - `SH-007` — Home 布局：居中 Logo + 输入 Prompt + home footer 槽 + To → `sh.home_shell, sh4.home_layout, sh4.home_toast`
  - `SH-009` — 路由进入会话：route=session 渲染 Session，按 sessionID keye → `sh4.route_stream_render, sh4.route_switch_keyed`
  - `SH-010` — 返回 Home：session.new 或当前会话被删或清空 → `sh.new_returns_home, sh4.new_after_switch, sh4.new_returns_home`
  - `SH-019` — base 模式绑定仅 base 生效；无 mode 绑定在 modal/autocomplete → `sh4.modal_captures_input, sh4.palette_captures_input, w5.help_blocks_background, w5.theme_command_and_invalid`
  - `SH-020` — leader 键（默认 ctrl+x）进入 leader 序列，超时默认 2000ms → `sh.leader_sequence, sh4.leader_enter_hint, sh4.leader_timeout_disarm`
  - `SH-024` — 文本域聚焦时启用 input 层（移动/选择/删除/撤销/重做/单词移动/全选/提交/换行） → `pr.type_insert, sh.esc_safe, sh4.composer_edit_ops, sh4.composer_multiline_newline, smoke.composer_type`
  - `SH-026` — app.exit 仅在输入为空时可触发（防止有输入时误退） → `pr.ctrl_c_empty_safe, sh.esc_safe, sh4.ctrl_c_clears_nonempty, sh4.ctrl_c_empty_two_stage`
  - `SH-027` — 命令面板：列出可达且非隐藏命令，含标题/描述/分类/键位 footer，suggested 分组 → `sh.command_palette, sh4.palette_filter_select, sh4.palette_list, sh4m.help_content`
  - `SH-028` — slash 命令由带 slashName 的 palette 命令生成并支持别名，输入 / 触发 → `sh.help_dialog, sh.slash_completion, sh4.slash_filter, sh4.slash_tab_complete`
  - `SH-031` — which-key 面板：默认关闭，ctrl+alt+k 显示/隐藏按分类分组可达键位 → `sh4.whichkey_leader, sh4m.whichkey_toggle`
  - `SH-036` — Help 对话框（/help 或 help.show）：标题 Help + 提示按命令面板键 + → `cc.resize_modal, sh.help_dialog, sh4.help_open_close, sh4.help_via_leader, sh4m.help_content, sh4m.help_scroll, w5.help_open_scroll_close`
  - `SH-049` — 应用退出：app.exit / ctrl+c / ctrl+d / leader+q（输入为空） → `sh.exit_ctrlq, sh4.exit_ctrl_q, sh4.exit_leader_q, sh4m.ctrl_d_exit`
  - `SH-056` — session.error 事件显示错误 toast（忽略 MessageAbortedErro → `cc.disconnect_actionable, dg.err_toast, sh.error_toast, sh4.error_event_toast, sh4.error_toast_expires, smoke.modal_error_feedback`

### session-view

- **已覆盖 (21/22)**：
  - `SV-001` — 会话转写按消息顺序渲染进可滚动容器 → `svb.part_order, svb.user_bar_color`
  - `SV-003` — 打开会话 / compact 后视口自动吸附到底部 → `sv.empty_follow_default, sv.sessions_switch_number, sv.stream_pin_bottom, sv.switch_reset_bottom`
  - `SV-006` — 用户消息左侧竖线以 agent 颜色着色，鼠标悬停底色变化 → `sv.stream_round, svb.user_bar_color`
  - `SV-013` — 助手消息按 part 顺序渲染，未知 part 类型不渲染 → `svb.part_order, svb.unknown_part_guard`
  - `SV-014` — 助手消息结尾显示 ▣ Mode · model · duration 摘要行 → `svb.interrupt_esc_meta, svb.summary_line`
  - `SV-015` — 被中断的助手消息在摘要行追加 interrupted 且 ▣ 用灰色 → `svb.interrupt_ctrlc_meta, svb.interrupt_esc_meta`
  - `SV-016` — 助手消息错误以红色左边框块展示错误文案 → `svb.error_border, svb.error_footer`
  - `SV-018` — 助手文本 part 以 markdown 流式渲染（增量可见，无需整段） → `cc.cjk_wrap_align, smoke.spinner_motion, sv.stream_round, svb.assistant_markdown`
  - `SV-019` — reasoning part 正文以 markdown code 流式渲染 → `sv.stream_round, svb.reasoning_stream`
  - `SV-020` — 增量 delta 追加到对应 part 字段而非整条替换 → `sv.stream_round, svb.delta_incremental, svb.reasoning_stream`
  - `SV-023` — 工具调用按 tool 名分派专用渲染，未知工具回退 generic → `svb.tool_icons_pending, svb.tool_resolve_glyphs`
  - `SV-024` — 内联工具行格式：图标 + 单行文案（可选 spinner） → `svb.tool_icons_pending, svb.tool_inline_bash`
  - `SV-025` — 未完成工具显示 ~ <pending 文案> → `svb.tool_icons_pending, svb.tool_resolve_glyphs`
  - `SV-047` — 转写默认 sticky 跟随底部：新内容到达时视口保持在最底部 → `cc.long_output_follow, smoke.wheel_manual, sv.empty_follow_default, sv.pagedown_follow, sv.stream_pin_bottom`
  - `SV-048` — 提交 prompt 或切换会话时立即回到底部 → `sv.sessions_switch_number, sv.stream_pin_bottom, sv.stream_round, sv.submit_jumps_bottom, sv.switch_reset_bottom`
  - `SV-049` — 键盘翻页滚动：PageUp/PageDown 与 Ctrl+Alt+B/F → `cc.line_scroll_keys, cc.resize_scroll_cjk, sv.pagedown_follow, sv.pageup_manual`
  - `SV-050` — 键盘逐行滚动：Ctrl+Alt+Y / Ctrl+Alt+E → `cc.line_scroll_keys`
  - `SV-055` — 鼠标滚轮滚动转写，禁用加速度时可配置固定速度（默认 3 行/刻度） → `cc.mouse_wheel, smoke.wheel_manual, sv.wheel_fixed_speed, sv.wheel_manual`
  - `SV-060` — 存在鼠标文本选中时，点击不再触发消息/工具动作 → `cc.mouse_click, sv.click_no_action, sv.wheel_manual`
  - `SV-070` — 打开不存在的会话时弹错误 toast 并返回 home → `sv.sessions_list_missing, sv.switch_number_oob`
  - `SV-072` — 空会话转写区域留白（无占位文案），仅显示输入框/footer → `sv.empty_follow_default, sv.empty_selected_blank`
- **P0 缺口 (未建剧本, 1)**：
  - `SV-035` [缺失] — edit 工具渲染统一/split diff（宽度 >120 默认 split），带行号与语法高亮

### stream-sync

- **已覆盖 (15/22)**：
  - `SS-001` — 订阅全局事件总线并把事件派发给消费者（过滤 sync 信封） → `cc.multi_isolation, ss.bridge_down_visible, ss.connected, ss.replay_connected, ss.session_isolation, ss.switch_no_leak`
  - `SS-003` — SSE 断线后自动重连并指数退避 → `cc.disconnect_actionable, cc.disconnect_visible, ss.bridge_down_visible, ss.connected, ss.replay_connected`
  - `SS-011` — 会话删除事件从列表移除会话 → `ss.session_deleted_count, ss.session_deleted_gone`
  - `SS-015` — 会话运行状态事件落库 → `ss.error_message, ss.status_busy_idle`
  - `SS-016` — 计算会话 working/idle/compacting 展示态 → `ss.growth_motion, ss.status_busy_idle, ss.status_retry`
  - `SS-028` — 消息更新事件就地刷新或有序插入新消息 → `ss.growth_cumulative, ss.settle_idempotent, ss.status_busy_idle, ss.stream_feedback, ss.switch_no_leak`
  - `SS-032` — 消息 part 新增或整体更新 → `ss.duplicate_seq_dedup, ss.growth_incremental, ss.part_multi_order, ss.reasoning_stream, ss.session_isolation, ss.settle_idempotent, ss.stream_feedback, ss.tool_pairing`
  - `SS-033` — 流式文本增量拼接，实现逐字上屏 → `cc.long_output_follow, cc.resize_streaming, cc.stream_frame_motion, ss.duplicate_seq_dedup, ss.growth_cumulative, ss.growth_incremental, ss.growth_motion, ss.long_stream_200, ss.out_of_order_stale, ss.reasoning_stream, ss.stream_feedback`
  - `SS-034` — part 结算：以服务端全量文本替换累积文本 → `ss.growth_cumulative, ss.long_stream_200, ss.out_of_order_stale, ss.settle_idempotent, ss.stream_feedback`
  - `SS-042` — tool 失败错误在消息内可见且可展开 → `ss.tool_error_visible, ss.tool_pairing`
  - `SS-043` — Esc 连按两次中断运行中的会话 → `ss.interrupt_ctrlc, ss.interrupt_esc`
  - `SS-044` — 中断提示文案随首次按压切换 → `ss.interrupt_esc`
  - `SS-045` — 中断后助手消息标记为 interrupted → `ss.interrupt_ctrlc, ss.interrupt_esc`
  - `SS-048` — 助手消息错误框（非中断型错误） → `smoke.modal_error_feedback, ss.error_message, ss.error_recover`
  - `SS-049` — 重试状态展示与 Retry Error 弹窗 → `ss.status_retry`
- **P0 缺口 (未建剧本, 7)**：
  - `SS-006` [缺失] — 启动分两阶段引导，状态 loading→partial→complete
  - `SS-013` [缺失] — 进入会话时拉取全量历史并滚动到底部
  - `SS-021` [缺失] — 历史水合去重与并发合并
  - `SS-022` [缺失] — 水合不以空历史覆盖已流出的非空文本
  - `SS-023` [缺失] — 水合期间实时增量优先保留
  - `SS-053` [部分] — 权限请求数据源与有序维护
  - `SS-055` [部分] — 提问请求数据源与有序维护

### prompt

- **已覆盖 (13/15)**：
  - `PR-001` — 多行输入框随内容纵向增长，超出上限后在框内滚动 → `pr.multiline_grow, pr.multiline_scroll_cap, pr.newline_multiline, pr.type_insert, smoke.composer_type`
  - `PR-002` — 在光标处插入字符并同步内部状态 → `cc.cjk_mixed_input, cc.rapid_input, pr.cjk_insert, pr.type_insert, pr.type_insert_mid`
  - `PR-003` — 光标左右移动 → `pr.cursor_edit, pr.cursor_home_end, pr.word_move`
  - `PR-005` — 退格删除光标前一字符 → `pr.backspace, pr.backspace_empty_safe`
  - `PR-006` — 删除光标后一字符 → `pr.cursor_edit, pr.delete_forward`
  - `PR-007` — 在输入框内插入换行（不提交） → `pr.newline_alt_enter, pr.newline_multiline`
  - `PR-008` — Enter 提交输入 → `pr.blank_submit_noop, pr.enter_submit_feedback`
  - `PR-011` — 空输入提交为无操作 → `pr.blank_submit_noop, pr.blank_whitespace_submit`
  - `PR-015` — ctrl+c 清空非空输入 → `pr.ctrl_c_clear, pr.ctrl_c_empty_safe, pr.esc_clears_input`
  - `PR-037` — 上翻输入历史 → `pr.history_next, pr.history_prev, pr.history_prev_empty_safe`
  - `PR-038` — 下翻输入历史 → `pr.history_next, pr.history_next_fresh_noop`
  - `PR-043` — 括号粘贴并归一化换行符 → `pr.bracketed_paste, pr.paste_single_line, pr.raw_multiline`
  - `PR-056` — 行首输入 `/` 触发斜杠命令补全弹窗 → `pr.slash_bare, pr.slash_completion, pr.slash_esc_close, pr.slash_tab_complete, sh.slash_completion`
- **P0 缺口 (未建剧本, 2)**：
  - `PR-052` [有缺陷] — IME 组合字符在提交前落盘
  - `PR-057` [缺失] — 空白后输入 `@` 触发文件/agent/引用补全弹窗

### dialog

- **已覆盖 (7/8)**：
  - `DG-040` — 权限裁决对话框：'Permission required' 标题 + 工具相关标题/正文 → `w5.permission_no_auto_decision, w5.permission_pending_synthetic`
  - `DG-041` — 权限裁决选项：允许一次 / 总是允许 / 拒绝，左右切换、回车确认、Esc 拒绝、可鼠标点击 → `w5.permission_no_auto_decision, w5.permission_pending_synthetic`
  - `DG-050` — 提问对话框：单问题或多问题（带 Confirm 标签页），显示问题与选项 → `w5.question_pending_synthetic`
  - `DG-070` — Toast 提示：右上角浮层显示标题/消息，按 variant 着色，自动消失，新 toast  → `dg.err_toast, w5.toast_expires, w5.toast_replace_single`
  - `DG-090` — 会话列表对话框：按 Pinned/Today/日期分组，显示当前、忙碌 spinner、快捷槽号 → `dg.sessions_list, w5.sessions_empty_state, w5.sessions_list_nav_switch`
  - `DG-092` — 选择会话即路由跳转并关闭列表 → `dg.sessions_list, w5.sessions_list_nav_switch, w5.sessions_switch_number`
  - `DG-098` — 新建会话入口：命令 'session.new'（/new、别名 clear）回到 home 并关 → `dg.new_session, sh.new_returns_home, w5.new_session_entry, w5.new_via_leader`
- **P0 缺口 (未建剧本, 1)**：
  - `DG-120` [缺失] — 模型选择对话框：Favorites/Recent 分区 + 按 provider 分组的模型列表，显示 Free

### chrome

- **已覆盖 (10/16)**：
  - `CH-001` — 会话侧栏容器固定 42 列、满高、面板底色、水平内边距 2 → `cc.no_color, ch.a_layout_140, ch.a_sidebar_140, ch.a_sidebar_cluster, ch.a_sidebar_trunc_cjk, ch.sidebar_present`
  - `CH-002` — 侧栏自动显示规则：宽 >120 时默认出现，subagent 会话恒不显示 → `cc.resize_startup, ch.a_resize_140_to_80, ch.a_resize_80_to_140, ch.a_sidebar_140, ch.a_sidebar_80_hidden, ch.a_sidebar_override_narrow, ch.sidebar_present`
  - `CH-003` — 侧栏手动开关并记忆 → `ch.a_sidebar_override_narrow, ch.a_sidebar_toggle_restore, ch.a_sidebar_toggle_wide, ch.sidebar_toggle`
  - `CH-005` — 侧栏内容独立滚动，滚动条使用主题色 → `ch.a_sidebar_scroll`
  - `CH-006` — 侧栏标题头显示会话标题与附加身份信息 → `ch.a_sidebar_140, ch.a_sidebar_cluster, ch.a_sidebar_trunc_cjk, ch.sidebar_present, smoke.home_shell`
  - `CH-017` — 底部状态栏左侧显示目录与分支 → `cc.disconnect_visible, ch.a_footer_cwd_branch, ch.b_connected_real, ch.b_connected_replay, ch.b_disconnected, ch.footer_status, smoke.home_shell`
  - `CH-024` — subagent 底部提供 Parent/Prev/Next 键位提示 → `ch.subagent_footer`
  - `CH-025` — composer 状态行 idle 显示 cwd 与键位/用量提示 → `ch.a_footer_hints_80, ch.a_footer_idle_hints, ch.a_theme_back_dark, ch.a_theme_cmd_light, ch.a_theme_ctrlt, ch.b_connected_real, ch.b_connected_replay, ch.b_disconnected, ch.b_idle_after, ch.footer_status`
  - `CH-026` — busy/retry 时状态行显示 spinner、esc 中断与重试信息 → `ch.b_busy_frame_motion, ch.b_busy_stream_140, ch.b_busy_stream_80, ch.b_idle_after, ch.b_retry_busy, ch.busy_status`
  - `CH-057` — 终端 resize 时整体重排（根尺寸、侧栏阈值、diff 布局） → `cc.narrow_40, cc.resize_modal, cc.resize_scroll_cjk, cc.resize_startup, cc.resize_streaming, ch.a_footer_hints_80, ch.a_layout_140, ch.a_layout_80, ch.a_resize_140_to_80, ch.a_resize_80_to_140, ch.a_sidebar_80_hidden, ch.b_busy_stream_80, ch.resize_reflow`
- **P0 缺口 (未建剧本, 6)**：
  - `CH-010` [缺失] — Context 面板显示 token 总量、上下文占用百分比与累计花费
  - `CH-014` [缺失] — Modified Files 面板列出本会话改动文件与增删行数
  - `CH-018` [部分] — 底部状态栏显示待处理权限数
  - `CH-019` [缺失] — 底部状态栏显示 LSP 数量与有/无状态
  - `CH-020` [缺失] — 底部状态栏显示 MCP 数量、错误标记与 /status 提示
  - `CH-052` [缺失] — 终端标题随路由变化并在退出时清空

## 三、P1/P2 抽样与说明

- P1 已覆盖：32 条；P2 已覆盖：4 条（其余为未建模，非静默）。
- 设计原则：一 case 可覆盖同一行为簇的多个 semantic_id；功能断言 + 显示断言 + 反馈断言齐全。
- 未覆盖项 = 进入 W1–W6 的增量剧本 backlog（见 DEFECT_TRIAGE.md 的域归属）。

## 四、prompt 域 P1 逐项 → case（W1）

- **已覆盖 (14/52)**：
  - `PR-004` — 光标上下移动；到首/末视觉行后转为历史导航 → `pr.cursor_vertical`
  - `PR-012` — 输入并提交 `exit` / `quit` / `:q` 退出应用 → `pr.quit_command`
  - `PR-020` — 移动光标到当前逻辑行首/行尾 → `pr.cursor_home_end`
  - `PR-024` — 按词前后移动光标 → `pr.word_move`
  - `PR-031` — 删除到行尾 → `pr.ctrl_k_delete_line_end`
  - `PR-032` — 删除到行首 → `pr.ctrl_u_delete_line_start`
  - `PR-034` — 向前删除一个词 → `pr.ctrl_w_delete_word`
  - `PR-040` — 自动补全可见时禁用历史上下翻 → `pr.completion_disables_history`
  - `PR-059` — 补全候选上下导航（循环） → `pr.completion_disables_history`
  - `PR-061` — Tab 补全；目录项展开为路径 → `pr.slash_tab_complete`
  - `PR-062` — 关闭自动补全弹窗 → `pr.slash_esc_close`
  - `PR-090` — 输入框底部显示键位提示 → `pr.footer_hints`
  - `PR-091` — 输入框下方显示当前工作目录 → `pr.footer_cwd`
  - `PR-099` — 宽字符/emoji/换行的显示宽度与偏移处理 → `cc.cjk_mixed_input, cc.cjk_wrap_align, cc.emoji_render, cc.rapid_input, pr.cjk_insert`
- **未覆盖 backlog (38)，逐项显式列出**：
  - `PR-009` — 自动补全可见时 Enter 选择补全项而非提交 〔补全可见时 Enter 选择（当前 Enter 走提交）〕
  - `PR-010` — 双击 Enter / 并发的重复提交被抑制，不产生空会话 〔并发/双击提交互斥（无 submitting 闸门）〕
  - `PR-013` — 提交进行中再次输入/提交的处理 〔提交进行中续编辑（Phase2 真实流）〕
  - `PR-014` — 输入框禁用态阻止输入并隐藏光标 〔disabled 态（无 disabled 概念）〕
  - `PR-016` — 空输入行首输入 `!` 进入 shell 模式 〔shell 模式（module16 无 shell 模式）〕
  - `PR-017` — shell 模式退出 〔shell 模式（module16 无 shell 模式）〕
  - `PR-018` — shell 模式状态标识 〔shell 模式（module16 无 shell 模式）〕
  - `PR-019` — shell 模式提交执行命令 〔shell 模式（module16 无 shell 模式）〕
  - `PR-021` — 选择到行首/行尾 〔选区（无选择模型）〕
  - `PR-022` — 移动/选择到视觉行首/行尾 〔选区（无选择模型）〕
  - `PR-023` — 移动/选择到缓冲区首/尾 〔缓冲区首尾（Home/End 已覆盖行级；缓冲级未单独建模）〕
  - `PR-026` — 全选输入内容 〔选区/全选（无选择模型）〕
  - `PR-027` — 按方向键扩展选择 〔选区（无选择模型）〕
  - `PR-028` — 鼠标点击输入框聚焦并定位光标 〔鼠标定位（未实现）〕
  - `PR-029` — 鼠标拖拽选择文本并复制/取消 〔鼠标拖拽选择（未实现）〕
  - `PR-030` — 删除当前行 〔删除整行（Ctrl+Shift+D 未绑定）〕
  - `PR-033` — 向后删除一个词 〔向后删词（Alt-d/Ctrl-Delete 未绑定）〕
  - `PR-035` — 撤销输入编辑 〔撤销（未实现）〕
  - `PR-036` — 重做输入编辑 〔重做（未实现）〕
  - `PR-039` — 输入历史持久化与去重/上限 〔历史持久化（仅内存）〕
  - `PR-044` — 大段粘贴折叠为占位摘要 〔大段粘贴摘要（未实现）〕
  - `PR-046` — 粘贴本地图片/PDF 文件路径生成附件 〔本地文件/图片附件（未实现）〕
  - `PR-048` — 从系统剪贴板粘贴图片 〔剪贴板图片（未实现）〕
  - `PR-050` — 从剪贴板粘贴纯文本 〔剪贴板文本粘贴（仅终端 paste）〕
  - `PR-053` — 附件以虚拟标记显示并在提交时作为文件 part 发送 〔附件 part（未实现）〕
  - `PR-058` — 补全候选模糊匹配与排序 〔补全模糊排序（本地静态表）〕
  - `PR-060` — 补全选择当前高亮项 〔补全 Enter 选择（未实现；Tab 已覆盖）〕
  - `PR-064` — 选择文件生成 `@路径` 虚拟引用并去重 〔@文件引用（未实现）〕
  - `PR-066` — 选择 agent 生成 `@agent` 引用 〔@agent 引用（未实现）〕
  - `PR-068` — 选择斜杠命令并执行 〔服务端斜杠命令执行（未实现）〕
  - `PR-077` — 用外部编辑器编辑当前输入 〔外部编辑器（未实现）〕
  - `PR-088` — 输入框底部显示 agent/模型/供应商/变体 〔footer agent/model（未实现）〕
  - `PR-092` — 会话忙碌时显示 spinner 与 retry/中断提示 〔busy spinner/retry（Phase2 真实流）〕
  - `PR-093` — esc 中断会话（双击确认） 〔Esc 双击中断（Phase2 真实流）〕
  - `PR-094` — shell 模式下 esc 仅退出 shell 模式 〔shell 模式 esc（module16 无 shell 模式）〕
  - `PR-097` — 附件/粘贴标记随文本编辑同步位置 〔附件 extmark 同步（未实现）〕
  - `PR-098` — 提交时按显示宽度展开粘贴占位为全文 〔粘贴占位展开（未实现）〕
  - `PR-101` — 复制选区写入系统剪贴板并提示 〔选区复制（未实现）〕
