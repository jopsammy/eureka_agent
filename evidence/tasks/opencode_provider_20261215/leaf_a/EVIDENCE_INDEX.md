# Leaf A 证据索引（opencode / opencode-go 内置 provider）

生成时间：2026-12-15（leaf A）

## 1. 模型来源（实时 GET）
- `fetch_models.py` → `models_opencode.json`（129 total / 85 chat）、`models_opencode-go.json`（37 total / 31 chat）、`models_summary.json`
- UA: `ai-sdk/openai-compatible/1.0.0`，无 key；两者均含 `deepseek-v4.1-flash`。

## 2. 测试（均经 test_entry_adapter.py；jsdom renderer 纯逻辑 2048MB 例外 `U-3=A/U-5=A (2026-11-26)`）
- RED: `red_adapter_run3/`（rc=1，7 failed）→ `red_vitest.txt`
- GREEN: `green_adapter/`（PASS，1 file / 7 tests passed，18.09s）→ `green_vitest.txt`
- 既有 provider 测试: `existing_provider_adapter/`（PASS，1 file passed）→ `existing_provider_test.txt`
- 既有 migrate 测试: `existing_migrate_adapter/`（PASS，1 file passed）→ `existing_migrate_test.txt`

## 3. 类型检查（未闭合 / 环境阻塞）
- 全量 tsgo（`typecheck_adapter/`, `typecheck_web_single_adapter/`）：BLOCKED `resource_rss_high`（child_rss max 2031.4 / 2040.9MB，cap 2048）
- 全量 tsc 回退：heap 1536 / 1700 / 1850 均 OOM（rc=134，`typecheck_web_tsc_*`）；heap 1950 被 adapter `resource_rss_high` 拦截（`typecheck_web_tsc_adapter_1950/`）
- 受影响文件定向 tsc（`typecheck_affected.tsconfig.json` + `typecheck_shim.d.ts`, heap 1600, PASS 运行完成):
  - `typecheck_affected_adapter_1600/`（adapter FAIL 仅因 tsc rc=2 报告 102 条**传递拉入的非修改文件**缺 `env.d.ts`/`vite/client` 产生的 shim 噪声错误）
  - 输出：`typecheck_affected_1600.txt`；**修改文件 error 行 = 0**（grep 证据见后）
- 结论：全量类型检查受 2048MB 资源门/可用内存限制无法完成；定向检查对全部 7 个修改/新增文件 0 error。

## 4. 构建（未闭合 / 环境阻塞）
- `build_adapter/`（BLOCKED avail_low）、`build_adapter_r2/`（BLOCKED avail_low，child_rss 1819MB）、`build_adapter_r3/`（BLOCKED rss_high 2237.5MB + avail_low 5907.7MB）
- `out/renderer` 尚未重建（仍为 17:55:45 旧产物），旧产物 grep 无 `OpenCode Go|OpenCode Zen|opencode.ai/zen|opencode-go`（`NO_MATCH_IN_OUT_RENDERER`）。
- 注意：被中断的 build 已重写 `out/main` 与 `out/preload`（18:51:57/58）；`out/renderer` 仍旧。需在资源充足时完整重跑 `run_build.py`。

## 5. 受影响文件类型检查 grep 复算
```
Select-String -LiteralPath '..\typecheck_affected_1600.txt' -Pattern 'types/provider\.ts|config/providers\.ts|config/models/default\.ts|store/migrate\.ts|store/index\.ts|i18n/label\.ts|opencodeProviders\.test\.ts'
```
预期无输出（0 条）。

## 6. 最小复算命令
- 状态/测试复算（adapter）：
  `python test_reports/_harness/test_entry_adapter.py --script test_reports/opencode_provider_20261215/leaf_a/run_vitest.py --script-arg src/renderer/src/config/__tests__/opencodeProviders.test.ts --script-arg renderer --script-arg <abs_out.txt> --script-arg 100 --evidence-dir <fresh_dir> --case-timeout-s 100 --whole-timeout-s 120 --rss-limit-mb 2048 --approval-ref 'U-3=A/U-5=A (2026-11-26) pure-logic renderer jsdom'`
- 类型检查（受影响文件）：
  `python test_reports/opencode_provider_20261215/leaf_a/run_tsc.py <abs_out.txt> 200 test_reports/opencode_provider_20261215/leaf_a/typecheck_affected.tsconfig.json 1600`
- 构建（资源充足时）：
  `python test_reports/opencode_provider_20261215/leaf_a/run_build.py <abs_build_log.txt> 280 1500`
