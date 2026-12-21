# f48 E1 · 改动清单 / 判据映射 / 残余

## 1. 改动文件（绝对路径 + 区段）

1. `D:\eureka_agent\modules\模块16_TUI终端面\src\ui\command.rs`
   - `Intent` 枚举：`Quit` 拆为 `Intent::QuitCurrent` + `Intent::QuitSystem`（保留 `Debug/Clone/PartialEq/Eq`）。
   - `dispatch`：`quit|exit|q → Intent::QuitCurrent`；命令表 usage 仍为 `/quit`。
   - `mod tests`：既有 `Intent::Quit` 断言改 `QuitCurrent`；新增 `quit_aliases_map_to_quit_current`、`quit_system_intent_exists_and_is_constructible`。

2. `D:\eureka_agent\modules\模块16_TUI终端面\src\ui\modal.rs`
   - `ConfirmChoice`：保留 `Yes/No`，新增 `QuitCurrent/QuitSystem`；新增 `label()`（binary 仍输出 `Yes`/`No`）。
   - `Modal` + `Layer`：新增 `choices: Vec<ConfirmChoice>`（默认 `[Yes, No]`），随 snapshot/restore 保存。
   - 新增 `open_confirm_choices(message, &choices, default)`；`open_confirm_with` 委托为 binary `[Yes,No]`。
   - `toggle_choice()` 在 `choices` 内循环（不再硬编码 Yes/No 互换）；新增 `choices()`、`is_binary_confirm()`。
   - `mod tests`：既有二值用例保持；新增多选项循环/默认安全项/默认项强制入列用例。

3. `D:\eureka_agent\modules\模块16_TUI终端面\src\app.rs`
   - `ConfirmAction`：`Quit` → `QuitCurrent` / `QuitSystem`（保留 `Retarget`）。
   - `App` 新增 `system_quit_handler: Option<Box<dyn Fn() -> Result<(), String>>>` + `set_system_quit_handler`。
   - 新增统一入口 `request_quit()`：root/root_gui（`decision::root_spawned::can_decide`）→ `[QuitCurrent, QuitSystem, No]` 默认 `No`；spawned → 直接 `quit()`（无系统项、不调 handler）。
   - 新增 `request_system_quit()`：仅 `can_decide` 时执行系统退出，否则降级 `quit()`。
   - 新增 `default_system_quit()`（`control::client::from_process_env().and_then(request_system_quit)`）+ `execute_system_quit()`：成功→关当前；失败→诚实 toast + 仅关当前，**不 kill**。
   - `on_modal_confirm`：`QuitCurrent→quit()`、`QuitSystem→execute_system_quit()`、`No/None→不动作`；`Yes` 路径保留给 retarget。
   - `apply_intent`：`QuitCurrent→request_quit()`、`QuitSystem→request_system_quit()`。
   - `leader_action('q')` 与裸 `quit|exit|:q` 改经 `request_quit()`。
   - `mod tests`：重写既有 quit 用例；新增 root 二选一/spawned 直关/QuitSystem 成功/失败诚实提示/FC11 RED。

4. `D:\eureka_agent\modules\模块16_TUI终端面\src\ui\layout.rs`
   - Ctrl-Q、Ctrl-D(空) 改经 `app.request_quit()`。
   - modal `'y'/'n'` 快捷键仅对 `is_binary_confirm()` 生效（多选项不被误触）。
   - `render_confirm_modal` 按 `modal.choices()` 渲染（binary 仍 `[ Yes ] [ No ]`，多选项渲染中文标签）。
   - `mod tests`：`ctrl_q_quits_directly` 替换为 root 弹确认 / spawned 直关 / Ctrl-D+leader-q spawned / FC11 RED；新增多选项渲染与 y/n 不误触用例。

## 2. 判据映射

| FC | E1 承载内容 | 单测证据 |
|---|---|---|
| FC10 | root / root_gui `/quit` 展开「只关当前 TUI / 彻底关 eureka 系统」二选一 | `root_quit_command_opens_two_way_confirm_with_safe_default`、`root_gui_quit_command_also_opens_two_way_confirm`、`ctrl_q_root_opens_two_way_confirm`、`confirm_modal_renders_multi_choice_quit_options` |
| FC11 | spawned 仅「只关当前 TUI」，无系统退出项 | `spawned_quit_command_closes_current_without_system_option`、`spawned_request_quit_direct_and_system_quit_degrades`、`ctrl_q_spawned_closes_current_without_system_option`、`ctrl_d_and_leader_q_spawned_close_current_without_system_option`、RED 两跑 |
| FC12（app 层） | 系统退出失败不 kill，仅关当前 + 诚实提示 | `root_quit_system_failure_closes_current_with_honest_toast`（E2 客户端本体见 E2 证据） |

## 3. 残余 / 未闭合

- 通道 B / MDLT live TUI 全部未做：真实 `/quit` 两路注入 + 控制端点收件日志 + 后端 PID 快照（FC10）；`--surface-parent` spawned 真实 TUI（FC11）；停控制端点故障注入（FC12 端到端）。
- E1 三值 = **未闭合**（单测 ≠ 端到端）。
- 既有 cjk 存量失败（`src/ui/cjk.rs:186`，layout.rs 既有注释 U+2192）非本波引入，未修复。

## 4. 范围声明

- 仅写：`src/ui/command.rs`、`src/app.rs`、`src/ui/modal.rs`、`src/ui/layout.rs`（含各自 `mod tests`）。
- 未写：`public/**`、`.eureka/**`、`current-note.md`、cherry 任何文件、`control/*`、`main.rs`。
- 未按进程名 kill；本 crate 无 kill 代码。
- 未宣称全局闭合。
