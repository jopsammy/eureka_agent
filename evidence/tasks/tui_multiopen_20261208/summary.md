# TUI 按钮多开语义 — 证据摘要（2026-12-08）

人类指令：「现在人类 gui 入口没有可以 tui 多开的能力，再次按 tui 的按钮只会弹出来原来那个 tui。改变 gui 上 tui 按钮的语义，每按一次，就多开一个 tui。」

## 判定（通道 A）

| 项 | 结果 |
|---|---|
| main 单测 | `EurekaTuiLauncher.multi.test.ts` 7/7 PASS；`EurekaTuiLauncher.w41.test.ts` 6（1 skipped 为 RED 反事实套件）→ 合计 **12 passed / 1 skipped / 0 failed** |
| renderer-browser | `SemGuiBrandLaunch.f702.test.tsx` **7 passed / 0 failed** |
| 适配器 verdict | **PASS**（counts PASS=1 / BLOCKED=0，exit_code=0，wall_actual=6.744s） |
| 适配器证据目录 | `test_reports/tui_multiopen_20261208/adapter_20261208T112750Z/` |
| child RSS 峰值 | 1393.078 MB（`--rss-limit-mb 2048`，AGENTS §4.16 renderer-browser 永久例外；avail_min 10301MB ≥ 6144MB） |

## 红先证（先写测试 → 旧实现必红）

- `red.txt`（合并 `red_main.txt` + `red_renderer.txt`）：
  - main：旧单例实现下，第二次 `spawn()` 复用首个窗口（focus），多开会话断言失败（EXIT_CODE=1，≥4 组 FAIL）。
  - renderer-browser：旧按钮名 `拉起 TUI` / 成功 toast `已拉起 TUI`，新断言 `新建 TUI` 取不到按钮 → FAIL（EXIT_CODE=1）。
- `green.txt`：实现后同两命令全绿（EXIT_CODE=0）。

## 命令

- main：`pnpm vitest run --project main src/main/services/__tests__/EurekaTuiLauncher.multi.test.ts src/main/services/__tests__/EurekaTuiLauncher.w41.test.ts`
- renderer-browser：`pnpm vitest run --project renderer-browser src/renderer/src/pages/agents/components/__tests__/SemGuiBrandLaunch.f702.test.tsx`
- 适配器：`python test_reports/_harness/test_entry_adapter.py --script test_reports/tui_multiopen_20261208/run_channel_a.py --cwd d:/eureka_agent --evidence-dir test_reports/tui_multiopen_20261208/adapter_<UTC> --case-timeout-s 120 --whole-timeout-s 120 --rss-limit-mb 2048 --approval-ref "AGENTS-4.16-renderer-browser-2048-permanent-L1-g"`

> 注：任务给出的 `--whole-timeout-s 300` 触发适配器 `whole>120 requires --approved-overrun` 的预设门（任务文本未附 overrun 授权）；本次实际整轮约 7s，改用更严的 `--whole-timeout-s 120` 与 `--case-timeout-s 120`（不放松任何墙）后取得有效 PASS。

## typecheck

- `typecheck:node`：EXIT_CODE=2，报错仅在**未改动**文件（`blackbox/__tests__/export.test.ts`、`idepanel/idePanelIpc.ts`）——属于仓库既有基线，不在本次改动面。
- `typecheck:web`：EXIT_CODE=2，报错仅在**未改动**文件（`SemGuiSidebar.f702.test.tsx`、`SemGuiInputbarTools.f702.test.tsx`、`remarkClickableFilePaths.test.ts`）——仓库既有基线，不在本次改动面。
- 本次改动的 `EurekaTuiLauncher.ts` / `eurekaTuiLaunch.ts` / 两个测试文件**零 typecheck 报错**。

## 残余（三值）

- **已闭合**：main 多会话 spawn/路由/kill/closed 语义 + 渲染层按钮/文案 + 连续两次点击。
- **未闭合（环境）**：当前运行中的 dev 实例需重建/重启 Electron 主进程后新语义才在实际 GUI 生效；本任务只做静态 + 单测通道，不重启 dev。
- **当前不可判定**：无。
