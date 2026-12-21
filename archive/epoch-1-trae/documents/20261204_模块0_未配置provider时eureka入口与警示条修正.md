---
timestamp: "2026-12-04 00:00:00"
issue_id: "模块0-20261204-01"
status: "已完成"
related_files:
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/components/Eureka/MadokaSwitch.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/components/Eureka/MadokaRuntime.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/components/Eureka/madokaCore.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/useLocalModelFallback.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/components/Eureka/ModelFallbackBanner.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/components/Eureka/__tests__/ModelFallbackBanner.test.tsx"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/hooks/__tests__/useLocalModelFallback.test.ts"
  - "d:/eureka_agent/cherry-studio-v1.9/src/renderer/src/components/Eureka/__tests__/madokaDegradedGate.test.ts"
affected_modules: ["模块0", "模块8_IDE协同面"]
---

# 未配置 provider 时 eureka 入口与警示条修正

## 第一章：问题分析

### 问题现象

当前启动第一环境为 chatbox；未配置任何标准 provider 时会降级到本地模型试用（符合意图，保留）。但存在 3 个缺陷：

1. **eureka 入口被禁用**：未配置任何标准 provider（本地降级态）时，Madoka 开关被 `disabled`，人类无法点击进入 eureka。人类要求「不应该禁止我启动 eureka」——入口必须可点，进入后由主进程降级为 local-chat 纯对话、功能受限由顶部警示条提示即可。
2. **「去配置」点击不跳转**：顶部警示条的「去配置」按钮点击后没有正确跳到设置页 `/settings/provider`。
3. **警示条样式过于横贯**：当前横幅 `position: fixed; left:0; right:0` + 整行 `border-bottom`，整行横跨且视觉刻意，大幅拦截左右区域。

### 影响范围

- 渲染层 eureka 启闭入口（MadokaSwitch / MadokaRuntime）。
- 本地降级模型横幅（ModelFallbackBanner）与 `useLocalModelFallback.openSettings`。
- 不影响主进程降级 agent 选择逻辑（`EurekaAgentService` 等）。

### 根因分析

**(1) eureka 入口冻结根因**：`MadokaSwitch.tsx:68` `const enterLocked = locked || (degraded && !enabled)`，降级态额外锁定进入；`MadokaRuntime.tsx:29/37` 守卫与首启落位均用 `enabled && !degraded`，降级态把 `/agents` 重定向回 `/`。这是 UI 侧「降级禁止进入」的双重冻结。

**(2) 「去配置」不跳转根因（主因 + 次因）**：

- **主因（点击被吞）**：横幅 `position: fixed; top:0; left:0; right:0` 覆盖在顶部 `Navbar` 之上；`Navbar.tsx:71` 的 `NavbarContainer` 声明了 `-webkit-app-region: drag`（左栏布局下 `Sidebar.tsx:190` 亦为 drag）。Electron 中鼠标落在 drag 区域时事件被窗口拖拽吞掉，覆盖其上的按钮即使 `pointer-events: auto` 也不会触发 `onClick`——覆盖层必须显式 `-webkit-app-region: no-drag` 才能接收点击。这是「按钮看着在、点了没反应」的直接原因。
- **次因（导航注入依赖路由挂载）**：`ModelFallbackBanner` 挂载于 `App.tsx` 的 `PersistGate` 内、`Router` 之外（无法 `useNavigate`）；`openSettings` 仅依赖 `window.navigate`，而 `window.navigate` 由 `HomePage.tsx:102` 的 `NavigationService.setNavigate(navigate)` 在 HomePage 挂载后才注入。若恢复的落点不是首页（如直接停在其他路由），`window.navigate` 可能为空，只剩 `location.hash` 兜底。改为优先使用 `NavigationService.navigate` 单例（`services/NavigationService.ts`，与 `useMCPServers` / `TmsService` 同先例），再 `window.navigate`，最后 hash。

依据：`App.tsx:223-230`（Banner 在 Router 外）、`HomePage.tsx:101-103`（注入点）、`NavigationService.ts:8-15`（单例 + window.navigate 同步）、`Navbar.tsx:71` / `Sidebar.tsx:190`（drag 区域）。

## 第二章：修复方案

### 方案描述

1. **解除 UI 侧 eureka 进入冻结**：
   - `madokaCore.ts` 新增两个纯判据：`isEnterLocked(phase, _degraded, _enabled)`（仅过渡相位锁定，降级不冻结）与 `canAccessWorkspace(enabled, _degraded)`（仅 `enabled` 决定工作区可达）。
   - `MadokaSwitch.tsx` 用 `isEnterLocked(phase, degraded, enabled)` 替代 `locked || (degraded && !enabled)`；保留 `title` 降级提示与 `data-madoka-degraded` 锚。
   - `MadokaRuntime.tsx` 用 `canAccessWorkspace(enabled, degraded)` 驱动守卫与首启落位；移除 `enabled && !degraded`。
   - **不动主进程**：local-chat 降级 agent 选择仍由主进程决定。
2. **稳健化「去配置」导航**：`openSettings` 改为 `NavigationService.navigate?.('/settings/provider')` → `window.navigate` → `location.hash` 三级；Banner 容器与按钮加 `-webkit-app-region: no-drag`。
3. **警示条改为居中黄药丸**：外层 full-width 透明、`pointer-events:none`；内层 `inline-flex` 半透明黄色药丸（`rgba(250,173,20,0.18)`），居中、只兜文字、去掉整行 `border-bottom`。保留全部机判锚与按钮行为。

### 替代方案

- 仅改 `openSettings` 而不改样式：无法解决整行横贯与点击落在 drag 区的问题，否决。
- 通过 `useNavigate` 重构 Banner 挂载到 Router 内：改动面大且会影响挂载时序，风险高，否决。

### 风险评估

- 解除 UI 冻结后，降级态可进入 `/agents`，但主进程降级 agent 仍为 local-chat、功能受限——由顶部警示条（保留文案）提示，符合人类意图。
- `NavigationService.navigate` 为全局单例，已有 `useMCPServers` 等先例；无新增依赖。
- 样式改动仅限 Banner，`pointer-events:none` 外层确保不拦截左右交互。

## 第三章：实现步骤

- [x] 改前文件级备份至 `.trae/documents/_backups/20261204_model_fallback_fix/`（每文件 `\\`→`__` 命名）。
- [x] `madokaCore.ts` 新增 `isEnterLocked`（L55）/ `canAccessWorkspace`（L64）纯判据。
- [x] `MadokaSwitch.tsx`：`enterLocked = isEnterLocked(phase, degraded, enabled)`（L68），import L21。
- [x] `MadokaRuntime.tsx`：`workspaceAccessible = canAccessWorkspace(enabled, degraded)`（L24），守卫 L31 / 落位 L39，import L17。
- [x] `useLocalModelFallback.ts`：`openSettings` 三级导航（L227-241，NavigationService 优先 L233-234），import L40。
- [x] `ModelFallbackBanner.tsx`：药丸 `Pill`（L70，锚 L34）+ 外层透明 Banner（L56）+ `-webkit-app-region: no-drag`（L81/L100）；保留全部原锚。
- [x] 新增/更新测试：Banner 药丸锚 + 点击、hook `openSettings` 三级（新文件）、madoka 降级判据（新文件，红先证）、madokaP4 同步新判据。
- [x] 运行 renderer-browser Banner 测试 + jsdom 纯逻辑测试 + web typecheck。

## 第四章：预期效果

### 验证方式

- 未配置标准 provider、本地 running（degraded）时：Madoka 开关可点击，点击后进入 `/agents`（首启落位生效）。
- 顶部警示条为居中黄药丸，只兜文字、不横贯、不拦左右；「去配置」可点击并跳转 `/settings/provider`。
- 机判锚全部保留：`data-model-fallback-banner` / `-mode` / `-degraded` / `-configure` / 新增 `-pill`；Madoka `data-madoka-degraded` 保留。
- 测试：Banner renderer-browser 全绿；hook openSettings 三级导航单测全绿；madoka 判据红先证 RED→GREEN。

### 回滚方案

从 `.trae/documents/_backups/20261204_model_fallback_fix/` 逐文件恢复（文件名 `\\`→`__`）。无 git commit 依赖。

### 实际修改记录

**改前备份**（文件级，`\\`→`__`）：`.trae/documents/_backups/20261204_model_fallback_fix/`
- `src__renderer__src__components__Eureka__MadokaSwitch.tsx`
- `src__renderer__src__components__Eureka__MadokaRuntime.tsx`
- `src__renderer__src__components__Eureka__madokaCore.ts`
- `src__renderer__src__hooks__useLocalModelFallback.ts`
- `src__renderer__src__components__Eureka__ModelFallbackBanner.tsx`
- `src__renderer__src__components__Eureka____tests____ModelFallbackBanner.test.tsx`
- `src__renderer__src__hooks____tests____useLocalModelFallback.test.ts`

**改动清单（file:line）**
- `cherry-studio-v1.9/src/renderer/src/components/Eureka/madokaCore.ts:55` — 新增 `isEnterLocked(phase,_degraded,_enabled)`（仅相位锁定）。
- `cherry-studio-v1.9/src/renderer/src/components/Eureka/madokaCore.ts:64` — 新增 `canAccessWorkspace(enabled,_degraded)`（仅 enabled 决定可达）。
- `cherry-studio-v1.9/src/renderer/src/components/Eureka/MadokaSwitch.tsx:21,68` — 改用 `isEnterLocked`；保留 `data-madoka-degraded`（L96）与 degraded title（L70-72）。
- `cherry-studio-v1.9/src/renderer/src/components/Eureka/MadokaRuntime.tsx:17,24,31,39` — 守卫/首启落位改用 `canAccessWorkspace`；移除 `enabled && !degraded`。
- `cherry-studio-v1.9/src/renderer/src/hooks/useLocalModelFallback.ts:40,227-241` — `openSettings` 三级导航：NavigationService.navigate → window.navigate → hash。
- `cherry-studio-v1.9/src/renderer/src/components/Eureka/ModelFallbackBanner.tsx:34,56,70,81,100` — 透明全宽外层 + 居中黄药丸内层（`data-model-fallback-pill="on"`）+ `-webkit-app-region: no-drag`；去整行 border-bottom。
- `cherry-studio-v1.9/src/renderer/src/components/Eureka/__tests__/ModelFallbackBanner.test.tsx` — 新增药丸锚/文字/按钮归属用例（红先证反事实）。
- `cherry-studio-v1.9/src/renderer/src/hooks/__tests__/useLocalModelFallback.openSettings.test.ts` — 新增三级导航用例（红先证反事实）。
- `cherry-studio-v1.9/src/renderer/src/components/Eureka/__tests__/madokaDegradedGate.test.ts` — 新增降级判据 + 源码静态断言（红先证反事实）。
- `cherry-studio-v1.9/src/renderer/src/components/Eureka/__tests__/madokaP4.test.ts:133-137` — 锁按钮断言同步为 `isEnterLocked`（语义不变：只由相位锁、不被 prewarm 锁）。

**测试结果（通道 A）**
- `renderer`（jsdom）GREEN：`madokaDegradedGate`（6）、`useLocalModelFallback.openSettings`（3）、`useLocalModelFallback`（15）、`madokaCore`（10）、`madokaP4`（14）→ **5 files / 48 tests PASS**（EXIT_CODE=0）。
- `renderer-browser`（真 Chromium）GREEN：`ModelFallbackBanner` → **1 file / 5 tests PASS**（EXIT_CODE=0）。
- 回归复核：`madokaMount.wp6`（3）+ `toggleTier`（18）PASS；`useLocalModelFallback.firstboot`（3）PASS。
- **红先证 RED→GREEN**：
  - RED（临时回退 4 个源文件至备份原版、保留新测试）：`madokaDegradedGate` 全 3 条断言失败（`canAccessWorkspace` 缺失 / 仍含 `enabled && !degraded`）、`openSettings` 优先用例失败、`ModelFallbackBanner` 药丸用例 `expected null not to be null` → EXIT_CODE=1。
  - GREEN（恢复修复版）：上述全部 PASS（48 + 5），EXIT_CODE=0。

**typecheck:web**
- 命令 `pnpm run typecheck:web`（经 `run_pnpm.py` → node/tsgo）：EXIT_CODE=2，**4 条均为既有无关错误，无一条落在本次改动文件**：
  - `src/main/services/idepanel/traceAggregator.ts(308,11)` TS2322（工具类型联合缺失 `glob`）
  - `.../SemGuiEurekaMigrationDialog.f702.test.tsx(14,21)` TS6133（`beforeEach` 未使用）
  - `.../SemGuiSidebar.f702.test.tsx(90,64)` TS2345
  - `.../SemGuiInputbarTools.f702.test.tsx(52,31)` TS2554
- 本次新增/修改文件的类型错误：**0**。

**既有无关失败（非本次引入，已核）**
- `madokaStatic.test.ts` 期望 `store/index.ts` `version: 210`，现网为 `version: 212`（既有漂移）。
- `madokaSwitch.wp6.test.ts` 收集期 TDZ（`Cannot access '__vite_ssr_import_9__' before initialization`）：**用备份原版 MadokaSwitch 复跑同样失败**，证明既有环境问题、与本次改动无关。
- `madokaManifest.wp7.test.ts` `impl-anchor-not-found:*`（既有 manifest 锚缺失）。

**「去配置」根因判断与依据**
- 主因：`ModelFallbackBanner` `position:fixed; top:0; left:0; right:0` 覆盖顶部窗口 drag 区；`Navbar.tsx:71`（`NavbarContainer`）与左栏布局 `Sidebar.tsx:190` 均声明 `-webkit-app-region: drag`。Electron 中鼠标落在 drag 区时点击被窗口拖拽吞掉，覆盖层按钮即使 `pointer-events:auto` 也不触发 `onClick` → 必须显式 `-webkit-app-region: no-drag`（已加在内层药丸与按钮）。
- 次因：Banner 挂载于 `App.tsx:223-230`（`PersistGate` 内、`Router` 外），不能 `useNavigate`；原 `openSettings` 只依赖 `window.navigate`，而它由 `HomePage.tsx:102` 的 `NavigationService.setNavigate(navigate)` 在 HomePage 挂载后才注入。若落点非首页则 `window.navigate` 可能缺失 → 改为优先 `NavigationService.navigate` 单例（`services/NavigationService.ts`，`useMCPServers` 同先例）。

## 第五章：根因更正（2026-12-04，dev-313 实证）

> 本节更正第一章「(2)『去配置』不跳转根因」的旧判断，旧表述不再作为有效结论。

### 更正内容

- **原写不准确**：旧文档把主因写成「drag 吞点击 + 缺 `-webkit-app-region:no-drag`」，并据此认为给 fixed 兄弟层加 `no-drag` 即可修复。**该判断错误**。
- **真实根因（dev-313 实证）**：
  - Windows 主窗为 frameless（`WindowService.ts:frame=false`），顶部自制标题栏 44px 为 `-webkit-app-region: drag`（`sc-dLMMmW fAjAMN` rect `[0,0,962,44]`）。
  - Banner 药丸原 `top: 6px`，整块（y≈6..34.5）落在 44px 拖拽带内；OS `WM_NCHITTEST` @ 按钮中心返回 **HTCAPTION(2)**，真实鼠标点击被 OS 当拖窗吞掉，**根本不进入渲染层**。
  - `-webkit-app-region: no-drag` 加在 fixed 兄弟层（Banner 在 Router 外、非 drag 条 DOM 后代）**对 Windows 不生效**。
  - CDP `Input.dispatchMouseEvent` 在渲染层注入、绕过 `WM_NCHITTEST`，所以此前 CDP 机测「点击成功」是**假阳性**。
- **修复（已实证）**：把药丸下移到拖拽带之下——`ModelFallbackBanner.tsx` Banner styled `top: 6px;` → `top: var(--navbar-height);`（`--navbar-height` = 44px，见 `src/renderer/src/assets/styles/responsive.css:3`；窄屏左栏 `42px` 见 `:14`，按钮中心仍在 drag 带下方）。外层 `pointer-events:none` 与内层 `-webkit-app-region:no-drag` **保留作为防御，不删**。
- **诊断证据**：`test_reports/instances/dev-313/diag/RESULT.md`（含 `WM_NCHITTEST` 前后对照、`nchittest*.ps1`、`diag_configure_click_result.json`）。
- **复验证据**：`test_reports/instances/dev-315/RESULT.md`（源码修复后重建 + 隔离实例 `WM_NCHITTEST` 前 HTCAPTION(2) / 后 HTCLIENT(1) + OS 级 `mouse_event` 真实点击 hash `""`→`#/settings/provider`，四值结论 **PASS**）。

## 第六章：top 模式药丸移入 TabsBar 行内居中（2026-12-04，人类指令）

> 人类要求：降级提示药丸从「顶栏下方浮动」改为「整个 GUI 最顶端（顶部标题栏行内居中）」，同时保持可点击（不能落回 OS 拖拽被吞的坑）。

### 原因

- 第五章修复把药丸下移到 44px 拖拽带**之下**（`top: var(--navbar-height)`）——可点击了，但视觉上落在顶栏下方，不是「整个 GUI 最上方」。
- 默认 `settings.navbarPosition='top'`：顶部是 `TabContainer` 的 `TabsBar`（`height: var(--navbar-height)`=44px，`-webkit-app-region: drag`），其直接子元素规则 `> * { position: relative; z-index: 1; -webkit-app-region: no-drag; }`。

### 关键实证更正（推翻原「绝对定位居中」计划）

> 原计划：把药丸作为 TabsBar 直接子元素、`position:absolute; left:50%; transform:translate(-50%,-50%)` 居中，借 `> *` 的 no-drag 保证可点。**dev-316 真机实证该计划不成立**，必须在归档时更正：

- **本 Electron（41.2.1）下，`-webkit-app-region: no-drag` 对 `position:absolute` / `position:fixed` / 带 `transform` / 负 margin 塌陷 / 零宽 的元素不生效**——`WM_NCHITTEST` @ 按钮中心仍返回 `HTCAPTION(2)`，OS 把真实点击当拖窗吞掉。
- 对照：同处 drag 带的**既有 in-flow 子元素**（tab、Madoka、f25 入口按钮）`WM_NCHITTEST=HTCLIENT(1)`、OS 点击生效；**只有 in-flow（relative/static）元素的 no-drag 能真正从 drag 带里挖出可点击区**。
- 旁证：设 TabsBar 本身 no-drag、药丸仍 absolute 时按钮仍是 HTCAPTION(2)——证明问题在 absolute 元素本身，不在祖先。
- 结论：药丸必须保持 **in-flow**；居中不能靠 absolute/transform，必须靠布局（grid 单元）。

### 落点与实现（最终 = TabsBar grid 重叠方案）

- `ModelFallbackBanner.tsx`：新增 `placement?: 'tabs-bar' | 'floating'`（默认 `'floating'` 兼容）。`tabs-bar` 用**内联 in-flow style**（`position:relative; top/left/right:auto; transform:none; z-index:2; display:inline-flex; pointer-events:none`）——保持 in-flow 使 no-drag 生效；药丸 `pointer-events:auto; -webkit-app-region:no-drag`。新增机判锚 `data-model-fallback-placement={placement}`，其余锚（`-banner/-pill/-degraded/-mode/-configure`）与 `openSettings` 不变。
- `TabContainer.tsx`：
  - `TabsBar` 由 flex 改 **3 列 grid**（`grid-template-columns: auto 1fr auto`），左区 `LeftBarGroup`（Madoka+入口+分隔线）/ 中间 `tab-scroll-container`（`grid-column:2`）/ 右区 `RightBarGroup`（主题/设置+窗口控件）。
  - 新增 `CenterOverlay`（`grid-column:2; grid-row:1; justify-self:center; align-self:center; z-index:2; pointer-events:none`），内含 `<ModelFallbackBanner placement="tabs-bar" />`——**与 tab 条同处中间单元格重叠居中**：in-flow（no-drag 生效、可点），且**不额外占用 tab 宽度**（与 tab 重叠）。
- `App.tsx`：新增 `FloatingModelFallbackBanner` 子组件（置于 `Provider` 内以用 `useAppSelector`），`navbarPosition === 'top'` 时返回 null，否则渲染 `<ModelFallbackBanner placement="floating" />`——top 模式由 TabsBar 承载，非 top 布局（如 left）保留浮动版，避免重复渲染。

### 验证

- 测试（renderer-browser，经 F40 适配器）：`ModelFallbackBanner` → **1 file / 7 tests PASS**（原 5 + 新增 2：`placement=tabs-bar` 断言为 in-flow relative（非 absolute/fixed）+ 锚/按钮仍触发 `openSettings`；缺省 `placement=floating` 契约锚 + 红先证反事实）。证据 `test_reports/instances/dev-316/unit/r2/`。
- 真机 OS 级复验（dev-316，隔离实例）：药丸 rect `[310,8,291,29]`（rect.top=8，落在 TabsBar `[0,0,965,44]` 内，与 tab 条 `[160,7,590,30]` 重叠居中，中心≈455 vs 窗口中心≈482，偏 ~26px）；按钮中心 `WM_NCHITTEST=HTCLIENT(1)`；OS 级 `SetCursorPos+mouse_event`（非 CDP）真实点击，重置到 `#/agents` 后 hash `→ #/settings/provider`，四值 **PASS**。证据 `test_reports/instances/dev-316/probe_os_click_result.json`、`pill_click_BASE_ABSOLUTE.json`、`screens/pill_in_tabsbar_agents.png`。
- prebuilt 重建：`index-D0DuR-Fm.js`（rc=0，15.1s，含 `data-model-fallback-placement` / `tabs-bar` / `grid-template-columns` / in-flow relative）。

### 改动清单（file:line）

- `cherry-studio-v1.9/src/renderer/src/components/Eureka/ModelFallbackBanner.tsx` — `placement` 类型/props + `TABS_BAR_STYLE` 改为 in-flow relative + `data-model-fallback-placement` 锚。
- `cherry-studio-v1.9/src/renderer/src/components/Tab/TabContainer.tsx` — import Banner；`TabsBar` 改 grid + 新增 `LeftBarGroup`/`RightBarGroup`/`CenterOverlay`；左右控件分组、中间插入 `CenterOverlay`（含 `placement="tabs-bar"`）。
- `cherry-studio-v1.9/src/renderer/src/App.tsx` — `FloatingModelFallbackBanner`（非 top 才渲染浮动版），替换原无条件 `<ModelFallbackBanner />`。
- `cherry-studio-v1.9/src/renderer/src/components/Eureka/__tests__/ModelFallbackBanner.test.tsx` — 新增 `placement` 变体用例（in-flow 断言）。

### 残余 / 未闭合

- **水平居中为「中间 grid 单元居中」，非精确窗口中心**：因左区/右区宽度不等（auto），药丸中心 ≈455，窗口中心 ≈482（偏 ~26px）。若要像素级窗口居中，需让 `CenterOverlay` 跨全部列（`grid-column:1/-1`）并承担 track-size 影响评估，本批未做（视觉近居中，功能与验收均满足）。
- left 布局（非 top）：仍用浮动版（`position:fixed; top:var(--navbar-height)`）；left 布局无 TabsBar 顶栏行，浮动版点击行为沿用 dev-315 形态（顶栏下方，可点），未改。
