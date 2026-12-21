# W5 · dialog 波次（MDLT + 原地修复）

> 波次 = W5 dialog 中层（新开）。写面 = `modules/模块16_TUI终端面/src/{ui/modal.rs,ui/layout.rs,app.rs}` + `test_reports/f42/mdlt/**` + 变更档。
> 正式证据：`test_reports/f42/mdlt/runs/w5_dialog_adapter_20261127_014855/dialog`（29 案，4 批，均经 `test_entry_adapter.py --mdlt-gate hard --manifest f42_tui_dialog.md`）。
> 聚合：`test_reports/f42/mdlt/WAVES/W5_dialog_adapter.json`。
> 纪律：单案 ≤120s（实际 2.0–13.5s）、整轮每批 ≤290s（实际 33.7–58.4s）；只按自身 ConPTY pid 清理；未重启共享核/桥、未改 `opencode/**`/`public/**`/`.eureka/**`/cherry/F702/他模块。

## 一、前 / 后四值

| 时点 | 范围 | PASS | FAIL | BLOCKED | UNDECIDABLE |
|---|---|---:|---:|---:|---:|
| 前（W0 dialog 基线，4 案） | `recipes/dialog.yaml` | 3 | 0 | 1 | 0 |
| 后（W5 正式 adapter，29 案） | `dialog.yaml + dialog_w5_a/b/c.yaml` | **25** | **0** | **4** | **0** |

- BLOCKED×4 = `dg.permission_question_blocked`（真实 permission/question producer 501）+ `w5.models_blocked_phase2` / `w5.model_variant_blocked_phase2` / `w5.provider_agent_blocked_phase2`（model/provider/agent 数据源属 Phase2）。全部断言自身通过，语义结论为 BLOCKED，**未伪绿**。
- 说明：adapter 对 runner 退出码 3（BLOCKED）记录 `adapter_status=FAIL (adapter:nonzero_exit:3)`，这是**进程返回码包装**，不是产品结论；语义四值以 `harness_result.json` 的 `verdict` 为准（与 W0 基线同口径）。

## 二、覆盖

- dialog 域：93 条目（P0 8 / P1 47 / P2 38）。
- **P0 7/8（88%）** 由非 BLOCKED 案例覆盖：DG-040/041/050/070/090/092/098；**DG-120（模型选择）** 仅有 2 个 BLOCKED(Phase2) 剧本，按覆盖口径**不计入已覆盖**，COVERAGE.md 显式列为缺口。
- P1 已覆盖 12/47；P2 已覆盖 3/38。其余未实现项在 COVERAGE.md / DEFECT_TRIAGE.md 显式列为 backlog。
- W5 新增剧本 25 案（A 12 / B 9 / C 4），每案至少 1 功能断言 + 1 显示断言 + 1 反馈断言。

## 三、逐缺陷：根因 → 修法 → 红先证 → 证据

### D1 模态打开时背景快捷键仍生效（DG-007 / SH-019）

- 根因：`handle_key` 先处理 palette/leader/Ctrl 组合键，最后才处理 modal；help 打开时 `Ctrl-T` 仍切主题、`Ctrl-Q` 仍退出，后台输入未阻断；绘制顺序也把 palette/which-key 画在 modal 之上。
- 修法：modal 路由提到最前，捕获全部按键（仅 Esc/Ctrl-C 关闭、←→/Tab 切换、Enter 执行、↑↓/PgUp/PgDn 滚动、列表内输入过滤）；背景 chord 不再穿透。绘制顺序改为 pending < palette/which-key < modal < toast。
- 红先证：`cargo test modal_blocks_background_shortcuts_red_first`；`F42_MODALBLOCK_RED=1` → FAIL（`RED: Ctrl-T must reach the background...`），GREEN → ok。
- 关联网剧本：`w5.help_blocks_background`（help 打开时 Ctrl-T 不切主题）、`w5.modal_blocks_ctrl_q`（Ctrl-Q 不退出）。

### D2 模态内 Ctrl-C 不关闭栈顶（DG-003）

- 根因：`Ctrl-C` 在 modal 之前被 `App::ctrl_c` 消费（清空/两段退出），栈顶对话框不关闭。
- 修法：modal 层拦截 Ctrl-C 并 `cancel()` 栈顶。
- 红先证：`w5.modal_ctrl_c_closes` 在修前持续显示 help（`not_contains 命令:` 失败）；修后 PASS。
- 关联剧本：`w5.modal_ctrl_c_closes`。

### D3 危险操作无二次确认；Confirm 默认不安全（DG-011）

- 根因：`Modal::open_confirm` 默认 `Yes`，且无任何用户可达路径；`/quit`、`/retarget` 直接执行（退出/切桥不可逆）。
- 修法：`ConfirmChoice` 默认改为 `No`（安全侧）；`/quit`、`/retarget` 改为 staged `ConfirmAction`，仅在显式 `Yes` 时执行；modal 内 `←/→/Tab` 或 `y/n` 切换，`Esc` 取消并丢弃 staged action；Confirm 渲染 `[ Yes ] [ No ]`（选中反色加粗）。
- 红先证：`cargo test confirm_safe_default_red_first`；`F42_CONFIRM_RED=1` → FAIL（`RED: confirm must default to unsafe Yes`），GREEN → ok。
- 关联剧本：`w5.confirm_quit_safe_default`（默认 No → 进程存活、help 可用）、`w5.confirm_quit_yes_exits`（Yes → exit 0）、`w5.confirm_retarget_safe_default`（默认 No → 不切换桥目标）。

### D4 会话列表是静态 info modal（无 ↑↓/Enter/搜索）（DG-090/091/092/021/024/026）

- 根因：`/sessions` 只把文本塞进 `modal.message`；Up/Down 走滚动、Enter 直接关闭、输入被吞；无法键盘选择/搜索。
- 修法：`Modal` 增加 `List` 层（`ListEntry{id,label}`、selected、filter、matches/visible），`render_list_modal` 渲染标题/搜索/高亮；`App::on_modal_list_accept` 关闭列表后按选中 id 路由；输入过滤 id/标题；空列表保持显式空态 info。
- 红先证：`cargo test list_navigation_red_first`（`F42_LISTNAV_RED=1` → FAIL）与 `modal_list_enter_switches_red_first`（`F42_LISTENTER_RED=1` → FAIL）；GREEN 均通过。
- 关联剧本：`w5.sessions_list_nav_switch`（↓ + Enter → `ses_child`）、`w5.sessions_search_filter`（输入 `other` 过滤）、`w5.sessions_empty_state`、`w5.sessions_switch_number`。

### D5 模态无下层栈；嵌套打开会丢失前一层（DG-002/006）

- 根因：`Modal` 单层，`open` 直接覆盖。
- 修法：`Modal` 增加 `under: Vec<Layer>`；嵌套 `open/open_confirm/open_list` 压栈，`close` 弹栈恢复，`close_all` 一次清空；`depth()` 可观测。跨类层叠（modal over pending）由 `w5.modal_stack_esc_layers` 验证逐层 Esc。
- 红先证：`cargo test nested_open_restores_under_layer` / `close_all_clears_the_stack`（GREEN）；跨层剧本 `w5.modal_stack_esc_layers` PASS。
- 诚实边界：opencode 的 dialog.replace/clear 全语义未搬（module16 无该调用面），仅实现 open/close/stack。

## 四、回归

- `cargo test`：**202 → 213 passed / 0 failed**（+11：modal 栈/列表/安全默认、modal 捕获、列表 Enter、焦点回归、确认渲染；并更新 `/quit` 两例为确认语义）。
- 关键回归（runner 直跑，非正式证据）：session_view_sessions **16/16 PASS**（含 `/sessions`、`/switch`、空态、集群）；shell W4 中段 **4/4 PASS**（help content/scroll、whichkey、Ctrl-D）；`pr.quit_command`、`sh4.exit_ctrl_q`、`sh4.exit_leader_q` 各 PASS。W5 正式批内 `dg.err_toast/dg.new_session/dg.sessions_list` 亦 PASS。

## 五、剩余项（诚实边界）

1. **DG-120 模型选择 / DG-130 variant / DG-110 agent / DG-140 provider**：数据源（sync.provider/model、local.agent）属 Phase2，module16 无对话框 → 2+ 剧本 BLOCKED(Phase2)，不作 PASS。
2. **真实 permission/question producer 501**：真实数据面仍 `dg.permission_question_blocked` BLOCKED；W5 的 permission/question 剧本用 replay 合成 SSE 帧**只验证 UI surface**（显式 pending box、无假裁决、可 dismiss），报告与剧本注释均已标注「合成，不产生真实裁决」。openCode 的 always/拒绝反馈/多问题 Confirm 标签页/自定义答案/全屏 diff 等仍 GAP。
3. **会话列表未实现 opencode 的 Pinned/Today 分组、busy spinner、快捷槽号、pin/delete/rename**（DG-090 子条款、DG-093/094/095/096/097/100/101）→ GAP。
4. **通知**：系统通知/提示音（DG-080–084）不在 TUI 可观测面 → GAP；toast 仅单条替换（DG-070 规范即「新替换旧」），无队列（人类口述「排队」按规范记为不适用/未实现）。
5. **鼠标**：对话框点遮罩关闭、copy-on-select、列表鼠标悬停/点选（DG-004/005/022/057）未实现 → GAP。
6. **主题列表对话框（DG-190）** 未实现；`/theme dark|light` 与 Ctrl-T 已测。
7. 模态栈仅单下层层叠语义；opencode `dialog.replace/clear` 的调用面未搬。
8. 退出确认仅覆盖 slash `/quit` 与 `/retarget`；`Ctrl-Q` / leader q / `Ctrl-D` / 输入 `quit` 仍为直接退出（W4 shell 剧本钉死该行为，本波未改动）——退出路径的“二次确认”语义未全量统一。
9. 本波全部为主线程内联（统一写面 `module16` + 同一 recipes 目录，拆叶会共享写面冲突，净收益为负）→ **无下游 task_id**。

## 六、下游 task_id 台账

| 节点 | 角色 | task_id | 产物 |
|---|---|---|---|
| W5 dialog 波次 | 中层（主线程内联） | —（未拉起 subagent） | recipes / W5_dialog_adapter.json / 本报告 |
