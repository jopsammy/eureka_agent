# fix_aiCore 证据索引（Cherry 渲染层 aiCore x-opencode-session 请求头修复）

生成时间：2026-12-15（fix_aiCore 叶）

## 1. 变更前 RED（经 test_entry_adapter.py）
- `red_adapter/`（rc=1；`red_vitest.txt`）：`Test Files 1 failed (1)` / `Tests 3 failed | 61 passed (64)`。
- 3 个失败均为新增「opencode-go / opencode / host=opencode.ai 注入」断言（actual `undefined`）；非 opencode 回归项通过（判据非恒真）。

## 2. 变更后 GREEN（经 test_entry_adapter.py，jsdom renderer 2048MB 例外 `U-3=A/U-5=A (2026-11-26)`）
- 文件：`src/renderer/src/aiCore/provider/__tests__/providerConfig.test.ts`
- `green_adapter/`（rc=0；`green_vitest.txt`）：`Test Files 1 passed (1)` / `Tests 64 passed (64)`，2.90s。

## 3. 真实 SDK 链路（经 test_entry_adapter.py）
- 脚本：`verify_ai_sdk_live.mjs`（`@ai-sdk/openai-compatible@2.0.37` + `ai@6.0.143` `generateText`；等价 `buildOpenAICompatibleConfig` 的 `{baseURL, apiKey, headers}`）
- 包装：`run_live_ai_sdk.py`（子进程经 Python subprocess 调 node.exe；avail ≥6144MB；60s 超时；不打印/不落盘 key）
- `live_adapter/`（rc=0）；结果 `live_ai_sdk_result.json`：
  - 带头（`x-opencode-session: eureka-live-<uuid>`）：HTTP 200，text `OK`，finishReason `stop`，2467ms；
  - 缺头反事实：HTTP 400，`MissingSessionID`，responseBody 已验证；
  - overall `PASS`。
- 密钥扫描：`secret_scan.py` → `secret_scan_result.json`，`secret_hits = 0`。

## 4. out/ 重建与 grep
- 构建脚本：`run_build_startdev_style.py`（start_dev 同构：文件句柄 stdout、pop `NODE_OPTIONS`、CREATE_NO_WINDOW、180s 代码级 deadline）
- `build_startdev_style.txt`：rc=0，elapsed 17.68s（main 5.41s / proxy 220ms / preload 30ms / renderer 10.31s），avail_before 10960.3MB / avail_min 7322.6MB / child RSS max 3705.6MB。
- `gen_out_grep.py` → `out_grep_evidence.txt`：`out/renderer` mtime 2026-12-15 20:29:10；`x-opencode-session` count=1（`assets/useAgentClient-BNVJD-80.js`，含修复后代码片段）；`opencode-go` count=16；`https://opencode.ai/zen/go/v1` count=3。

## 5. 最小复算命令
```powershell
# 单测（经适配器）
python test_reports/_harness/test_entry_adapter.py --script test_reports/opencode_provider_20261215/leaf_a/run_vitest.py --script-arg src/renderer/src/aiCore/provider/__tests__/providerConfig.test.ts --script-arg renderer --script-arg D:\eureka_agent\test_reports\opencode_provider_20261215\fix_aiCore\green_vitest_r2.txt --script-arg 100 --evidence-dir D:\eureka_agent\test_reports\opencode_provider_20261215\fix_aiCore\green_adapter_r2 --case-timeout-s 100 --whole-timeout-s 120 --rss-limit-mb 2048 --approval-ref "U-3=A/U-5=A (2026-11-26) pure-logic renderer jsdom"

# 真实 SDK 链路（经适配器）
python test_reports/_harness/test_entry_adapter.py --script test_reports/opencode_provider_20261215/fix_aiCore/run_live_ai_sdk.py --script-arg D:\eureka_agent\test_reports\opencode_provider_20261215\fix_aiCore\live_ai_sdk_result.json --evidence-dir D:\eureka_agent\test_reports\opencode_provider_20261215\fix_aiCore\live_adapter --case-timeout-s 90 --whole-timeout-s 120

# out/ 重建与 grep
python test_reports/opencode_provider_20261215/fix_aiCore/run_build_startdev_style.py
python test_reports/opencode_provider_20261215/fix_aiCore/gen_out_grep.py
```
