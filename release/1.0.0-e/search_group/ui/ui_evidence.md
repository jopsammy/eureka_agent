# UI 叶证据 — 搜索方案设置页与工程根自动加载

日期：2026-12-19
范围：`cherry-studio-v1.9` 设置页搜索区段（仅渲染层 UI / 纯函数 / 三语 locale）

## 改动文件:行

- `D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\settings\EurekaConfigSettings.tsx`
  - L84-L106：`resolveInitialEurekaRoot` 纯函数（stored 优先 / defaultRoot 回填 trim / 空值、`null`/`undefined` 无效 stored、桥缺失、抛错容错）。
  - L156-L164：`SearchProvider='free'|'deepseek'`、`SEARCH_PROVIDERS=['free','deepseek']`、`LEGACY_SEARCH_PROVIDERS=['auto','exa','parallel']`。
  - L189-L253：默认 `searchProvider='free'`、`normalizeSearchProvider`、`isAcceptableSearchProvider`、`validateSearchFilesInput`（接受新值与 legacy，拒绝未知/越界）、`buildSearchFilesDraft`（归一 + 仅契约字段）。
  - L312-L342：`parseSearchFilesConfig` 内 `readSearchProvider`（legacy→free + warning；未知→free + invalid warning；缺失→默认无 warning）。
  - L2473、L2510：`initialRootLoadRef` / `latestRootRef` 与 `handleRootChange`。
  - L2604-L2708：`loadSearchFilesForRoot` / `reloadSearchFiles` / `persistSearchFiles` / `saveSearchFiles` / `handleSearchProviderChange` / 首次自动加载 effect（只执行一次；不覆盖用户已选 root；root 空时置 error 状态）。
  - L2846-L2877：搜索方案二选一 radio（free / deepseek）+ freeHint / deepseekHint / keyHint 提示。
  - L2979-L2984：状态区优先展示 `searchFilesError`（root 为空/写失败可见）。
- `D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\pages\settings\__tests__\eurekaSearchSettings.test.ts`：整文件更新为契约测试（L1-L380 左右）。
- `D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\i18n\locales\zh-cn.json` L5339-L5353
- `D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\i18n\locales\en-us.json` L5339-L5353
- `D:\eureka_agent\cherry-studio-v1.9\src\renderer\src\i18n\locales\zh-tw.json` L5339-L5353
  - key 清单（三语同）：新增 `settings.eureka.search.deepseekHint`、`settings.eureka.search.freeHint`、`settings.eureka.search.providerFree`；修改 `settings.eureka.search.keyHint`、`settings.eureka.search.providerDeepSeek`、`settings.eureka.search.providerHint`、`settings.eureka.search.providerLabel`；保留旧键 `providerAuto/providerExa/providerParallel`（UI 不再渲染为选项）。
- `D:\eureka_agent\.trae\documents\20261219_模块0_搜索方案设置页与工程根自动加载.md`：变更档（rules-6 模板）。

## 契约逐条落点

1. **配置路径与 defaultRoot 自动加载**：
   - 路径保持 `searchFilesPathFor(root) = <root>/.eureka/config/search_and_files.json`（未改）。
   - 首次加载 effect：`EurekaConfigSettings.tsx` L2669-L2707；调用链 `window.api.eurekaProject.defaultRoot()`（preload L1537，未改）→ `resolveInitialEurekaRoot` → 回填 root + `persistStorage('eureka.probe.root')` → `loadSearchFilesForRoot` 自动读取配置（不只显示 defaults）。
   - 容错：`window.api` 缺失 / 无 `defaultRoot` / 抛错 / 返回空均在纯函数与 effect 中安全回落 `none` 并置 error 状态；不覆盖 localStorage 已有非空 root，异步期间用户已输入 root 也不覆盖。
2. **搜索方案值**：`SEARCH_PROVIDERS=['free','deepseek']`；默认 `free`；legacy `auto|exa|parallel` 在 parse 归一为 `free` + warning，在 build 归一为 `free`，在 validate 中被接受（可归一合法），未知值 `bogus` validate 拒绝、parse/build 回落 `free`；`deepseek` 保持；build/serialize 输出无任何密钥字段（测试断言 `/api[_-]?key/i` 不匹配且 search 仅 3 字段）。
3. **（契约编号 5）UI 显式选择**：二选一 radio 卡片（`data-eureka-search-provider-option="free|deepseek"`），默认 free；切换即 `handleSearchProviderChange` → `persistSearchFiles` 写盘（root 为空/失败置 error/rejected 不崩溃）；保留保存/刷新按钮与状态区；max results / fetch / files 配置保留；三语 key 齐全且 JSON 合法。
4. **其余不变**：未改 preload、未改 main、未改其他页面、未改 package.json 版本（仍 1.0.0-d）、未打包。

## 测试命令 / rc / passed / failed

- 命令（workdir=`D:\eureka_agent\cherry-studio-v1.9`）：
  - `node_modules\.bin\vitest.cmd run src/renderer/src/pages/settings/__tests__/eurekaSearchSettings.test.ts --project renderer`
- 结果：**rc=0**；Test Files 1 passed (1)；Tests **30 passed (30)** / **0 failed**；Duration 30.20s。
  - 注意：stderr 有既有 jsdom 环境噪声（xterm canvas `getContext` not implemented、store bootstrap `window.api.getAppInfo is not a function`），与本次用例结果无关（30/30 绿）。
- 输出落盘：`test_reports/release_1_0_0_e/search_group/ui/vitest_ui.txt`
- 扩展类型检查：
  - `node_modules\.bin\tsgo.cmd --noEmit -p tsconfig.web.json --composite false` → **rc=2**，报错全部位于既有无关文件（`SemGuiSidebar.f702.test.tsx`、`AgentChat.tsx`、`AgentSessionMessages.*`、`Sessions.runIntentPromote.test.tsx`、`SemGuiInputbarTools.f702.test.tsx`、`remarkClickableFilePaths.test.ts`、`projectionReducer.independent.test.ts`、`subagentCallbacks.ts`、`stateIdempotency.redteam.test.ts`、`messageThunk.optimisticProtect.test.ts`）；**无一条涉及 `EurekaConfigSettings.tsx` 或 `eurekaSearchSettings.test.ts`**。
  - 输出落盘：`test_reports/release_1_0_0_e/search_group/ui/typecheck_web.txt`
- locale 合法性：node `JSON.parse` 三语均通过；`providerFree/providerDeepSeek/providerHint/freeHint/deepseekHint/keyHint` 三语均为 string。

## 残余风险 / 未闭合项

- 仅更新 `zh-cn` / `en-us` / `zh-tw` 三语 locale；其他语言缺新 key 按框架 fallback 英文（契约允许）；未运行 `pnpm i18n:check`（全量翻译同步不在本叶范围）。
- 组件级交互（effect 首次加载时序、radio 切换触发落盘）未做 React 挂载/Playwright 测试；纯函数辅助（`resolveInitialEurekaRoot`、provider 归一/校验/往返）已被 30 个单测覆盖，Component 逻辑依赖 typecheck + 代码走查。
- `typecheck:web` 全量存在既有无关错误（rc=2），非本次改动引入；本次改动文件自身无 TS 报错。
- 未改 `preload` / `main` / 其他页面 / 版本号；无越界写入。
- 本叶只声明叶内闭合，不宣称整体发布闭合。

## 二轮小修（2026-12-19 续接）

- `EurekaConfigSettings.tsx` L2615-L2619：`loadSearchFilesForRoot` 在 `doc === null` 时不再把 `loadFailed` 塞入 warnings（改为 `setSearchFilesWarnings([])`），保持 `searchFilesStatus='missing'`。
- `EurekaConfigSettings.tsx` L2791：`searchFilesStatusText` 对 `missing` 返回新增 `t('settings.eureka.files.notSaved')`。
- `zh-cn.json` / `en-us.json` / `zh-tw.json`：
  - 新增 `settings.eureka.files.notSaved`（各 L5270）。
  - 更新 `settings.eureka.search.keyHint`（各 L5342）为：免费搜索无需 API Key；DeepSeek 搜索使用模型服务中已配置的 DeepSeek Key（或对应环境变量）；密钥不写入此配置文件。
- 复跑命令：`node_modules\.bin\vitest.cmd run src/renderer/src/pages/settings/__tests__/eurekaSearchSettings.test.ts --project renderer`（workdir=`D:\eureka_agent\cherry-studio-v1.9`）→ **rc=0；Test Files 1 passed (1)；30 passed (30) / 0 failed**（Duration 30.64s），输出已刷新 `vitest_ui.txt`。
- JSON / 三语 key 对齐检查：node `JSON.parse` 三语均 OK；`files.notSaved` 与 `search.keyHint` 三语均为 string（`notSaved=true`）。
- 未改冻结契约（provider 枚举/默认/legacy 归一）与 radio 行为；未改其它文件。
- 残余：其余语言仍缺新 key 走英文 fallback；未重跑全量 typecheck（本轮仅改一个字符串 key 与两处状态赋值，无类型面变化）。
