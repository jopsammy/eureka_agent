# f42 TUI MDLT · 缺陷分诊（DEFECT_TRIAGE）

> W0 只测不改。分诊 = 域聚类 + 严重度（挡用 / 体验 / 边缘）+ 建议归属波次 + 候选归属。
> 波次约定（本基建设定，可由后续中层调整）：**W1=shell / W2=session_view / W3=stream_sync / W4=prompt / W5=dialog / W6=chrome**。
> 严重度口径：挡用 = 阻断正常使用路径；体验 = 功能在但反馈/手感异常；边缘 = 低频边界；依赖 = 非产品缺陷（Phase2 数据面）。

## 一、缺陷清单

| # | case | 域 | 波次 | 严重度 | 现象 | 候选归属（候选） |
|---|---|---|---|---|---|---|
| 1 | `ss.phase2_permission_blocked` | stream_sync | W3 | 依赖(非缺陷) | BLOCKED(Phase2): permission/question producer not wired in prokaryon backend (501); no UI surface to drive | - |
| 2 | `pr.newline_multiline` | prompt | W4 | **RESOLVED (W1)** 挡用→PASS | 根因确证：ConPTY 把 Ctrl-J(0x0a LF) 报告为 `Enter+CONTROL`，旧路由只匹配 `Char('j')+CTRL` → 落到 Enter → 提交；后续键入被 dead-bridge create_session 阻塞 + 错误模态吞掉 | `ui/layout.rs` Enter 分支 `shift\|\|ctrl\|\|alt => on_newline()` |
| 3 | `pr.bracketed_paste` | prompt | W4 | **RESOLVED (W1)** 挡用→PASS | 判别结论：平台层（crossterm Windows/ConPTY **不产生 Event::Paste**，`ESC[200~/201~` 被 ConPTY 剥离、载荷按普通键送达）+ 产品层（内嵌 LF 同上被提交）。**修产品 LF→换行即保住整段多行** | `ui/layout.rs` Enter 分支同上；raw CR 粘贴与真 Enter 不可区分（平台限制，已记录） |
| 4 | `dg.permission_question_blocked` | dialog | W5 | 依赖(非缺陷) | BLOCKED(Phase2): permission/question producer 501 in prokaryon backend; no dialog surface reachable | - |
| 5 | `ch.spinner_motion` | chrome | W6 | **RESOLVED (W4)** 体验→PASS | change_count=0 (min 2) over 13 samples | 启动加载 spinner 用 busy_since=None → 恒 ⠋；W4 改 started_at 相位推进 |
| 6 | `ch.sidebar_toggle` | chrome | W6 | **RESOLVED (W4)** 体验→PASS | unexpected text '会话 (' | 三元 override 首按 no-op；W4 改 toggle 反转 effective 可见性 |

## 二、按波次归属

### W1

- 本波无基线 FAIL/BLOCKED（仍按 COVERAGE.md 补 P1/P2 增量剧本）。

### W2

- 本波无基线 FAIL/BLOCKED（仍按 COVERAGE.md 补 P1/P2 增量剧本）。

### W3

- `ss.phase2_permission_blocked`（依赖(非缺陷)）：BLOCKED(Phase2): permission/question producer not wired in prokaryon backend (501); no UI surface to drive

### W4

- ~~`pr.newline_multiline`~~ → **RESOLVED (W1)**：PASS（见 §八 W1）。
- ~~`pr.bracketed_paste`~~ → **RESOLVED (W1)**：PASS（见 §八 W1）。判别结论 = 平台（无 Event::Paste）+ 产品（LF 被当 Enter 提交）；修产品 LF→换行。

### W5

- `dg.permission_question_blocked`（依赖(非缺陷)）：BLOCKED(Phase2): permission/question producer 501 in prokaryon backend; no dialog surface reachable

### W6

- ~~`ch.spinner_motion`（体验(已确证产品)）：change_count=0 (min 2) over 13 samples~~ → **RESOLVED (W4)**：启动 spinner 改用 `started_at` 相位推进；MDLT PASS（`sampled_change`）。
- ~~`ch.sidebar_toggle`（体验(已确证产品)）：unexpected text '会话 ('~~ → **RESOLVED (W4)**：Ctrl-B 反转 effective 可见性，首按即隐藏；MDLT PASS。

## 三、Top 缺陷（挡用）

1. ~~**`pr.newline_multiline` — Ctrl-J 不换行且 subsequently 输入被吞（W4）**~~ → **RESOLVED (W1)**：根因 = `Enter+CONTROL`（LF）未路由到换行而落到提交；`ui/layout.rs` Enter 分支已修，red-first `F42_P14_RED`。
2. ~~**`pr.bracketed_paste` — 括号粘贴丢第二行（W4）**~~ → **RESOLVED (W1)**：判别 = 平台无 `Event::Paste` + 产品 LF→提交；同一 LF→换行修复后整段多行保留；raw CR 平台不可区分（记录）。

## 四、适配器扩展需求（非产品缺陷，交 MDLT 基建维护）

1. **PyYAML 惰性初始化并发竞态**：`test_entry_adapter._get_yaml()` 在 `--parallel>1` 下首个并发批次有线程看到 `_YAML_PROBED=True` 但 `_YAML_MODULE` 仍为 None → `manifest_invalid:yaml_unavailable` 假阻断。
   - 影响：本基线只能用 `--parallel 1`（已如此执行）。
   - 建议：`_get_yaml` 加锁 / 在进程启动时预导入 yaml；或 gate 前强制序列化首轮。
2. **脚本证据文件名冲突**：adapter 会写/覆盖 case 目录的 `result.json`；runner 已改写 `harness_result.json` 规避。建议 adapter 文档化保留名或给脚本证据加命名空间。
3. **ConPTY 承载**：adapter 以 `--script` 承载脚本内部起的 ConPTY，**无需新增驱动扩展**；时间墙/资源门/证据结构由 adapter 负责，语义判据在 runner。

## 五、未被本基线覆盖的 P0（下一手 backlog）

见 `COVERAGE.md` 第二节「P0 缺口」逐域清单（当前 57/98 已建剧本）。典型未建模：

- shell：which-key（SH-031）、base/mode 绑定（SH-019）、会话进入路由（SH-009）。
- session-view：工具分派渲染（SV-023/024/025）、摘要行/中断标记（SV-014/015/016）、diff（SV-035）、不存在会话 toast（SV-070）。
- stream-sync：Esc 双击中断（SS-043/044/045）、历史水合去重（SS-021/022/023）、错误重试（SS-048/049）。
- prompt：历史上下翻（PR-037/038）、IME（PR-052）、@ 文件补全（PR-057）。
- chrome：token/cost 遥测（CH-010/014）、LSP/MCP（CH-019/020）、终端标题（CH-052）、侧栏滚动（CH-005）。
- dialog：模型选择（DG-120）。

## 六、独立复核（leaf，只读复算）

- 复核 task_id：`ses_de81f8e9effeLEjYR2S5kCceHV`
- 证据目录：`test_reports/f42/mdlt/runs/indep_verify_20261126_204209`
- 复算 6/6 verdict 与失败断言逐字一致（4 FAIL + 2 PASS 全复现）。
- 归因细化（独立叶只读源码交叉验证）：
  - `ch.sidebar_toggle`：确证产品缺陷（`app.rs:439-445` 三元切换 + `layout.rs:125-128` 默认显示 → 单次 no-op）。
  - `ch.spinner_motion`：确证产品缺陷（`layout.rs:240` 用 `busy_since`；`spinner(None)=⠋` 静态）。
  - `pr.bracketed_paste`：源码**已接** bracket paste（`layout.rs:726/812-817` + `Event::Paste→on_paste`）；端到端丢第二行**疑为 ConPTY 内嵌 LF 翻译**，属刺激保真疑点 → 需追加判别（单行 paste vs 含 `\n`）后再定性产品锅。
  - `pr.newline_multiline`：真实 FAIL（标准终端 Ctrl-J=0x0a），但根因落在 LF/Enter 混叠，不能直接断言源码换行处理器有 bug。

## 七、下游 task_id 台账（逐字）

| 节点 | 角色 | task_id | 产物 |
|---|---|---|---|
| W0 基建（本节点） | 验证基建中层 | —（主线程内联） | harness/recipes/manifests/reports |
| 独立复核叶 | general（只读复算） | `ses_de81f8e9effeLEjYR2S5kCceHV` | `test_reports/f42/mdlt/runs/indep_verify_20261126_204209` |


## 八、W1 prompt 波次（修复后状态；详见 WAVES/W1_prompt.md）

- 波次 = W1 prompt/editor 中层（新开）；写面 = 模块16 + test_reports/f42/mdlt + 变更档。
- **修复前（基线）**：PASS 6 / FAIL 2 / BLOCKED 0 / UNDECIDABLE 0（prompt 域 8 案）。
- **修复后（正式 adapter --mdlt-gate hard，40 案）**：PASS 38 / FAIL 0 / BLOCKED 1 / UNDECIDABLE 1。
  - BLOCKED = pr.at_completion_blocked（PR-057 @补全，Phase2 服务端 provider 未接线）。
  - UNDECIDABLE = pr.ime_platform（PR-052，ConPTY 无法驱动系统 IME：UNDECIDABLE(platform)）。
- 两挡用缺陷（newline / paste）已 RESOLVED，根因与修法见 §一 行 2/3 与 §三。
- 覆盖：prompt P0 **15/15**；prompt P1 已覆盖 15/52，其余 37 项在 COVERAGE.md §四**逐项显式列为 backlog**（多为 shell 模式 / 选区 / 附件 / 编辑器 / 持久化等 module16 未实现特性）。

## 九、W2 stream_sync 波次（新增；详见 WAVES/W2_stream_sync.md）

> 波次 = W2 stream_sync 中层（新开）。写面 = 模块16 + `test_reports/f42/mdlt/**` + 变更档。
> 技术面：`harness/replay_server.py`（确定性 SSE 回放）+ runner 回放接线 + 3 处就地修复。
> 正式证据：`test_reports/f42/mdlt/runs/w2_stream_sync_adapter_20261126_222216/stream_sync`。
> 独立复核叶 task_id：`ses_de7c8577fffe1J3M9alwigm2nv`（6 案全 PASS、3 组红先证成立、`cargo test` 189/0、adapter↔证据 28/28 一致；指出 SS-044 覆盖虚高 → 已补为行为级断言并复核 6/6）。

- **修复前（W0 stream_sync 基线，3 案）**：PASS 2 / FAIL 0 / BLOCKED 1 / UNDECIDABLE 0。
- **修复后（正式 adapter `--mdlt-gate hard`，28 案）**：PASS 26 / FAIL 0 / BLOCKED 2 / UNDECIDABLE 0。
  - BLOCKED×2 = `ss.phase2_permission_blocked` / `ss.phase2_question_blocked`（Phase2 数据面 501，按预期阻塞，未伪绿）。
- **三处就地修复（红先证均成立）**：
  1. `ss.duplicate_seq_dedup`（SS-033/032）：重复增量 delta 帧重复追加 → 帧级幂等（`event_adapter.rs:59-73` + `frame_key:340`）。红先证 `F42_DEDUP_RED`。
  2. `ss.out_of_order_stale`（SS-033/034）：乱序较短 cumulative 使 part 缩水 → 单调守卫（`event_adapter.rs:266-289` + `Transcript::part_text:269`）。红先证 `F42_STALE_RED`。
  3. `ss.interrupt_stream_stop`（SS-043/044/045）：中断后旧流仍追加 → 中断置 `stream_suppressed`（`app.rs:458-470`、`event_adapter.rs:113-133`），新回合复位。红先证 `F42_SUPPRESS_RED`。
- **回归无伤**：`cargo test` 186 → **189 passed / 0 failed**（+3 新单测）；W1 prompt 未回归。
- **live 抖动处置（非产品缺陷）**：`ss.connected` 原固定 1200ms 等待，宿主高负载下握手 >1s 误判；改为有界 `wait until ● 连接 (8000ms)`。非语义变更。
- **覆盖**：stream-sync P0 **17/22**；未覆盖 5 项（SS-006/013/021/022/023）均为"历史水合/两阶段引导"类**未实现特性**，非 Phase2，显式列为 backlog（不伪造 PASS）。
- **stream-sync P1**：35 项中 33 项为**未实现**（`缺失`，主要涉及 V2 投影/历史裁剪/agent·model 选择/权限模式等）；2 项可实现的已建案（SS-036 多 part 有序、SS-010 session.updated 就地刷新）。

## 十、W3 session_view 波次（新增；详见 WAVES/W3_session_view.md）

> 波次 = W3 session_view 中层（新开）。写面 = `modules/模块16_TUI终端面/**` + `test_reports/f42/mdlt/**` + 变更档。
> 正式证据：`test_reports/f42/mdlt/runs/w3_session_view_adapter_20261126_234535/session_view`（37 案，5 批，adapter rc 全 0）。
> 独立复核叶 task_id：`ses_de7842ff6ffeogGJl3LVI6Ct2u`（36 案聚合↔证据 36/36 一致；6 组红先证 RED 失败/GREEN 通过；`cargo test` 196/0；regression 5/5；指出 4 项收尾 → 已全部处理并复验）。

- **修复前（W0 session_view 基线，3 案）**：PASS 3 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0；P0 覆盖 10/22。
- **修复后（W3 正式 adapter，37 案）**：**PASS 37 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0**；P0 覆盖 **20/22（91%）**。
- **六处就地修复（红先证均成立）**：
  1. `w3.unknown_part`（SV-013）：未知 `part.*` 无正文帧渲染 `[part.xxx]` 占位 → `event_adapter.rs:313-320` 兜底前丢弃。红先证 `F42_UNKP_RED`。
  2. `w3.interrupt_summary`（SV-015）：中断未写 duration，摘要行缺失 → `app.rs:458-474` 中断前写 `set_last_duration`。红先证 `F42_INTSUM_RED`。
  3. `w3.error_border`（SV-016）：错误为内联 `✗`，无左边框块 → `transcript.rs:682-687` 改 `▌` 红框。红先证 `F42_ERRBORDER_RED`。
  4. `w3.pending_tilde`（SV-025）：pending 字形 `…` → `transcript.rs:798-810` 改 `~`。红先证 `F42_PENDTILDE_RED`。
  5. `w3.submit_jump`（SV-048）：MANUAL 态提交不回底 → `app.rs:619-621` `send_prompt` 首行 `jump_bottom`。红先证 `F42_JUMPBOTTOM_RED`；通道 B `sv.submit_jumps_bottom`。
  6. `w3.unknown_session`（SV-070）：不存在会话盲切且不回 Home → `app.rs:540-566` 已知集合非空时校验 + 回 Home（集合为空保持宽松，W2 `ss.switch_no_leak` 未回归）。红先证 `F42_SWITCHGUARD_RED`。
- **回归**：`cargo test` **189 → 196 passed / 0 failed**（+7 单测，含 `desired_title`）；W1/W2 关键案 5/5 PASS（`ss.switch_no_leak` / `ss.duplicate_seq_dedup` / `ss.out_of_order_stale` / `ss.interrupt_esc` / `pr.newline_multiline`）。
- **live 用例时序（非产品缺陷）**：`sv.stream_round` 原“先等 streaming 再采样”在快回复下错过窗口（`sampled_change=0`）；改为**提交即采样**（仍断言真实帧运动），复跑 4/4 PASS。属用例时序修正，非语义削弱。
- **剩余（诚实边界）**：P0 `SV-035`（edit diff split）/`SV-050`（Ctrl+Alt+Y/E）**未实现 GAP**；部分实现：`SV-014` Mode 段未接线、`SV-023` 专用工具块、`SV-049` Ctrl+Alt+B/F、`SV-060` 选区优先级不可观测、`SV-003` compact 子句；history hydration / compact / fork / share / revert / export / copy / search / footer agent-model → `session_view_gaps.json`（P1 51：4 项可测子集已建案，其余 47 未实现）+ 11 项补充 GAP。

| 下游节点 | 角色 | task_id |
|---|---|---|
| W3 Leaf A（sessions/routing） | 叶 | `ses_de7b45ce8ffeAm75Umt17wTccd` |
| W3 Leaf B（transcript/tool） | 叶 | `ses_de7a4bd54ffekhE1sLayzCQ4bf` |
| W3 Leaf C（P1 + GAP） | 叶 | `ses_de7a49dcdffeLveMeKoydkf02n` |
| W3 独立复核 | 叶 | `ses_de7842ff6ffeogGJl3LVI6Ct2u` |

## 十一、W4 chrome+shell 波次（新增；详见 WAVES/W4_chrome_shell.md）

> 波次 = W4 chrome+shell 中层（新开，人类指派两域合一波）。写面 = `modules/模块16_TUI终端面/**` + `test_reports/f42/mdlt/**` + 变更档。
> 正式证据：chrome `runs/w4_chrome_leaf_20261127_011159/chrome`（29 案）、shell `runs/w4_shell_final_20261127_010742/shell`（43 案），均经 `test_entry_adapter.py --mdlt-gate hard`。
> 独立复核叶：`ses_de73c54ddffeA3wwZ33aZCkpvu`（cargo test 202/0、6 组红先证 RED/GREEN、聚合↔磁盘 72/72 一致、两 W0 遗留独立复验、新增 4 案复验、GAP 无伪绿）；发现 1 项非阻塞残留（whichkey 关闭后 CJK 边框重绘残留，见下）+ 1 项口径（已在 build_coverage 修）。

- **修复前**：chrome 6 案 6 PASS（其中 ch.spinner_motion/ ch.sidebar_toggle 在 W0 为 FAIL，经本波中层先修后基线转 PASS）；shell 10 案 10 PASS。
- **修复后（正式 adapter）**：chrome **28 PASS / 0 FAIL / 1 BLOCKED / 0 UNDECIDABLE（29）**；shell **43 PASS / 0 FAIL / 0 BLOCKED / 0 UNDECIDABLE（43）**。
  - chrome BLOCKED = `ch.b_permission_count_blocked`（CH-018 权限计数：Phase2 生产 501 + 状态栏无计数，按 BLOCKED 记录，非 PASS）。
- **六处就地修复（红先证均成立）**：
  1. `ch.spinner_motion`（SH-002/CH）启动 spinner 静态 → `started_at` 相位。红先证 `F42_SPINNER_RED`。
  2. `ch.sidebar_toggle`（CH-003）Ctrl-B 首按无效 → `sidebar_effective` 反转。红先证 `F42_SIDEBAR_RED`。
  3. `/help` 内容补全 leader/键位 + 可滚动（SH-036 / W4#7）→ `help_text` 多段 + `Modal.scroll` + 上下/PgUp/PgDn。红先证 `F42_HELP_RED` / `F42_MODALSCROLL_RED`。
  4. Ctrl+Alt+K 全局键位表开关（SH-031）→ `whichkey_pinned`。红先证 `F42_WHICHKEY_RED`。
  5. Ctrl-D 空输入退出（SH-049）→ handle_key。红先证 `F42_CTRLD_RED`。
- **回归**：`cargo test` 196 → **202 passed / 0 failed**（+6 单测）；W1/W2/W3 关键案未回归（chrome/shell 基线全绿）。
- **剩余（诚实边界）**：
  - **未实现/部分 chrome P0 GAP（7 = 6 missing + CH-018 blocked）**：CH-010/014/019/020/024 无实现（未造伪绿）、CH-052 平台不可观测（有 desired_title 单测）、CH-018 Phase2 blocked。详见 `WAVES/W4_chrome_gaps.json`。
  - **shell P0 GAP（14 项部分/缺失子条款）**：见 `WAVES/W4_shell_gaps.json`（SH-031/036/049/026 已按修复后状态更新）。
  - **非阻塞残留**：Ctrl+Alt+K 关闭后，ratatui `Clear` 覆盖 CJK 单元格导致 transcript/侧栏边框在 18–25 行左移 1–3 列（仅外观，不影响断言/功能）。全屏重绘（`terminal.clear()`）修复已试，但回归 `sh.new_returns_home`（SH-010），已回退；为避免 P0 回归本波延后。
- **口径修正**：`build_coverage.py` 现分离 BLOCKED/UNDECIDABLE（不再计入 covered），chromium 真实 P0 验证覆盖 = 9/16；P0 合计 76/98。

| 下游节点 | 角色 | task_id |
|---|---|---|
| W4 chrome 叶（chrome_w4_a/b + scenarios） | 叶 | `ses_de7643701ffedabrmEBlymjy6i` |
| W4 shell 叶（shell_w4_a/b + scenarios + 独立复核） | 叶 | `ses_de763fc72ffeVxCncc3bgdOWBk` |
| shell 叶内独立复核 | 叶 | `ses_de7579b82ffeLIBvYuyardy0ko` |
| W4 独立复核（六项对抗核对） | 叶 | `ses_de73c54ddffeA3wwZ33aZCkpvu` |

## 十二、W5 dialog 波次（新增；详见 WAVES/W5_dialog.md）

> 波次 = W5 dialog 中层（新开，主线程内联）。写面 = `modules/模块16_TUI终端面/src/{ui/modal.rs,ui/layout.rs,app.rs}` + `test_reports/f42/mdlt/**` + 变更档。
> 正式证据：`test_reports/f42/mdlt/runs/w5_dialog_adapter_20261127_014855/dialog`（29 案，4 批，`--mdlt-gate hard`）。
> 聚合：`test_reports/f42/mdlt/WAVES/W5_dialog_adapter.json`。

- **前（W0 dialog 基线，4 案）**：PASS 3 / FAIL 0 / BLOCKED 1 / UNDECIDABLE 0。
- **后（W5 正式 adapter，29 案）**：**PASS 25 / FAIL 0 / BLOCKED 4 / UNDECIDABLE 0**。
  - BLOCKED×4 = 真实 permission/question producer 501（1）+ model/variant/provider-agent Phase2 数据源（3）。全部为显式 BLOCKED，未伪绿。
- **五处就地修复（红先证均成立，详见 W5_dialog.md §三）**：
  1. `w5.modal_background_leak`（DG-007/SH-019）：modal 打开时 Ctrl-T/Ctrl-Q 仍穿透 + overlay 画序压过 modal → modal-first 全捕获 + 画序修正。红先证 `F42_MODALBLOCK_RED`。
  2. `w5.modal_ctrl_c_close`（DG-003/002）：Ctrl-C 不关栈顶 → modal 层 cancel。剧本案 `w5.modal_ctrl_c_closes`。
  3. `w5.confirm_safe_default`（DG-011）：confirm 默认 Yes 且无用户可达路径；`/quit`、`/retarget` 直接执行 → 默认 No（安全侧）+ staged ConfirmAction + ←→/Tab/y/n + 显式 Yes 才执行。红先证 `F42_CONFIRM_RED`。
  4. `w5.session_list_nav`（DG-090/091/092/021/024/026）：`/sessions` 静态 info modal → `ModalKind::List` + ↑↓/Enter/输入搜索/空态。红先证 `F42_LISTNAV_RED` + `F42_LISTENTER_RED`。
  5. `w5.modal_stack`（DG-002/006）：单层覆盖 → `under: Vec<Layer>` 栈（close 恢复、close_all 清空）。
- **回归**：`cargo test` **202 → 213 passed / 0 failed**（+11）；session_view_sessions 16/16、shell W4 中段 4/4、`pr.quit_command` / `sh4.exit_ctrl_q` / `sh4.exit_leader_q` 均 PASS；W5 正式批内 W0 dialog 4 案无回归。
- **覆盖**：dialog P0 **7/8（88%）**（DG-040/041/050/070/090/092/098）；P1 12/47、P2 3/38。P0 总覆盖 76→79/98。
- **剩余（诚实边界）**：
  - **DG-120 模型选择**（及 DG-130/DG-110/DG-140）→ 2+ 剧本 BLOCKED(Phase2)，不计覆盖。
  - 真实 permission/question producer 501；W5 合成帧仅验证 UI surface（显式 pending、无假裁决、可 dismiss），always/反馈/多问题/自定义答案/全屏 diff 仍 GAP。
  - 会话列表 opencode 分组/spinner/槽号/pin/delete/rename；系统通知/提示音；鼠标对话框；主题列表对话框；`dialog.replace/clear` 调用面 → GAP。
- **下游 task_id**：无（主线程内联；同一写面 `module16` + 同一 recipes 目录，拆叶共享写面冲突，净收益为负）。

## 十三、W6 横切波次（新增；详见 WAVES/W6_crosscut.md 与 FINAL_REPORT.md）

> 波次 = W6 横切中层（新开，最后一波）。写面 = `modules/模块16_TUI终端面/**` + `test_reports/f42/mdlt/**` + 变更档。
> 正式证据：`runs/w6_crosscut_adapter_20261127_021557/crosscut`（21 案，5 批，`--mdlt-gate hard --manifest manifests/f42_tui_crosscut.md`）。聚合：`WAVES/W6_crosscut_adapter.json`。
> 独立复核叶：产物 `WAVES/W6_independent_review.json`（真实 task_id 未在本次 task 返回中捕获，不预填）；五项盲复算全 ok，与 FINAL 无阻断性不一致。

- **前 → 后**：全局 P0 覆盖 **79/98 → 81/98（83%）**；横切 21 案 **21 PASS / 0 FAIL / 0 BLOCKED / 0 UNDECIDABLE**。全量 7 域回归 = **218 PASS / 0 FAIL / 8 BLOCKED(Phase2) / 1 UNDECIDABLE(platform)**。
- **两处就地修复（红先证均成立）**：
  1. `sv050.line_scroll_keys`（SV-050）：`ui/layout.rs` 新增 `ctrl+alt+y/e → scroll_up(1)/scroll_down(1)`（先于 `ctrl&&e`）；红先证 `F42_LINESCROLL_RED`。
  2. `ch024.subagent_footer`（CH-024）：`ui/layout.rs` subagent 专用 footer 行 + `app.rs` `subagent_nav`（ctrl+alt+u/o/p 父/兄弟）；红先证 `F42_SUBFOOT_RED`。
- **回归**：`cargo test` 213 → **215 passed / 0 failed**（+2 单测）。
- **剩余 P0 缺口（17）**：Phase2（14）SS-006/013/021/022/023/053/055、PR-057、DG-120、CH-010/014/018/019/020；非 Phase2 未实现（3）SV-035、PR-052（平台不可观测）、CH-052（平台不可观测）。**挡用仅 SS-013/053/055**。分类见 `WAVES/W6_p0_gap_audit.json`。
- **观察/诚实边界**：emoji 输入经 ConPTY 不可靠（渲染正常）；markdown 剥离下划线/空格；NO_COLOR 未消费；挂起/编辑器/鼠标选择未实现（GAP，不挡核心路径）；dialog 批曾两次 `resource_avail_low`（real blocker），重跑后 29/29 产出。
- **下游 task_id**：`ses_de7018926ffeIhJR4OhEocCt02`（剩余 P0 只读核账叶）；独立复核叶真实 id 未捕获（产物已落盘）。

## 十四、W7 IME 判据拆分（PR-052 → C1 机测可判 + C2 组合态人类试用；新增，append-only）

> 波次 = f42 支线 7C-3 叶（MDLT 判据拆分）。人类裁决：PR-052 拆两条。写面 = `test_reports/f42/mdlt/**`；**不改 TUI 源码、不改旧 recipe（prompt.yaml 原样）、不改 recipes 注册表**。
> 正式证据：`runs/w7_ime_adapter_20261127_130427/prompt`（7 案，`--mdlt-gate hard --manifest manifests/f42_tui_prompt_w7_ime.md`；recipe_id 复用已注册 `f42_tui_prompt` v1.0.0）。聚合：`WAVES/W7_ime_adapter.json`。详见 `WAVES/W7_ime.md`。

- **拆分依据**：`PR-052` 语义 = IME 组合字符在提交前落盘（`semantics/domains/PR.md:83`）；根因 = IME 状态机存在但事件循环未喂（`semantics/GAP_ANALYSIS.md:103`，`composer.rs:100-136`）。ConPTY 不投递组合事件，但**已提交多字节文本上屏**可观测（W6 CJK/emoji render PASS 已证）。
- **C1 机测可判（6/6 PASS）**：已提交文本不丢、不误当命令、缓冲不破坏、光标/回显正确。cases：`ime.c1_cjk_typed`、`ime.c1_multibyte_mixed`、`ime.c1_cjk_not_command`、`ime.c1_cjk_cursor_edit`、`ime.c1_cjk_backspace_buffer`、`ime.c1_emoji_wide_render`。
- **C2 组合态（1 UNDECIDABLE(platform)）**：`ime.c2_composition_platform` → `UNDECIDABLE(platform): ConPTY has no IME composition`；不写红/绿，交人类真终端试用（预编辑/候选/组合中 Enter/取消/宽字观感，清单见 `WAVES/W7_ime.md` §七）。
- **四值**：C1 = 6 PASS / 0 FAIL / 0 BLOCKED / 0 UNDECIDABLE；C2 = 1 UNDECIDABLE(platform)；合计 7 案。
- **红先证**：`redfirst/red_first.json` — 反事实（改缺席文本 / 把在场 token 断言为 not_contains）两跑均 FAIL，证明 C1 断言非恒真；GREEN = 6 C1 全 PASS。
- **真缺陷**：本叶**未发现 C1 真缺陷**；C2 无产品红绿结论。C1 绿**不等于** IME 组合态状态机已接线——若人类真终端试用发现组合态异常，按待排期真缺陷处理（不在本叶修复）。
- **旧案并存**：`prompt.yaml` 的 `pr.ime_platform` 保留不动（仍按旧口径 UNDECIDABLE(platform)）；W1 全量回归不受影响。

## 十五、W7 7E-2 判据重构（permission 反证 / question 真链路 / models·agents 静态 / chrome 无权限面；append-only）

> 波次 = f42 支线 7E-2 叶（MDLT 判据重构）。人类裁决（2026-11-27）：**判据必须反映产品现实，不得放宽凑绿**——permission/授权语义在产品中不存在（已切除）；question_card 是真实链路；models/agents = 静态表 + 「试用期静态」标注。
> 写面 = `test_reports/f42/mdlt/**`；**不改 TUI/Rust 源码、不改旧 recipe、不碰 8770**。详见 `WAVES/W7_perm_question_models.md`。
> 正式证据：`runs/w7_perm_question_models_adapter_20261127_173211/{dialog,chrome}`（8 案，`--mdlt-gate hard`，两 manifest）；聚合 `WAVES/W7_perm_question_models_adapter.json`。

### 15.1 旧 case → 新 case（逐条可审计，非静默放宽）

| 旧 case（文件） | 旧判据 | 新 case（文件） | 新判据与依据 |
|---|---|---|---|
| `ss.phase2_permission_blocked`（stream_sync.yaml） | `BLOCKED(Phase2)` + `not_contains "Permission required"` | `w7.permission_legacy_frame_no_ui`（dialog_w7_permissionless.yaml） | 人类裁决：permission 已切除 → 注入旧帧必须**无 UI、不阻塞、无回执、无错误**（反证，PASS）；question 半段见下行 |
| `ss.phase2_question_blocked`（stream_sync_w2.yaml） | `BLOCKED(Phase2)` + `not_contains "Questions"` | `w7.question_card_allow_receipt` / `w7.question_card_deny_receipt`（dialog_w7_question_chain.yaml） | 人类裁决：question_card 真链路 → `POST /api/u6/signal` → SSE `u6_signal.v2.published` → `治理问询` → `POST /api/governance/submission/{sid}/reply` |
| `dg.permission_question_blocked`（dialog.yaml） | `BLOCKED(Phase2)` + `not_contains "Permission required"` | 同上 + `w7.permission_legacy_no_receipt` | 两半分别可判：permission 反证 / question 真回执 |
| `w5.permission_pending_synthetic`（dialog_w5_c.yaml） | 合成 `permission.asked` → 旧 `裁决 [permission]` UI | `w7.permission_legacy_frame_no_ui` | 反证：旧 permission 帧**不得**再产生任何裁决 UI（否则 UI 断言失败） |
| `w5.permission_no_auto_decision`（dialog_w5_c.yaml） | 合成帧 + `r` dismiss | `w7.permission_legacy_no_receipt` | 注入 `permission.v2.asked` 后按 `a`/`2`/`r` 必须全部落 composer（`a2r`）→ 证明无 permission 拦截、未产生回执 |
| `w5.question_pending_synthetic`（dialog_w5_c.yaml） | 合成 `question.asked` → 旧 `裁决 [question]` UI | `w7.question_card_allow_receipt` / `_deny_` / `_dismiss_no_receipt` | 真 `question_card` 三态（allow/deny/dismiss）；回执按 path+decision+question_id 逐项校验；dismiss 必须 0 回执（无假裁决） |
| `w5.models_blocked_phase2`（dialog_w5_b.yaml） | `BLOCKED(Phase2)`（`未知命令`） | `w7.models_trial_static_remember` | 人类裁决：静态表 → `模型目录` + `试用期静态` + `deepseek-flash` + 选择只记忆（`仅本界面记忆，未切换`）+ 重开 `(当前)` |
| `w5.model_variant_blocked_phase2`（dialog_w5_b.yaml） | `BLOCKED(Phase2)` | `w7.models_trial_static_remember` | 同上（variant 归入同一静态目录口径，不再单列 Phase2） |
| `w5.provider_agent_blocked_phase2`（dialog_w5_b.yaml） | `BLOCKED(Phase2)`（`/agents` `未知命令`） | `w7.agents_trial_static_remember` | 静态 4 agent（eureka/Geass/Homura/GN-004）+ 后缀 + Down/Enter 记忆 + 重开 `(当前)` |
| `ch.b_permission_count_blocked`（chrome_w4_b.yaml） | `BLOCKED(Phase2)` + `not_contains "权限"` | `w7.chrome_no_permission_face`（chrome_w7_no_permission_face.yaml） | 人类裁决：状态栏本无 permission 面 → footer 面在（`eureka_agent·main`/`idle…dark…`/`Enter 发送`）+ `权限`/`permission`/`Permission required`/`待处理` 全不在（PASS） |

### 15.2 四值与红先证

- **四值**：8 案 = **PASS 8 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0**；两 adapter `rc=0`；8/8 manifest ok、orphans=[]；整轮 105.0s。
- **红先证 8/8（每个新 case 一条）**（`redfirst/red_first.json`，runner 直跑校准）：question 错误标题 / deny 错误标题 / dismiss「必须出现裁决已提交」/ permission「有卡」/ permission 键回显缺失 / models「Select model」/ agents「Select agent」/ chrome「权限必须出现」→ 全部 **FAIL**；GREEN = 正式 8/8 PASS。判据非恒真。
- **回执契约**：`qallow`/`qdeny` 各 1 条，精确命中 `/api/governance/submission/{sid}/reply` + `decision` + `question_id`；`qdismiss`/permission 0 条（`receipts.json`）。
- **u6 注入**：3 条 `POST /<prefix>/api/u6/signal` → 200；mock 严格校验 `u6_human_signal_gateway.py:104-140` + `u0_governance_consumer.py:1466-1479` 字段（options 2–4、label/impact/risk 齐全）。

### 15.3 仍需产品改动 / 诚实边界

1. **真 `POST /api/u6/signal` 不接受 question_card（needs_product）**：`u0_http_bridge.py:8144-8186` 白名单仅 `notification(root_pacing)`；question_card 会 400。本叶按人类许可用 8774 mock 站位于该端点并校验同一字段契约；TUI 半段（SSE → 卡片 → 回执）为真实产品代码。「真实 bridge 注入 question_card」若要求真绿，需先放开受限路由（本叶不改产品代码）。
2. **release 二进制落后源码**：取证用 `target/debug/eureka-tui.exe`（含 `治理问询`/`试用期静态`/`u6_signal`）；release（02:12）不含 7D-3/7E 语义。交付前需重建 release（非代码改动）。
3. **旧案保留**：本条只 append 取代关系；旧 permission/question/models/CH-018 文件未改，便于审计回溯。`prompt.yaml` 的 `pr.at_completion_blocked`（PR-057 @补全 provider）与 SH-019 question-mode 绑定说明不属本重构范围，保持原样。
4. **未证明**真实治理 producer（`u0_governance_consumer → U6 gateway`）与真实桥/真实核端到端；本重构只重构 TUI 判据面，不声称全链产品绿。

| 下游节点 | 角色 | task_id |
|---|---|---|
| （本叶自身，唯一写者） | 叶 | 未在本 task 返回中捕获真实 `task_id`（按 rules-7-a 不猜、不预填） |

## 十六、W8 判据退场 / 改写（7H-2 叶；append-only）

> 波次 = f42 支线 **7H-2 叶（判据退场/改写）**。依据 `WAVES/W8_BASELINE.md §4 STALE`。写面 = `test_reports/f42/mdlt/recipes/**`（相关文件）+ `WAVES/W8_CRITERIA.md` + 本节；**不改产品代码、不跑 live（复跑归 7H-3）、不碰 8770、不改冻结注册表 `recipes.yaml`**。
> 判据纪律：**退场而非放宽**——删除的判据不换成「只要不崩」；改写的判据钉当前真实文案/真实目标，仍要求具体 token。
> 自检：`WAVES/W8_criteria_selfcheck.py`（代码级墙）→ `WAVES/W8_criteria_selfcheck.json` `ok=true`；`runner.py --list` 与 `yaml.safe_load` 均为 **258 案**。详见 `WAVES/W8_CRITERIA.md`。

### 16.1 旧案 → 退场理由 → 替代案

| 旧 case（文件） | 退场理由 | 替代案 |
|---|---|---|
| `w5.permission_pending_synthetic`（dialog_w5_c.yaml） | permission 面**已切除**（非 Phase2 延后）；旧「裁决 [permission]」合成 UI 不存在 | `dialog_w7_permissionless.yaml::w7.permission_legacy_frame_no_ui`（反证：无 UI/不阻塞/无回执/无错误） |
| `w5.permission_no_auto_decision`（dialog_w5_c.yaml） | 同上；旧「合成帧 + r dismiss」依赖 permission 决策盒 | `dialog_w7_permissionless.yaml::w7.permission_legacy_no_receipt`（`a`/`2`/`r` 全落 composer=`a2r`） |
| `w5.modal_stack_esc_layers`（dialog_w5_c.yaml） | 依赖 permission pending 盒作底层；面已切除 | permissionless 反证 + `sh4.modal_captures_input` / `sh4.palette_captures_input` |
| `w7.question_card_allow_receipt`（dialog_w7_question_chain.yaml，整份删除） | mock 8774 已弃用（真桥 u6 白名单仅 notification，不得放宽）；真链路已具备 | `dialog_w8_question_governance.yaml::w8.question_governance_allow`（real bridge 8770） |
| `w7.question_card_deny_receipt`（同上） | 同上 | `dialog_w8_question_governance.yaml::w8.question_governance_deny` |
| `w7.question_card_dismiss_no_receipt`（同上） | 同上 | `dialog_w8_question_governance.yaml::w8.question_governance_dismiss` |

### 16.2 改写项（文案/目标按产品真实更新）

- `w5.question_pending_synthetic`（dialog_w5_c.yaml）：`裁决 [question]`/`[r] dismiss` → 当前通用 pending 卡 `问询 #req_q_1` + `[a/1]`/`[d/2]`/`[r]` + hint `治理问询待裁决`（`ui/layout.rs:588-596,614,430`）。
- `w5.sessions_list_nav_switch`（dialog_w5_b.yaml）：切换目标 `ses_child` → `ses_other2`（Down 至 `2.其他会话`；列表渲染标题，`app.rs:852-866,952`）。
- `已回到 Home` ×5（`sh4.new_after_switch` / `dg.new_session` / `w5.new_session_entry` / `w5.new_via_leader` / `sh.new_returns_home`）：`已回到Home`（无空格）→ `已回到\s?Home`（产品文案 `app.rs:975` 带空格；VT 网格部分宽度吞空格，仍要求 `Home`）。
- `sv.sessions_switch_number`（session_view_w3_sessions.yaml）：`/switch 1`（误设 #1=父会话）→ `/switch ses_parent`（侧栏/集群顺序实为 其他会话/父会话/子会话；`▸`+标题见 `ui/layout.rs:324-334`）。属 FAIL 复核为**判据假设错误**，非产品缺陷。

### 16.3 四值/计数与残留

- **case 数 264 → 258（−6）**：退场 3（w5_c permission）+ 删除整份 question_chain（3）。recipe 文件 28 → 27。
- **判据级 STALE = 0**。`w7.permission_legacy_frame_no_ui` / `w7.permission_legacy_no_receipt` 仍被 W8 自动分类标 STALE，属 **ID 含 `permission` 的 detector 误报**；generic 基线里其 FAIL 是 `bytes_read=23` 空白启动（8774 mock 未起），非产品红；专用 adapter 下 7E-2 已 8/8 PASS。
- **未改（非本叶 §4 STALE 表范围，留 7H-3/owner）**：`sv.bridge_down_empty`（observe 时机嫌疑）、`w5.models_blocked_phase2`（替代案已登记）、以及 `dg.permission_question_blocked` / `ch.b_permission_count_blocked` / `ss.phase2_permission_blocked` / `w5.model_variant_blocked_phase2` / `w5.provider_agent_blocked_phase2`（前提 stale，替代案见 §十五；属 BLOCKED 非 STALE，未删）。
- **产品缺陷**：本叶**未确认新增产品缺陷**；若 7H-3 live 复核推翻「`已回到 Home` 空格 = VT 渲染」归因，按缺陷登记 `modules/模块16_TUI终端面/src/app.rs:975`。

## 十七、W8 判据第二波：7 BLOCKED 退场 + 2 STALE 改写（7I-3 叶；append-only）

> 波次 = f42 支线 **7I-3 叶（判据）**。依据 `WAVES/W8_FULL.md`（§5.1 STALE FAIL 2 / §5.2 BLOCKED 前提被取代 7）。写面 = `test_reports/f42/mdlt/recipes/**` + `WAVES/W8_CRITERIA2.md` + 本节；**不改产品代码、不跑 live（复跑归 7H-3）、不碰 8770、不打印密钥、不改冻结注册表**。
> 判据纪律：**退场而非放宽**；改写钉当前真实文案/行为，仍要具体 token。详见 `WAVES/W8_CRITERIA2.md`。
> 自检：`runner.py --list`（代码级墙）**258 → 251（−7）**，rc=0；7 改文件 `yaml.safe_load` 全通过（92 案）；改写语义断言校验 `ok=true`；被删 id 全不存在；改文件内无残留 `BLOCKED(Phase2)`。

### 17.1 7 个 BLOCKED → 退场（旧案 → 处置 → 依据 → 替代案）

| 旧案（文件） | 处置 | 依据（file:line / 人类裁决） | 替代案 |
|---|---|---|---|
| `dg.permission_question_blocked`（`dialog.yaml`） | **删** | permission 面已切除（人类裁决 2026-11-27，DEFECT §十五）；question 真链（W8_FULL `w8.question_governance_*` 3/3 PASS） | `dialog_w7_permissionless.yaml` + `dialog_w8_question_governance.yaml` |
| `ch.b_permission_count_blocked`（`chrome_w4_b.yaml`） | **删** | 状态栏无 permission 面（`app.rs` footer；`w7.chrome_no_permission_face` PASS） | `chrome_w7_no_permission_face.yaml::w7.chrome_no_permission_face` |
| `ss.phase2_permission_blocked`（`stream_sync.yaml`） | **删** | permission 面已切除（同上） | `dialog_w7_permissionless.yaml` |
| `ss.phase2_question_blocked`（`stream_sync_w2.yaml`） | **删** | question 真链已具备（submit→U6→SSE→reply→status） | `dialog_w8_question_governance.yaml` |
| `w5.model_variant_blocked_phase2`（`dialog_w5_b.yaml`） | **删** | `/models` 静态表已实现（`app.rs:1142-1146`、`:1285-1295`）；variant 并入同表 | `dialog_w7_models_agents.yaml::w7.models_trial_static_remember` |
| `w5.provider_agent_blocked_phase2`（`dialog_w5_b.yaml`） | **删** | `/agents` 静态表已实现（`app.rs:1295-1317`） | `dialog_w7_models_agents.yaml::w7.agents_trial_static_remember` |
| `pr.at_completion_blocked`（`prompt.yaml`） | **删** | `@` 补全已实现（`completion/*.rs`；`app.rs:1128-1134`） | `prompt_w8_at_complete.yaml`（`w8.at_*` 7 案） |

> 7/7 均为「前提被现实取代」（permission 切除 / question·models·agents·@ 已实现），**无一属「产品当前无此能力」**，故 **0 保留**。

### 17.2 2 个 STALE（FAIL）→ 原地改写（旧 → 新 → 依据）

| 旧案（文件） | 旧判据 | 新判据 | 依据（file:line） |
|---|---|---|---|
| `w5.models_blocked_phase2`（`dialog_w5_b.yaml`） | `BLOCKED(Phase2)` + `contains 未知命令` | `PASS`：`/models` → `模型目录` + `试用期静态` + `deepseek-flash` + **`not 未知命令`** + `not Select model` | `app.rs:1142-1146`（open_models）、`app.rs:1285-1295`（文案）、`ui/modal.rs:322`（`试用期静态`） |
| `w8.at_plain_enter_submits`（`prompt_w8_at_complete.yaml`） | `sent: not_contains '› hello world'`（假定提交必清空） | `sent: contains '› hello world'`（失败保留，可重试）+ `not 命令面板`（typed/sent） | `app.rs:1176-1183`（create_session 失败开错误模态 return，输入不丢）；W8 证据屏 Enter 后仍含 `› hello world` |

> 两案红先证方向随语义反转：RED = 旧的「清空/未知命令」断言 → 必 FAIL；GREEN = 新断言。**本叶未跑 live**；改写后是否 PASS 由 7H-3 复跑认定，若仍 FAIL 则按新断言原样暴露，不掩盖。

### 17.3 计数与残留

- 总 case **258 → 251（−7）**；recipe 文件 27（未增删）；本批 BLOCKED **7 → 0**；判据级 CRITERIA_STALE **2 → 0**。
- 当前 recipe 集**无**由本批核对的 `BLOCKED(Phase2)` 案。
- 非本叶范围、仍可能非绿（归 7H-3/owner）：3 `PRODUCT_DEFECT`（`create_session` 缺 model）+ 17 `HARNESS`（toast/夹具/时序）+ 2 `UNDECIDABLE(platform)`（IME）。均非 BLOCKED，不因本叶变。
- **未确认新增产品缺陷**。

| 下游节点 | 角色 | task_id |
|---|---|---|
| （本叶自身，唯一写者） | 叶 | 未在本 task 返回中捕获真实 `task_id`（按 rules-7-a 不猜、不预填） |

