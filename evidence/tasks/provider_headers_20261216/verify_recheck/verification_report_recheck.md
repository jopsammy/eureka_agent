# 独立复核续接报告：trailing-LF header 名缺陷修复复验（2026-12-16）

## 0. 边界与方法

- 角色：独立复核叶续接（不采信实施方 group lead 自述与 fix 证据结论）。
- 只读产品源码；只写 `test_reports/provider_headers_20261216/verify_recheck/`。
- 未改产品代码、未重启活栈、未打印/落盘真实密钥。
- 本轮资源：`avail≈7439–7460MB`（≥6144）；单案 adapter ≤5.3s、整轮 ≤120s；RSS ≤34MB。
- 所有正式复跑经 `test_reports/_harness/test_entry_adapter.py`；全部使用新 evidence 目录。

---

## 1. 更新后总体结论

**PASS_WITH_CAVEATS**

上一轮阻断缺陷已独立复验修复：
- `model_runner.py:102` 与 `u0_provider_catalog.py:504` 已改用 `.fullmatch(...)`；`"X-Bad\n"` 被丢弃，不再进入请求，不再触发 `Invalid header name`。
- 上一轮 `verify/edge_result.json` 的 6 条失败断言已全部由本轮 21 项独立检查覆盖并转 PASS；真实 fake HTTP 请求返回 200、`x-ok` 到达、保留头未被覆盖、`x-bad`/`x-bad\n` 未发送。
- 独立复跑：Python 10 文件 `140 passed, 6 subtests passed`；Cherry main `1 file / 51 passed`。
- 文档修复记录与 10 文件回归计数一致；但最小复算命令 2 文件计数仍写成修复前的 `45 passed`（实际已为 `47 passed, 6 subtests passed`），属非阻断文档 GAP。

---

## 2. 逐项复核结果

| 项 | 结论 | 证据 / 方式 | 备注 |
|---|---|---|---|
| 1) 两处 Python 修复逐行核对 | **PASS** | 实读 `model_runner.py:86,101-105`：`CUSTOM_HEADER_NAME_RE.fullmatch(name) is None` 丢弃；值仍显式检查 `\r`/`\n`/`\x00`；`u0_provider_catalog.py:472,503-508` 同改 `fullmatch`。正常 token 名、值、保留头规则未放宽；仅校验由 `match` 改 `fullmatch` + 注释。 | 两个文件哈希相对上一轮变化仅来自本修复（`model_runner.py` 80577B、`u0_provider_catalog.py` 32066B）；`provider_runner_pool.py` 哈希/ mtime 未变。 |
| 1) TS 源与 out 未受影响 | **PASS** | `prokaryonProviderContract.ts` SHA256 仍为 `f15654ab...`（与上一轮 manifest 一致）；`out/main/index.js` SHA256 仍为 `7a4ddbd1...`、mtime `16:09:27` 未变；本轮仅改 TS 测试文件。 | `audit_recheck_result.json`。 |
| 2) 独立边角反例复验（原 6 条转 PASS） | **PASS** | 新脚本 `probe_edge_cases_recheck.py` 经适配器执行：`21 passed / 0 failed`，rc=0。覆盖：fullmatch token 表（含 trailing LF/CR/CRLF/NUL/空格/冒号/非 ASCII 均拒绝）、`sanitize_custom_headers` 丢弃 `X-Bad\n` 并保留 `X-Ok`/`X_Custom.1`/`x-empty`、值 CR/LF/NUL 丢弃、保留名大小写不敏感丢弃、`_parse_contract_custom_headers` / `_parse_provider_specs` 丢弃 trailing-LF 且非法形状仍 typed error、`u0._provider_headers`/`normalize_catalog` 丢弃、`ProviderRunnerPool`→fake server HTTP 200 且 `x-ok=1`、`x-bad` 不存在、Authorization Bearer 保持、Content-Type JSON 保持、坏值未发送、status 不泄漏。 | 原 6 条映射：sanitize / parse_contract / pool_spec / u0_provider_headers / u0_normalize_catalog / request_bad_name 均转 PASS。证据 `verify_recheck/edge_recheck_result.json`、`runs/edge_recheck_adapter/summary.json`。 |
| 3) Python 10 文件独立回归 | **PASS** | 经适配器：`140 passed, 6 subtests passed in 3.76s`，rc=0（较修复前 138 增加 2 条新用例）。 | `verify_recheck/logs/pytest10.txt`、`runs/pytest10_adapter/summary.json`。 |
| 3) Cherry main vitest 独立复跑 | **PASS** | 经适配器：`Test Files 1 passed (1)` / `Tests 51 passed (51)`，rc=0（含新增 `'X-Bad\n'` 丢弃断言）。 | `verify_recheck/logs/vitest_main.txt`、`runs/vitest_main_adapter/summary.json`。 |
| 3) 文档最小 2 文件命令独立复跑 | **PASS（文档计数 GAP）** | 经适配器实际：`47 passed, 6 subtests passed in 1.82s`，rc=0；不能复现文档第 104 行所写 `45 passed + 6 subtests`（修复前旧数），但可复现修复后 10 文件 140/6。 | 证据 `verify_recheck/logs/pytest2.txt`、`runs/pytest2_adapter/summary.json`；文档 104 行需改为 47 passed（非阻断）。 |
| 3) 实施方 fix RED/GREEN 证据核对 | **PASS（仅作对照）** | 实读 `fix_trailing_lf/red_pytest.txt`：2 条新用例 failed、`2 failed, 45 passed, 6 subtests`；green `140 passed, 6 subtests`；green vitest `51 passed`。与独立复跑一致。 | 本结论不依赖其自述，已独立复跑。 |
| 4) 文档修复记录 / 口径注记 | **PASS（1 处 GAP）** | 修复记录（115-125）与源码/复跑一致；口径注记（110-113）明确 `headers:null` 视为缺省、`headers` 优先于 `extra_headers`、`from_env` 不带 headers；10 文件命令（106-107）计数 140 正确。GAP：104 行 2 文件计数仍为 45（应为 47）。 | `verify_recheck/audit_recheck_result.json` 无文档外异常。 |
| 4) 保护面 / 越界改动核对 | **PASS（有运行期缓存注记）** | 16:30 后保护面 `public/**`、`.eureka/**`、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、生产 `provider_contract.json`、`opencode/**` 均 0 改动；Cherry provider 存储（`EurekaAgent` Local Storage / IndexedDB、`CherryStudio` 对应存储）无 16:30 后改动。16:30 后源码/文档变更仅命中预期 6 文件：`model_runner.py`、`u0_provider_catalog.py`、两处测试文件、`prokaryonProviderContract.test.ts`、变更档（另 `modules/模块0_核适配层/data/**` 为运行中应用日志/状态写入，非本次实现）。`cherry-studio-v1.9/node_modules/.vite/vitest/.../results.json` 因独立 vitest 运行于 `16:36:04` 更新（缓存，非源码）。 | 证据 `audit_recheck_result.json`；密钥扫描全部目标 `secret_hits=0`。 |
| 5) 密钥与证据卫生 | **PASS** | `verify_recheck` / `fix_trailing_lf` / `verify` / `leaf_a` / `leaf_b` / `group_lead_verify` 扫描真实 key 命中均 0；未打印/落盘 key。 | `verify_recheck/secret_scan_result.json`。 |

---

## 3. 独立复跑真实尾行与边角结果

- Python 10 文件（经 adapter）：`140 passed, 6 subtests passed in 3.76s`，rc=0。
- Python 2 文件最小命令（经 adapter）：`47 passed, 6 subtests passed in 1.82s`，rc=0。
- Cherry main vitest（经 adapter）：`Test Files 1 passed (1)` / `Tests 51 passed (51)`，rc=0。
- 边角独立探针（经 adapter）：`status=PASS, passed=21, failed=0, elapsed_s≈0.07s`。
  - `sanitize_custom_headers({"X-Bad\n":"v","X-Ok":"1"})` → `{"X-Ok":"1"}`。
  - `_parse_contract_custom_headers({"X-Bad\n":"v","X-Ok":"1"},"p")` → `{"X-Ok":"1"}`。
  - `u0._provider_headers` / `normalize_catalog` → `headers == {"X-Ok":"1"}`。
  - fake server 实测：HTTP 200，收到 `x-ok: 1`，未收到 `x-bad` / 含换行 header；Authorization 仍 `Bearer verify-recheck-key-123`；Content-Type JSON；x-crlf/x-nul 未发送；pool/runner status 不泄漏。
  - 观测项（文档已口径化，不判失败）：`headers:null` → `{}`；`headers:{}` + `extra_headers` → `{}`（headers 非 None 优先）。

---

## 4. 仍存 GAP / 残差（均非阻断）

1. **[文档小 GAP]** 变更档第 104 行最小 2 文件命令仍写 `45 passed + 6 subtests`；实测修复后为 **`47 passed, 6 subtests`**（新增 2 条 trailing-LF 用例）。建议更正为 47。
2. **[未重启活栈]** 未重启任何活栈；Cherry 新 `out` 与 Kernel 修复在下次重启后生效；未做真实 Cherry GUI 点击改 `extra_headers` → 新回合活测。
3. **[同步/缓存窗口]** GUI 保存后需下一次 invoke 的 `syncKernelProvider` 同步；`getAvailableProviders` 10s 缓存，renderer `updateProvider` 不触发主进程缓存清理，存在约 10s 旧 provider 列表窗口。
4. **[覆盖边界]** legacy `--kernel-backend opencode` 路径未覆盖；`ModelRunner.from_env` 属预期无 headers 兼容路径；`u0_provider_catalog.normalize_catalog/write_provider_contract` 非生产主链；websearch/fetch/MCP 等非模型 provider 请求不在本能力范围。
5. **[安全提示]** 自定义头（如 `x-api-key`）明文落盘 `provider_contract.json`；日志/status 不泄漏已验证；运行期 Vitest 缓存 `cherry-studio-v1.9/node_modules/.vite/vitest/.../results.json` 属测试运行副作用，非源码改动。
6. **[口径已确认]** `headers: null` 按缺省 `{}` 处理、`headers` 优先 `extra_headers`、`from_env` 不带 headers 已在文档口径注记中固定，本轮不再判 GAP。

---

## 5. 证据目录

`D:\eureka_agent\test_reports\provider_headers_20261216\verify_recheck\`

关键文件：
- 复核报告：`verification_report_recheck.md`
- 边角复验：`edge_recheck_result.json`、`probe_edge_cases_recheck.py`
- 审计：`audit_recheck_result.json`、`secret_scan_result.json`
- 日志：`logs\vitest_main.txt`、`logs\pytest10.txt`、`logs\pytest2.txt`
- 适配器证据：`runs\{vitest_main_adapter,pytest10_adapter,pytest2_adapter,edge_recheck_adapter}\summary.json`
