# 搜索方案与工具可用性 · 组中层整合验收（group lead）

日期：2026-12-19
角色：general 中层 lead（会话 ses_d71052b70ffeTgstJjg66eLnuy 的父节点）

## 子叶台账（task_id 来自 task 工具返回）
- Runtime 叶：`ses_d71052b70ffeTgstJjg66eLnuy`（general）— 已完成叶内交付
- UI 叶：`ses_d7104eca4ffeVIVVjCkCS44iBJ`（general）— 已完成叶内交付

## 组级契约冻结与落点（已逐条实读两端代码核对，无漂移）
1. **配置路径**：`<root>/.eureka/config/search_and_files.json`
   - Runtime：`builtin_tools.py:7015-7044`（`CURRENT_REPO_ROOT` → `REPO_ROOT` → `EUREKA_PROJECT_ROOT`，首个存在文件，每次重读无缓存，坏 JSON/缺失→`{}`）
   - UI：`EurekaConfigSettings.tsx:412-413`（`searchFilesPathFor` 写 `<root>/.eureka/config/search_and_files.json`）；`:2672-2708` 首次加载 `window.api.eurekaProject.defaultRoot()` 回填+持久化并自动读取配置
2. **搜索方案值**：`search.provider ∈ {free, deepseek}`，默认 `free`；旧 `auto|exa|parallel` 与未知→`free`
   - Runtime：`builtin_tools.py:7092-7096, 7116-7135`（文件旧值/未知归一 free；env 显式 exa/parallel 兼容保留；deepseek 缺 key→`deepseek_api_key_missing`）
   - UI：`EurekaConfigSettings.tsx:156-164, 189-253, 313-327`（`SEARCH_PROVIDERS=['free','deepseek']`、默认 free、legacy parse/build/validate 归一）
3. **免费搜索**：无 key，按 opencode 算法 FNV-1a 32-bit over UTF-16LE code units 选路（偶→exa 奇→parallel，无 session→exa）；无 key 不附 `exaApiKey`/`Authorization`，带 key（env 或 `EUREKA_PROVIDER_KEYS_PATH` overlay）才附；`content.provider` 报实际 exa/parallel；形状对齐 opencode
   - Runtime：`builtin_tools.py:6992-6996, 7099-7113, 7413-7448, 7503-7521`；已与 `opencode/packages/core/src/util/encode.ts`、`websearch.ts` 实读对拍
4. **DeepSeek 搜索**：`_deepseek_search`；key 顺序 env `DEEPSEEK_API_KEY`/`EUREKA_DEEPSEEK_API_KEY` → `EUREKA_PROVIDER_KEYS_PATH` JSON 同名 key（重读/坏 JSON fail-open/不打印）；缺 key→`search_provider_unavailable` detail `deepseek_api_key_missing`；fetch deepseek 共用
   - Runtime：`builtin_tools.py:6973-7006, 7116-7135, 7451-7467, 7565-7570`
5. **UI 显式选择**：二选一 radio `free`（“免费搜索（OpenCode 同款 Exa / Parallel，无需 API Key）”）/`deepseek`（“DeepSeek 搜索（使用已配置的 DeepSeek Key）”）；默认 free；切换即持久化；三语提示（free 无需 key / DS 需要 key / 密钥不写配置）；保留 max results/fetch/files 与保存/刷新按钮
   - UI：`EurekaConfigSettings.tsx:2661-2668, 2846-2877`；locale `zh-cn/en-us/zh-tw.json`（三语 key 齐，JSON 合法，计数 4683/4683/4683，互相无缺 key）
6. **webfetch 加固**：direct 用浏览器 UA + 按 format Accept + `Accept-Language: en-US,en;q=0.9`；403 用 UA `opencode` 重试一次；`_http_get` 签名不变；deepseek fetch 协议不变
   - Runtime：`builtin_tools.py:6949-6960, 7592-7604`；已与 `opencode/packages/opencode/src/tool/webfetch.ts` 实读对拍

## 中层独立复跑（本会话亲跑）
- Runtime：`PYTHONUTF8=1 python -m pytest modules/模块i_EurekaProkaryon/session/test_web_tools.py -q`（workdir=`D:\eureka_agent`）→ **rc=0，66 passed / 0 failed**
- UI：`node_modules\.bin\vitest.cmd run src/renderer/src/pages/settings/__tests__/eurekaSearchSettings.test.ts --project renderer`（workdir=`D:\eureka_agent\cherry-studio-v1.9`）→ **rc=0，30 passed / 0 failed**（stderr 仅既有 jsdom 环境噪声）
- `python -m py_compile modules/模块i_EurekaProkaryon/session/builtin_tools.py` → **rc=0**
- locale 三语 JSON 解析 + key 对齐 + 6 个搜索 key 非空校验 → 通过
- 变更档存在且 frontmatter `status: "已完成"`（两份）；`cherry-studio-v1.9/package.json` 版本仍 `1.0.0-d`（未改动）

## 残余 / 风险（未闭合项）
- 全部网络调用为 mock，未做真实 Exa / Parallel / DeepSeek 联网探针
- 未打包、未做真实 UI 实机/React 挂载/Playwright 验证（组件 effect/radio 交互仅代码走查 + 纯函数单测）
- 全量 `typecheck:web` 存在既有无关文件错误（UI 叶记录 rc=2，无本次改动文件报错）；未跑 `pnpm i18n:check`
- `EUREKA_PROJECT_ROOT` 回退仅在单测覆盖，未在打包运行态核验
- 未做独立 GN-004 审查（本组未宣称整体发布闭合）

## 证据路径
- Runtime 叶：`test_reports/release_1_0_0_e/search_group/runtime/pytest_runtime.txt`、`runtime_evidence.md`
- UI 叶：`test_reports/release_1_0_0_e/search_group/ui/vitest_ui.txt`、`ui_evidence.md`、`typecheck_web.txt`
- 本整合记录：`test_reports/release_1_0_0_e/search_group/group_lead_verification.md`
- 变更档：`.trae/documents/20261219_模块i_EurekaProkaryon_免费搜索与DeepSeek方案及配置路径修复.md`、`.trae/documents/20261219_模块0_搜索方案设置页与工程根自动加载.md`
