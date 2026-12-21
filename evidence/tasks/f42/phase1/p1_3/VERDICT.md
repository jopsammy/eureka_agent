# P1.3 VERDICT —— 输入/命令面（composer / command / modal）

- 判据：**FC2**（输入/命令面：composer/IME/斜杠/档位/权限显示）
- 三值：**未闭合**（FC2 整体依赖真实输入活测 `f42.p13.input` + UI loop 接线，均不在本叶能力内）
- 本叶贡献：**输入/命令/档位与权限显示状态机 = 通道 A 已绿**（27 项 `#[cfg(test)]` 单测 + 两跑红先证）
- 日期：2026-11-26
- 角色：f42-tui-surface Phase1 **叶（P1.3）**，由 Phase1 组级 lead 委派

## 1. 写面与边界（诚实）

- 只写（严格）：
  - `src/ui/composer.rs`
  - `src/ui/command.rs`
  - `src/ui/modal.rs`
  - `test_reports/f42/phase1/p1_3/**`（本目录）
- 未写（冻结 / 兄弟叶）：`src/main.rs`、`src/app.rs`、`Cargo.toml`（P1.0 冻结）；`src/ui/{mod,layout,transcript,scroll,cjk}.rs`（P1.2）；`src/ui/cluster_tree.rs`（P1.7）；`bridge/ surface/ decision/ glue/`。
- 未触碰：`public/**`、`.eureka/**`、cherry、其他 modules、`current-note.md`、git；未启停共享核/桥；未按进程名清场。
- 未引入新依赖（仅用 std；`unicode-width`/`crossterm`/`serde` 等既有依赖未新增用途）。

## 2. 保持 / 扩展的接口

| 模块 | 保持不变（兼容） | 扩展（新增，不破坏旧接口） |
|---|---|---|
| `Composer` | `Default`、`insert_char(&mut self, char)`、`take(&mut self) -> String`、`pub buffer: String` | `paste`（多字符 + 换行规整）、逻辑层 IME `ime_begin/ime_push_char/ime_backspace/ime_commit/ime_cancel/ime_preedit/is_composing`、`submit`（取走 + 历史）、`clear`、`is_empty`、`text`、`history`、`normalize_newlines` |
| `command` | `parse(line) -> Option<Command>`、`Command { name, args }`（`Default` + 可构造，新增 `PartialEq/Eq` 便于断言） | `ModeArg`、`Intent`、`CommandError`（含 `message`/`Display`）、`CommandSpec` + `COMMAND_TABLE`、`dispatch(&Command)`、`handle_line(&str)` |
| `Modal` | `Default`、`open(&str)`、`close()`、`pub visible`、`pub message` | `open_confirm`、`kind`、`choice`、`toggle_choice`、`confirm`、`cancel`；纯函数 `mode_text(ModeArg)`、`permission_text(PermissionStatus)` |

- 语义要点：
  - composer 的 IME 是**逻辑层组合缓冲（preedit/commit）**，不调用任何系统 IME API；`take()` 会先 commit 未提交的 preedit，避免静默丢字。
  - command 的 `dispatch` **只产出结构化意图（Intent）**，不执行网络/桥/文件动作；未知命令、缺参、非法档位均返回 `Intent::Error`。
  - modal 的 `mode_text`/`permission_text` 是**纯函数**，且 `ModeArg` 独立于 `decision::mode::SurfaceMode`（显示层不耦合安全关键的 mode 检测）。

## 3. 构建 / 测试命令与结果

构建隔离：

```powershell
$env:CARGO_TARGET_DIR="target\leaf_p13"
cargo test
```

| 跑次 | 命令 | 结果 |
|---|---|---|
| GREEN | `$env:CARGO_TARGET_DIR="target\leaf_p13"; cargo test` | `test result: ok. 87 passed; 0 failed`，`CARGO_EXIT=0` |
| RED | `$env:CARGO_TARGET_DIR="target\leaf_p13"; $env:P13_RED="1"; cargo test p13_red` | `test result: FAILED. 0 passed; 3 failed`，`CARGO_EXIT=101` |

- 本叶测试计数（从 GREEN 日志核实）：`ui::composer::tests` **10** + `ui::command::tests` **10** + `ui::modal::tests` **7** = **27**。
- 全库 87 passed 含兄弟叶（P1.1/P1.2/P1.5/P1.6/P1.7）已落测试；本叶未改其文件。

## 4. 红先证（两跑，同一判据能红）

三处反事实探针（`P13_RED=1` 时断言错误期望，必失败；未设时断言正确期望，通过）：

| 探针 | RED 行为（实测失败） | GREEN 行为 |
|---|---|---|
| `ui::composer::tests::p13_red_paste` | 期望粘贴保留 `\r\n` → 实际已规整为 `\n`：`left: "a\nb" / right: "a\r\nb"` | 断言 `a\r\nb` → `a\nb` 通过 |
| `ui::command::tests::p13_red_unknown_command` | 期望未知命令 → `Intent::Help` → 实际 `Error(UnknownCommand { name: "definitely-unknown" })` | 断言未知命令 → `Error(UnknownCommand)` 通过 |
| `ui::modal::tests::p13_red_mode_display` | 期望 `root == spawned` → 实际两者文本不同 | 断言 `mode_text(Root) != mode_text(Spawned)` 通过 |

- RED 日志：`red_run.log`（3 failed，exit 101）；GREEN 日志：`green_run.log`（27 项本叶 + 兄弟叶共 87 passed）。
- 结论：判据非恒真（能红），能可靠转绿。

## 5. 覆盖清单（通道 A）

- composer：字符插入 / 多行粘贴 / 换行规整（`\r\n`、`\r`→`\n`）/ Unicode 中文 / IME preedit→commit / IME cancel / `take` 提交待定 preedit / `submit` 历史与空白忽略 / `take` 清空。
- command：斜杠解析 / 非命令返回 `None` / 前导空白容忍 / 已知命令意图（help/quit/clear/mode/retarget）/ 未知命令拒绝 / `/mode` 缺参与非法值 / `/retarget` 缺 URL / 命令表条目全部可 dispatch / `handle_line` 普通文本返回 `None`。
- modal：默认隐藏 / info 开合 / confirm 状态机（toggle→confirm 选择回传并关闭）/ info 不受 confirm 关闭 / 档位文本 root≠spawned / 权限五态文本齐全且互异。

## 6. 接线 seam 现状（诚实边界，重要）

- **当前未接入 UI loop**：`run_terminal` / `run_loop` / `handle_key` 在冻结文件 `src/ui/layout.rs`，`App::tick()` 在冻结文件 `src/app.rs`。二者目前只处理 `q/Esc` 与滚动键，**没有 composer / command / modal 的实例与调用点**。
- 因此本叶交付的是**已实现且单测全绿的状态机模块**，不是"界面上已可输入"。**不谎称已接入界面。**
- 需主线程裁决的接线点（二选一，均需解冻一个冻结文件）：
  1. 解冻 `src/app.rs`：给 `App` 增加 `composer/command` 状态并扩展 `tick()`/事件入口（推荐，状态归属清晰）；
  2. 或解冻 `src/ui/layout.rs`：在 `handle_key` 增加字符/Enter/`/`/IME 分流，并新增 `modal` 叠加渲染钩子。
- 本叶已为接线预留纯入口：`composer::{insert_char,paste,submit,take,ime_*}`、`command::handle_line`、`modal::{open,open_confirm,confirm}` + `mode_text`/`permission_text`。

## 7. 通道 B（MDLT `f42.p13.input`）＝ 当前不可判定

同时不满足以下条件，未进入被测路径：

1. `8770` 桥未运行（无法驱动真实输入→命令→切档链路）；
2. `f42.p13.input` manifest 未在 `mdlt-machinery` 注册（recipe 不存在）；
3. 无人类终端可注入（本叶不启真实 `run_terminal` 交互）。

按 `rules-MDLT.md` 判 **`BLOCKED` / 当前不可判定**；**不写产品红/绿**。真实"输入/斜杠/切档"活测须待桥起 + manifest 登记 + 人类/终端窗口，并在接线完成后执行。

## 8. 证据清单

- `green_run.log`（`cargo test`，87 passed / 0 failed，`CARGO_EXIT=0`）
- `red_run.log`（`P13_RED=1 cargo test p13_red`，3 failed，`CARGO_EXIT=101`）
- 本 `VERDICT.md`
- 源码：`modules/模块16_TUI终端面/src/ui/{composer,command,modal}.rs`
- 隔离构建目录：`modules/模块16_TUI终端面/target/leaf_p13/`（隔离，不污染 baseline target）

## 9. 未闭合 / 阻塞 / 猜测项

- **未闭合**：FC2 整体（依赖真实输入活测 + UI loop 接线）；本叶状态机通道 A 已完成。
- **阻塞（接线）**：composer/command/modal 未被 loop 调用，需主线程裁决解冻 `app.rs` 或 `layout.rs` 增加钩子。
- **当前不可判定（通道 B）**：`f42.p13.input`（桥未起 + manifest 未登记 + 无终端）。
- **猜测/待确认**：`/mode` 命令语义当前仅切换**显示标签**（`ModeArg`），不改变真实 `SurfaceMode` 检测；真实档位/权限来源由 P1.4 与桥治理面承载，接线时须由主线程确认 `/mode` 是否允许影响实际模式（涉及 [V6] 安全模型）。

## 10. 本轮接线（R1，组 lead 执行；三值仍 未闭合）

- 主线程裁决 R1 已一次性解冻 `src/app.rs`（sha 记录见 `p1_0/FREEZE.json` 的 `freeze_v2`）；组 lead 在 `app.rs` 增装配调用点：`on_char / on_backspace / on_paste / submit_current_line / apply_intent`，并在 `layout.rs` 的 `handle_key` 把可打印字符 / Enter / Backspace 路由到 composer，`render_ui` 新增 composer 行并在状态栏显示 modal / 档位 / 权限标签。
- 即：composer/command/modal 现已**接入 UI loop 调用点**（Enter 走 `command::handle_line` → `apply_intent`；`/help` 开 modal；`/quit` 退出；`/clear` 清 composer；`/mode` 仅切显示；`/retarget` 调 `surface::retarget`）。
- 新增 app 接线单测（`app::tests`：typing→/help 开 modal、/quit 停、普通文本回显 transcript、paste 规整、set_cluster、spawned 无裁决入口）；全量 `cargo test` = **107 passed / 0 failed**。
- **三值仍 `未闭合`**：FC2 仍需通道 B 真实输入活测 `f42.p13.input`（桥未起 + manifest 未登记 + 无终端）；本轮仅证明"已接线 + 通道 A 绿"，不宣称闭合。
- `/mode` 仍仅切显示标签；是否影响实际 SurfaceMode 仍属 [V6]（未变）。
## Round update (2026-11-26 live-fix)
- D2 input throughput fixed (drain-all events in run_loop) + D6 prompt send wired (app.send_prompt).
- Live PASS (see _GROUP/round_live_fixes.md). FC2 still NOT closed (IME/paste not physically tested).
## Round update (2026-11-26 P1.3 bracketed paste fix: FAIL -> code-fixed + unit-proven)
- Root cause: run_loop handled only Event::Key (_ => {}); no EnableBracketedPaste; Event::Paste ignored; on_paste only in tests. So raw multi-line paste auto-submitted the first line; bracketed paste lost the 2nd line.
- Fix (src/ui/layout.rs):
  - run_terminal: write_paste_mode(stdout,true) after EnterAlternateScreen -> EnableBracketedPaste; unconditional teardown write_paste_mode(false) -> DisableBracketedPaste (covers panic/error paths).
  - run_loop routes every event via handle_event(); handle_event: Event::Paste(s) -> app.on_paste(&s) (multi-line insert, NO auto-submit); Event::Key unchanged.
  - render_ui composer row height = clamp(line_count,1,5) so multi-line is visible; buffer NEVER truncated (display capped at 5 lines); Enter still submits once via composer.submit() (whole multi-line content).
- Unit (cargo test; p1_3/paste_green.log): paste inserts `第一行\n第二行` without submit (transcript empty); submit() returns both lines; 4KB paste not truncated; write_paste_mode emits ESC[?2004h / ESC[?2004l.
- Red-first: F42_P13_PASTE_RED => rc=101 (paste_red.log); GREEN rc=0.
- E2E (ConPTY): UNDECIDABLE — pywinpty.write is translated by the console into key events, NOT raw CSI paste bytes, so this driver cannot inject a bracketed paste (app stayed alive, banner shown, but paste cannot be asserted). Real-terminal paste re-verify by device branch. Not faked.
- P1.3: still 未闭合 overall (real input/IME live + device re-verify); the paste DEFECT is code-fixed + unit-proven (not the old FAIL).

## FINAL closure-package block (2026-11-26)
- judgement: FC2
- three_value: NOT_CLOSED
- key_command: cargo test (paste_event_*, bracketed_paste_*) ; conpty paste probe (V2)
- red_first: F42_P13_PASTE_RED => rc=101 ; GREEN rc=0 (p1_3/paste_red.log, p1_3/paste_green.log)
- evidence: p1_3/VERDICT.md ; p1_3/green_run.log ; p1_3/red_run.log ; p1_3/paste_green.log ; p1_3/paste_red.log ; _LIVE/evidence/V2_paste.json ; _LIVE/evidence/V2_paste_bracketed.txt ; _LIVE/evidence/V2_paste_raw_multiline.txt
- residual/unproven: R3 real-machine paste UNDECIDABLE (ConPTY cannot inject CSI paste); IME composition BLOCKED(platform)
- NOTE: closure = human ruling + G2; NOT a closure declaration.
