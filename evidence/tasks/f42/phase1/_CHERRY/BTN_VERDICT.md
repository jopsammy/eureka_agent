# f42-BTN 判定：GUI「一键拉起 TUI」按钮不可用 + 文案过长

> 角色：f42 cherry 叶（单闭合）。日期：2026-11-26。人类原话：「我点击拉起tui也不好使。那个dev的tui按钮字太多了，精简点。直接拉起个tui给我看看外观」
> 装置：dev-11（vite 5184 / cdp 9344 / api 23344 / 桥 8770 / 核 23336）。

## 1) 根因（带证据）

**定性：交互层级（UX）缺陷，非功能缺陷。** 单击顶栏图标只**打开二次确认 Popover**，须再点确认按钮才拉起；用户单击后无 TUI 出现 ⇒ 感知「不好使」；Popover 内长说明段 + 长确认按钮 ⇒「字太多」。

已排除（CDP 9344 只读取证 `BTN_probe.json` / `BTN_click_confirm.json`）：

| 猜测项 | 结论 | 证据 |
|---|---|---|
| 可见性/被裁 | 否 | 按钮 `display=flex/visibility=visible/79×30px/atPoint=self`（win 962；`max-[1000px]:hidden` 被 styled 覆盖未生效） |
| gating（dev-only 隐藏） | 否 | dev-11 下可见；`import.meta.env.DEV` 生效 |
| IPC 面缺失 | 否 | `window.api.eurekaTui` = {getInfo,previewSpawn,spawn,kill} |
| 参数解析 | 否 | preview 解析桥 8770；spawn args `--surface-origin human:gui --bridge http://127.0.0.1:8770` |
| 异常吞没 | 否 | 确认点击成功，无 exception/相关 console.error；pid 23084 存活 ≥5s |
| **交互层级** | **是** | 单击仅 `popoverOpen=true`；须二次点击确认才 spawn |

**RED（修复前最小复现）**：单击 `[data-eureka="tui-launch-button"]` → 仅弹 Popover，无新进程；须再点 `[data-eureka="tui-launch-ok"]` 才 spawn。

## 2) 修复 diff（最小）

- `components/LaunchTuiButton.tsx`：删除 Popover/二次确认；单击直接 `launchTui(window.api.eurekaTui, window.toast)`；主文案「拉起 TUI」；tooltip「拉起 TUI（人类起源 · 可裁决）」；latch 复用；dev-only 门控保留；去掉无效 `max-[1000px]:hidden`。
- `components/eurekaTuiLaunch.ts`（新）：纯逻辑 `launchTui`/`shorten` + 常量（无 React/DOM，便于 node 单测）。
- `AgentNavbar.tsx`：仅口径注释（spawned→人类起源·可裁决）。

## 3) 按钮最终文案

- 主文案：**拉起 TUI**（可见，≤6 字）
- tooltip：拉起 TUI（人类起源 · 可裁决）
- toast：`拉起中…` → `已拉起 TUI` / `pid <n>`；失败 `拉起失败` / 短原因
- 无 Popover 长说明段、无长角标。

## 4) 真机点击验证（四值 + 证据）

| 项 | 结果 |
|---|---|
| 按钮存在/可见 | ✅（`BTN_after.json.inspect`） |
| 文案 = 拉起 TUI | ✅ |
| 无 Popover 残留 | ✅ `popoverPresent=false` |
| 单击直接 spawn | ✅ pid 13128 |
| cmdline 含 `--surface-origin human:gui` + `--bridge` | ✅ |
| 存活 ≥5s | ✅ |
| 按 pid 精确 kill | ✅（只杀本次新增 13128） |
| **结论** | **PASS** |

证据：`BTN_after.json`、`BTN_after_screenshot.png`、`BTN_probe.json`、`BTN_click_confirm.json`。
单测：`BTN_launch.f42.test.ts` GREEN 29/29；`red/BTN_launch.red.test.ts` RED 2/2 按设计失败（`green_run.log` / `red_run.log`）。
typecheck node+web PASS；build offset-11 rc=0（bundle 含新 tooltip、无旧 popover 标题，见下）。

## 5) 是否需要重启 GUI

- **dev-11（当前）**：vite HMR + reload 即时生效，已截图证实（无需重启）。
- **打包/生产形态**：bundle 已重建，**需重启 GUI 才生效**。本轮**未自行重启** GUI/桥/核。

## 6) 诚实边界

- 此修复仅在 dev-11 实机 + 单测验证；未跑全量 renderer-browser 套件（§4.8 jsdom 不可用；本批走纯逻辑单测 + CDP 真机两证据）。
- 已存在 TUI 供观感：pid 10736（root，`--bridge`）、pid 27260（`human:gui` → root_gui）；另经修复后按钮单击拉起 **pid 27728**（`human:gui` → root_gui）并**保留打开供观察外观**（未 kill，可手动关闭）。
- 本次真机验证 spawn 的两个 pid（23084、13128）均已按 pid 精确 kill。
