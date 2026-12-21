# 2026-12-18 首次打包前最终状态 — 独立复核报告

- 复核角色：独立复核叶（general；非改动实现者）
- 时间：2026-12-18 21:42–21:47（本地）
- 方式：只读检查 + 限时测试/只读校验；未改生产代码/配置/staging/构建物；未停 dev；未运行打包/构建；仅写本报告目录。
- 证据目录：`D:\eureka_agent\test_reports\packaging_prep_20261218\final_prepack_verify\`

## 一、结论（三值）

**无阻断**

全部独立复核项通过：`provider_contract` 值/hash/静态读取正确且 staged 同步；GUI 陈旧取值已修复并通过 22 项测试；内核种子相关 76 项测试通过；构建物/暂存/manifest 新鲜度与预期一致；`packaging-preflight` 311 PASS / 0 WARN / 0 FAIL；NSIS 说明页完整；OpenAPI check 通过且 spec hash 前后不变；未发现会阻塞打包的陈旧代码/残留。

## 二、逐项证据

### 1. `provider_contract.json` 1000000 裁决落地

| 项 | 结果 |
|---|---|
| 源文件 | `D:\eureka_agent\modules\模块i_EurekaProkaryon\contracts\provider_contract.json`：3977B / mtime 2026-12-18 21:34:07 / sha256 `DEE9A6307EF940379308CF6B52613A83A97CE20B758347138D5EB8AC39740155` |
| staged 文件 | `D:\eureka_agent\cherry-studio-v1.9\resources\runtime\modules\模块i_EurekaProkaryon\contracts\provider_contract.json`：3977B / mtime 2026-12-18 21:34:07 / sha256 `DEE9A6307EF940379308CF6B52613A83A97CE20B758347138D5EB8AC39740155` |
| 源/staged 一致性 | 两者 SHA256 相同；逐字 JSON 文本比较 `staged_eq_source=True` |
| 实际值 | 源 `providers.deepseek.models["deepseek-flash"].limit.context = 1000000`（`provider_contract.json:9-14`）；staged 同为 `1000000` |
| 静态读取 | 设置 `PYTHONDONTWRITEBYTECODE=1`，调用 `ProviderRunnerPool.context_limit('deepseek','deepseek-flash')` → `1000000`；全形 ref `'deepseek/deepseek-flash'` → `1000000` |
| 旧值残留 | 在 `modules/模块i_EurekaProkaryon` 与 staged `modules/模块i_EurekaProkaryon` 的非测试源码/契约（排除 `data/`、`__pycache__/`、`test_*`）中搜索 `1380000` → **0 命中**；全 runtime 仅第三方 `idna` 数据含无关数字串 |

说明：`modules/模块i_EurekaProkaryon/session/test_provider_catalog.py:212`、`modules/模块0_核适配层/test_u0_provider_catalog.py:341,360` 及历史 DB 记录中仍有 `1380000`，属测试夹具/历史数据（非产品配置，不构成包装残留，按任务提示不误报）。

### 2. GUI 陈旧代码修复（`lookupKernelTerminalFailure`）

- 源码 `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts:1970-1997`：
  - `:1971-1973` 注释已更新为「从 `terminal.reason` / `terminal.error_code`（含顶层回退）映射」；
  - `:1983` `const errorCode = terminalErrorCodeOfState(view)`；
  - `:1985` `describeKernelContextOverflowFailure(errorCode, errorDetailsOfState(view))`；
  - `:1987-1988` `mapKernelTerminalFailure(errorCode)`；
  - `:1989-1991` `if (terminalReasonOfState(view).trim().toLowerCase() === 'failed') return describeKernelTerminalFailure(errorCode)`。
  - 函数内**不再出现** `view.terminal_error_code` / `view.terminal_reason` 直接读取；全文件仅保留 `terminalReasonOfState` / `terminalErrorCodeOfState` 两个 helper 内部的顶层回退读取（`:6491-6516`，为设计口径「含顶层回退」），调用方全部走 helper（`:1983,:1989,:3187-3188,:7834`）。
- 测试 `.../__tests__/EurekaAgentService.wp4TerminalReconcile.test.ts:795-842` 新增「GUI 超时兜底：非溢出 failed 陈旧取值修正」；`:812-841` 用严格桥整形（仅 `terminal.reason='failed'` + `terminal.error_code='model_http_500'`，无顶层 `terminal_error_code`/`terminal_reason`/`error_details`）断言返回非 null、含 `model_http_500` 与 `HTTP 500`。
- 独立复跑（Python `subprocess` 调 node.exe，无窗旗标，cwd `cherry-studio-v1.9`）：
  - `node node_modules/vitest/vitest.mjs run src/main/services/agents/services/__tests__/EurekaAgentService.wp4TerminalReconcile.test.ts --project main`
  - **RC=0；Test Files 1 passed (1)；Tests 22 passed (22)；Duration 3.68s**（总耗时 5.62s）
  - 原始输出：`final_prepack_verify\gui_wp4_vitest.txt`

### 3. 内核种子相关测试

- 命令（cwd 仓库根）：
  `python -m pytest modules/模块i_EurekaProkaryon/session/test_provider_runner_pool.py modules/模块i_EurekaProkaryon/session/test_context_usage_model_contract.py modules/模块i_EurekaProkaryon/session/test_context_auto_compaction.py modules/模块i_EurekaProkaryon/session/test_context_overflow_signal.py -q -p no:cacheprovider`
- 结果：**RC=0；76 passed in 2.39s**（总耗时 3.64s）
- 原始输出：`final_prepack_verify\kernel_pytest.txt`

### 4. 构建物 / 暂存新鲜度

| 对象 | 实测 | 预期对照 | 结果 |
|---|---|---|---|
| `cherry-studio-v1.9/out/main/index.js` | 27,258,618B / mtime 2026-12-18 21:35:33 / sha256 `F021840166622483707019D8326BD93688F87E5C89890B6F74480A46EE6943AC` | 27,258,618B / 21:35:33 / `f0218401…43ac` | 一致 |
| `EurekaAgentService.ts` mtime | 2026-12-18 21:34:48（677,511B） | 早于 out（21:35:33） | 一致 |
| `out` 新逻辑 | 含 `model_context_overflow`（`out/main/index.js:162264,162266`）；`lookupKernelTerminalFailure` 编译片段使用 `terminalErrorCodeOfState(view)` / `terminalReasonOfState(view)`，无顶层字段直接读取 | 含溢出文案+新 lookup | 一致 |
| TUI exe ×3 | `modules/模块16_TUI终端面/target/release/eureka-tui.exe`、`resources/eureka-tui/eureka-tui.exe`、`resources/runtime/modules/模块16_TUI终端面/target/release/eureka-tui.exe`：均 2,949,632B / 21:11:44 / sha256 `571B21009D5CAEA838468BD2D31BCCC1562A48EB8A315EE5CD1E82DFFE3F83BB` | 同 hash/size | 一致 |
| runtime session 三文件 | `execution.py` `C89D1ED9…EDB37`、`model_runner.py` `1C96D508…23BBF`、`provider_runner_pool.py` `5F0A5331…B6A1`，与源逐文件 SHA256 相同 | 源/rt 同 hash | 一致 |
| `resources/runtime/manifest.json` | 12,174B / mtime 2026-12-18 21:38:35 / sha256 `05FDE6BC3392015EC3C968E4D615E217EAA13BD15A06AE8FEF0DFB5EB1EFB951`；`modulesMirror`：`moduleCount=20` / `totalFiles=784` / `totalBytes=30332611`；`modules` 20 条目、files 合计 784 | 21:38:35；20 模块/784 文件/30,332,611B | 一致 |
| `test_context_*.py` 是否入 runtime/mirror | 遍历 `resources/runtime` 全树（含 `modules`）`test_context_*.py` 命中 **0** | 不应包含 | 一致 |
| `dist/` | 目录存在，条目为空（0 文件）；全仓（排除 node_modules/target/resources）无 `*setup*.exe` | dist 空 / 无 setup.exe | 一致 |
| `package.json` version | `1.0.0-a` | `1.0.0-a` | 一致 |

原始证据：`final_prepack_verify\check_manifest.py`（只读解析输出）及上述 hash 命令输出。

### 5. 预检 / 契约 / 安装器说明页 / OpenAPI

- `node scripts/packaging-preflight.js`（经 Python subprocess 调 node.exe，cwd `cherry-studio-v1.9`，无窗旗标）：
  - **RC=0；`汇总: PASS=311 WARN=0 FAIL=0`**（耗时 1.88s）
  - 原始输出：`final_prepack_verify\packaging_preflight.txt`
  - 其中确认 `resources/runtime/manifest.json 存在且可解析`、provider 契约种子来源（源仓库 / staged）检查 PASS。
- `resources/runtime/.../provider_contract.json` staged JSON == 源：已核对（sha256 相同 + 全文文本比较 `True`，值均 `1000000`）。
- NSIS 安装器说明页 `cherry-studio-v1.9/build/nsis-installer.nsh:443-478`：
  - `:443-445` `!macro customWelcomePage` → `Page custom EurekaWelcomePageCreate` → `Page custom EurekaNoticePageCreate`（欢迎页→说明页顺序）；
  - `:447-461` 欢迎页标题/三行标签完整；`:463-477` 说明页三条带编号原文完整：`1. 由于GPT之api内部有高度相似的Agent系统…`（`:470`）、`2. 任何api后侧有类似GPT内部的Agent系统…`（`:472`）、`3. 经过大量实践对照…`（`:474`），`nsDialogs::Show` 与函数/宏闭合完整。
  - 结果：未被破坏。
- OpenAPI 只读核对：
  - 执行 `node node_modules/tsx/dist/cli.mjs scripts/generate-openapi-spec.ts --check`（cwd `cherry-studio-v1.9`）：**RC=0；`openapi:check passed`**（0.79s）；
  - `src/main/apiServer/generated/openapi-spec.json` 前后 hash/mtime/size 完全一致：90317B / `4EFD52F47D8FAC9A4389298E63CE5D5342A133F376C3F13A7D6ECCDC3A1322EF`（未写文件）。
  - 原始输出：`final_prepack_verify\openapi_check.txt`

### 6. 陈旧代码 / 残留搜索

- `EurekaAgentService.ts` 中 `lookupKernelTerminalFailure` 已改用 `terminalErrorCodeOfState` / `terminalReasonOfState`；函数区（`1975-1997`）无顶层字段直接读取。
- `provider_contract.json` 源/staged 实际值均为 `1000000`；非测试产品路径与 staging 无 `1380000` 残留。
- 上一轮审计指出的低-中危相邻缺陷（lookup 非溢出分支顶层读取）已确认修复，`out/main/index.js` 已包含修复后代码。
- 测试夹具中的 `1380000`（`test_provider_catalog.py:212`、`test_u0_provider_catalog.py:341,360`）及历史 DB 内容为夹具/历史记录，不影响打包与运行，按任务口径不计为残留缺陷。
- 未发现其它会阻塞打包的陈旧代码/残留。

## 三、残余（非阻断）

1. 本次只读复核未执行真实 provider 端到端活测；未重启共享核 / Cherry / TUI，激活仍待人类/主线程按既有窗口执行（非本次打包前检查阻断项）。
2. `kernelCredentialErrors.ts` 归并（写面闸门包）仍为既有建议项，未影响本次验证的 GUI 溢出显示路径。
3. 本目录新增的辅助脚本/日志（`run_checks.py`、`check_manifest.py`、`run_openapi_check.py`、`*.txt`）仅为本次复核证据，未触碰生产路径。

## 四、本次写面声明

仅写入 `D:\eureka_agent\test_reports\packaging_prep_20261218\final_prepack_verify\**`；未修改生产代码/配置/staging/构建物，未停止 dev，未运行打包/构建，未运行 question。
