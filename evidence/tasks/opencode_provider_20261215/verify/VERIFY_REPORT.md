# 独立复核报告 — opencode / opencode-go 内置 provider 接入

- 复核角色：独立复核叶（不采信实施方自述，逐文件打开原文、独立复跑、独立真实连通）
- 复核时间：2026-12-15（UTC 11:49–11:56）
- 证据根：`test_reports/opencode_provider_20261215/verify/`
- 总体结论：**PASS_WITH_CAVEATS**（实现与端到端链路独立复核通过；存在已登记残差与少量文档/观察项，无产品级 FAIL）
- 未闭合项：opencode Zen 本机 key 401；GUI 未重启活栈故未做真机活测；变更档 frontmatter 漏列 3 个新增文件；typecheck 20 条既有无关 error；current-note mtime 观察项

## 1. 逐项复核结果

| 项 | 结论 | 复核方式 / 证据 | 备注 |
|---|---|---|---|
| 1 渲染层内置注册完整性 | PASS | `inspect_static.py` → `static_inspection.json`；逐文件读原文核对 | `SystemProviderIdSchema`/`SystemProviderIds` 均含两 id；`SYSTEM_PROVIDERS_CONFIG` 两 provider 字段精确（name/type/apiKey ''/apiHost/isSystem true/enabled false）；`PROVIDER_LOGO_MAP` 与 `PROVIDER_URLS` 均有 entries；`INITIAL_STATE_EXCLUDED_PROVIDER_IDS` 未排除；logo `opencode.svg` 293B 非空无害且被 import；`label.ts` + 三语 locale 值均为 `OpenCode Zen`/`OpenCode Go`；`migrate '214'` 幂等 `addProvider`（带 find 防覆盖），`store/index.ts version: 214`，迁移键 205–214 连续；无真实密钥（静态正则命中的 `sk-...` 均为 `__tests__` 合成哨兵字符串；auth.json 真实 key 扫描 0 命中） |
| 1b 模型清单与来源 | PASS | `live_model_sources.py` → `live_model_sources.json` | 独立拉取 `GET /zen/v1/models`（129 total / 85 chat）与 `/zen/go/v1/models`（37 total / 31 chat）；与 `default.ts` 硬编码集合**完全相等**（missing/extra 均空）；均含 `deepseek-v4.1-flash`；非 chat 已排除；模型对象经 `buildOpencodeModels` 设置 `provider=id`、group 合法 |
| 2 内核 transport 修复正确性 | PASS | 读 `model_runner.py` / `execution.py` / 测试原文；`red_baseline_verify` 复跑；真实反事实 | `_is_opencode_family()` = provider 前缀 `opencode`（strip/lower）或 base_url host `opencode.ai`/`*.opencode.ai`；`_build_request` 仅家族内加 `x-opencode-session`，非家族 headers 与 red baseline 旧实现逐字等价；chat(非流式/流式/responses) 两处 `_build_request` 均传 `session_id`；缺省 `eureka-<uuid4hex>` 每 runner 稳定非空；`DEFAULT_USER_AGENT` 未改；`execution.py` `_runner_accepts_session_id` + 三个调用点（`_model_chat` legacy、`_delta_attempt`、compaction）均按能力传 `session_id=sess.session_id`，stub runner 不接收时不传；`test_execution.py` 21 passed |
| 2b 单测是否恒真 | PASS | `verify/red_baseline_verify`（旧版 `model_runner.py` 副本）经 adapter 复跑 | 旧版缺 `_build_request(session_id=)`/家族逻辑：**7 failed, 1 passed**（通过项为非家族对照），判据非恒真；独立真实反事实：无头 400 `MissingSessionID` / 有头 200 有 content。说明：fake server 自身不实现“缺头返 400”，但“opencode 家族头必为非空 / 非家族头必为 None”断言等价且能红，线上 400/200 语义由真实反事实验证 |
| 3 独立复跑关键测试 | PASS | 全部经 `test_entry_adapter.py` + 自建 `run_vitest_verify.py`/`run_pytest_verify.py`，新 run-scoped 目录 `verify/runs/*` | 真实尾行见 §2；全部 rc=0（RED 基线按预期 rc=1）。首跑 `renderer_new` 因**复核方 runner 自身**打印 `✓` 时 GBK `UnicodeEncodeError` 导致 adapter 记 FAIL（vitest 输出本身 `RC: 0 / Tests 7 passed`）；修正 runner stdout 编码后新目录 `renderer_new_r2` 干净 PASS（非产品问题） |
| 4 独立真实连通 | PASS | `verify_live_independent.py` → `verify_live_independent_result.json`；adapter 目录 `verify/runs/live_independent/` | 运行时读 `~/.local/share/opencode/auth.json`（key 仅内存，输出脱敏 + 断言不含 key/Authorization）：opencode-go `deepseek-v4.1-flash` stream=False 200 text `OK` len2 1667ms；stream=True 200 `OK` len2 chunks4 1407ms；`ProviderRunnerPool` + `verify_tmp_contract.json`（含两 provider，api_key_env 指向临时 env）resolve→chat 200 `OK` 1553ms，runner provider/base_url/model/credential/opencode_family 均正确；反事实 raw 无头 400 `MissingSessionID` / 有头 200 has_content=true；Zen 本机 key 401 `Invalid credential`（残差如实记录）；**验证目录 + 变更文件扫描 628 文件 6.9MB，真实 key 命中 0**（`secret_scan_result.json`） |
| 5 out/ 与保护面 | PASS（含观察项） | `inspect_protection_and_doc.py` → `protection_and_doc.json` | out/renderer 最新 mtime 2026-12-15 19:36:46（out/main/preload/proxy 19:36:36）；独立扫描 out/renderer 计数 `OpenCode Go 4 / OpenCode Zen 4 / zen/go 3 / zen 3 / opencode-go 16`、文件数 2/2/1/1/3，与 `out_grep_evidence.txt` **一致**（亦含新 SVG 片段）；`public/**` 0 新改、`.trae/rules/**` 0 新改、`AGENTS.md` 12-10 未改、生产 `provider_contract.json` mtime 14:21 未改且不含 opencode entries、`.eureka/documents` 0 新改；`.eureka/specs` 5 个新 mtime 文件为并发无关任务 `anyaforger-full-wiring` 归档（内容不含 opencode-go/OpenCode Zen）。**观察项**：`current-note.md` mtime 18:36:54 在任务窗口内，但全文 `OpenCode Zen/opencode-go/内置 provider/opencode_provider_20261215` 命中均 0，内容与本任务无关，无法归因实施方，提请主线程确认 |
| 5b 变更档与实际改动一致 | PASS（1 处 GAP） | `protection_and_doc.json` + 逐项比对 | 实际修改文件与正文 §1 清单一致；测试尾行（leaf A 7 passed / leaf A red 7 failed / leaf B 72 passed / red 7 failed 1 passed / cherry main 50 passed / test_execution 21 passed / stub 53 passed）与证据文件一致；残差清单与实际一致；group lead typecheck 20 error / 8 文件（均为既有无关文件，修改文件命中 0）核对一致；最小复算命令引用脚本全部存在。**GAP（文档级）**：frontmatter `related_files` 漏列正文已列出的 3 个新增文件（`opencode.svg`、`opencodeProviders.test.ts`、`test_model_runner_opencode_session_header.py`） |

## 2. 独立复跑真实尾行（均经 F40 adapter）

| 套件 | 结果 | evidence dir / out |
|---|---|---|
| 渲染层新增 `opencodeProviders.test.ts` | `Test Files 1 passed (1)` / `Tests 7 passed (7)` rc=0 | `verify/runs/renderer_new_r2/`、`verify/renderer_new_out_r2.txt` |
| 内核新增 8 + 5 个受影响回归 | `72 passed in 1.89s` rc=0 | `verify/runs/py_new_regression/`、`verify/py_new_regression_out.txt` |
| `test_execution.py` 整套 | `21 passed in 12.74s` rc=0 | `verify/runs/py_execution/`、`verify/py_execution_out.txt` |
| Cherry main 契约 2 文件 | `Test Files 2 passed (2)` / `Tests 50 passed (50)` rc=0 | `verify/runs/cherry_main_contract/`、`verify/cherry_main_contract_out.txt` |
| 既有 `utils/__tests__/provider.test.ts` | `Test Files 1 passed (1)` / `Tests 18 passed (18)` rc=0 | `verify/runs/renderer_existing_provider/`、`verify/renderer_existing_provider_out.txt` |
| 既有 `store/__tests__/migrate.test.ts` | `Test Files 1 passed (1)` / `Tests 9 passed (9)` rc=0 | `verify/runs/renderer_existing_migrate/`、`verify/renderer_existing_migrate_out.txt` |
| RED 基线（旧 `model_runner.py` 副本） | `7 failed, 1 passed in 1.63s` rc=1（预期 RED） | `verify/runs/py_red_baseline/`、`verify/py_red_baseline_out.txt` |

## 3. 独立真实连通结果

- opencode-go `deepseek-v4.1-flash`（ModelRunner，默认 UA）：stream=False HTTP 200 text `OK` (len 2) 1667ms；stream=True HTTP 200 text `OK` (len 2) chunks=4 1407ms。
- `ProviderRunnerPool` + 临时契约（`verify/verify_tmp_contract.json`，含 opencode/opencode-go，api_key_env=`EUREKA_PKEY_VERIFY_OPENCODE*`）：resolve→chat HTTP 200 text `OK` (len 2) 1553ms；runner provider=`opencode-go` base_url=`https://opencode.ai/zen/go/v1` model=`deepseek-v4.1-flash` credential_present=true opencode_family=true。
- 反事实：同请求无 `x-opencode-session` → HTTP 400 `{"type":"error","error":{"type":"MissingSessionID",...}}`；带该头 → HTTP 200 且 choices 非空。
- opencode（Zen）本机 auth.json key：HTTP 401 `Invalid credential`（端点可达；残差，未伪造修复）。
- 脱敏与扫描：结果 JSON 不含 key/Authorization；对任务证据目录 + 变更文件共 628 文件 / 6.9MB 扫描真实 auth key 命中 **0**。

## 4. 发现的 GAP / 残差清单

1. **opencode（Zen）本机 key 401 `Invalid credential`**（需人类刷新/更换 key 才能做 Zen 真实调用）；端点/请求头/契约链路已完成。
2. **GUI 真机活测未做**：按人类裁决未重启运行中的 Cherry/Eureka/内核；`out/` 已重建，但当前活栈仍运行旧 bundle，未做 GUI 内选择 provider/模型及真实对话的活测（未重启活栈的自然残差）。
3. **变更档 frontmatter 不完整**：`related_files` 漏列 `opencode.svg`、`opencodeProviders.test.ts`、`test_model_runner_opencode_session_header.py`（正文已列；按 rules-6 完整性检查属元数据缺口）。
4. **全量 web typecheck**：20 条既有无关 error（8 个非本次修改文件）；本次修改/新增文件 0 error；未处理既有错误。
5. **current-note.md mtime 观察项**：18:36:54 在任务窗口内但内容与本任务无关（全文无 OpenCode Zen/opencode-go/内置 provider 命中），疑为并发任务改动；未发现实施方越界写入该文件的证据，但时间线需主线程知悉。
6. **未跑全量 Python session 测试集**（按契约跑了新增 + 受影响回归 + `test_execution.py` 整套）；未独立重跑 stub runner 6 文件回归（实施方证据 53 passed；本次 `test_execution.py` 21 passed 与静态 `_runner_accepts_*` 核对覆盖 stub 兼容逻辑）。
7. **单测 fake server 未直接建模“缺头 400”**：以“家族头非空 / 非家族无头”断言 + RED 基线 + 真实反事实（400/200）共同覆盖，非恒真，不构成缺陷，属可增强点。
8. **验证方首跑 wrapper 编码问题**：`run_vitest_verify.py` 首次打印 `✓` 在 GBK 子进程 stdout 抛 `UnicodeEncodeError` 致 adapter 记 FAIL（vitest 本身 7 passed rc=0）；已修正并重跑 PASS，证据保留 `verify/runs/renderer_new/` 与 `renderer_new_r2/`。另注：实施方 `leaf_a/run_vitest.py` 也有 `print(tail)` 同类潜在编码脆点（其历史证据 rc=0，不构成本次产品缺口）。

## 5. 证据目录

`D:\eureka_agent\test_reports\opencode_provider_20261215\verify\`

核心文件：`VERIFY_REPORT.md`、`verify_summary.json`、`static_inspection.json`、`live_model_sources.json`、`verify_live_independent_result.json`、`protection_and_doc.json`、`secret_scan_result.json`、`verify_tmp_contract.json`、`runs/*`（adapter run-scoped 证据）、`py_*_out.txt`、`renderer_*_out.txt`、`cherry_main_contract_out.txt`。
