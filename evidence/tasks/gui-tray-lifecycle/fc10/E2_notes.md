# E2 · module16 Rust TUI control client — notes（FC10 横切关联说明）

> 工作包：f48 `gui-tray-lifecycle` · E2（leaf）· 日期：2026-12-04 · 三值：**未闭合**
> FC10 承载 = E1/E2/E3 横切；本文件只登记 **E2 对 FC10 的关联部分**（系统退出请求半边）。
> FC12 主承载见 `../fc12/E2_notes.md` 与 `../fc12/E2_result.json`。

## E2 对 FC10 的关联

- FC10「TUI 退出命令弹二选一；选『彻底关 eureka 系统』由拥有该实例的 Electron 执行动态策略」——E2 提供该路径的**client 半边**：
  - `request_system_quit(descriptor)` → `POST <base>/control/system-quit`（Bearer token）；
  - 端点受理后由 Electron `onSystemQuit` → C2 执行动态策略（E2 **不做 kill**）。
- FC10 另一半（二选一 UI / spawned 仅当前 TUI）属 **E1/W3**（`command.rs`/`app.rs`/`modal.rs`/`layout.rs`）。
- 端点本体属 **E3**（`EurekaControlEndpoint.ts`）。

## 本点证据

- 单测 GREEN：`cargo test --quiet control::` → RC 0，13 passed（详见 `../fc12/E2_GREEN.log`）。
- 红先证 RED：`EUREKA_E2_RED=1` → 反事实用例失败（RC 101），证明「缺 token → 拒绝」非恒真（详见 `../fc12/E2_RED.log`）。

## 三值

- **未闭合**：E2 client 单测完成，FC10 端到端（TUI 注入 `/quit` 两路 + 端点收件 + 进程快照）需 E1 接线后经 live（VB-TUI）验证，尚未进行。
- 未写面：E1/W3 文件、Cargo.toml、public/、其它任何文件均未改。
