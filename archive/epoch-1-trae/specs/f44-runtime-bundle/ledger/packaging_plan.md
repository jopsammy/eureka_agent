# F44-E · 打包设计档（defer，不执行安装包）

> 定位：把 f44 运行时/本地模型落成 electron-builder 可执行的布局与清单；**本档只设计，不执行打包/签名**。
> 上游：F44-B `runtime_architecture.md`、F702 PKG 1-01a/1-01c、`electron-builder.yml`、`before-pack.js`、F44-A staging。

## 一、目标布局（packaged）

```text
<install>/
  Eureka Agent.exe
  resources/
    app.asar / app.asar.unpacked/
    runtime/
      python/                 # F702 1-01c embeddable CPython 3.13.5 + site-packages
      modules/                # 模块0/1/2/3/5p/6/7/13/14/i（核/桥/守卫/HSG/治理消费者/崔判官）
      node/                   # Node 24.11.1 + npm/pnpm（从 .nodejs zip 重建）
      git/                    # Windows MinGit/PortableGit；posix 用系统
      llama/
        cpu/                  # llama-server.exe + ggml-cpu*.dll
        cuda/                 # llama-server.exe + CUDA runtime DLL（可选设备）
        vulkan/               # llama-server.exe + Vulkan DLL
      models/
        qwen2.5-0.5b-instruct-q3_k_m.gguf   # 432,041,824 B; sha256 590D2479…1469D0
      templates/
        eureka/               # .eureka/{rules,skills,agents,specs,config,documents} 模板
      bin/                    # rg / rtk / jq 等
      manifest.json           # 组件/版本/sha256/license/platform/backend
```

## 二、electron-builder 变更（拟）

`extraResources` 追加（逐项列名，禁泛化）：

| from | to | 说明 |
|---|---|---|
| `resources/runtime/python` | `runtime/python` | F702 1-01c payload；`_pth` 指向 `runtime/modules`，不含 `import site` |
| `resources/runtime/modules` | `runtime/modules` | 模块树；`PYTHONPATH=runtime/modules` |
| `resources/runtime/node` | `runtime/node` | 从 `.nodejs/node-v24.11.1-win-x64.zip` 解压；**当前解压目录不完整（无 node.exe）** |
| `resources/runtime/git` | `runtime/git` | Windows MinGit/PortableGit；mac/linux 不随包 |
| `resources/runtime/llama` | `runtime/llama` | cpu/cuda/vulkan 三后端 |
| `resources/runtime/models` | `runtime/models` | Q3_K_M |
| `resources/runtime/templates/eureka` | `runtime/templates/eureka` | init 模板 |
| `resources/runtime/bin` | `runtime/bin` | 工具二进制 |
| `resources/runtime/manifest.json` | `runtime/manifest.json` | 版本/sha/license |

- `files` 继续 `!.*`（防 `.eureka` 误入 asar）；模板只经 `extraResources`。
- **不要**把模型/二进制放进 asar；`asarUnpack` 只保留既有原生件。
- `.gitignore` 已有 `/resources/runtime/`（F44-A），打包前从受控 staging 生成。

## 三、before-pack（拟）

1. **Python**：取 F702 1-01c payload；把 `_pth` 的 `D:\eureka_agent\modules` 改为相对 `runtime/modules`；校验 site-packages 闭包（httpx/jsonschema/zstandard/psutil/PyYAML）。
2. **模块树**：复制 `modules/{0,1,2,3,5p,6,7,13,14,i}` 到 `runtime/modules`；排除 `__pycache__`/tests/`_freeze`；另排除模块14 的 Rust 构筑中间产物 `模块14_崔判官系统/cui/native/target/`（~115MB，非运行必需），**保留** `cui/native/*.pyd` 与 `cui/**/*.py`。
3. **Node**：从 `.nodejs/node-v24.11.1-win-x64.zip` 解压到 `runtime/node`；校验 `node.exe` 存在（当前解压目录不完整，必须以 zip 为准）；npm/pnpm 随包或 corepack。
4. **Git**：Windows 下载/暂存 MinGit（版本固定 + sha256）；mac/linux 不随包。
5. **llama**：从 F44-A staging 取 cpu/cuda/vulkan；校验 `llama-server.exe` + DLL；CUDA 构建需 CUDA runtime DLL（版本固定）。
6. **模型**：校验 sha256/大小；写 manifest。
7. **模板**：从 `.eureka` 取 `rules/skills/agents` + 空 `specs/config/documents`；不复制 `config/settings.json`。
8. **manifest**：`schemaVersion/generatedAt/platforms/components[{name,version,license,platform,backend,relativePath,sha256,sizeBytes,source}]`。
9. **fail-loud**：缺 Python/Node/Git/llama/模型/模板任一 → 构建失败，不产出半包。

## 四、路径与进程接线（拟）

- **三层根**：`EUREKA_APP_ROOT=<resources>`；`EUREKA_PROJECT_ROOT=<用户工程仓>`；`EUREKA_RUNTIME_ROOT=<resources/runtime>`。
- `BridgeProcessManager` / `OpenCodeKernelManager` / guardian 使用 `runtimePaths.resolveToolPaths`，不再用 `getProjectRoot()/modules`。
- dev 仍走 `start_dev.py` + 系统 Python/Node；packaged 走 bundled；`EUREKA_RUNTIME_MODE=bundled|system|hybrid` 可覆盖。
- PATH 只注入 agent 子进程 / 服务 spawn env；不改全局 PATH。
- audit 路径：packaged 用 `app.getPath('userData')/eureka/degraded_tools.jsonl`；env 可覆盖。
- 本地模型：`EurekaLocalModelService` 解析 `runtime/llama/{cuda,vulkan,cpu}` + `runtime/models`；探测 `--list-devices`；失败回落 CPU。
- 首启 onboarding（F44-O）：选/建工程仓 → 检测/初始化 `.eureka`（模板来自 `runtime/templates/eureka`）→ 无标准 provider 自动本地 Q3_K_M → Runtime Doctor → 进入 eureka。

## 五、平台矩阵（拟）

| 平台 | Python | Node | Git | llama | 签名 |
|---|---|---|---|---|---|
| Windows x64 | embeddable CPython | zip 解压 | MinGit | cpu/cuda/vulkan | Authenticode（defer） |
| macOS arm64/x64 | python-build-standalone | zip | 系统 | metal | 公证（defer） |
| Linux x64 | python-build-standalone | zip | 系统 | cpu/vulkan/cuda | 无（defer） |

> 第一优先 Windows x64；mac/linux 后置。所有路径用 `path.join` + 平台键，不写死 `D:\`。

## 六、验收（打包批，defer）

- 干净机（DEV-CLEAN）：安装 → 启动 → 无系统 Python/Node/Git 下核/桥 `/healthz` 200；本地 Q3_K_M 对话；`.eureka` 初始化；降级横幅；工具审计。
- 1-01f：≥2 AV 不误报；卸载残留 0；升级保留配置。
- 1-01g/h：干净机全链路；E2E 黄金路径。
- 目标机 benchmark：i5-8265U / E3-1230 v3（F44-D benchmark 包）。

## 七、残余/风险

- `.nodejs` 解压目录不完整（无 node.exe）→ 必须从 zip 重建。
- CUDA 构建依赖 CUDA runtime DLL 版本；无 NVIDIA 设备时不得启用。
- 无网络兜底：本地模型失败只能引导配置标准模型。
- 签名/公证/AV 后置；无签名时 SmartScreen 会警告。
- 包体约 1.2–1.5GB（模型 432MB + Python 41MB + Node/zip 36MB + Git ~50MB + llama 三后端 + Electron）。
