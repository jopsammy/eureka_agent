# W3 · session_view 波次收口（2026-11-26）

> 角色：W3 session_view 波次中层（新开）。职责 = 补全该域 MDLT 剧本 → 跑 → **原地修** → 复跑，直到该域 P0 正常（Phase2 依赖允许 BLOCKED 但写明）。
> 写面：`modules/模块16_TUI终端面/**` + `test_reports/f42/mdlt/**` + 变更档；未改 `opencode/**`（参考仓）、`public/**`、`.eureka/**`、cherry、F702、其他 modules、`current-note.md`；未 git；`Cargo.toml` / `main.rs` 冻结；未新增 crate。
> 正式证据根：`test_reports/f42/mdlt/runs/w3_session_view_adapter_20261126_234535/session_view`（37 案 / 5 批，adapter rc 全 0）。
> 正式入口：`test_reports/_harness/test_entry_adapter.py --mdlt-gate hard`（manifest `f42_tui_session_view` v1.0.0，**未改 manifest**）。
> 独立复核：`ses_de7842ff6ffeogGJl3LVI6Ct2u`（36 案时点；聚合↔证据 36/36 一致、红先证 6/6、`cargo test` 196/0、regression 5/5；其 4 项收尾建议已全部处理并在最终 37 案复跑）。

## 一、四值（修复前 / 修复后）

| 阶段 | 案数 | PASS | FAIL | BLOCKED | UNDECIDABLE |
|---|---|---|---|---|---|
| 修复前（W0 session_view 基线） | 3 | 3 | 0 | 0 | 0 |
| **修复后（W3 正式 adapter，37 案）** | **37** | **37** | **0** | **0** | **0** |

- 37 案 = 基线回归 3（`session_view.yaml`）+ W3 sessions/routing/scroll 16 + W3 transcript/tool 14 + W3 P1 可测子集 4。
- **过程异常（非产品结论，已归因并消除）**：
  1. **live 用例时序**：`sv.stream_round` 原“等 streaming 再采样”，在快回复下采样窗开始时流已结束（`sampled_change=0`）→ 改为**提交即采样**（仍断言真实帧运动），复跑 4/4 PASS。**非语义削弱**。
  2. **资源门中途触发**：一次分批跑到 b4 时系统 `avail` 跌破 6144MB → adapter 按规则拒跑（`resource_avail_low`），该 4 案在内存恢复后经正式 adapter 复跑全 PASS。最终 coherent run 5 批全部 rc=0。
- **Phase2 依赖**：session_view 域本轮**无** permission/question 数据面依赖；未用 BLOCKED 掩盖任何未实现项。

## 二、覆盖（该域）

- **P0：10/22 → 20/22（91%）**（`COVERAGE.md` §二 session-view）。新增覆盖：SV-001/013/014/015/016/023/024/025/049/070；沿用 SV-003/006/018/019/020/047/048/055/060/072。
  - 每项域内 ≥2 案（含基线）：见 `COVERAGE.md` 逐项 → case 列表。
- **P0 剩余 2 项（未实现，显式 GAP，不伪绿）**：
  - `SV-035` — edit 工具 unified/split diff + 行号 + 语法高亮（无专用 diff 渲染器）。
  - `SV-050` — Ctrl+Alt+Y / Ctrl+Alt+E 逐行滚动（无键位绑定）。
- **P0 部分实现（已在 `session_view_gaps.json` 逐条登记）**：
  - `SV-014` Mode 段未接线（`event_adapter.rs:292` 恒传 `None`；model+duration 已覆盖）。
  - `SV-023` 专用工具块渲染（图标分派 + generic 回退已覆盖；14 类专用块未实现）。
  - `SV-049` Ctrl+Alt+B/F 未绑定（PageUp/PageDown 已覆盖；固定 10 行，非半页）。
  - `SV-060` 选区优先级不可观测（headless 无文本选区；已用“点击无动作”代理覆盖，登记 accepted residual）。
  - `SV-003` compact 子句（compact 自身不存在；打开/提交吸附底部已覆盖）。
- **P1：4/51 可测子集已建案**（SV-021 reasoning `·` 前缀、SV-028 bash 块、SV-043 generic 多行、SV-052 Home/End 跳首末）；其余 47 项 + 11 项补充（history hydration / compact / fork / share / revert / export / copy / search / footer agent·model / OS title / 交互式列表选择）→ `session_view_gaps.json` 与 `WAVES/W3_p1_gaps.md` 逐项显式登记。
- **W3 结构性剧本（无 session_view 库存 id，`semantic_ids: []`，不计入 P0 覆盖）**：`sv.cluster_indent_highlight`（父子缩进 + 高亮随当前会话移动 + 只读）、`sv.long_title_truncate`（侧栏长标题截断 `…`）、`sv.bridge_down_empty`（`○ 未连接` + `（无会话）`）、`sv.error_footer`（footer `⚠`）、`sv.new_home`（`/new` 回 Home）。此外会话列表/切换/空态/越界/重复切换等由 `sv.sessions_*` / `sv.switch_*` 覆盖。

## 三、逐缺陷根因 + 修法 + 红先证

### F1 `SV-013` 未知 part 不渲染（`w3.unknown_part`）

- 现象：`part.snapshot` 等未知 part 渲染 `[part.snapshot]` 占位行。
- 根因（修前）：`apply_event` 仅对带 `text/content/full` 的 part 结算；未知无正文 `part.*` 落到兜底 `adapt_value`。
- 修法：`event_adapter.rs:313-320` 兜底前——`part.*` 且无 `text/content/delta/full` → 丢弃。
- 红先证：`cargo test unknown_part_is_not_rendered` — `F42_UNKP_RED=1` → 断言占位存在（失败，证明非恒真）；GREEN 通过。
- 证据：`.../b4/svb.unknown_part_guard/screen`（PASS 6/6，`NOISE`/`[part.snapshot]` 均不在）。

### F2 `SV-015` 中断摘要行（`w3.interrupt_summary`）

- 现象：中断后只有 `■ interrupted` 独立行，摘要行（`▣`）不出现。
- 根因（修前）：`request_interrupt` 未记录 duration；摘要行需 model/duration/mode。
- 修法：`app.rs:458-474` 中断前 `set_last_duration(busy_since.elapsed)`，再 `mark_interrupted`。
- 红先证：`cargo test interrupt_summary_shows_interrupted_meta` — `F42_INTSUM_RED=1` → 失败；GREEN 通过。
- 证据：`.../b2/svb.interrupt_esc_meta/screen`（PASS 7/7，`▣ · 1.0s · interrupted` + `■ interrupted`）。

### F3 `SV-016` 错误左边框块（`w3.error_border`）

- 现象：错误以内联 `✗ 文本` 展示。
- 根因（修前）：`PartKind::Error` 前缀 `✗ `。
- 修法：`transcript.rs:682-687` 改 `▌ `（U+258C）红框 + error 色。
- 红先证：`cargo test error_part_renders_left_border` — `F42_ERRBORDER_RED=1` → 失败；GREEN 通过。
- 证据：`.../b2/svb.error_border/screen`（`▌ 会话错误: BOOMERR`，attr fg=Red，footer `⚠` 在）。

### F4 `SV-025` pending 字形 `~`（`w3.pending_tilde`）

- 现象：未完成工具显示 `…`。
- 根因（修前）：`tool_state_glyph` running/pending/start → `…`。
- 修法：`transcript.rs:798-810` → `~`。
- 红先证：`cargo test pending_tool_shows_tilde` — `F42_PENDTILDE_RED=1` → 失败；GREEN 通过。
- 证据：`.../b4/svb.tool_icons_pending/screen`（`$ ~ bash running` / `⚙ ~ weirdname running`）。

### F5 `SV-048` 提交回底（`w3.submit_jump`）

- 现象：MANUAL 态提交 prompt 后仍停留。
- 根因（修前）：`send_prompt` 未重置 scroll。
- 修法：`app.rs:619-621` `send_prompt` 首行 `scroll.jump_bottom()`。
- 红先证：`cargo test submit_jumps_to_bottom` — `F42_JUMPBOTTOM_RED=1` → 失败；GREEN 通过。**通道 B**：`sv.submit_jumps_bottom`（滚轮 MANUAL → 提交 → FOLLOW，PASS 5/5）。
- 证据：`.../b1/sv.submit_jumps_bottom/screen`。

### F6 `SV-070` 不存在会话回 Home（`w3.unknown_session`）

- 现象：任意非空 id 盲切；数字越界仅弹 modal 且不回 Home。
- 根因（修前）：`switch_session` 无存在性校验、错误分支不改变视图。
- 修法：`app.rs:540-566` 已知会话集合**非空**时校验目标；未知（或数字越界）→ 错误 modal + toast + `create_new_session()`（Home）。集合为空保持宽松（避免误伤 W2 `ss.switch_no_leak`）。
- 红先证：`cargo test switch_unknown_session_returns_home` — `F42_SWITCHGUARD_RED=1` → 失败；GREEN 通过。
- 证据：`.../b2/sv.sessions_list_missing/screen`（`会话不存在: ghost（已返回 Home）` + Home 提示）；`sv.switch_number_oob`。

### F7（覆盖）`CH-052` OS 标题（单测，非 MDLT）

- `layout.rs` `desired_title` 单测：Home=`eureka`、会话=`eureka · …shortid`、busy 追加 `…`；退出清空在 `run_terminal`。
- 诚实边界：VT 网格**不可观测** OS 标题（ConPTY 不暴露 window title）→ 仅单测 + 平台边界登记（SUP-010），不造伪绿 case。

## 四、`cargo test` 与回归

- 修前：**189 passed / 0 failed**；修后：**196 passed / 0 failed**（+7 单测：6 修复 + `desired_title`），`cargo build --release` 成功。
- 红先证 6 组两跑：RED rc=101（真失败）/ GREEN rc=0（独立复核复算一致）。
- W1/W2 关键回归（独立复核直跑 runner）：`ss.switch_no_leak` 3/3、`ss.duplicate_seq_dedup` 3/3、`ss.out_of_order_stale` 3/3、`ss.interrupt_esc` 6/6、`pr.newline_multiline` 4/4 —— 未见本轮改动破坏。

## 五、方法与基建（本波新增）

- 新增确定性剧本：`recipes/session_view_w3_sessions.yaml`（16 案）、`session_view_w3_transcript.yaml`（14 案）、`session_view_w3_p1.yaml`（4 案）；新增场景 `recipes/scenarios/{sva_,svb_,svc_}*.json`（回放桥 `harness/replay_server.py`，绑定 127.0.0.1:0，不碰共享核/桥）。
- 正式跑器：`test_reports/f42/mdlt/w3_session_view_adapter.py`（分批 ≤300s/批，唯一入口 adapter，`--mdlt-gate hard`，`--parallel 1 --no-window`）。
- 资源门复跑器：`test_reports/f42/mdlt/w3_session_view_rerun.py`（有界重试，avail≥6144 才跑；本轮仅用于资源/时序异常复算）。
- 断言面：功能（状态/结果）+ 显示（`contains_at`/`line_regex`/`ordered`/`region_bounds`）+ 反馈（summary `▣`/颜色/图标/`MANUAL↔FOLLOW`/toast），并对关键修复做行为级断言（非仅“存在”）。
- 已知 harness 边界：`screen.find`（去控制序列文本索引）与 `assertions.attr_at`（网格列）在宽字后错位 → footer `⚠` 等宽字后颜色不作断言（仅存在）；`replay_server` 对 `sessions: []` 回退默认主会话 → 真正空列表用 dead bridge 验证（**未改 harness**）。

## 六、剩余项（诚实边界）

1. **未实现（P0）**：`SV-035`（edit diff split/行号/语法高亮）、`SV-050`（Ctrl+Alt+Y/E）。
2. **部分实现（P0，已登记）**：`SV-014` Mode 段未接线；`SV-023` 14 类专用工具块；`SV-049` Ctrl+Alt+B/F + 半页；`SV-060` 选区优先级（平台不可观测，代理覆盖）；`SV-003` compact 子句。
3. **P1**：51 项中仅 4 项可测子集建案（SV-021/028/043/052 的部分语义），其余 47 项未实现（V2 投影/历史裁剪/工具专用块/diff 视图/fork·revert·copy·export/子代理 footer 等）。
4. **补充未实现（11）**：history hydration（SS-013/021/022/023 数据面）、compact、fork、share、revert、export、copy、search/filter、footer agent·model、OS title（不可观测）、交互式会话列表选择。
5. **平台边界**：headless ConPTY 无文本选区、VT 无 window title → 相关语义只能代理/单测或登记 accepted residual。

## 七、下游 task_id（逐字）

| 节点 | 角色 | task_id | 产物 |
|---|---|---|---|
| W3 Leaf A（sessions/routing/scroll/status/cluster） | 叶 | `ses_de7b45ce8ffeAm75Umt17wTccd` | `recipes/session_view_w3_sessions.yaml` + `scenarios/sva_*.json`（15 案，校准 15/15 PASS） |
| W3 Leaf B（transcript/tool/summary/error） | 叶 | `ses_de7a4bd54ffekhE1sLayzCQ4bf` | `recipes/session_view_w3_transcript.yaml` + `scenarios/svb_*.json`（14 案，校准 14/14 PASS） |
| W3 Leaf C（P1 + GAP） | 叶 | `ses_de7a49dcdffeLveMeKoydkf02n` | `recipes/session_view_w3_p1.yaml`（4 案）+ `session_view_gaps.json` + `WAVES/W3_p1_gaps.md` |
| W3 独立复核 | 叶 | `ses_de7842ff6ffeogGJl3LVI6Ct2u` | `runs/indep_w3_verify_20261126_234000/**` + 7 项核验结论 |

## 八、复算命令

```powershell
# 正式（分批，经 adapter；需 avail>=6144MB）
python test_reports\f42\mdlt\w3_session_view_adapter.py

# 资源/时序异常的有界复跑
python test_reports\f42\mdlt\w3_session_view_rerun.py

# 单案（调试，非正式证据）
$env:PYTHONPATH="D:\eureka_agent\test_reports\f42\mdlt"; $env:PYTHONIOENCODING="utf-8"
python test_reports\f42\mdlt\harness\runner.py --cases test_reports\f42\mdlt\recipes\session_view_w3_sessions.yaml `
  --case-id sv.submit_jumps_bottom --out test_reports\f42\mdlt\runs\dbg_submitjump --deadline-s 60

# 红先证（各跑一次 RED，应失败）
$env:F42_UNKP_RED='1';        cargo test unknown_part_is_not_rendered
$env:F42_INTSUM_RED='1';      cargo test interrupt_summary_shows_interrupted_meta
$env:F42_ERRBORDER_RED='1';   cargo test error_part_renders_left_border
$env:F42_PENDTILDE_RED='1';   cargo test pending_tool_shows_tilde
$env:F42_JUMPBOTTOM_RED='1';  cargo test submit_jumps_to_bottom
$env:F42_SWITCHGUARD_RED='1'; cargo test switch_unknown_session_returns_home
```
