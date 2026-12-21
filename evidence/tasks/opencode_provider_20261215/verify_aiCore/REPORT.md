# 独立复核报告：opencode-go 连接失败（Cherry 渲染层 aiCore 请求头修复）

- 复核角色：独立复核叶（verify_aiCore）
- 时间：2026-12-15
- 证据目录：`D:\eureka_agent\test_reports\opencode_provider_20261215\verify_aiCore\`
- 总体结论：**PASS_WITH_CAVEATS**（不阻塞用户重试；但运行中的 Cherry 需重启/重载加载新 out）

## 1. 逐项结果

| 项 | 结论 | 证据 / 方式 | 备注 |
|---|---|---|---|
| 源码修复正确性 | PASS | 逐行读 `providerConfig.ts:164-200`；`isOpenCodeProvider` 覆盖 id 小写前缀 `opencode`（含 `opencode`/`opencode-go`）与 host `opencode.ai`/`*.opencode.ai`；`buildCommonOptions` 合并顺序 `defaultAppHeaders()` → opencode 头 → `extra_headers`（`providerConfig.ts:186-200`）；`buildOpenAICompatibleConfig`（:380）与 `buildGenericProviderConfig`（:397）共用；非 opencode 分支展开为 `{}` 不注入 | `providerConfig_HEAD.ts` 与 `pre_fix_source_grep.txt`：HEAD 版本 x-opencode-session 命中 0；`diff_stat.txt`：仅 +25 行（源码）/ +75 行（测试） |
| 路径判定：opencode-go 走 openai-compatible | PASS | `factory.ts:30-58` 返回 as-is；`merged.ts` / `@cherrystudio/ai-core` 无 opencode 注册（grep 0）；`hasProviderConfig('opencode-go')=false` → `buildOpenAICompatibleConfig` | `providerToAiSdkConfig:136-145` |
| 未改内核 / 受保护面 | PASS | `timeline.json`：`model_runner.py` 19:00:13、`execution.py` 19:00:24（均早于 20:15 本批）；`public/` 2026-11-26、`.eureka/` 2026-12-10、`.trae/rules/` 2026-10-16、`AGENTS.md` 2026-12-10、`current-note.md` 19:58:02；cherry 自仓 diff 仅 providerConfig.ts + 测试；cherry src 自 20:15 仅这两个文件变更 | 内核文件仍含上一批 `x-opencode-session` 逻辑（grep 命中） |
| 单测独立复跑 | PASS | 经 `test_entry_adapter.py` → 自建 `run_vitest_verify.py`（renderer jsdom，2048MB 例外 `U-3=A/U-5=A (2026-11-26)`，单轮 11.3s）：`Test Files 1 passed (1)` / `Tests 64 passed (64)`（2.90s 日志见实施方；本次 7.64s） | `vitest_adapter/`（adapter PASS）、`vitest_verify.txt`、`unit_test_tail.txt` |
| 新增用例覆盖 | PASS | 4 用例：opencode-go 注入 / opencode 注入 / 非 opencode 不注入 / host=zen.opencode.ai 注入；另校验非空 + `eureka-` 前缀 | `providerConfig.test.ts:1075-1148` |
| 红先证（真能红） | PASS | 时间线：测试 20:26:22 → RED 20:26:36（rc=1，3 failed：`expected 'undefined' to be 'string'`）→ 源码 20:26:50；HEAD 源码无 `isOpenCodeProvider` / `x-opencode-session`（grep 0） | `providerConfig_HEAD.ts`、`pre_fix_source_grep.txt` |
| 独立真实链路 | PASS | 自写 `verify_live_aiCore.mjs`（`@ai-sdk/openai-compatible` + `ai.generateText`，headers 同构 `defaultAppHeaders + x-opencode-session + extra_headers`），经适配器 `run_live_aiCore.py`（rc=0，2.91s）：带头 200 + text `OK` + finishReason `stop`（observed `hasSession=true, appHeadersPresent=true`）；缺头 400 `MissingSessionID` | `live_adapter/`、`live_aiCore_result.json` |
| `/models` 等其他路径 | PASS（非阻塞观察） | `listModels.ts:115-122` 的 `defaultHeaders()` 未注入 session 头；但独立实测 `GET https://opencode.ai/zen/go/v1/models`：无 session 头（listModels shape）返回 200（带 UA；无 UA 会被 Cloudflare 1010 拦截，应用自带 UA） | `models_header_matrix_ua.json` |
| 健康检查链路覆盖 | PASS | `ApiService.checkApi`（:848-897）→ `new AiProvider(model, provider)` → `providerToAiSdkConfig`；`HealthCheckService.checkModelsHealth` → `checkModel` → `checkApi`；均走 `buildCommonOptions` | 读源码 |
| `out/` 与源码时间线 | PASS | `out_check.json`：`out/renderer` mtime 2026-12-15 20:29:10 晚于源码 20:26:50；`out/renderer/assets/useAgentClient-BNVJD-80.js` 实读命中 `x-opencode-session`（count=1） | 未重建 out |
| 变更档一致性 | PASS_WITH_MINOR_CAVEAT | `20261215_模块0_opencode连接失败_aiCore请求头修复.md` 文件清单/测试尾行/真实结果/残差/状态与实读一致；**最小复算命令引用了 `green_vitest_r2.txt` / `green_adapter_r2`（当前不存在，实际产物为 `green_vitest.txt` / `green_adapter`）** | 仅命名陈旧，命令仍可运行生成新目录；不影响修复语义 |
| 密钥泄漏扫描 | PASS | 独立脚本对 `fix_aiCore/`（48 文件，7 provider keys）与 `verify_aiCore/`（含报告）扫描：`secret_hits=0` | `secret_scan_fix_aiCore.json`、`secret_scan_verify_dir.json` |

## 2. 独立真实尾行与真实调用结果

- 单测（打码 ANSI）：
  - `Test Files 1 passed (1)`
  - `Tests 64 passed (64)`
  - `Duration 7.64s`
- 真实 SDK 调用（`live_aiCore_result.json` 内嵌 stdout）：
  - `overall = PASS`
  - withSession：`ok=true, http=200, text="OK", textNonEmpty=true, finishReason="stop", elapsedMs=2169`
  - withoutSession：`ok=false, http=400, errorName=AI_APICallError, missingSessionId=true`，响应含 `MissingSessionID : Request is missing x-opencode-session ...`

## 3. GAP / 残差清单

1. 运行中的 Cherry（`electron-vite preview --skipBuild`，主进程 17:58 起）未重启：需重启/重载窗口加载新 `out/`（20:29:10 重建）后用户方可重试；本次未重启活栈、未做 GUI 真机点击。
2. 运行中的 Prokaryon 内核启动于 18:26，早于上一批 Python 修复（`model_runner.py` 19:00）；Eureka 会话路径验证也需重启栈（不属本批渲染层修复范围）。
3. `opencode`（Zen）本机 `auth.json` key 401 为既有残差（需人类刷新 key）；与 `opencode-go` 本批修复无关。`opencode-go` key 实测有效。
4. 渲染层 `aiCore/services/listModels.ts` 的 `defaultHeaders()` 仍不注入 `x-opencode-session`；独立实测 `/models` 无该头亦 200（非阻塞）。仅为一致性观察，未要求扩面修改。
5. 变更档最小复算命令引用 `green_vitest_r2.txt` / `green_adapter_r2`（不存在），实际 GREEN 产物为 `green_vitest.txt` / `green_adapter`（陈旧命名）。
6. `isOpenCodeProvider` 边界观察（非缺陷）：a) schemeless `apiHost`（如 `opencode.ai/zen/go/v1`）`new URL` 抛错→false（仅当 id 不以 opencode 开头时）；b) `extra_headers` 若显式含空值 `x-opencode-session` 会覆盖注入值（有意的用户覆盖语义）；c) session id 在单次 `providerToAiSdkConfig` 结果内稳定，重新构造配置时生成新 id（每请求会话语义）。
7. 未跑全量/定向 typecheck（本复核遵循只读验收边界；变更档已登记）。

## 4. 证据目录

`D:\eureka_agent\test_reports\opencode_provider_20261215\verify_aiCore\`
- `REPORT.md` / `summary.json`
- `run_vitest_verify.py`、`vitest_verify.txt`、`unit_test_tail.txt`、`vitest_adapter/`
- `verify_live_aiCore.mjs`、`run_live_aiCore.py`、`live_aiCore_result.json`、`live_adapter/`
- `out_check.json`、`timeline.json`、`diff_stat.txt`、`pre_fix_source_grep.txt`、`providerConfig_HEAD.ts`
- `models_header_matrix_ua.json`、`models_noheader_check.json`
- `secret_scan_verify.py`、`secret_scan_fix_aiCore.json`、`secret_scan_verify_dir.json`
