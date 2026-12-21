# 独立复核报告：Eureka 内核自定义请求头透传（2026-12-16）

## 0. 复核身份与边界

- 角色：独立复核叶（不采信实施方 group lead / 叶 A / 叶 B 的自述与证据结论，全部实读源码、独立复跑、独立搭链路）。
- 只读：产品源码、现有测试、构建产物、治理锚点、保护面。
- 只写：`D:\eureka_agent\test_reports\provider_headers_20261216\verify\`。
- 未重启任何活栈；未修改产品代码；未打印/落盘任何真实密钥。
- 资源实测：复核开始 `avail_mb≈7928-9765`（≥6144）；各轮单案 ≤4.2s、整轮 ≤120s；RSS 28–35MB（远低 1024MB）。

---

## 1. 总体结论

**FAIL**（核心端到端链路、全部指定测试与真实 opencode-go 调用均通过，但冻结契约中「非法 header 名必须丢弃（内核侧 defense-in-depth）」在 Python 侧存在可复现的 trailing-LF 绕过，导致非法契约不是被清洗而是使请求失败）。

阻断缺陷（唯一需修）：

- `modules/模块i_EurekaProkaryon/session/model_runner.py:86,101` 与 `modules/模块0_核适配层/u0_provider_catalog.py:472,503` 使用 `^...$` + `re.match` 校验 header 名。Python 正则 `$` 允许匹配末尾 `\n` 之前，故 `"X-Bad\n"` 被判为合法 RFC token。
- 结果：`sanitize_custom_headers` / `_parse_contract_custom_headers` / `_parse_provider_specs` / `u0_provider_catalog._provider_headers` / `normalize_catalog` 均保留 `"X-Bad\n"`；`_build_request` 将其带入 `urllib.request.Request`，实际发送时 `http.client` 抛 `Invalid header name b'X-Bad\n'`，最终变成 `ModelCallError: model_network_error`，而不是按契约丢弃非法名后正常发送合法头。
- Cherry JS 侧正则 `$` 不匹配末尾换行前，故 GUI 写入侧会拒绝；缺口仅在内核/桥解析层的 defense-in-depth，但仍直接违反冻结项 1/5/6「非法名丢弃 / 同规则规范化」。
- 建议修复：两处改为 `fullmatch`（或 `\Z` 锚点），并补 `"X-Bad\n"` 名称用例。

---

## 2. 逐项复核结果

| 项 | 结论 | 证据 / 方式 | 备注 |
|---|---|---|---|
| 1) 源码逐行核对 — Cherry `prokaryonProviderContract.ts` | **PASS** | 实读全文件；TS `HEADER_NAME_PATTERN` `/^[!#$%&'*+\-.^_`\|~0-9A-Za-z]+$/` 符合 RFC token；`RESERVED_HEADER_NAMES` 10 项大小写不敏感过滤；值仅 string 且 CR/LF/NUL 丢弃；`buildProkaryonProviderEntry` 非空才写 `headers`；`mergeProviderIntoContract` 无有效 entry headers 时 `delete nextEntry.headers`，保留 `variants/default_variant/unknown_variant_policy/default model fields`；`syncProkaryonProviderContract` 原子写 + 幂等。 | 行号：`prokaryonProviderContract.ts:86-204,317-319,365-373,444-514`；GUI 来源 `CustomHeaderPopup.tsx:33-41` 写 `updateProvider({...provider, extra_headers: headers})`；`formatProviderApiHost` 浅拷贝保留 `extra_headers`。 |
| 1) 源码逐行核对 — `model_runner.py` | **FAIL** | 正常路径全部符合：`RESERVED_CUSTOM_HEADERS` 10 项、`sanitize_custom_headers`、`_parse_contract_custom_headers`（非 object/非 string key/value → `provider_contract_invalid_shape`）、`ModelRunner(..., headers=...)`、`from_provider_contract` 透传、`_build_request` 顺序 基础头→opencode 自动 session→自定义头 大小写去重、`Authorization: Bearer` 不可覆盖、`status()` 无 headers；`chat` 的 chat/stream/responses 三路均经 `_build_request`。 | 缺陷仅在 `CUSTOM_HEADER_NAME_RE`+`.match` 接受 trailing-LF 名（`:86,101`）；其余行 `:84-124,563-603,634-710,720-733,745-816,1055-1078` 符合。 |
| 1) 源码逐行核对 — `provider_runner_pool.py` | **FAIL**（继承同源缺陷） | 复核 `_ProviderSpec.headers` 默认 `{}`、`_parse_provider_specs` 调 `_parse_contract_custom_headers`、`_runner_for` 传 `headers=spec.headers`、`status()` 不投影 headers；但沿用的清洗函数接受 trailing-LF 名。 | 行号 `:89-90,379-380,426,518-539,689-728`；同源缺陷见 `model_runner.py:86,101`。 |
| 1) 源码逐行核对 — `u0_provider_catalog.py` | **FAIL**（同源缺陷） | 接受 `headers`/`extra_headers`，非法形状 `provider_catalog_invalid_shape`，仅非空写入，输出既有字段不变；但 `_HEADER_NAME_RE`+`.match` 接受 trailing-LF 名并写入契约。 | 行号 `:472-510,513-560`；另见 GAP：显式 `headers: null` 被当作缺省 `{}`（语义口径待澄清）。 |
| 1) 绕过路径 / 遗漏核对 | **PASS（有残差）** | 静态追踪 `EurekaAgentService.ts:2199-2244` 每次 invoke 同步 provider 到 prokaryon contract；`getAvailableProviders` 来源 Redux provider 完整保留 `extra_headers`；`ProviderRunnerPool` 生产使用点（`execution.py:2385,5017/5254`）：所有 resolve→chat 路径经 `_runner_for`；`aep/shard_worker.py:77` 用 `ModelRunner.from_provider_contract` 且同样传 headers；未见其它生产 `ModelRunner` 构造绕过该字段。 | 残差：legacy `opencode` 后端不走该 contract；`from_env` 无 headers（兼容旧路径）；websearch/fetch 等工具 HTTP 不在模型 provider header 范围；GUI 修改到下次 invoke + 10s provider 缓存见 GAP。 |
| 2) Cherry vitest 独立复跑 | **PASS** | 经 `test_entry_adapter.py`；`vitest_main.txt`：`1 file / 51 passed (51)`，rc=0；`vitest_reasoning.txt`：`1 file / 5 passed (5)`，rc=0。 | 证据：`verify/logs/vitest_main.txt`、`verify/logs/vitest_reasoning.txt`、`verify/runs/vitest_main_adapter/summary.json`、`verify/runs/vitest_reasoning_adapter/summary.json`。 |
| 2) Prokaryon pytest 独立复跑 | **PASS** | 经适配器：7 个 core 文件 `95 passed in 2.54s`（rc=0）；u0 3 个文件 `43 passed, 6 subtests passed in 1.19s`（rc=0）；合计 `138 passed, 6 subtests passed`，与文档回归数一致。 | 证据：`verify/logs/pytest_core.txt`、`verify/logs/pytest_u0.txt`、`verify/runs/pytest_core_adapter/summary.json`、`verify/runs/pytest_u0_adapter/summary.json`。 |
| 2) 新增测试非恒真 / 红先证 | **PASS（存在测试盲区）** | 实读 TS 新增用例（`prokaryonProviderContract.test.ts:799-963`）与 Python 新增用例（`test_model_runner_custom_headers.py`、`test_u0_provider_catalog.py:404-453`）：断言真实请求头到达 fake server、保留头不覆盖、非法形状抛 typed error、merge 删除旧 header、status 不泄漏；旧实现缺少 `headers` 参数/写入/解析会真实失败，非恒真。 | 盲区：未覆盖 header 名 trailing `\n`，故未发现上述阻断缺陷。 |
| 3) 独立 fake HTTP 链路（自定义头 / 保留头 / opencode / 非 opencode / hot reload / 坏形状 / status） | **PASS** | 独立脚本 `verify/verify_chain_headers.py` 经适配器跑 32 项断言全 PASS（rc=0，0.587s）。含：自定义 `x-custom`/`x-api-key`/`User-Agent` 覆盖；保留头全部未覆盖（Authorization 仍 Bearer env key、Content-Type JSON、Host 非 evil、Content-Length 非 999 等）；非法名 / CRLF / NUL 丢弃；`opencode-go` 自动 session 头、无自定义时仍存在、自定义 `x-opencode-session` 覆盖自动头且单值；非 opencode 无自动 session；headers 修改热重载 + 清空后旧头消失；坏形状全部 `provider_contract_invalid_shape` 且零 HTTP 请求；`from_provider_contract`、streaming、responses 路径均带自定义头；pool/runner status 不泄漏值。 | 结果：`verify/chain_result.json`；适配器证据：`verify/runs/chain_adapter/summary.json`。 |
| 3) 独立真实 opencode-go 调用 | **PASS** | 独立脚本 `verify/verify_live_opencode.py` 经适配器：key 仅内存注入；临时契约带 `x-opencode-session: eureka-verify-<uuid>` + `x-eureka-verify`；`opencode-go` / `deepseek-v4.1-flash` / `https://opencode.ai/zen/go/v1` → HTTP 200，text_len=2 且含 `OK`，latency 3247ms；`_build_request` 四断言全 true；反事实无 session 头原始请求 → HTTP 400 + `MissingSessionID`。 | 结果：`verify/live_result.json`；适配器证据：`verify/runs/live_adapter/summary.json`；密钥扫描 0 命中（见下）。 |
| 3) 独立非法名 trailing-LF 反例 | **FAIL（阻断缺陷）** | `verify/probe_edge_cases.py` 6 项应满足契约的断言全失败（rc=1）；`verify/probe_bad_header_send.py` 实际请求失败：`ModelCallError: model_network_error: provider I/O 错误: Invalid header name b'X-Bad\n'`，`received=false`、无 HTTP status。 | 结果：`verify/edge_result.json`、`verify/bad_header_send_result.json`；适配器证据：`verify/runs/edge_adapter_r2/summary.json`、`verify/runs/bad_header_send_adapter/summary.json`。 |
| 4) `out/main/index.js` 与源码一致性 | **PASS** | `out/main/index.js` mtime `16:09:27` 晚于 TS `16:08:30`；size `27223869`；实读 bundle：`normalizeCustomHeaders`（150348-150359）、`buildProkaryonProviderEntry` headers 非空写入（150428-150429）、`mergeProviderIntoContract` `delete nextEntry.headers`（150453-150454）、`HEADER_NAME_PATTERN`/`RESERVED_HEADER_NAMES`（150666-150678）均在。 | 未重建 out；证据 `verify/artifact_manifest.json`。 |
| 4) 变更档一致性与文档 GAP | **PASS（有 GAP）** | 文档 `20261216_模块0_Eureka内核自定义请求头透传.md` 与源码改动、测试尾行、残差、保护面结论总体一致；但 `最小复算命令`（文档 103-104 行）Prokaryon 仅列 2 文件，独立复跑为 `45 passed, 6 subtests passed`，不能复现同文档 97/99 行声称的 `138 passed, 6 subtests passed`（10 文件全量清单只在实施方 `green_regression` 证据中）。 | 证据：`verify/logs/pytest_doc_min_two_files.txt`、`verify/runs/pytest_docmin_adapter/summary.json`。 |
| 4) 保护面 / 密钥扫描 | **PASS（有运行期缓存注记）** | 复核时点：`public` 最新 12-15 20:24；`.eureka` 最新 12-16 11:18；`.trae/rules` 最新 10-15；`AGENTS.md` 12-10；`current-note.md` 12-16 01:04；生产 `provider_contract.json` 12-15 20:54；`opencode/**` 最新 12-02：均无 15:50 后改动。Cherry provider 存储（`EurekaAgent` Local Storage/IndexedDB 最新 11:17–11:19；`CherryStudio` 相应存储 12-11）无任务期改动；`node_modules` 仅 Vitest 缓存 `cherry-studio-v1.9/node_modules/.vite/vitest/.../results.json` 因独立测试运行于 16:20 更新（非产品源码）。密钥扫描：verify 145 文件、leaf_a 44、leaf_b 80、group_lead_verify 38 全部 `secret_hits=0`。 | 证据：`verify/artifact_mtimes_result.json`、`verify/node_modules_mtimes_result.json`、`verify/secret_scan_result.json`。注：运行中的 `EurekaAgent` 应用同期有 `blackbox_ring`/`agents.db` 等运行态写入，非本次实现改动；未触碰。 |

---

## 3. 真实尾行与真实调用结果

- Cherry vitest main：`Test Files 1 passed (1)` / `Tests 51 passed (51)`，rc=0。
- Cherry vitest reasoning：`Test Files 1 passed (1)` / `Tests 5 passed (5)`，rc=0。
- Prokaryon core 7 文件：`95 passed in 2.54s`，rc=0。
- u0 3 文件：`43 passed, 6 subtests passed in 1.19s`，rc=0。
- 合计：`138 passed, 6 subtests passed`。
- 文档最小命令 2 文件：`45 passed, 6 subtests passed in 1.78s`，rc=0（对应文档 GAP）。
- fake HTTP 链路：`status=PASS, passed=32, failed=0, elapsed_s=0.587`。
- 真实 opencode-go：HTTP 200，`text_len=2`，`text_contains_ok=true`，`latency_ms=3247`；无 session 反事实 HTTP 400 `MissingSessionID`。
- 非法名 trailing-LF 反例：6/6 契约断言失败；实际 chat 抛 `ModelCallError: model_network_error ... Invalid header name b'X-Bad\n'`。
- 所有正式复跑均经 `test_reports/_harness/test_entry_adapter.py`；新证据目录均为 run-scoped。

---

## 4. GAP / 残差清单

1. **[阻断・需修]** `model_runner.py:86,101` 与 `u0_provider_catalog.py:472,503` 的 `^...$` + `.match` 接受 trailing-LF header 名，违反冻结契约“非法名丢弃”，并使请求失败；应改 `fullmatch`/`\Z` 并补测试。
2. **[次要口径]** 显式 `"headers": null` 在两处 Python 解析被当作缺省 `{}`（未抛 `provider_contract_invalid_shape`）；若冻结契约把 null 视为非 object，应改为 typed error。`u0_provider_catalog` 中 `headers` 为空 dict 且同时有 `extra_headers` 时忽略后者（优先级未定义）。证据：`edge_result.json` observations。
3. **[测试盲区]** 现有新增测试未覆盖 header 名 trailing-LF，导致上述缺陷在全部 GREEN 下漏检。
4. **[文档 GAP]** 文档“最小复算命令”只列 2 文件、只能得 45 passed/6 subtests，不能复现文中 138 passed/6 subtests；应补全 10 文件命令或分开标注。
5. **[未活测・生效时点]** 未重启任何活栈；新 `out/main/index.js` 与 Kernel `.py` 仅在下次重启后生效；未做真实 Cherry GUI 点击改 `extra_headers` → 新回合活测。
6. **[同步时延风险]** `EurekaAgentService` 在每次 invoke 的 `syncKernelProvider` 才写契约；`getAvailableProviders` 有 10s `CacheService`（`apiServer/utils/index.ts:15,79`），主进程只对经 `reduxService.dispatch` 的 provider action 清缓存，renderer `updateProvider` 直接 dispatch 不经过该清理；GUI 保存后若 10s 内立即发起 invoke，可能仍读到旧 provider 列表，需等缓存过期/下一次 invoke 才同步新 headers（静态链路结论）。
7. **[覆盖边界]** legacy `--kernel-backend opencode` 路径未接入 `provider_contract.headers`；`ModelRunner.from_env` 兼容路径无 headers；`u0_provider_catalog` 生产仅 `load_provider_contract` 读投影，`normalize_catalog/write_provider_contract` 非生产主链（主链为 Cherry main 直接写）。
8. **[安全提示]** 用户自定义头（含 `x-api-key` 等）会明文落盘到 `provider_contract.json`；不在日志/status 泄漏已验证，但契约文件本地敏感性需运维知晓。
9. **[环境注记]** 独立 Vitest 运行更新了 `cherry-studio-v1.9/node_modules/.vite/vitest/.../results.json` 缓存；未改 `node_modules` 源码/依赖。

---

## 5. 证据目录路径

- 根目录：`D:\eureka_agent\test_reports\provider_headers_20261216\verify\`
- 源码/产物清单：`verify\artifact_manifest.json`
- 保护面 / 缓存审计：`verify\artifact_mtimes_result.json`、`verify\node_modules_mtimes_result.json`
- 密钥扫描：`verify\secret_scan_result.json`
- 独立链路结果：`verify\chain_result.json`、`verify\edge_result.json`、`verify\bad_header_send_result.json`、`verify\live_result.json`
- 独立测试尾行：`verify\logs\vitest_main.txt`、`vitest_reasoning.txt`、`pytest_core.txt`、`pytest_u0.txt`、`pytest_doc_min_two_files.txt`
- 适配器 run-scoped 证据：`verify\runs\{vitest_main_adapter,vitest_reasoning_adapter,pytest_core_adapter,pytest_u0_adapter,pytest_docmin_adapter,chain_adapter,live_adapter,edge_adapter_r2,bad_header_send_adapter}\summary.json`
