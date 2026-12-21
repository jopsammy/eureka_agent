# f42 W7M — 人类试用反馈修复批（逐条结论）

> 角色：f42 支线 7M 中层 lead（人类试用反馈修复批）。单写者纪律：`app.rs` 与 `layout.rs` 各只有一个写者（本中层）。
> 叶：A = W7M live forensics（before）`ses_dde4d702effemTooK2EYzDQthv`；B = W7M after-evidence + independent verify `ses_dde302900ffeB22raeaaP1hh5i`。
> 时间：2026-11-28（本机）。真实桥：`http://127.0.0.1:8770`（全程未重启 8770/核）。
> 交付 exe：`modules/模块16_TUI终端面/target/release/eureka-tui.exe`
> SHA256：`F0445A7CA8EFE38CE1A06EDD63A21888900C595EFA8679BEE4F31A3B349A1792`（2,578,432 B）
> `cargo test`：`344 passed; 0 failed; 1 ignored`（盲跑复核一致）。

---

## 0. 九条速览

| # | 人类反馈 | 结论 | 四值 |
|---|---|---|---|
| 1 | 很多显示问题；是否没上现代 TUI 模拟器？自带启动器？ | **已解释 + 给设计**：根因是应用状态机/布局缺陷，不是终端能力缺陷；自带启动器方案见 §1 | 已解释（不写代码） |
| 2 | 下方 `streaming` 一直滚、永不停止 | **已修**：终态识别 + `turn_closed` 闭锁 + 30s「无响应」兜底 | PASS（单测红绿 + 真机 before/after） |
| 3 | TUI 汇报拿不到子代理返回 | **已修（数据源存在）**：父会话一行「[子代理] … 完成」，去重不刷屏 | 单测 PASS；live 子代理端到端未单独复跑 → UNDECIDABLE(live) |
| 4 | 下方一大堆一行行、无信息增量 | **已修**：同名工具连续行聚合为单行 + 状态行「工具 bash×N」；保留错误/裁决 | PASS（3 行→1 行红绿） |
| 5 | 配色能否固定/默认 solarized | **已修**：Solarized Dark 为默认（真实 RGB + base03 背景），保留 light，`/theme solarized` | PASS（单测 + 渲染） |
| 6 | 与 GUI 使用差异很多 | **已解释 + 收窄**：列出已对齐/仍差异项 | 已解释 |
| 7 | 贤者/指挥/疯狂在哪里设置 | **已修**：`/mode` 查看/切换（走 `/api/governance/mode` + UI token），状态行档位徽标；无权限明确提示 | 实现 PASS（GET 真机验证；未实切以避免副作用） |
| 8 | `Ctrl+X` 面板等一会自己消失 | **已修**：去掉 tick 2s 自动关闭；仅 Esc / leader 键 / 再次 Ctrl+X 关闭 | PASS（单测「61s 仍在」+ 真机 6s 仍在） |
| 9 | 空的新 session 界面装修 | **已修**：欢迎屏（项目名/档位/主题/5 常用命令/一句话），有内容后不干扰 | PASS（空白行 31→24，非空 4→11 行） |

---

## 1. 第 1 条专章：模拟器/终端能力与这些缺陷的关系 + 自带启动器设计

### 1.1 书面结论：这些显示问题**不是**“没上现代 TUI 模拟器”造成的

九条中的 2/3/4/7/8/9 的根因全部落在**应用自己的状态机与布局逻辑**，与终端是不是“现代模拟器”无关：

- `streaming` 永不停：`bridge/event_adapter.rs` 在 text-delta/reasoning/tool 帧上无条件 `touch_busy()`，而 `idle` 清 `busy` 之后**晚到的 delta 又把它重新点亮**；同时旧的“看到 `*terminal*` 就 return”分支**把 `session.terminal` 直接吞掉、从不清 `busy`**。即使在 kitty/Windows Terminal 里跑，同样的状态机也会一样永转。
- `Ctrl+X` 2s 消失：`app.rs` 的 tick 里有一个**写死的 2 秒 `leader_armed` 超时**，与终端无关。
- 子代理无返回：TUI 只渲染 `current_session` 的内容帧，子会话帧被会话过滤丢弃；这是**订阅/投影策略**，不是终端能否显示的问题。
- 一堆逐行噪声：工具心跳被逐行 upsert 成 row；这是**渲染聚合**问题。
- 欢迎屏空白：`is_home()` 条件是 `transcript 空 && current_session 为 None`，新 session（selected 但空）就被判成“非 home”，于是大片空白；这是**判定条件**问题。

反过来，**终端能力确实影响审美与保真度**，但属于“降级”而非“功能坏掉”：
- Solarized 是 24-bit truecolor RGB。Windows Terminal / ConPTY 支持 24-bit；老旧 conhost 可能把 `Rgb` 降到 16 色。
- CJK 宽字符列宽、鼠标/括号粘贴、alt-screen、redraw 频率依赖终端。TUI 已用 `TestBackend` 做确定性网格快照（测试侧“模拟器”），生产侧不应强依赖某个模拟器。

**一句话**：换成现代模拟器不会修好这些缺陷（它们已在本批修复）；模拟器只决定“颜色是否 24-bit、字符是否对齐、输入是否顺滑”。

### 1.2 “自带启动器”可行方案（设计，不需现在写代码）

目标：人类双击即得到一个 **固定 profile 的现代终端**，且在任何情况下都能降级运行。

1. **能力探测（启动前，纯读环境）**
   - 已是 Windows Terminal：`WT_SESSION` 存在 → 直接用。
   - truecolor：`COLORTERM` 含 `truecolor`/`24bit`，或 `TERM`/`TERM_PROGRAM` 已知支持 → truecolor 主题；
   - 否则 → 256/16 色降级主题（Solarized 的近似色）。
2. **优先 re-exec 进现代终端**
   - 若未在 Windows Terminal：探测 `wt.exe`（PATH / Microsoft Store 路径）→ `wt.exe -p "Eureka" <exe> --bridge ...`。
   - 备选：wezterm / alacritty（若存在）。
   - 设置 `COLORTERM=truecolor`、初始尺寸、字体 Cascadia Mono、`colorScheme: "Solarized Dark"`。
3. **固定 profile 生成（一次性）**
   - 生成/合并一个 Windows Terminal `settings.json` 片段：profile 名 `Eureka`，`colorScheme: "Solarized Dark"`，字体、光标、`startingDirectory`、`commandline` 指向 TUI。
   - 不覆盖用户已有配置（结构化 merge，幂等）。
4. **降级链**
   - 无 `wt.exe` → 在**当前控制台**启动（功能不受影响，仅颜色/字体退化）。
   - `enable_raw_mode` 失败（无控制台，如 DETACHED）→ 明确报错退出（现有 pywinpty 负控已证）。
5. **不做的事**：不把“必须某个模拟器”作为运行前提；不自带一整个终端渲染器（成本远大于收益，且缺陷根因不在渲染器）。

> 结论：**先修应用逻辑（本批已做），再以启动器提升观感**。启动器是“体验增强”，不是“缺陷修复”。

---

## 2. 逐条：现象 → 根因 → 修法 → 证据 → 四值

### 2（A）`streaming` 永不停

**现象（before，真机）**：发 `只回复四个字符：OK42` 后，`OK42` 于 1077ms 上屏，但底部状态行从 568ms 起一直 `streaming…` 到采样窗末 22002ms，全程无 `idle`；末帧 `streaming… 21s`。另见计时器在 ~1.3s 被重新起算（屏幕出现 `▣ · 1.3s` 后又归零）。

**根因（file:line）**：
- `src/bridge/event_adapter.rs:503` `touch_busy()` 无条件置 `busy=true`；被 `reasoning/text-delta`（~393/431 区）与 `tool`（~533）调用。
- `src/bridge/event_adapter.rs:200-207`：旧逻辑把任何含 `terminal` 的帧当“诊断投影”直接 `return`，**`session.terminal` 从不清楚 `busy`**。
- 终态 `idle` 清 `busy` 之后，**晚到的 delta 再次 `touch_busy`**；此后没有第二个 `idle` → 永久 `streaming`（真机计时器重置即此机制）。

**修法（file:line）**：
- `event_adapter.rs:200` 收窄为 `is_tx_projection`（仅 `transaction_id+state` 才当诊断）。
- 新增 `is_turn_terminal()`（`event_adapter.rs:534`）+ `close_turn()`（:519）：`session.terminal` / `session.idle` / `state=terminal` / `status∈{idle,done,complete,terminal}` 一律收口；`session.next.*` 显式排除。
- `turn_closed` 闭锁：`touch_busy`（:503）在 `turn_closed` 时直接 return；新用户回合（`message.user`）与 `send_prompt` 重新开锁（`app.rs:1231` / `event_adapter.rs` 用户帧分支）。
- 30s 无事件兜底：`expire_timers`（`app.rs:225`）置 `stalled`；状态行显示「⚠ 无响应… Ns」而非永转（`layout.rs:554`）。

**证据**：
- before：`test_reports/f42/waves/7M/before/before_result.json`（`streaming_last_ms=22002, idle_first=null, final=streaming, observed_streaming_stuck=true`）
- after：`test_reports/f42/waves/7M/after/after_result.json`（`streaming_last_ms=509, idle_first_after_prompt_ms=1034, final=idle, observed_streaming_stuck=false`；turn2 长流 30 行亦 2626ms 回 idle）
- 单测：`session_terminal_closes_busy_red_first`、`late_delta_after_idle_does_not_rearm_busy_red_first`、`stall_flag_after_30s_without_events_red_first`（RED 全 FAILED，GREEN 全过）。

**四值：PASS**（单测红绿 + 真机 before/after）。

---

### 8（B）`Ctrl+X` 面板等一会自己消失

**现象（before）**：`\x18` 后面板 502ms 出现，最后一次出现 2007ms、2509ms 已消失（≈2.0–2.5s 自动消失，4/4 复现）。

**根因**：`app.rs` tick 里的 `leader_armed` **2 秒超时**（旧 `app.rs:203-207`）。

**修法**：删除该超时（现 `expire_timers`（`app.rs:225`）**不再处理 leader_armed**）；关闭路径只保留 `ui/layout.rs:1216` `handle_key`：Esc / leader 动作键 / **再次 Ctrl+X**（toggle）；`app.rs:727` `on_escape` 亦先关 leader。

**证据**：before `ctrlcx_panel_last_ms=2007, persisted=false`；after `ctrlcx_panel_first_ms=501, last=5518, persisted=true`（6s 窗末仍在）。单测 `ctrl_x_panel_persists_past_60s_red_first`（把 opens 时间设为 61s 前再 `expire_timers`，仍 active；RED 反向 FAILED）。

**四值：PASS**。

---

### 3（C）拿不到子代理返回

**现象**：TUI 只把 `current_session` 的内容帧放进转录，子会话内容帧被会话过滤丢弃 → 父会话“什么都看不到”。

**数据源核查（存在，不是无源）**：
- 桥 SSE 为**全局**流（`/api/event`），子会话的 `session.created`（带 `parentID`）与 `session.status{state:terminal}` / `session.idle` **都会广播**；`event_adapter::index_session` 已把子会话及其 `parentID` 收进 `view.sessions`（`event_adapter.rs` index_session）。
- `GET /api/session`（真机）返回子会话 `parent_id/parentID`；`GET /api/session/:sid/children` 端点存在（桥侧归约）。

**修法**：在会话过滤**之前**检测“该帧属于当前会话的子会话且为终态”→ 父转录追加**一行** `[子代理] <label> 完成`，`seen_child_done` 去重（`event_adapter.rs:559` `surface_child_done`；调用点在 `apply_event` 会话作用域段）。子会话其余内容仍被过滤，不刷屏。

**证据**：单测 `child_completion_summarised_in_parent_once_red_first`（喂真实帧形状 `session.created` + `session.status idle state=terminal`，断言恰好 1 行「子代理 ChildA 完成」；重复 idle 不重复；RED 反向 FAILED）。

**四值**：单测 **PASS**；**live 子代理端到端未在本批单独复跑 → UNDECIDABLE(live)**（不冒充产品红绿）。数据源与接线已由单测 + 真机列表接口证据支撑。

---

### 4（D）footer/转录逐行噪声

**现象**：工具心跳/每次 step-tool 被逐行 upsert；工具重的回合变成“一大堆一行行”。

**根因**：`transcript.rs` 对每个 tool part 各出一行（`logical_rows` / `styled_logical_lines`），无同名聚合。

**修法（file:line）**：
- 展示层：同名**连续** tool part 聚合为一行 `[工具] <name> ×N · 失败n · 进行m`（`transcript.rs:445` logical / `:616` styled）。
- 状态行聚合：`ViewState.tool_counts` 等 + `handle_tool`（`event_adapter.rs:621`）按 `call_id` 去重计数；状态行显示「工具 bash×N [...]」（`layout.rs:611`）。
- 保留：错误（`PartKind::Error`）、治理问询（pending overlay）、工具名+结果计数。

**证据（裁剪前后条目数）**：单测 `tool_calls_counted_once_per_call_and_coalesced`：3 个同名 `bash` 调用（各 running+completed 心跳）→ **裁剪前 3 行**、**裁剪后 1 行** `[工具] bash ×3`；计数每 call 一次（3，不是 6）。RED 反向断言 3 行 → FAILED。

**四值：PASS**。

---

### 5（E）Solarized 默认配色

**现象**：默认非 solarized；人类希望固定/默认 solarized。

**修法（file:line）**：
- `ui/theme.rs`：`Theme::Dark`（默认，`name()="solarized"`）改用**真实 Solarized Dark RGB**（`BASE03=(0,43,54)` :23 等；yellow/cyan/red…），新增 `bg()`（:66）铺 base03 背景，`layout.rs` 首帧全屏填底色；
- `Theme::parse` 接受 `solarized`/`solarized-dark`/`dark`/`d`/`ember` → Solarized Dark；`light` 保留；
- `/theme solarized` 可切换；状态行显示主题名；空 session 与有内容均验证（`status_line`/`render_home`）。

**证据**：`cargo test` 中 `solarized_dark_uses_real_palette_values`（断言 base03/yellow/cyan/red 具体值）、`names_and_parse_roundtrip`、`theme_name_shown_in_status`、`home_welcome_ribbon_for_empty_new_session`（含 `solarized`）。RED（`F42_THEME_RED`）反向 FAILED。

**四值：PASS**（24-bit 保真取决于终端，见 §1；老 conhost 会降级但不影响可读性）。

---

### 7（F）贤者/指挥/疯狂模式设置

**现象/问题**：人类不知道档位在哪设。

**结论与修法（file:line）**：
- 桥端点已存在且真机验证：`GET /api/governance/mode` → `{"mode":"贤者","tier":"sage",...}`；`POST /api/governance/mode` 需 `X-Eureka-Mode-Token`（UI 唯一通道；token 文件默认 `modules/模块0_核适配层/data/logs/bridge_mode_token`，已存在）。
- TUI 新增：`ui/command.rs:59` `GovMode{Sage,Command,Madness}`（wire `sage/command/madness`，标签 贤者/指挥/疯狂）；`/mode` 裸命令=查看；`/mode sage|command|madness`（或中文）=切换；leader `m` 查看。
- `bridge/client.rs:236` `set_governance_mode`（带 token 头，**不打印 token**）、`:1204` `parse_mode_label`、`:1169/:1188` token 解析；
- `app.rs:1481` `refresh_gov_mode`（启动一次性 GET，非致命）、`:1514` `request_gov_mode`（无 token → 明确「无权限…」；失败 → 「档位切换失败: …」）；
- 状态行档位徽标「档位 贤者/指挥/疯狂」（`layout.rs:589`）。

**证据**：真机 GET 返回 `sage/贤者`；`Cargo.toml` token 文件存在（43B）；单测 `parse_mode_label_reads_get_and_post_shapes`、`humanize_mode_maps_three_tiers`、`gov_mode_wire_label_cycle_red_first`、`set_gov_mode_surfaces_outcome`（RED `F42_MODELABEL_RED`/`F42_GOVMODE_RED` FAILED）。

**四值**：实现 **PASS**（解析/标签/token/错误路径单测 + GET 真机）；**未执行真实 POST 切换**（避免改变正在运行系统的档位，属有意不产生副作用）→ live-switch = 未演练（非红非绿）。

---

### 9（G）空的新 session 装修

**现象（before）**：首页转录内区 35 行里 31 行空白，仅 4 行非空（logo/副标题/连接/一行提示）。

**根因**：`is_home = transcript 空 && current_session 为 None`（旧 `layout.rs:130`）——新 session（已选中但空）被判非 home。

**修法（file:line）**：`is_home` 改为 `transcript.is_empty() && 无 error && 无 pending`（`layout.rs:165`）→ 启动与新空 session 都显示欢迎屏；`render_home`（`layout.rs:298`）加档位/主题 ribbon、5 条常用命令（`/new`、`/mode`、`/theme solarized`、`/sessions`、`/help`）、一句话提示；有真实内容后 `is_home=false`，不干扰。

**证据**：before `home_blank_lines=31`（4 非空）→ after `home_blank_lines=24`（11 非空）；单测 `home_welcome_ribbon_for_empty_new_session`、`home_hidden_once_transcript_has_content`。

**四值：PASS（改进）**。诚实注记：35 行里仍余 24 行空白，属竖向留白；若人类要“填满式”卡片面板可再迭代（属观感取舍，非缺陷）。

---

### 6 GUI 使用差异（解释 + 收窄）

- **已对齐**：会话列表/切换、健康连接指示、主题、档位查看与切换（新）、欢迎屏、子代理完成提示、工具活动聚合、中断/退出确认。
- **仍是差异（诚实）**：TUI 是键盘范式（无鼠标面板密集操作）；`/models`、`/agents` 仍为“试用期静态目录，仅界面记忆，不实切”；治理裁决仅 root 面可选、spawned 面无入口；GUI 的档位拨动与 TUI `/mode` 共用同一桥 UI token 通道。
- 结论：本批把“信息-动作缺口”收窄到“键盘 vs 鼠标 + 静态目录”两类；不是缺陷回归。

---

## 3. 关键实现锚点（file:line）

| 主题 | 位置 |
|---|---|
| 终态识别 | `src/bridge/event_adapter.rs:534` `is_turn_terminal` |
| 收口/闭锁 | `src/bridge/event_adapter.rs:519` `close_turn`、`:503` `touch_busy`、`:301` 早收口 |
| 子代理摘要 | `src/bridge/event_adapter.rs:559` `surface_child_done` |
| 工具聚合 | `src/bridge/event_adapter.rs:621` `handle_tool`；`src/ui/transcript.rs:445/616` |
| 无响应兜底 | `src/app.rs:225` `expire_timers`；`src/ui/layout.rs:554` |
| Ctrl+X 持久 | `src/app.rs:225`（无 leader 超时）、`src/ui/layout.rs:1216`、`src/app.rs:727` |
| 档位 | `src/ui/command.rs:59`；`src/bridge/client.rs:236/1204/1169`；`src/app.rs:1481/1514`；`src/ui/layout.rs:589` |
| Solarized | `src/ui/theme.rs:23/66` |
| 欢迎屏 | `src/ui/layout.rs:165/298` |

---

## 4. 编译与不可变审计

- `cargo test --no-fail-fast`：**344 passed, 0 failed, 1 ignored**（叶 B 盲跑一致；日志 `test_reports/f42/waves/7M/cargo_test_full.log`）。
- 红先证矩阵（9 项），每项 RED 均**真实 FAILED**（`0 passed; 1 failed`），跑后 env 全部清空：
  `TERMINAL_BUSY / LATEBUSY / CHILD_SUM / TOOL_AGG / LEADER_PERSIST / STALL / MODELABEL / GOVMODE / THEME`。
- **未改 `Cargo.toml` / `src/main.rs`**：
  - `Cargo.toml` SHA256 `35AC5808963DC4CE1137208FC82B08B841B4E11F8B795F59CFD87769836D5AB8`（mtime 2026-11-26 01:30:02）
  - `src/main.rs` SHA256 `4BC703B484E43BFC49712E6BB03500056DA7A73EC7CA2513F1F8EB8E8D013F6A`（mtime 2026-11-26 01:30:19）
- 未新增 crate；未重启 8770/核；未打印任何密钥；未按名清场。
- **release 重建障碍与处置（诚实）**：`target/release/eureka-tui.exe` 被一个**非本批**的旧 TUI 进程 `pid 42596`（2026-11-27 23:13 起）占用，cargo 覆盖报 `os error 5 拒绝访问`。处置：把旧 exe **重命名**为 `eureka-tui.exe.prev_7m_pre`（仅构建产物，**未杀任何进程**），随后 `cargo build --release` 成功；`pid 42596` 全程未触碰（仍在运行旧镜像）。新 exe SHA 见文首。

---

## 5. 证据索引

- BEFORE（叶 A）：`test_reports/f42/waves/7M/before/`（`before_result.json`、`frames/`、`raw_stream.txt/.raw`、`replicates_summary.json`）
- AFTER（叶 B）：`test_reports/f42/waves/7M/after/`（`after_result.json`、`before_result.json` 原样保留、`frames/`、`raw_stream.txt/.raw`）
- 全量测试日志：`test_reports/f42/waves/7M/cargo_test_full.log`
- 采集脚本：`test_reports/f42/waves/7M/w7m_live_probe.py`（含代码级 deadline + 只清自身 pid）

> 说明：该探针 `verdict` 语义为 **PASS = 复现「streaming 卡死」**，故 AFTER 的 `verdict=FAIL` 恰好表示“卡死未复现 = 符合修复预期”，**不是产品红**。真正的 after 判据见 `final_status_marker=idle` 与 `idle_first_after_prompt_ms=1034`。

---

## 6. 残余 / 需人类裁决

1. **欢迎屏留白**：24/35 行空白（较 31 改善）。若要“卡片填满式”，属观感取舍，需人类定调。
2. **live 子代理端到端**：本批仅单测 + 数据源证据，未单独跑一次真实子代理回合；标 UNDECIDABLE(live)。
3. **live 档位实切**：为避免改变运行中系统，未实际 POST 切换；GET 与错误路径已验证。
4. **终端保真**：老 conhost 可能降级 solarized 为 16 色；自带启动器为后续增强（§1.2），非本批缺陷。
5. **旧 TUI 进程 pid 42596**：非本批所起、未触碰；它仍跑旧镜像（旧 `streaming` 缺陷），建议人类按需自行关闭。
