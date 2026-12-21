# 设置页顶部搜索提示与 Eureka 搜索跳转 — 叶证据

日期：2026-12-20
范围：`cherry-studio-v1.9` 渲染层设置页提示与定位（不打包、不改版本号、不改 dist / resources / Python / 主进程 provider）

## 改动文件:行

- `cherry-studio-v1.9/src/renderer/src/pages/settings/WebSearchSettings/WebSearchGeneralSettings.tsx`（共 86 行，新增 `EurekaSearchHint`）
  - L1-L86：顶部提示块实现与挂载。
  - L50-L69：`EurekaSearchHint`，容器 `data-websearch-eureka-search-hint="true"`，按钮 `data-websearch-eureka-search-jump="true"`，点击 `navigate('/settings/eureka', { state: { focusSection: 'eureka-search' } })`。
  - L78：`<EurekaSearchHint />` 位于 `SettingContainer` 内、`<BasicSettings />` 之前。
  - 未改 `BasicSettings.tsx` / provider 保存逻辑。
- `cherry-studio-v1.9/src/renderer/src/pages/settings/EurekaConfigSettings.tsx`（共 3289 行）
  - L26：导入 `useInRouterContext, useLocation`（`react-router-dom`）。
  - L33：导出常量 `EUREKA_SEARCH_SETTINGS_ID = 'eureka-search-settings'`。
  - L2470-L2487：`EurekaSearchFocusAnchor`，监听 `location.state.focusSection === 'eureka-search'`，optional 调用 `scrollIntoView({ block: 'start', behavior: 'smooth' })`。
  - L2490-L2492：组件内 `inRouter = useInRouterContext()`（无 Router 挂载不崩，兼容既有测试）。
  - L2822：`{inRouter ? <EurekaSearchFocusAnchor .../> : null}`。
  - L2854-L3094：搜索区包一层 `<div id="eureka-search-settings" data-eureka-search-settings="true">`；搜索方案 radio / 自动保存 / 默认根 / 配置读写逻辑未改。
- 三语 locale（仅新增 `settings.tool.websearch.eurekaHint*` 并更新 `settings.eureka.search.deepseekHint`）：
  - `cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-cn.json`：L5340（deepseekHint），L6525-L6528（eurekaHintBody / eurekaHintFallback / eurekaHintJump / eurekaHintTitle）。
  - `cherry-studio-v1.9/src/renderer/src/i18n/locales/en-us.json`：L5340，L6525-L6528（同 key 对齐）。
  - `cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-tw.json`：L5340，L6525-L6528（同 key 对齐）。
  - 新增 key：`settings.tool.websearch.eurekaHintTitle`、`eurekaHintBody`、`eurekaHintFallback`、`eurekaHintJump`；更新 key：`settings.eureka.search.deepseekHint`。
- `cherry-studio-v1.9/src/renderer/src/pages/settings/__tests__/WebSearchEurekaHint.test.tsx`（新增，共 193 行）
  - 6 个用例：提示块渲染/顺序/按钮跳转（含 state）、搜索区 id、带 state 滚动、无 state 不滚动、无 Router 兼容渲染、三语 JSON 合法与新 key 非空/对齐。
- `.trae/documents/20261220_模块0_顶部搜索设置加Eureka搜索提示与跳转.md`（本变更档）。
- 证据：`test_reports/release_1_0_0_f/settings_banner/ui_evidence.md`、`vitest_settings_banner.txt`、`typecheck_web.txt`。

## 测试命令 / rc / passed / failed

- 测试命令（workdir=`D:\eureka_agent\cherry-studio-v1.9`，Python subprocess 调 `node_modules\.bin\vitest.cmd`）：
  - `node_modules\.bin\vitest.cmd run src/renderer/src/pages/settings/__tests__/WebSearchEurekaHint.test.tsx src/renderer/src/pages/settings/__tests__/eurekaSearchSettings.test.ts --project renderer`
- 结果：**rc=0**；Test Files **2 passed (2)**；Tests **36 passed (36)** / **0 failed**（新增 6 + 既有 `eurekaSearchSettings.test.ts` 30）；Duration 17.89s。
  - 日志：`test_reports/release_1_0_0_f/settings_banner/vitest_settings_banner.txt`。
  - stderr 仅有既有 React act/jsdom 噪声，不影响断言结果。
- 扩展类型检查：
  - `node_modules\.bin\tsgo.cmd --noEmit -p tsconfig.web.json --composite false` → **rc=2**，输出 70 行错误全部位于既有无关测试文件（`stateIdempotency.redteam.test.ts`、`messageThunk.optimisticProtect.test.ts` 等）；无一条涉及 `WebSearchGeneralSettings.tsx`、`EurekaConfigSettings.tsx`、`WebSearchEurekaHint.test.tsx`。
  - 输出：`test_reports/release_1_0_0_f/settings_banner/typecheck_web.txt`。

## 残余 / 未闭合项

- 仅对 `zh-cn` / `en-us` / `zh-tw` 三语补 key；其他语言缺 key 按 i18n fallback 英文。
- 未重新运行 `SemGuiEurekaConfigSettings.f702.test.tsx` 全量 GUI 测试；通过新增“无 Router 上下文兼容渲染”用例覆盖既有测试挂载路径。
- 未启动 dev / 真机浏览器手工验收；本轮仅 jsdom 组件/纯函数与静态三语 JSON/类型检查。
- `typecheck:web` 全量存在既有无关报错（rc=2），非本次改动引入。
- 未改 `BasicSettings.tsx`、未改搜索方案逻辑、未打包/未改版本号/未改 dist、resources、Python、主进程 provider。
- 本叶仅声明叶内闭合，不宣称整体发布闭合。
