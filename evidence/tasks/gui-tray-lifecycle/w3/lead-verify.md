# f48 W3 · 组级 lead 独立复跑与写面审计（B2 / E1）

- 日期：2026-12-04
- 性质：W3 lead 对两叶产物的**独立主体复跑**（非叶自审）+ 写面 mtime 审计 + 静态扫描。
- 结论：两叶 GREEN/RED 两跑与声明一致；无按名 kill；写面外仅一处不可归因 mtime 异常待主线程核实。

## 一、独立复跑（lead 亲自执行）

### B2（cherry 主进程 vitest）

| 用例 | env | RC | 结果 |
|---|---|---|---|
| `EurekaWindowRegistry.test.ts` GREEN | 无 | 0 | 9 passed / 0 failed / 1 skipped（RED 用例默认跳过） |
| `EurekaWindowRegistry.test.ts` RED | `EUREKA_B2_RED=1` | 1 | 9 passed / 1 failed / 0 skipped；`AssertionError: expected "kill" to be called at least once` |
| `TrayService.hideWiring.test.ts` GREEN | 无 | 0 | 4 passed / 1 skipped |
| `TrayService.hideWiring.test.ts` RED | `EUREKA_B2_RED=1` | 1 | 4 passed / 1 failed；`AssertionError: expected "spy" to be called at least once` |
| `TrayService.eureka.test.ts` 回归（A2） | 无 | 0 | 12 passed / 3 skipped |

### E1（module16 cargo test）

| 用例 | env | RC | 结果 |
|---|---|---|---|
| 全 crate（skip 存量 cjk） | 无 | 0 | 459 passed / 0 failed / 1 ignored / 1 filtered |
| `app::tests::red_first_spawned_must_not_have_system_quit_option` RED | `EUREKA_E1_RED=1` | 101 | 按反事实失败（spawned 不得暴露系统退出项） |
| `ui::layout::tests::red_first_ctrl_q_spawned_must_not_have_system_option` RED | `EUREKA_E1_RED=1` | 101 | 按反事实失败（spawned Ctrl-Q 不得暴露系统退出） |
| 同两测试 GREEN | 无 | 0 / 0 | 均通过 |

> 存量失败 `ui::cjk::tests::layout_chrome_avoids_ambiguous_width_glyphs`（`src/ui/cjk.rs:186`）为 W2 已记录 pre-existing，非本波引入；skip 后 0 failed。

## 二、写面审计（mtime 2026-12-04 ≥18:00）

本波预期改动：
- cherry：`EurekaWindowRegistry.ts`（新）、`WindowService.ts`、`TrayService.ts`、`__tests__/EurekaWindowRegistry.test.ts`（新）、`__tests__/TrayService.hideWiring.test.ts`（新）
- module16：`ui/command.rs`、`app.rs`、`ui/modal.rs`、`ui/layout.rs`

禁写面核对（旧 mtime，未被本波改动）：
- `EurekaTuiLauncher.ts` 17:30、`EurekaControlEndpoint.ts` 17:29（E3/W1）、`EurekaInstanceLauncher.ts` 2026-11-08、module16 `main.rs`/`control/client.rs` 17:49（E2/W2）。
- 未写 `public/**`、`.eureka/**`、`current-note.md`、`cherry-write-surface.md`、claudecode。

**异常（不可归因，待主线程核实）**：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` mtime `18:03:57`，但文件内无 f48/W3/B2/WindowRegistry 标记（命中的 “B2” 均为 T9-C.2 历史注释）；非 B2/E1 写面。推测并发进程/编辑器所致；本波未编辑该文件，不纳入 W3 改动。typecheck 该文件无错误。

## 三、静态扫描（按名 kill）

对两叶全部改动源文件 grep `taskkill|Stop-Process|pkill|process\.kill|child_process|\.kill(` → **0 命中**。
（B2 测试文件对 `process.kill` 的 spy 仅在 `__tests__`，不属生产 kill 路径。）

## 四、三值

- B2 = `未闭合`（通道 A 单测通过；FC4/FC9 端到端 MDLT + C4/D1 集成属后续）
- E1 = `未闭合`（通道 A 单测通过；FC10/FC11/FC12 live TUI 通道 B 属后续）
- 本文件不构成任何 FC 的端到端闭合结论。
