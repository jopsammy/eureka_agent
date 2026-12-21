# f43 P0 · F7 打包运行时审计（只读）

> 结论：**packaged prewarm = `blocked`（打包运行时缺失）**。`electron-builder.yml` **未改**（本波按指导文档 §10.1 禁止改）。
> 证据：`cherry-studio-v1.9/electron-builder.yml:99-119`（extraResources）、`package.json:19-30`（build 脚本，无内联 extraResources）、
> `src/main/services/BridgeProcessManager.ts:28-32,73-83`、`src/main/apiServer/portSpectrum.ts:67-75,647-652`。

## 一、应随包清单 / 当前是否在包 / 缺口

| # | packaged 运行所需资产 | 代码期望路径 / 证据 | 当前是否在包 | 缺口 |
|---|---|---|---|---|
| 1 | **Python 运行时**（解释器 + stdlib） | `BridgeProcessManager.ts:73` `process.env.PYTHON \|\| 'python'`；`start_dev.py` 用 `sys.executable` | **否**（extraResources 未含；`cherry-studio-v1.9` 树内无 `python*.exe`） | 目标机若无 Python/正确 PATH → 桥无法 spawn |
| 2 | **`modules/模块0_核适配层`**（桥 + `u0_kernel_standalone` + 工具） | `BridgeProcessManager.ts:32` `getProjectRoot()/modules/模块0_核适配层`；`:80` `PYTHONPATH=<root>/modules`；`:83` `python -m 模块0_核适配层.u0_http_bridge` | **否**（extraResources 无 `../modules/**`） | packaged `getProjectRoot()` 在 asar/resources 下找不到仓库 `modules` → 模块树缺失 |
| 3 | **`modules/模块i_EurekaProkaryon`**（核 provider） | 由 kernel provider / start helper 解析 | **否** | 核冷启 helper 缺失 → `blocked` |
| 4 | **bridge sidecar 落点** | `portSpectrum.ts:647-652` 默认 `getProjectRoot()/modules/模块0_核适配层/data/logs/bridge_instance.json` | **否（路径不可写/不存在）** | packaged 需改为 userData 可写路径（当前默认依赖仓库根） |
| 5 | **kernel sidecar / instance json** | `portSpectrum.ts:267` `.../kernel_instance.json` | **否（同上）** | 同上 |
| 6 | **桥启动脚本** | `python -m 模块0_核适配层.u0_http_bridge`，cwd=`modules/模块0_核适配层` | **否** | 随 #1/#2 一并缺失 |
| 7 | **f44 本地模型运行时（llama-server / Q3_K_M）** | f44-runtime-bundle；`test_reports/f44/**` | **否**（packaging defer；extraResources 无） | 本地降级模型在 packaged 不可用 |
| 8 | eureka-tui 二进制 | extraResources `resources/eureka-tui → eureka-tui`（`electron-builder.yml:116-119`） | **是** | —（与本 P0 无关） |
| 9 | watcher-host、governance 工具 | extraResources（`:105-115`） | **是** | — |

## 二、文件内既有登记（非本波新增）

`electron-builder.yml:99-104` 原文注释已明示：桥为 Python 进程，其**模块树与 Python 运行时随包布局尚未定档**，属打包设计分叉，须人类/打包批确认后追加 extraResources，**本批不自行改**。

## 三、补齐建议（不在本波执行；需人类打包批 / F44-E）

1. 随包 embeddable Python（或 PyInstaller/Nuitka 冻结桥/核 helper），并在 packaged 解析 `PYTHON` 指向包内解释器。
2. extraResources 追加 `modules/模块0_核适配层`（排除 `__pycache__`/`data`/测试）与 `modules/模块i_EurekaProkaryon`，落 `process.resourcesPath/`。
3. sidecar / instance json / 日志落 `app.getPath('userData')`（packaged 可写），不再依赖 `getProjectRoot()/modules`。
4. f44 本地模型运行时随包（F44-E 完成后重判 packaged 预热）。
5. 重判判据：packaged 下 `GET /healthz` 200 + sidecar ready + 首 prompt 接受；在此之前 `packaged_prewarm` 只能报 `blocked`。

## 四、对本 P0 的影响

- dev / py / bat 路径不受影响（本波 chatbox-only 实测量针对 dev）。
- **packaged chatbox**：若 chatbox 走远端 provider，可能不依赖 Python/核/桥；但**本地降级模型**（f44）同样未随包 → packaged 本地 chatbox 仍 `blocked`。P0 不宣称 packaged 任何 ready。
