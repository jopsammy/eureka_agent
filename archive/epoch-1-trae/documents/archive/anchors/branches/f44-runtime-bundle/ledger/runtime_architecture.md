# F44-B · 运行时三层根 / Runtime Resolver / Runtime Doctor 设计

> **归属**：f44 Runtime Bundle · 工作包 **F44-B**（设计档）。对应闭合判据 **FC4**（三层根/Resolver/Doctor）。
> **上游**：人类 2026-12-02 裁决（Windows x64 设计优先、打包后置；bundled 默认、system/hybrid 可覆盖；只注入子进程 env、不改全局 PATH）；F702 PKG 1-01a/1-01c 证据；`.nodejs` 便携 Node；f29 W6 工程仓初始化。
> **实现面**：`cherry-studio-v1.9/src/main/services/runtime/runtimePaths.ts`（纯函数，无 Electron 依赖）+ `__tests__/runtimePaths.test.ts`。
> **边界（只做 B）**：不改 `BridgeProcessManager.ts` / `OpenCodeKernelManager.ts`（只给设计建议）；不碰 A 的 service/IPC/banner、`.eureka/skills`、f44 四锚、current-note、`public/`；不做完整安装包/签名，不执行 electron-builder。

---

## 一、三层根（不变量 J1）

| 根 | 语义 | 可写 | 典型来源（packaged / dev） |
|---|---|---|---|
| **`appRoot`** | 应用根：安装目录 / 代码（`app.asar`）/ 运行时 / 模板 | **只读** | packaged：`dirname(process.resourcesPath)`；dev：工程/app 目录 |
| **`projectRoot`** | 用户工程仓（`.eureka/`、`modules/`、用户数据） | **可写** | `EUREKA_PROJECT_ROOT`（f29 W6 注入）或首启向导选定 |
| **`runtimeRoot`** | 随包运行时根（Python/Node/Git/llama/models/templates/bin） | 只读（安装形态） | packaged：`<resourcesPath>/runtime`；dev：`<appRoot>/resources/runtime` |

**硬红线**：
- `projectRoot` **绝不回退为 `appRoot`**。应用安装目录不是用户可写工程仓（J1）；解析失败必须 fail-loud，而不是把只读安装根当可写工程根。
- `runtimeRoot` 只承载运行时二进制与模板，不承载用户产出。
- 三段根各自可被 env 显式覆盖，覆盖优先级最高。

---

## 二、`runtimeRoot` 目录布局

```
runtime/
├─ manifest.json                 # 运行时清单（见 §六）
├─ python/                       # embeddable CPython 3.13.5（win-amd64）
│  ├─ python.exe                 #   win32
│  ├─ python313.zip / python313._pth
│  ├─ DLLs/ ... / Lib/
│  └─ Lib/site-packages/         #   pip --target 依赖闭包
├─ modules/                      # Python 模块树（供 PYTHONPATH）
│  ├─ 模块0_核适配层 / 模块1_治理事件日志 / 模块2_状态投影引擎 /
│  │  模块3_控制面闸门 / 模块5p_Subagent治理域 / 模块6_人机信号网关 /
│  │  模块7_档位配置器 / 模块13_Homura-s-gun锚点契约 / 模块14_崔判官系统 /
│  │  模块i_EurekaProkaryon
│  └─ （其余桥运行时依赖闭包，见 F702 1-01c §三）
├─ node/                         # Node 24.11.1（含 npm / corepack；pnpm 由 corepack 提供）
│  ├─ node.exe                   #   win32
│  ├─ node_modules/npm/          #   npm-cli.js
│  └─ corepack / corepack.cmd
├─ git/                          # Windows MinGit / PortableGit
│  └─ cmd/git.exe                #   win32（PortableGit 布局）
├─ llama/                        # llama.cpp 三后端（同一 Q3_K_M）
│  ├─ cuda/llama-server.exe
│  ├─ vulkan/llama-server.exe
│  └─ cpu/llama-server.exe
├─ models/                       # 本地降级模型
│  └─ qwen2.5-0.5b-instruct-q3_k_m.gguf   # sha256 590D2479…1469D0, Apache-2.0
├─ templates/
│  └─ eureka/                    # .eureka 工程模板（首启初始化写入 projectRoot）
└─ bin/                          # 附加辅助工具（可选；PATH 前置）
```

**平台键**（J7，不写死绝对路径）：统一用 `win32 | darwin | linux` 选择路径分隔符与二进制名；Windows 设计优先，macOS/Linux 后置不返工（`python3` / `bin/node` / `bin/git` / `llama-server` 无 `.exe`）。

---

## 三、解析规则

### 3.1 dev vs packaged

| 形态 | 判定 | `runtimeRoot` | 备注 |
|---|---|---|---|
| **packaged** | `app.isPackaged === true` | `<resourcesPath>/runtime` | `resourcesPath` 由 Electron 注入；缺则 fail-loud |
| **dev** | `app.isPackaged === false` | `<appRoot>/resources/runtime` | `start_dev.py` 起的 dev 栈**不注入** `EUREKA_RUNTIME_MODE`，行为不变 |

> **dev 不受影响（实证）**：`start_dev.py:96` 当前硬编码本机 `NODE = C:\Users\jopsa\...\node.exe`、桥/核由 `PYTHON`/`python` 启动；F44-B 的解析只在**产品打包态**与**显式 env**下生效，dev 路径保持原样。

### 3.2 环境变量（覆盖优先级 = env > mode 解析）

| 变量 | 作用 | 缺省 |
|---|---|---|
| `EUREKA_APP_ROOT` | 覆盖 appRoot | 由 `isPackaged/resourcesPath` 推导 |
| `EUREKA_PROJECT_ROOT` | 覆盖 projectRoot | 首启向导选定；**无则报错，不回退 appRoot** |
| `EUREKA_RUNTIME_ROOT` | 覆盖 runtimeRoot | dev/packaged 推导 |
| `EUREKA_RUNTIME_MODE` | `bundled|system|hybrid` | `bundled` |
| `EUREKA_PYTHON` | Python 可执行文件路径/命令 | 按 mode 解析 |
| `EUREKA_NODE` | Node 可执行文件路径/命令 | 按 mode 解析 |
| `EUREKA_GIT` | Git 可执行文件路径/命令 | 按 mode 解析 |
| `EUREKA_LLAMA_SERVER` | llama-server 可执行文件路径/命令 | 按 mode + backend 解析 |

**非法 mode 值**（非三值之一）→ 回落 `bundled`（不抛错，避免用户手改配置导致启动失败），并在 Runtime Doctor 标 `warn`。

### 3.3 模式语义

| mode | Python/Node/Git/llama | 适用 |
|---|---|---|
| **`bundled`**（默认） | 一律使用 `runtimeRoot` 内随包二进制；逐运行时 env 覆盖优先 | 非 IT 用户双击安装 |
| **`system`** | 一律使用系统 PATH（`python`/`python3`、`node`、`git`、`llama-server`）；逐运行时 env 覆盖优先 | 专业用户已装好工具链 |
| **`hybrid`** | 逐运行时 env 覆盖 > bundled（经可用性探测）> system | 部分随包、部分用系统 |

**hybrid 的可用性探测**：`resolveToolPaths` 接受可选 `isAvailable(path) => boolean` 注入（纯函数不触文件系统；调用方在 Runtime Doctor 用 `fs.existsSync` 实现）。未注入时按「bundled 可用」确定性处理。实际后端选择（CUDA→Vulkan→CPU）由 **F44-A** 的 GPU 探测负责，F44-B 只给**确定性路径候选**。

### 3.4 逐运行时解析（`resolveToolPaths`）

返回每个工具的 `{ name, path, source: 'env'|'bundled'|'system', platform }`；llama 额外返回 `backends: [{backend:'cuda'|'vulkan'|'cpu', path}]`（顺序固定 = 探测优先级），主路径确定性取 `cpu`（GPU 是否可用由 A 探测后覆盖）。

---

## 四、PATH / PYTHONPATH 注入策略（不变量 J2）

**只注入 agent 子进程 / 服务 spawn env，不改全局 PATH。**

`buildRuntimeEnv(input)` 返回**新对象**（绝不修改 `process.env` 或传入的 env），内容：

1. **PATH 前置**：仅当工具 `source ∈ {bundled, env}` 且路径为绝对路径时，取其 `dirname` 前置；`source=system` 不前置（系统命令本就靠 PATH）。去重保序，再接原 `PATH`。
2. **PYTHONPATH 前置**：默认 `<runtimeRoot>/modules`（供 `-m 模块N_...`）；bridge 侧仍可用 `<projectRoot>/modules`（system/hybrid 下由调用方传 `modulesDir`）。
3. **`PYTHONNOUSERSITE=1`**：`bundled`/`hybrid` 强制置 1（隔离宿主 user-site，依赖只来自随包副本，承 F702 1-01c `_pth` 口径）；`system` 模式不强制（尊重系统 Python）。
4. **`EUREKA_RUNTIME_MODE` / `EUREKA_RUNTIME_ROOT`**：写入子进程，使子进程内再次解析得到同一结果。
5. 平台分隔符：win32 `;`，posix `:`。

**反例（必须被测试拒绝）**：修改 `process.env.PATH` 全局；把 system 模式解析成 bundled 路径；把 projectRoot 解析成 appRoot。

---

## 五、Runtime Doctor 契约（设计）

人类可在设置 UI 查看/覆盖/修复每个运行时；Doctor 也是首启 onboarding（F44-O）与降级（F44-A）的前置。

### 5.1 每运行时字段

| 字段 | 含义 |
|---|---|
| `name` | `python / node / git / llama / model` |
| `source` | `env` / `bundled` / `system`（来自 resolver） |
| `path` | 解析出的绝对路径或系统命令名 |
| `version` | 探测版本（`python --version` / `node -v` / `git --version` / `llama-server --version`） |
| `health` | `ok` / `missing` / `unhealthy` / `unknown` |
| `detail` | 失败原因（缺席、DLL 加载失败、端口占用等） |
| `overridable` | 是否允许用户覆盖（默认 true） |
| `repair` | 修复动作建议：`redetect` / `reinstall` / `fallback-system` / `fallback-cpu` |

### 5.2 覆盖 / 修复

- **覆盖**：写 `EUREKA_<TOOL>` → 解析优先级最高；UI 显示「已覆盖」并提供「恢复默认」。
- **修复**：`redetect` 重跑 resolver + 版本/健康探测；`fallback-system` 临时切 system；`fallback-cpu` 仅 llama（GPU 失败回落 CPU）。
- **llama 健康**：`/health`（llama-server 自带）或端口 LISTEN；后端记 `cuda|vulkan|cpu`，失败不伪造 GPU 成功。

### 5.3 机判锚建议（供 F44-D 通道 A 取证）

| 锚 | 断言 |
|---|---|
| RD-1 三层根分离 | `projectRoot !== appRoot` 且 `resolveProjectRoot` 无 appRoot 回退 |
| RD-2 mode 生效 | `system` 模式工具 `source==='system'`，不返回 bundled 绝对路径 |
| RD-3 env 覆盖 | `EUREKA_PYTHON=<x>` 时 `python.path===x && source==='env'`（三 mode 一致） |
| RD-4 不污染全局 | `buildRuntimeEnv` 前后 `process.env` 不变；返回对象 PATH 前置且含原 PATH |
| RD-5 bundled 完整 | manifest 列出的每个组件文件 `exists` 且 `sha256` 匹配 |
| RD-6 GPU 不伪造 | 无 GPU 时 `llama` 健康后端 ∈ {vulkan?, cpu}，绝不虚报 cuda |

---

## 六、`runtime/manifest.json` 字段契约

结构示例见同目录 `runtime-manifest.example.json`（**示例值以 `TODO_` 前缀标注，不填假版本**）。

| 顶层字段 | 类型 | 说明 |
|---|---|---|
| `schemaVersion` | string | manifest 结构版本（`1.0.0`） |
| `generatedAt` | string | 生成时间（ISO-8601） |
| `platforms` | object | 平台键 → 平台块（`win32-x64` 等） |
| `components` | array | 组件清单 |

`components[i]`：

| 字段 | 说明 |
|---|---|
| `name` | `python` / `node` / `git` / `llama-server` / `model` |
| `version` | 语义版本或量化标识 |
| `license` | SPDX 标识（如 `Apache-2.0`、`PSF-2.0`、`MIT`） |
| `platform` | `win32` / `darwin` / `linux`（+ arch） |
| `backend` | 仅 llama：`cuda` / `vulkan` / `cpu` |
| `relativePath` | 相对 `runtimeRoot` 的路径（**不写绝对路径**） |
| `sha256` | 文件/归档摘要（小写十六进制；未知填 `TODO_sha256`） |
| `sizeBytes` | 字节数（未知填 `0` + `TODO`） |
| `source` | 来源 URL/说明（可空） |

> 权威定义原则承 AGENTS §4.12 精神：manifest 是运行时资产的**自描述清单**，非公共契约（不落 `public/`）；校验以本文件字段为准，变更随打包批。

---

## 七、与既有资产的关系

### 7.1 与 F702 1-01c（Python 桥运行时冻结）

- 直接复用 1-01c 冻结方案：**embeddable CPython 3.13.5（win-amd64）** + `pip --target` 依赖闭包 + `python313._pth`（**不含 `import site`**）。证据：`test_reports/f702/pkg/20261125T_faceA_101c/1-01c/freeze_result.md`。
- 1-01c 的 `_pth` 曾指向仓内 `D:\eureka_agent\modules`；**产品化时必须改为相对 `runtime/modules`**（本设计以 `PYTHONPATH=<runtimeRoot>/modules` 覆盖，不写死 D 盘）。
- 1-01c 证明「无系统 python 下 `/healthz` 200」；产品化只需把 payload 从 `test_reports/.../payload` 搬进 `resources/runtime/python` + `resources/runtime/modules`。

### 7.2 与 `.nodejs`（便携 Node）

- 版本 **Node 24.11.1**；源 = `d:\eureka_agent\.nodejs\node-v24.11.1-win-x64.zip`（36,343,385 B）。
- **现状事实（诚实边界）**：`.nodejs/node-v24.11.1-win-x64/` 目录当前**不完整**——仅含 `CHANGELOG.md / corepack / corepack.cmd / install_tools.bat / LICENSE`，**无 `node.exe`**。产品化须从 zip 重新解压/校验，**不得假设已解压目录完整**。
- 打包批（F44-E，defer）：解压 zip → `runtime/node/`，并保留 `corepack`（pnpm 由 corepack 提供）。

### 7.3 与 f29 W6（appRoot / projectRoot）

- f29 W6 已落地 `EUREKA_PROJECT_ROOT` 注入与 `getProjectRoot()`（`portSpectrum.ts:67`：env 优先，否则自 `__dirname` 上溯找含 `modules/`+`public/` 的目录，最终 fallback 硬编码 `D:\eureka_agent`）。
- F44-B 的 `resolveProjectRoot` 与其**语义对齐**（env 优先），但**严格禁止 appRoot 回退**；产品打包态下由首启向导/launcher 注入 `EUREKA_PROJECT_ROOT`。f29 W6 的 dev fallback 属开发期便利，不进入产品解析优先级。

### 7.4 对 `BridgeProcessManager` / `OpenCodeKernelManager` 的设计建议（不改代码）

- **BridgeProcessManager**：现 `python = process.env.PYTHON || 'python'`、`PYTHONPATH = <projectRoot>/modules`、`cwd = moduleDir`。打包态建议改为：`python = resolveToolPaths(...).python.path`，`env = buildRuntimeEnv(...)`，`PYTHONPATH` 取 `<runtimeRoot>/modules`；`cwd` 用 `<runtimeRoot>/modules/模块0_核适配层`。**当前不改**（A/打包批接线）。
- **OpenCodeKernelManager**：`applyMadokaProductionConfig` 与核启动同样 `python = EUREKA_PYTHON/PYTHON`；`resolveKernelBin` 已有 `EUREKA_KERNEL_BIN` 覆盖。建议打包态把 python 注入统一走 `runtimePaths`，核二进制随包布局由 1-01b（门后）负责。**当前不改**。

---

## 八、回退

- 删除 `ledger/runtime_architecture.md`、`runtime-manifest.example.json`、`src/main/services/runtime/**` 即回到「无运行时解析」。
- 纯函数与设计档零产品副作用；不改变 dev 启动（`start_dev.py`）与现有桥/核行为。

## 九、残余 / 未闭合

| # | 项 | 状态 |
|---|---|---|
| R1 | manifest 真实版本/sha256 | 未填（打包批，defer）；本批仅结构示例 |
| R2 | CUDA/Vulkan/CPU 三后端二进制就位与真机探测 | F44-A / F44-E |
| R3 | `.nodejs` 解压目录不完整 | 事实登记；打包批从 zip 重建 |
| R4 | `runtime/templates/eureka` 模板随包 | 打包批 + F44-O |
| R5 | 首启向导写入 `EUREKA_PROJECT_ROOT` | F44-O（承接 f29 W6 / FC13 UI） |
