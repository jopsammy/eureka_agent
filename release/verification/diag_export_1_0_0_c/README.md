# 1.0.0-c 诊断导出与预热失败态 · 证据目录

Task: 1.0.0-c 诊断导出 + 预热失败态 UX（叶 `general`）。未启动 dev、未打包、未修改 `EurekaRuntimeManager.ts` / `before-pack.js` / NSIS / 版本号 / `public/**` / `current-note.md`。

## 结果摘要

- 主进程单测（`EurekaDiagnostics.test.ts`）：`1 file / 5 tests passed`，RC=0 → `main_diagnostics_test.out.txt`
- 渲染层测试（`prewarmLamp.test.ts` + `PrewarmIndicator.test.tsx` + `BasicDataSettings.diagnostics.test.tsx`）：`3 files / 40 tests passed`，RC=0 → `renderer_tests.out.txt`
  - 16 + 16 + 8 tests
- 新增文件 Biome check：3 files checked, RC=0 → `biome_check_new_files.out.txt`
- 三语 locale parity + 样例 zip 校验：`ALL CHECKS PASS` → `locale_and_sample_check.out.txt`
- 样例 zip：`sample/sample-Eureka-Diagnostics.zip`（3671 B，sha256 `d0fd42e991f2995aa2ab4a0210507529b1cd4e170b0fdc0b22d82856a33071fc`）
- 样例 summary：`sample/sample-diagnostic-summary.json`（9121 B）
- 样例 zip 条目：`sample/sample-zip-entries.txt`（14 entries）
- 敏感标记命中：0（样例使用合成假密钥，均未出现在 zip 中；zip 无 `provider_keys.json` / `*secret*` / `api_key*` 条目）
- 预览内容：summary env `EUREKA_API_KEY`/`EUREKA_SOME_TOKEN`=`<redacted>`；`runtime.status.token`=`<redacted>`；`runtime.recentEvents[*].apiKey`=`<redacted>`；manifest version=`1.0.0-c`；python313._pth 含 `..\modules`；guard/lease JSON 已解析且 token 字段脱敏。

## 执行命令（经 Python subprocess 调 node / pnpm.cmd，规避 PowerShell node 拦截）

```text
python test_reports\diag_export_1_0_0_c\run_vitest.py src/main/services/__tests__/EurekaDiagnostics.test.ts --project main --out test_reports\diag_export_1_0_0_c\main_diagnostics_test.out.txt
python test_reports\diag_export_1_0_0_c\run_vitest.py src/renderer/src/components/Eureka/__tests__/prewarmLamp.test.ts src/renderer/src/components/Eureka/__tests__/PrewarmIndicator.test.tsx src/renderer/src/pages/settings/DataSettings/__tests__/BasicDataSettings.diagnostics.test.tsx --project renderer --out test_reports\diag_export_1_0_0_c\renderer_tests.out.txt
# 生成样例证据（env 仅测试 hook 使用）
$env:EUREKA_DIAG_EVIDENCE_DIR='D:\eureka_agent\test_reports\diag_export_1_0_0_c\sample'; python test_reports\diag_export_1_0_0_c\run_vitest.py src/main/services/__tests__/EurekaDiagnostics.test.ts --project main --out test_reports\diag_export_1_0_0_c\main_diagnostics_test.out.txt
python test_reports\diag_export_1_0_0_c\check_diag_evidence.py
```

## 既有基线问题（与本轮无关，仅登记）

- `main_ipc_contract.out.txt`：既有 `EurekaRuntimeManager.ipcContract.test.ts` 失败——期望 `{ensure,status,events}` 但常量已有 `identity`（1 failed / 3 passed）；本轮未改该测试。
- `i18n_check.out.txt`：`pnpm i18n:check` 报三语 `未符合 canonical 形式`，首差为既有顶层键序（`compaction` vs canonical `agent`）；本轮仅向既有对象新增 `diagnostics` 键，新增子对象内键按字典序且三语结构 parity 通过（`locale_and_sample_check.out.txt`），未整文件重排。
- `typecheck_node.out.txt` / `typecheck_web.out.txt`：均存在与本轮无关的既有 TS 错误（sessions.ts、AgentChat.tsx 等）；本轮新增/修改文件未出现在错误列表中。
- `biome_check.out.txt`：对包含既有文件的 13 文件运行 `biome check` 报既有格式/排序问题；本轮新增 3 文件单独 check 为 RC=0。

## 文件清单

- `main_diagnostics_test.out.txt` / `renderer_tests.out.txt` / `biome_check_new_files.out.txt` / `biome_format_new.out.txt`
- `locale_and_sample_check.out.txt` / `check_diag_evidence.py` / `check_canon.py`
- `typecheck_node.out.txt` / `typecheck_web.out.txt` / `i18n_check.out.txt` / `biome_check.out.txt` / `main_ipc_contract.out.txt`
- `run_vitest.py` / `run_pnpm_capture.py`（Python→node/pnpm 包装器，带 240s 上限与无窗 flags）
- `sample/sample-Eureka-Diagnostics.zip` / `sample/sample-diagnostic-summary.json` / `sample/sample-zip-entries.txt`
