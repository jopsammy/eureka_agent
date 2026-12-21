# F43/F44-P 打包运行时 · P0 审计 / 设计 / 配置脚手架

> **任务**：把 packaged 运行时缺口变成可执行治理方案（P0 = 审计 + 设计 + 配置脚手架；**不触发大构建**）。
> **权威**：`.trae/specs/f43-startup-runtime/EXECUTION_GUIDE.md` §2 F7 / §10.1 / §13 [V]4；`.trae/specs/f44-runtime-bundle/**`（spec/tasks/checklist + ledger `packaging_plan.md`、`runtime_architecture.md`）；`cherry-studio-v1.9/electron-builder.yml`；`cherry-studio-v1.9/scripts/before-pack.js`。
> **日期 / 断面**：2026-12-03；dev-307 在飞 → **暂停重构建 / 重测量**。
> **拓扑决策（G0 元纪律）**：本节点为 P0 审计+设计+配置脚手架，属「可并行读取但强依赖同一事实基」的单一闭环；写面仅 2 个构建配置文件 + 2 个文档。**不派 leaf**（架构分叉需上位裁决，且 dev-307 在飞、无干净窗口，派 subagent 只会增加资源与协调面）；由本中层 lead 直接收口审计，架构分叉以闸门包返回。
> **写面约束遵守**：只改 `electron-builder.yml` / `scripts/before-pack.js`（两者 dev 运行期不加载，**不影响 dev-307**）+ 新建 `test_reports/f44/f43_packaging/**` 与变更档。**未改 `src/main/**`**（会触发 dev-307 HMR/重启），未碰 `public/**`、`.eureka/**`、`.trae/rules/**`、`AGENTS.md`、`current-note.md`；未杀共享核/桥。

---

## 〇、结论摘要（三值，均基于静态审计，非打包实测）

| 项 | 结论 | 一句话 |
|---|---|---|
| Python 运行时 | **缺失 / 待暂存** | `resources/runtime/python` 不存在；F702 1-01c embeddable payload 在 `test_reports/f702/...`（28.7MB），`_pth` **写死 `D:\eureka_agent\modules`**，必须重写。 |
| `modules/模块0_核适配层` | **未随包** | 源码在仓内；`resources/runtime/modules` 不存在。随包需复制（含 httpx 依赖，见 Payload site-packages）。 |
| `modules/模块i_EurekaProkaryon` | **未随包** | 源码在仓内；`_freeze` / `__pycache__` 需排除。 |
| 本地模型运行时（Q3_K_M） | **资产在、接线缺** | `resources/runtime/{llama,models,manifest.json}` 已解压（≈1.41GB，含 CUDA 834MB）；但 `extraResources` **无 runtime 映射** → 若靠 `files: resources/**` 会落 `app.asar.unpacked/resources/runtime`，与 `EurekaLocalModelService` 期望的 `<resourcesPath>/runtime` **错位**。 |
| `public/` 三层契约 | **未被列入随包计划** | U0/U1/U4 运行期只读消费 `public/schema|interface_stub|config_template`（如 `u0_http_bridge.py:4187`、`u0_capability_semantics_consumer.py`）；原 `packaging_plan.md` 未列此项。 |
| sidecar / 账本 / 日志落点 | **指向只读安装目录 + 硬编码 D 盘** | `portSpectrum.ts:647-652 / :267` 默认落 `<projectRoot>/modules/.../data/logs`；`getProjectRoot()` fallback `D:\eureka_agent`（`:83`）；`EurekaLocalModelService` 日志落 `<runtimeRoot>/logs`（`:120-122`）→ 均需 packaged 重定向到 `userData`。 |
| provider 配置 | **机制就绪 / 打包待接线** | 无标准 provider → 注入 `eureka-local`（`eurekaLocalProvider.ts`），base 来自本地 llama；打包后可用性依赖 runtime 接线。 |
| packaged `blocked`（不假绿） | **结构就绪** | `EurekaRuntimeManager.ts:353-362` 已含阻断码 `packaged_runtime_missing`；实际 kernel/bridge provider（P2a/P2b）尚未接线（f43 P1 默认 `provider_not_implemented` → `blocked`）。 |

> **一句话**：缺口是**接线与暂存**，不是资产从零造；核心分叉在「packaged 下 EUREKA_PROJECT_ROOT 语义拆分」与「CUDA/体积/License」，见 §七 [V]。

---

## 一、逐项审计（证据制）

### 1.1 资产现状（静态盘点）

| 组件 | 现状 | 证据 |
|---|---|---|
| `cherry-studio-v1.9/resources/runtime/` | 仅 `llama/`、`models/`、`manifest.json`；**无** python/modules/public/node/git/templates/bin | `Get-ChildItem resources/runtime` |
| Python embeddable | `test_reports/f702/pkg/20261125T_faceA_101c/payload/python-embed`（28.7MB；`python.exe` / `python313.zip` / `Lib/site-packages`：httpx/jsonschema/zstandard/psutil/PyYAML 等） | 目录盘点 + `_pth` 原文 |
| `python313._pth` | `python313.zip` / `.` / `Lib\site-packages` / **`D:\eureka_agent\modules`**（绝对路径，产品化必须去掉） | `payload/python-embed/python313._pth` |
| Node | `.nodejs/node-v24.11.1-win-x64.zip`（36.3MB，内含 `node.exe` 89,894,400B）；**解压目录不完整（无 node.exe）** | zip entry 列表 vs `Test-Path ...\node.exe` = False |
| llama 后端 | cpu 64.1MB(52 文件) / **cuda 834.5MB(53)** / vulkan 103.9MB(53)；均含 `llama-server.exe` | 目录按后端汇总 |
| 模型 | `qwen2.5-0.5b-instruct-q3_k_m.gguf` 432,041,824B（sha256 `590D…1469D0`，Apache-2.0） | 文件 stat + `resources/runtime/manifest.json` |
| runtime 合计 | **1,414.4MB / 160 文件**（不含 Python/Node/Git/modules/public） | 递归汇总 |
| 模块源码体量（原始） | 0:141.4MB / i:138.3MB（含 `__pycache__`/tests/`data`/`_freeze`；实际源码远小于此，staging 会排除） | 递归汇总 |

### 1.2 路径 / 进程接线现状

| 关注点 | 现状（file:line） | 打包影响 |
|---|---|---|
| 本地模型运行时根 | `EurekaLocalModelService.ts:112-114` packaged = `<resourcesPath>/runtime`；日志 `:120-122` = `<runtimeRoot>/logs` | runtime 未映射则找不到；日志落安装目录（只读风险） |
| 桥模块目录 | `BridgeProcessManager.ts:32` `<projectRoot>/modules/模块0_核适配层` | 安装目录不含 modules → 桥起不来 |
| 桥 Python / PYTHONPATH | `:73` `process.env.PYTHON || 'python'`；`:80` `<projectRoot>/modules` | 依赖系统 Python；应改随包 python + runtime/modules |
| 桥 sidecar | `portSpectrum.ts:647-652` `<projectRoot>/modules/模块0.../data/logs/bridge_instance.json` | 安装目录不可写 → sidecar 写不进 |
| 核 lease | `portSpectrum.ts:267` 同族 `data/logs/kernel_instance.json` | 同上 |
| `getProjectRoot()` | `portSpectrum.ts:67-84` env 优先，否则上溯找 `modules/`+`public/`，**最终 fallback `D:\eureka_agent`** | packaged 命中 fallback → 指向不存在的 D 盘 |
| 核二进制 | `OpenCodeKernelManager.ts:81-91` `DEFAULT_KERNEL_BIN = D:\...\opencode.exe` | prokaryon 路径不用；opencode 路径打包不可用 |
| 治理 agent prompt | `OpenCodeKernelManager.ts:452` / `:509` `'{file:D:/eureka_agent/modules/.../Homura_prompt.md|Geass_prompt.md}'` | **硬编码绝对路径**；若打包注入该配置则文件不存在 |
| EUREKA_PROJECT_ROOT | `OpenCodeKernelManager.ts:96` env || `D:\eureka_agent` | 与 user project 语义混同（见 §七 V1） |
| Madoka 编译 | `OpenCodeKernelManager.ts:827-838` `python -m 模块3...madoka_compiler`，cwd/PYTHONPATH = `EUREKA_PROJECT_ROOT/modules` | packaged 需改随包 python/modules |
| Python 侧根推导 | `u0_kernel_standalone.py:46-48,70` `_ROOT=dirname(dirname(module_dir))` 且设 `EUREKA_PROJECT_ROOT=_ROOT`；`u0_http_bridge.py:4186,4388` 由模块位置推 `project_root=runtime` | 若 modules 落 `runtime/modules`，则契约读 `runtime/public`、账本写 `runtime/modules/模块1/data` → **安装目录写入** |
| Python 侧根覆盖 | `u0_kernel_adapter.py:815-816` `_project_root()` **env `EUREKA_PROJECT_ROOT` 优先** | 与主进程 user-project 语义冲突（V1） |
| env 覆盖键（已存在） | `port_spectrum.json data_roots`：`EUREKA_LEDGER_PATH` / `EUREKA_SUBMISSION_LEDGER_PATH` / `EUREKA_BRIDGE_LOG_DIR` / `EUREKA_BRIDGE_STDERR_PATH` / `EUREKA_BRIDGE_SIDECAR_PATH` / `EUREKA_KERNEL_LEASE_PATH`（`portSpectrum`） | 已有重定向抓手，但 packaged launcher 未统一注入 |
| blocked 判定 | `EurekaRuntimeManager.ts:353-362` 含 `packaged_runtime_missing`；`:357` | 缺运行时→blocked 的语义骨架已就绪 |
| packaged 桥 boot | `index.ts:249-256` `if (app.isPackaged) bridgeProcessManager.ensureReadyAndWait()` | 现打包 boot 即起桥；f43 拟改为 coordinator on-demand（P1，进行中） |

### 1.3 由审计新发现的三处「计划外」缺口

1. **`public/` 未列入随包**：U0/U1/U4 运行期读 `public/schema`（如 `u0_http_bridge.py:4187` snapshot schema、`u0_governance_consumer.py` 合法契约域）。缺它 → 部分契约校验 fail-open 仅告警 / 治理 target 判定异常。**P0 已在 extraResources 增补 `runtime/public`**。
2. **`resources/runtime` 未接 extraResources**：当前会被 `files: resources/**` + `asarUnpack: resources/**` 打进 `app.asar.unpacked/resources/runtime`，与 `EurekaLocalModelService` 的 `<resourcesPath>/runtime` 不一致。**已加 `!resources/runtime/**` + extraResources 映射**。
3. **治理 agent prompt 绝对路径**：`OpenCodeKernelManager.ts:452/509` 写死 `D:/eureka_agent/...`。是否命中取决于 prokaryon 是否注入该配置（prokaryon `ensureReady` skip，见 `:334`），需在打包批确认并改为随包相对路径——**本批不改代码**，登记为 G7。

---

## 二、缺口清单（G1–G11，可逐项销账）

| # | 缺口 | 现状 | 归属 / 建议动作 |
|---|---|---|---|
| G1 | Python 运行时未暂存 + `_pth` 绝对路径 | 缺失 | before-pack staging（已落脚手架）+ 重写 `_pth`（已落） |
| G2 | modules（0/1/2/3/5p/6/7/13/i）未随包 | 缺失 | before-pack 复制（已落），排除 cache/test/data |
| G3 | Node 未随包（解压目录不完整） | 缺 `node.exe` | before-pack 从 zip 解压（已落，adm-zip） |
| G4 | llama/models 有解压态但未接 extraResources | 路径错位 | extraResources 映射（已落）+ `!resources/runtime/**`（已落） |
| G5 | `public/` 三层契约未随包 | 计划遗漏 | extraResources `runtime/public`（已落）+ staging（已落） |
| G6 | sidecar/ledger/log 落只读 + D 盘 fallback | 未重定向 | **launcher env 契约**：packaged 注入 `EUREKA_*` 指向 `userData/eureka/**`（设计，待接线） |
| G7 | 主进程硬编码（kernel bin / Homura·Geass prompt / EUREKA_PROJECT_ROOT 默认） | 硬编码 | 打包批改 `src/main/**`（**本批不改**，避免扰 dev-307） |
| G8 | Git 未随包 | 缺失 | 暂存 MinGit/PortableGit 或显式 `EUREKA_ALLOW_SYSTEM_GIT=1`（脚手架 fail-loud） |
| G9 | `.eureka` 模板未随包 | 缺失 | before-pack 从 `.eureka/{rules,skills,agents}` 暂存（已落） |
| G10 | 运行时 manifest 非 F44-B 完整 schema | 现为 F44-A 模型清单 | 打包批生成完整 manifest（TODO；本批不覆盖） |
| G11 | real kernel/bridge provider 未接线 | f43 P1 `provider_not_implemented`→blocked | f43 P2a/P2b（在飞，不在本批） |

---

## 三、设计

### 3.1 `extraResources` 逐项 from→to（已落 `electron-builder.yml`）

| from | to（process.resourcesPath 下） | filter / 说明 |
|---|---|---|
| `resources/runtime/python` | `runtime/python` | embeddable CPython 3.13.5 + site-packages；`_pth` 去绝对路径 |
| `resources/runtime/modules` | `runtime/modules` | 9 个模块；排除 `__pycache__`/`.pytest_cache`/`_freeze`/`test_*.py`/`data/logs`/`data/*.jsonl|db` |
| `resources/runtime/public` | `runtime/public` | 三层契约只读（G5 新增） |
| `resources/runtime/node` | `runtime/node` | Node 24.11.1（zip 解压，含 `node.exe`） |
| `resources/runtime/git` | `runtime/git` | Windows MinGit/PortableGit（`cmd/git.exe`） |
| `resources/runtime/llama` | `runtime/llama` | cpu/vulkan/cuda 三后端 |
| `resources/runtime/models` | `runtime/models` | Q3_K_M（432,041,824B） |
| `resources/runtime/templates/eureka` | `runtime/templates/eureka` | `.eureka` 模板（首启初始化源） |
| `resources/runtime/bin` | `runtime/bin` | 可选辅助工具（空位，不阻断） |
| `resources/runtime/manifest.json` | `runtime/manifest.json` | 现有 F44-A 模型清单（完整 schema 为 G10 TODO） |

- 同时在 `files` 增 `!resources/runtime/**`，避免 asar 双份；`asarUnpack` 保持既有（runtime 已不进 asar）。
- 不放 asar 的理由：二进制需直接执行；Python 模块树由 `PYTHONPATH` 只读消费；sidecar/账本由 env 重定向到 `userData`，不写安装目录。

### 3.2 `before-pack.js` 暂存步骤（已落 `stageRuntimeBundle()`）

顺序（Windows x64；非 win32 fail-loud；`EUREKA_SKIP_RUNTIME_STAGE=1` 仅调试）：

1. **Python**：若 `runtime/python/python.exe` 缺 → 从 `EUREKA_PYTHON_PAYLOAD` 或 F702 默认 payload 复制；重写 `python313._pth`（丢绝对盘符路径，保 `python313.zip`/`.`/`Lib\site-packages`）。
2. **modules**：复制 9 模块，排除 cache/tests/`_freeze`/运行期 `data` 状态。
3. **public**：复制三层契约。
4. **templates**：从 `.eureka/{rules,skills,agents}` 复制，建空 `specs/config/documents`，**不复制 `settings.json`**。
5. **Node**：若缺 `node.exe` → `adm-zip` 解压 `.nodejs/node-v24.11.1-win-x64.zip`（剥顶层目录）。
6. **fail-loud 校验**：python.exe / node.exe / modules0 入口 / modulesi `__init__` / public/schema / 三后端 llama-server.exe / 模型存在 + 大小 432,041,824 / manifest / git（缺则要求 `EUREKA_ALLOW_SYSTEM_GIT=1`）/ templates。
7. 缺任一 → `throw`，不产出半包。

> 说明：本函数**尚未实际执行**（dev-307 在飞、无干净窗口；见 §五）。`EUREKA_ALLOW_SYSTEM_GIT=1` 时允许空 `runtime/git` 目录通过 extraResources，但运行时按 hybrid/system 兜底——这是显式降级，不是假绿。

### 3.3 主运行时路径解析（设计；**本批不改 `src/main/**`**）

目标（承 F44-B `runtimePaths.ts`，已实现纯函数）：

- **packaged**：`runtimeRoot = <process.resourcesPath>/runtime`；`python = runtime/python/python.exe`；`node = runtime/node/node.exe`；`git = runtime/git/cmd/git.exe`；`llama = runtime/llama/<backend>/llama-server.exe`；`modulesDir = runtime/modules`；`publicDir = runtime/public`。
- **dev**：维持 `start_dev.py` + 系统 Python/Node（`runtimePaths` 只在 packaged 或显式 env 生效；实证 `start_dev.py:96` 硬编码本机 node，属 dev-only）。
- `buildRuntimeEnv()`：只返回新对象、只注入子进程 spawn env、不改全局 PATH；`PYTHONNOUSERSITE=1`；写 `EUREKA_RUNTIME_MODE` / `EUREKA_RUNTIME_ROOT` 使子进程解析一致。
- 接线点（待打包批最小改）：`BridgeProcessManager`（python/PYTHONPATH/moduleDir/cwd）、`OpenCodeKernelManager`（`applyMadokaProductionConfig` 的 python/PYTHONPATH、DEFAULT_KERNEL_BIN、prompt 绝对路径）、`EurekaLocalModelService`（已按 `resourcesPath` 解析，无需改）。
- **不做**：不改 `EUREKA_PROJECT_ROOT` 的语义（见 V1 闸门包），不在本批改 kernel/bridge provider（f43 在飞）。

### 3.4 sidecar / 账本 / 日志 → `userData`（设计）

packaged launcher（或 main `whenReady` 早期）统一注入，落到 `app.getPath('userData')/eureka/**`：

| env | packaged 目标 | 现状默认（须覆盖） |
|---|---|---|
| `EUREKA_BRIDGE_SIDECAR_PATH` | `userData/eureka/bridge/bridge_instance.json` | `projectRoot/modules/.../data/logs/...` |
| `EUREKA_BRIDGE_LOG_DIR` | `userData/eureka/bridge/logs` | `projectRoot/modules/.../data/logs` |
| `EUREKA_KERNEL_LEASE_PATH`（`portSpectrum` 读取） | `userData/eureka/kernel/kernel_instance.json` | `projectRoot/modules/.../data/logs` |
| `EUREKA_LEDGER_PATH` | `userData/eureka/ledger/events.jsonl` | `runtime/modules/模块1/data/events.jsonl` |
| `EUREKA_SUBMISSION_LEDGER_PATH` | `userData/eureka/ledger/submission_events.jsonl` | `runtime/modules/模块3/data/...` |
| `EUREKA_LOCAL_MODEL_LOG_DIR` | `userData/eureka/model/logs` | `<runtimeRoot>/logs` |
| `EUREKA_RUNTIME_EVENT_DIR` | `userData/eureka/runtime-events` | tmp |

> 该表是**设计契约**，需与 V1 的根语义决定一起落地；单点集中注入，避免散落。

### 3.5 Python 运行时选型 / 体积 / 许可（分析，不锁定）

| 方案 | 体积 | 许可 | 结论 |
|---|---|---|---|
| **embeddable CPython 3.13.5**（F702 1-01c 冻结） | 28.7MB（payload） | PSF-2.0（+OpenSSL Apache-2.0） | **Windows 首选，已有冻结证据**；仅需 `_pth` 相对化 |
| python-build-standalone | ~40–60MB | PSF-2.0 | mac/linux 后置备选（defer） |
| venv | 依赖宿主 Python | — | 不满足「非 IT 用户免装 Python」，**排除** |

> 结论：**Windows 选型不是新分叉**（F702 已冻结 embeddable）；真分叉在 **CUDA 是否随包（+q 体积/License）** 与 **Node/Git 在 prokaryon 路径的必要性** → §七。

### 3.6 packaged 行为契约（缺运行时 → blocked，不假绿）

- 前置门（P0/preflight）：读 `runtime/manifest.json` + 校验 `python.exe`/`modules/模块0`/`modules/模块i`/`llama-<backend>`/模型/bridge 模块目录存在。任一缺 → step errorCode = `packaged_runtime_missing`。
- `EurekaRuntimeManager` 已把该码归入阻断集（`blockedErrorCodes()`），状态落 `blocked`，事件 `prewarm_skipped`/`eureka_error`，UI 显示原因 + 重试/回 chatbox；**不得 resolve 为 ready**。
- chatbox 不依赖核/桥（J1）——缺运行时 chatbox 仍可用；eureka 按钮显示 `blocked`。
- 补齐运行时后，packaged prewarm/click 复用同一 `ensureEurekaRuntime` operation 才可用（f43 P2a/P2b）。

---

## 四、本批已改文件（配置脚手架，dev 不加载）

| 文件 | 改动 | 是否影响 dev-307 |
|---|---|---|
| `cherry-studio-v1.9/electron-builder.yml` | `files` 加 `!resources/runtime/**`；`extraResources` 加 runtime 段（10 项 from→to）；更新 F14d 旧注释指向本档 | **否**（electron-builder 仅打包期读取） |
| `cherry-studio-v1.9/scripts/before-pack.js` | 新增 `stageRuntimeBundle()`（Python/modules/public/templates/Node 暂存 + fail-loud 校验），并在 `default` 开头调用；导出 `stageRuntimeBundle` | **否**（beforePack 仅打包期执行） |
| `test_reports/f44/f43_packaging/P0_AUDIT.md` | 本档 | 否 |
| `.trae/documents/20261203_模块0_f43F44打包运行时.md` | 变更档 | 否 |

- **未改** `src/main/**`（会触发 dev-307 HMR/重启）：路径解析与 sidecar 重定向以设计+闸门包形式给出，待 dev-307 结束、干净窗口后落地。
- YAML 语法校验：`yaml.safe_load` 通过（extraResources 13 项）；`node --check before-pack.js` rc=0。

---

## 五、构建与 packaged 验证步骤（**defer：dev-307 结束后、干净窗口执行**）

> 本批**未执行**以下任一步（dev-307 在飞、无干净窗口；不得重构建/重测量）。

**A. 打包前 preflight（本地）**

1. 资源门：`avail ≥ 6144MB`（目标 8192MB）；单实例 ≈2.6GB、启动峰值 ≈2.9GB；串行。
2. 资产就位：`resources/runtime/{llama,models,manifest.json}` 在；准备 `runtime/git/cmd/git.exe`（MinGit）或显式 `EUREKA_ALLOW_SYSTEM_GIT=1`。
3. F702 payload 可达（默认路径）或设 `EUREKA_PYTHON_PAYLOAD`。
4. 运行 `stageRuntimeBundle('windows')` 单测式冒烟（可直接 `node -e` 调导出函数，经 Python subprocess 调 node）→ 校验 python/node/modules/public/templates 落位与 fail-loud 生效。
5. `pnpm rebuild selection-hook`（clean 机前置，见 electron-builder.yml 注释）。

**B. 构建（干净窗口）**

6. `EUREKA_SKIP_RUNTIME_STAGE` **不设**；执行 `electron-builder --win`（或项目既有打包脚本）。预期 before-pack 暂存后 extraResources 落 `resources/runtime/**`。
7. 装机前静态核验安装目录：`<install>/resources/runtime/{python/python.exe, modules/模块0_核适配层/u0_http_bridge.py, public/schema, node/node.exe, git/cmd/git.exe, llama/*/llama-server.exe, models/*.gguf, templates/eureka/rules}`。

**C. packaged 活测（干净机）**

8. 无系统 Python/Node/Git 启动 → chatbox 可用（J1）。
9. eureka prewarm/click → 若 runtime 完整：kernel/bridge healthy、`/healthz` 200、本地 Q3_K_M `/v1/chat/completions` 200；若故意移除 runtime → **`blocked`（`packaged_runtime_missing`）**，chatbox 仍可用，不假绿。
10. 校验 sidecar/ledger 落 `userData/eureka/**`，**安装目录无写入**。
11. 降级横幅 + 工具审计 `degraded=true`（F44-A/C 口径）。
12. 目标机 benchmark（i5-8265U / E3-1230 v3）包可复现。

> 判定值：`PASS`/`FAIL`/`BLOCKED`/`UNDECIDABLE`；本批全部为**设计/审计**，打包实测 = `UNDECIDABLE`（未执行）。

---

## 六、风险

| 风险 | 影响 | 缓解 |
|---|---|---|
| **EUREKA_PROJECT_ROOT 语义混同**（V1） | 契约读不到 / 账本写安装目录 / 用户工程根错位 | [V] 裁决根语义后再改 provider；本批不锁定 |
| CUDA 后端 834MB + NVIDIA runtime License | 包体 ≈1.4GB+；License 未清 | [V] 决定是否随包/可选下载；先按 plan 保留 |
| Git 未暂存 | engage 链 F1 失败 | fail-loud + `EUREKA_ALLOW_SYSTEM_GIT=1` 显式降级 |
| 治理 prompt 绝对路径（G7） | 注入配置指向不存在文件 | 打包批改随包相对路径；先确认 prokaryon 是否命中 |
| `.nodejs` 解压目录历史不完整 | 误用不完整目录 | scaffold 强制从 zip 解压并校验 `node.exe` |
| 本批未实跑 staging/打包 | 脚手架可能有未暴露 bug | §五 preflight 先冒烟；正式打包为独立批 |
| `public` 运行期只读但被写（fail-open） | 治理契约判定偏差 | 随包 public 只读 + 账本 env 重定向 userData（G6） |

---

## 七、[V] 人类裁决分叉（闸门包：证据 + 选项 + 待决）

> 本中层 **不自行锁定**以下架构/体积/许可分叉，返回上位裁决。每项给证据与选项（选择题，非填空）。

### V1（最高风险）· packaged 下「运行时根 / 用户工程根」语义拆分

- **证据**：Python 侧由模块位置推根（`u0_kernel_standalone.py:46-48,70`；`u0_http_bridge.py:4186,4388`；`u0_kernel_adapter.py:815-816` env 优先）；主进程 `EUREKA_PROJECT_ROOT` 默认 `D:\eureka_agent`（`OpenCodeKernelManager.ts:96`）。dev 下两者同为仓根；packaged 下必然分离。
- **选项**：
  - **A（推荐，承 J1/J2）**：`runtime/{modules,public,python,...}` 只读随包；新增/启用 `EUREKA_APP_ROOT` 供 Python 侧定位契约与模块；`EUREKA_PROJECT_ROOT` 专指用户工程（`.eureka`）；可写面全量 `EUREKA_*` 重定向 `userData`。改动：launcher env 契约 + U0 根解析小改 + 主进程 provider。
  - **B（改动最小）**：首启把 modules+public 复制到 `userData/runtime`，`EUREKA_PROJECT_ROOT` 指向该可写副本。牺牲只读隔离与升级一致性。
  - **C（维持 dev 语义）**：`EUREKA_PROJECT_ROOT`=安装根，用户工程仅经 session `metadata.workspace_root`；安装目录承担写入（不推荐，违 J1 初衷）。
- **待决**：选 A / B / C？（影响 §3.4 与 §3.3 接线范围）

### V2 · CUDA 后端是否随包（体积 / License）

- **证据**：`llama/cuda`=834.5MB（`ggml-cuda.dll` 807MB）；runtime 合计 1,414.4MB；CUDA runtime DLL 再分发需 NVIDIA 许可确认。
- **选项**：
  - **A**：cpu/vulkan/cuda 全随包（≈1.4GB，最省心，包体最大）。
  - **B（推荐候选）**：随包 cpu+vulkan，CUDA 作为可选组件下载/外挂。
  - **C**：仅 cpu+vulkan（无 CUDA 加速）。
- **待决**：选 A / B / C？（影响包体、License 清关、目标机 GPU 体验）

### V3 · Node / opencode 二进制在 prokaryon 路径的必要性

- **证据**：prokaryon 核为 Python（`u0_kernel_standalone`）；但 engage 链 F1 用 Git Bash、治理工具为 TS（`opencode-tool`）、`preseedKernelPluginDeps` 走 `.opencode/node_modules`。Node/opencode 是否被 prokaryon 路径实际调用，需打包批确认。
- **选项**：
  - **A**：按现计划随包 Node+Git（保守）。
  - **B**：prokaryon-only → 随包 Git，暂不随 Node/opencode（显著减体积），确认无运行期依赖后生效。
- **待决**：选 A / B？（影响包组成与体积）

### V4 · 非 Windows 运行时（defer，非本轮分叉）

- Windows 已由 F702 1-01c 冻结 embeddable CPython；macOS/Linux（python-build-standalone / metal）**后置**，本批 scaffold 对非 win32 fail-loud。若人类要求本轮扩平台 → 升级为新分叉。

---

## 八、证据路径 / 复算命令

- 本档：`test_reports/f44/f43_packaging/P0_AUDIT.md`
- 变更档：`.trae/documents/20261203_模块0_f43F44打包运行时.md`
- 配置：`cherry-studio-v1.9/electron-builder.yml`（extraResources runtime 段）、`cherry-studio-v1.9/scripts/before-pack.js`（`stageRuntimeBundle`）
- 审计证据（复算）：
  - `Get-ChildItem cherry-studio-v1.9/resources/runtime -Force`
  - `Get-Content test_reports/f702/pkg/20261125T_faceA_101c/payload/python-embed/python313._pth`
  - Node zip entry：`[System.IO.Compression.ZipFile]` 读 `node-v24.11.1-win-x64/node.exe`（89,894,400B）
  - 逐后端体量：`Get-ChildItem resources/runtime/llama/<cpu|cuda|vulkan> -Recurse | Measure-Object Length -Sum`
  - YAML/JS 校验：`python -c "yaml.safe_load(...)"`（13 项）；`node --check scripts/before-pack.js`（rc=0）

> 本档为 **P0 审计+设计+脚手架**，非打包实测，不宣称 packaged PASS；构建与 packaged 验证 = `UNDECIDABLE`（defer 至 dev-307 结束）。
