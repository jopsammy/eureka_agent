# f42 TUI MDLT · 最终报告（FINAL_REPORT）

> 波次 = **W6 横切中层（最后一波）** · 2026-11-27 · 收口全部域正式套件 + 剩余 P0 + 原地修复。
> 正式证据根：`test_reports/f42/mdlt/runs/w*_adapter_20261127_*`（逐案 run-scoped）。聚合：`WAVES/W{1..6}_*.json`。
> 执行纪律：`test_entry_adapter.py --mdlt-gate hard`（逐域 manifest）；单案 ≤120s；整轮每批 ≤290s；只按自身 ConPTY pid 清理；未启停共享核/桥、未改 `opencode/**`/`public/**`/`.eureka/**`/cherry/F702/他模块。

---

## 一、逐域四值（全量正式套件，7 域）

| 域 | recipe | case 数 | PASS | FAIL | BLOCKED | UNDECIDABLE |
|---|---|---:|---:|---:|---:|---:|
| shell | f42_tui_shell | 43 | 43 | 0 | 0 | 0 |
| session_view | f42_tui_session_view | 37 | 37 | 0 | 0 | 0 |
| stream_sync | f42_tui_stream_sync | 28 | 26 | 0 | 2 | 0 |
| prompt | f42_tui_prompt | 40 | 38 | 0 | 1 | 1 |
| dialog | f42_tui_dialog | 29 | 25 | 0 | 4 | 0 |
| chrome | f42_tui_chrome | 29 | 28 | 0 | 1 | 0 |
| crosscut | f42_tui_crosscut | 21 | 21 | 0 | 0 | 0 |
| **合计** | | **227** | **218** | **0** | **8** | **1** |

- BLOCKED×8 = Phase2 数据面依赖（真实 permission/question producer 501；model/provider/agent 数据源；CH-018 权限计数），按预期阻塞，**未伪绿**。
  - stream_sync 2 = `ss.phase2_permission_blocked` / `ss.phase2_question_blocked`
  - prompt 1 = `pr.at_completion_blocked`（PR-057 @补全 Phase2）
  - dialog 4 = `dg.permission_question_blocked` + models / model_variant / provider_agent Phase2
  - chrome 1 = `ch.b_permission_count_blocked`（CH-018）
- UNDECIDABLE×1 = `pr.ime_platform`（PR-052，ConPTY 无法驱动系统 IME 组合会话，平台不可观测）。
- **产品 FAIL 全局 = 0**。

---

## 二、全局 P0 覆盖（81/98，83%）

| 域 | P0 | 已覆盖 |
|---|---|---:|
| shell | 15 | 15 |
| session-view | 22 | 21 |
| stream-sync | 22 | 15 |
| prompt | 15 | 13 |
| dialog | 8 | 7 |
| chrome | 16 | 10 |
| **合计** | **98** | **81** |

### 剩余 P0 缺口（17）分类与是否挡用

| 分类 | 项 | 挡用? |
|---|---|---|
| **Phase2（14）** | SS-006 两阶段引导、SS-013 进入会话拉全量历史、SS-021/022/023 历史水合去重/空覆盖/增量优先、SS-053 权限数据源、SS-055 提问数据源、PR-057 @补全、DG-120 模型选择、CH-010 Context 遥测、CH-014 Modified Files、CH-018 权限计数、CH-019 LSP、CH-020 MCP | **SS-013 / SS-053 / SS-055 = 是**（既有会话无历史；真实审批/提问对话框 producer 501）；其余否 |
| **非 Phase2 未实现（3）** | SV-035 edit split diff、PR-052 IME 状态机接线（ConPTY 不可观测）、CH-052 终端标题（SetTitle 已发，VT 网格不暴露） | 否（核心路径可用） |

> 依据：`WAVES/W6_p0_gap_audit.json`（19 项只读核账，逐项 file:line）；`COVERAGE.md` §二逐域缺口。

---

## 三、全部 RESOLVED 缺陷清单（23 项，含 file:line + 红先证）

> 来源：`defects.json`（`status=RESOLVED`），红先证 = RED 反事实断言失败 + GREEN 通过（两跑制）。

| # | 缺陷 | 语义 | 修复点（file:line/ref） | 红先证 |
|---|---|---|---|---|
| 1 | pr.newline_multiline | PR-007/001 | `ui/layout.rs` Enter arm：shift‖ctrl‖alt → on_newline | F42_P14_RED |
| 2 | pr.bracketed_paste | PR-043 | 同上（LF→换行保整段） | F42_P14_RED |
| 3 | ch.spinner_motion | EC-025/SH-002 | `ui/layout.rs` started_at 相位 | F42_SPINNER_RED |
| 4 | ch.sidebar_toggle | CH-003 | `app.rs` sidebar_effective + `ui/layout.rs` last_width | F42_SIDEBAR_RED |
| 5 | ss.duplicate_seq_dedup | SS-033/032 | `bridge/event_adapter.rs:59-73,340` 帧级幂等 | F42_DEDUP_RED |
| 6 | ss.out_of_order_stale | SS-033/034 | `event_adapter.rs:266-289` 单调守卫 | F42_STALE_RED |
| 7 | ss.interrupt_stream_stop | SS-043/044/045 | `app.rs:458-470,627-631` + `event_adapter.rs:113-133` | F42_SUPPRESS_RED |
| 8 | w3.unknown_part | SV-013 | `event_adapter.rs:313-320` | F42_UNKP_RED |
| 9 | w3.interrupt_summary | SV-015 | `app.rs:458-474` set_last_duration | F42_INTSUM_RED |
| 10 | w3.error_border | SV-016 | `ui/transcript.rs:682-687` ▌红框 | F42_ERRBORDER_RED |
| 11 | w3.pending_tilde | SV-025 | `transcript.rs:798-810` ~ | F42_PENDTILDE_RED |
| 12 | w3.submit_jump | SV-048 | `app.rs:619-621` jump_bottom | F42_JUMPBOTTOM_RED |
| 13 | w3.unknown_session | SV-070 | `app.rs:540-566` 校验 + 回 Home | F42_SWITCHGUARD_RED |
| 14 | w4.help_content | SH-036 | help_text + `ui/modal.rs` scroll + `layout.rs` skip(offset) | F42_HELP_RED / F42_MODALSCROLL_RED |
| 15 | w4.whichkey_ctrl_alt_k | SH-031 | `layout.rs` whichkey_pinned | F42_WHICHKEY_RED |
| 16 | w4.ctrl_d_exit | SH-049 | `layout.rs` 空输入才退出 | F42_CTRLD_RED |
| 17 | w5.modal_background_leak | DG-007/SH-019 | `layout.rs` modal-first + 画序 | F42_MODALBLOCK_RED |
| 18 | w5.modal_ctrl_c_close | DG-003/002 | `layout.rs` modal cancel | w5.modal_ctrl_c_closes |
| 19 | w5.confirm_safe_default | DG-011 | `ui/modal.rs`+`layout.rs`+`app.rs` 默认 No | F42_CONFIRM_RED |
| 20 | w5.session_list_nav | DG-090/091/092/021/024/026 | `modal.rs` List + `layout.rs` + `app.rs` | F42_LISTNAV_RED / F42_LISTENTER_RED |
| 21 | w5.modal_stack | DG-002/006 | `modal.rs` under 栈 | nested_open/close_all |
| 22 | **sv050.line_scroll_keys** | SV-050 | `ui/layout.rs` ctrl+alt+y/e 逐行滚动 | F42_LINESCROLL_RED |
| 23 | **ch024.subagent_footer** | CH-024 | `ui/layout.rs` subagent footer + `app.rs` subagent_nav | F42_SUBFOOT_RED |

- 本轮 W6 新增修复 = #22 / #23；其余 21 项由 W1–W5 修复，本轮全量回归确认未回归。
- `cargo test`：**215 passed / 0 failed**（W6 新增 +2）。

---

## 四、「人类试用判据」逐条 yes/no

| # | 判据 | 结论 | 证据 |
|---|---|---|---|
| 1 | 流式 | **yes** | SS-033/034 增量和结算、crosscut 220 行流式 follow、帧运动 ≥2 |
| 2 | 滚动 | **yes** | SV-047/049/050/055/060（PageUp/Dn、Ctrl+Alt+Y/E、滚轮、点击不误触） |
| 3 | 右栏 | **yes** | CH-001/002/003/005/006（42 列、>100 自动显示、Ctrl-B、独立滚动、CJK 截断） |
| 4 | footer | **yes** | CH-017/025/026（cwd·branch、idle 键位、busy spinner/Esc/retry）+ CH-024 subagent |
| 5 | 危险键 | **yes** | SH-026/049（空输入才退出）、W5 安全确认默认 No、模态内 Ctrl-C 关栈顶 |
| 6 | 会话 | **部分**：新建/列表/切换 yes；**重开历史 no** | DG-090/092/098、SV-070、/sessions 导航全 PASS；SS-013 历史水合属 Phase2 |
| 7 | 富文本 | **yes** | SV-018/019/020（markdown 流式/reasoning/增量）、SV-016 错误红框 |
| 8 | 主题 | **yes** | CH-025 主题名、Ctrl-T / `/theme dark|light` |
| 9 | 命令面板 | **yes** | SH-027（Ctrl-P、标题/分类/键位、suggested）、slash 补全 |
| 10 | 对话框 | **yes（help/会话/确认/toast）；真实权限/提问 no** | DG-070/090/092/098、W5 全部；permission/question 真实 producer 501 → 仅合成 UI 面 |
| 11 | 断线反馈 | **yes** | SS-003 重连、crosscut `○ 未连接` + 加载态 + 失败反馈可见可继续 |
| 12 | resize | **yes** | CH-057、crosscut 4 案（启动/流式/modal/滚动保留） |
| 13 | CJK | **yes** | PR-099、crosscut 中英混排、长 CJK 折行（头尾可见）、emoji 渲染 |

---

## 五、一句话结论 + 试用步骤 + 已知短板

**结论：可有条件交付人类试用**——TUI 核心会话面（新建会话流式渲染、滚动跟随、侧栏/footer、危险键守卫、会话列表/切换、富文本、主题、命令面板、help/确认/toast、断线反馈、resize、CJK）功能可运作且显示/反馈正常，产品 FAIL=0；**既有会话历史水合（SS-013）与真实权限/提问对话框（SS-053/055，producer 501）属 Phase2 短板**，不挡新会话试用。

**试用步骤（建议）**
1. 启动 `eureka-tui --bridge <dev 桥 URL>`（真实控制台；TUI 需真实 ConPTY，纯管道 stdin 不可用）。
2. Home 输入一句提示 → Enter：观察流式逐字上屏、footer `streaming…`、`Esc` 两次中断、输出增长时保持 follow。
3. 滚动：PageUp/PageDown、Ctrl-Alt-Y/E、鼠标滚轮；End 回底。
4. `/sessions`（↑↓+Enter 切换）、`/new`、`/help`、`Ctrl-P` 命令面板、`Ctrl-T` 主题、`Ctrl-B` 侧栏、`Ctrl-X` leader、`Ctrl-Alt-K` 键位表。
5. `/quit` 看二次确认（默认 No，←→ 选 Yes 再 Enter 才退出）。
6. 拖动改窗宽（宽/窄）观察侧栏阈值与 CJK 折行；试 `NO_COLOR=1` / 40 列极窄不崩。

**已知短板（诚实边界）**
- 进入既有会话不拉全量历史（SS-013 Phase2）：重开会话只显示实时新帧。
- 真实权限裁决/提问对话框不可在试用中驱动（producer 501）；合成 UI 面已验证「显式待处理、无假裁决、可 dismiss」。
- edit 工具无 split/unified diff 渲染（SV-035）；IME 组合输入平台不可观测（PR-052）；终端标题平台不可观测（CH-052）。
- NO_COLOR 未被主题消费；挂起/恢复、外部编辑器、鼠标文本选择/拖拽未实现（GAP，不挡核心路径）。
- 观察：AC 级 emoji **输入**经 ConPTY 不可靠（非 BMP surrogate），emoji **渲染**正常（`cc.emoji_render`）。

---

## 六、W6 修复/回归摘要

- 覆盖：P0 **79→81/98**（新增 SV-050、CH-024）；横切新增 21 案（8 类每类≥2，另加 CH-024）。
- 修复 2 处（SV-050、CH-024），红先证 RED/GREEN 两跑成立；`cargo test` 213→215/0。
- 全量 7 域正式回归：**218 PASS / 0 FAIL / 8 BLOCKED(Phase2) / 1 UNDECIDABLE(platform)**。
- 资源门真实触发记录：dialog 批两次 `resource_avail_low`（系统 avail<6144MB，多 agent 并发），重跑后 29/29 产出。

## 七、下游 task_id 台账

| 节点 | 角色 | task_id | 产物 |
|---|---|---|---|
| W6 剩余 P0 只读核账叶 | general | `ses_de7018926ffeIhJR4OhEocCt02` | `WAVES/W6_p0_gap_audit.json` |
| W6 独立复核叶 | general（只读盲复算） | 未在本次 task 返回中捕获真实 id（按 rules-7-a 不猜、不预填） | `WAVES/W6_independent_review.json` |

## 八、独立复核（盲复算）

- 复核叶产物：`test_reports/f42/mdlt/WAVES/W6_independent_review.json`（真实 task_id 未在本次 task 返回中捕获，不预填）。
- 复核任务：只读核对 FINAL 的四值/覆盖/缺陷/红先证与磁盘证据一致性，不写产品代码。
- 复核结论（逐项 **ok**，与 FINAL 无阻断性不一致）：
  1. **四值复算 ok**：7 域聚合与对应 `runs/w*_20261127_*` 匹配；合计 **227 案 = 218 PASS / 0 FAIL / 8 BLOCKED / 1 UNDECIDABLE**，逐格一致。
  2. **覆盖复算 ok**：独立复算 P0 **81/98**（排除 9 个 BLOCKED/UNDECIDABLE case），缺失 17 id 与 §二 一致；挡用仅 SS-013/053/055。
  3. **红先证抽查 ok**（6 项含 sv050/ch024）：RED 均按要求 FAIL 且命中反事实断言、GREEN 均 PASS；`cargo test` 215/0。
  4. **BLOCKED 不伪绿 ok**：8 BLOCKED + 1 UNDECIDABLE 无一记 PASS。
  5. **证据存在性 ok**：227/227 case 的 harness_result 存在且 verdict 与聚合一致。
- 非阻断口径差（已记录）：`COVERAGE.md` case 合计 239（含 smoke/scenario 非正式跑）vs FINAL 227（正式执行案）；`W6_p0_gap_audit.json` 19 项含已修的 SV-050/CH-024，FINAL §二 17 项为剔除这 2 项后的剩余缺口。
- 复核诚实边界：未重跑 adapter/ConPTY（依赖磁盘 run-scoped 证据 + 实跑 `cargo test`）；覆盖按 recipes `semantic_ids` 并集口径；未逐条人工读全部 assertion 文本；未改源码/报告。
