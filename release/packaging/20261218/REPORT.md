# 首次实际打包执行报告（2026-12-19）

- 执行叶：general（首次实际打包执行叶）
- 证据目录：`D:\eureka_agent\test_reports\packaging_run_20261218\`
- 结论：**打包失败（rc=1）——未产出有效安装包**。构建已完成 `generate:openapi` → `electron-vite build` → `pnpm rebuild selection-hook` → `electron-builder` 的 before-pack staging → `win-unpacked` 打包，但 **NSIS `makensis.exe` 编译失败**（`warning 6000` 被当作 error）。`dist\` 中的 `Eureka Agent-1.0.0-a-x64-setup.exe` 仅为失败残留（186,844 字节），**不是可用安装包**，不得分发/安装。
- 未启动 dev；未设置 `EUREKA_SKIP_RUNTIME_STAGE` / `EUREKA_SPECTRUM_OFFSET` / `EUREKA_INSTANCE_TAG`；未杀任何他方进程；未跑安装器；未改源码/配置/锚点。

## 1. 开工前快照（`START_SNAPSHOT.txt`）

- 时间：2026-12-19T13:02:15（本地）
- 版本：`EurekaAgent` `1.0.0-a`
- 端口：23333 / 23336 / 8770 / 4096 / 5173 / 5174 / 9333 / 9334 均 **closed**
- 进程：除本快照 python 自身外，无 electron / node / python / eureka 进程
- 资源：avail=23,114MB / total=28,356MB；D: free=72,018,030,592 B（67.07 GiB）
- `dist/`：空（0 files / 0 bytes）
- `selection-hook.node`：`node_modules\selection-hook\build\Release\selection-hook.node`（270,848 B，mtime 2026-09-11T13:55:29，sha256 `de79b2b0ae4935f1794aca91b7cab3e37947cdeb13e89e74c12b9b9628658b1c`）与 pnpm 副本均可 `open r+b` OK
- `out/main/index.js`：27,258,618 B，mtime 2026-12-18T21:35:33，sha256 `f021840166622483707019d8326bd93688f87e5c89890b6f74480a46ee6943ac`
- `src/main/apiServer/generated/openapi-spec.json`：90,317 B，sha256 `4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef`
- TUI exe：`modules\模块16_TUI终端面\target\release\eureka-tui.exe` 2,949,632 B，mtime 2026-12-18T21:11:44，sha256 `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb`
- staged `resources/runtime`：4,202 files / 1,810,446,436 B；manifest 12,174 B mtime 2026-12-18T21:38:35 sha256 `05fde6bc3392015ec3c968e4d615e217eaa13bd15a06ae8fef0dfb5eb1efb951`
- provider_contract：
  - **源** `modules\模块i_EurekaProkaryon\contracts\provider_contract.json`：mtime 2026-12-19T01:24:03，sha256 `bd43c731b3b6527d968d844a8061f198409e9bb08af5a24fdf45966468f97a94`，`deepseek-flash.limit.context = 1380000`
  - **staged** `cherry-studio-v1.9\resources\runtime\modules\模块i_EurekaProkaryon\contracts\provider_contract.json`：mtime 2026-12-18T21:34:07，sha256 `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`，context = 1000000
  - ⚠️ 与 X6 skill I-17（「源+staged 同步 1000000，sha256 DEE9A630…0155」）不一致：源已被改为 1380000（today 01:24），staged 仍为旧的 1000000。

## 2. preflight（before，`preflight_before.txt`）

- 命令：`node scripts/packaging-preflight.js`（经 Python subprocess，cwd=`cherry-studio-v1.9`，timeout 120s）
- rc=0，elapsed=1.56s
- **汇总：PASS=311 WARN=0 FAIL=0** ✅（与前置基线一致，允许继续）

## 3. 正式打包（`pack.log` / `pack_meta.json`）

- 命令：`pnpm.cmd pack:win:x64`（Python `subprocess.Popen`，no-window flag `0x08000000`，shell=False，cwd=`cherry-studio-v1.9`，timeout 1800s，显式移除 `EUREKA_SPECTRUM_OFFSET`/`EUREKA_SKIP_RUNTIME_STAGE`/`EUREKA_INSTANCE_TAG`）
- 实际 script：`npm run generate:openapi && electron-vite build && pnpm rebuild selection-hook && electron-builder --win --x64`
- 开始：2026-12-19T13:04:25；结束：约 13:08:00
- **rc=1**，timed_out=false，**elapsed=215.31s**，log 3,517 行
- 阶段结果：
  1. `generate:openapi`：完成（openapi-spec.json 内容未变，见 §4）
  2. `electron-vite build`：完成（`✓ built in 6.18s`）
  3. `pnpm rebuild selection-hook`：`node-gyp-build` → Done，但 `selection-hook.node` 的 mtime/sha256 **未变化**（沿用 2026-09-11 预构建文件）
  4. `electron-builder` before-pack staging：**成功**
     - `modules` 暂存 12 模块 / 500 文件 / 11.15MB
     - 模块镜像树 `20 模块 / 784 文件 / 30.34MB`
     - `public` 92 files / 1.07MB；`templates/eureka` 125 files / 1.61MB
     - GNU bash 暴露成功（GNU bash 5.3.20）；bundled Git 2.56.1.2；VC++ 25.64MB
     - `runtime bundle 校验通过`；总体积 4,202 files / 1810.5MB；manifest 生成成功（含 components + modulesMirror）
     - TUI staged ok；node-pty win32 native present；rtk cached
  5. `win-unpacked` 打包：成功（2,307 files / 2,420,539,820 B）
  6. **NSIS 编译：失败**
     - `building target=nsis file=dist\Eureka Agent-1.0.0-a-x64-setup.exe archs=x64 oneClick=false perMachine=true`
     - `makensis.exe process failed ERR_ELECTRON_BUILDER_CANNOT_EXECUTE`（Exit code 1）
     - `warning 6000: unknown variable/constant "{INSTALL_REGISTRY_KEY}" detected, ignoring (D:\eureka_agent\cherry-studio-v1.9\build\nsis-installer.nsh:306)`
     - `Error: warning treated as error`
     - `ELIFECYCLE Command failed with exit code 1.`
- 其他构建日志警告（非致命）：npm `Unknown env config` ×4；vite `[EVAL] Warning: Use of direct eval`（@protobufjs/inquire）；node DEP0190 DeprecationWarning；`dependency not found on disk`（其他平台 sharp-libvips 包，构建排除项）

### NSIS 失败定位（只读观察，未修改）
- `build/nsis-installer.nsh:306`：`ReadRegStr $R0 HKLM "${INSTALL_REGISTRY_KEY}" InstallLocation`（`EurekaReadPreservedCacheDir`，由 `customInit` 早期调用）。
- `${INSTALL_REGISTRY_KEY}` 由 electron-builder 的 `app-builder-lib\templates\nsis\multiUser.nsh` 以 `!define` 提供，但 `nsis-installer.nsh` 被包含/展开时该宏尚未定义（NSIS 宏在解析期展开）→ 展开为字面 `{INSTALL_REGISTRY_KEY}` → warning 6000 → electron-builder 将 warning 视为 error。
- 需由有写权的支线/人类决定修复方式（例如调整宏定义顺序或在 include 内用 `!ifndef` 定义/延迟解析），本叶无 `build/nsis-installer.nsh` 写权，未改。

## 4. 证明与产物取证（`postpack_evidence.json` / `.txt`）

### `dist/` 全部顶层条目（共 2,311 files / 3,226,837,157 B）

| 产物 | 字节数 | mtime | sha256 |
|---|---:|---|---|
| `dist\Eureka Agent-1.0.0-a-x64-setup.exe`（**失败残留/不完整，不可用**） | 186,844 | 2026-12-19T13:08:00 | `0514bfc849848409f6e8af5a2c7470bc11f27a5c9900d58759896f3bd4b53a9d` |
| `dist\Eureka Agent-1.0.0-a-x64-setup.__uninstaller.exe`（NSIS 中间/残留） | 164,705 | 2026-12-19T13:08:00 | `aa3d93e1b7a10f8fb992ff7e2c897ba1edf3517c79bec7e73e56eb7c12df1c43` |
| `dist\EurekaAgent-1.0.0-a-x64.nsis.7z`（打包载荷，非安装器） | 805,927,775 | 2026-12-19T13:07:58 | `f8acae24fa8f6e87fa15be36fe32379891accdbad4205699b6b9e0d047714783` |
| `dist\builder-debug.yml` | 18,013 | 2026-12-19T13:08:00 | `9f5c54a44a126e6d2e47e9425df0a68f7350d597a0ef569a663f90b680bae773` |
| `dist\win-unpacked\**`（2,307 files） | 2,420,539,820 | — | — |

- 实际命名使用空格：**`Eureka Agent-1.0.0-a-x64-setup.exe`**（不是 skill 初版预期的 `Eureka-Agent-...`）；但该文件因 makensis 失败只有 186KB（载荷 7z 已 805MB），**不是有效安装包**。
- 未清理 dist 或任何构建产物（遵指令保留）。

### 关键构建物

| 项 | 结果 |
|---|---|
| `out/main/index.js` | **已重建**：27,258,536 B，mtime 2026-12-19T13:04:31，sha256 `b3923e5ea04dc69deeb0ee1b10219dbc6dd266f5955f9fb9d54f594ae2288393`；含 `model_context_overflow` = **true** |
| `src/main/apiServer/generated/openapi-spec.json` | **前后 hash 不变**：`4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef`（mtime 变为 2026-12-19T13:04:26，内容一致） |
| `selection-hook.node`（及 pnpm 副本） | 未变：270,848 B，mtime 2026-09-11T13:55:29，sha256 `de79b2b0ae4935f1794aca91b7cab3e37947cdeb13e89e74c12b9b9628658b1c` |
| TUI `eureka-tui.exe` | 未变：2,949,632 B，mtime 2026-12-18T21:11:44，sha256 `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb`；staged `resources\eureka-tui\eureka-tui.exe` 同 hash |
| staged `resources/runtime` | 4,202 files / 1,810,450,231 B；manifest 12,174 B，mtime 2026-12-19T13:04:46，sha256 `561c3dc6fd521e58271d31fd47edf5701be5413a7d7f31990bf03263ecfb248e`；`generatedAt=2026-12-19T05:04:46.476Z` |
| `modulesMirror` | 20 模块 / 784 files / 30,336,406 B（manifest 内全部 20 目录列出；runtime/modules 下实际 20 个目录、784 files、30,336,406 B） |
| `provider_contract.json`（staged） | **被重新 staging 为 1380000**：sha256 `bd43c731b3b6527d968d844a8061f198409e9bb08af5a24fdf45966468f97a94`，`deepseek-flash.limit.context=1380000`（与源一致；**不满足指令期望的 1000000**，为 before-pack 从 `modules\模块i_EurekaProkaryon\contracts\provider_contract.json` 原样复制的后果） |

### 未执行/不可判定
- 未运行安装器、未做安装验收、未做干净机验证。
- 未修改任何源码/配置/锚点（含未修 `nsis-installer.nsh`、未改 provider_contract 源）。
- 无任何安装器闭合声明。

## 5. preflight（after，`preflight_after.txt`）

- 命令同上，rc=1，elapsed=0.87s
- **汇总：PASS=309 WARN=0 FAIL=2**
- 2 条 FAIL（均为「假定 dist 仍为空」的前置快照断言，构建后 dist 自然重新出现）：
  - `[FAIL] 旧 dist/win-unpacked 已归档（不存在）`
  - `[FAIL] 旧 dist/builder-debug.yml 已归档（不存在）`
- 这两条不代表新增产品源码缺陷，但说明 `packaging-preflight.js` 的这两条断言只对「打包前空 dist」状态成立，打包后复跑会因构建产物而红。

## 6. 残余与需上级/人类处置项

1. **阻断：NSIS 编译失败**（`nsis-installer.nsh:306` `${INSTALL_REGISTRY_KEY}` 未定义 → warning 6000 → treated as error）。需修复 NSIS include 后重跑打包；本叶无该文件写权。
2. **provider 契约种子回归**：源 `modules\模块i_EurekaProkaryon\contracts\provider_contract.json` 当前为 1380000（mtime 2026-12-19T01:24:03），导致 before-pack 重启 staging 后 staged 也变回 1380000，**违反 I-17 的 1000000 口径**。未手改，需有权支线确认修复源文件后重新打包。
3. **dist 残留**：`Eureka Agent-1.0.0-a-x64-setup.exe`（186,844 B）与 `.__uninstaller.exe`（164,705 B）为失败残留，**不是有效安装包**；按指令未删除。
4. `selection-hook.node` 在 `pnpm rebuild selection-hook` 后仍为 2026-09-11 旧文件（sha 未变）；该步骤实际走 `node-gyp-build` 且 Done，但未刷新二进制（如需确认是否需强制清理 rebuild 由上级裁定）。
5. preflight after 的 2 条 FAIL 来自「旧 dist 不存在」断言对构建后状态不适用。
6. 构建非致命警告：npm Unknown env config ×4、vite direct eval（@protobufjs/inquire）、node DEP0190、其他平台 sharp-libvips 依赖未在盘（排除项）。
7. 未做安装/干净机/首启验证。

## 7. 证据文件清单（本目录）

- `START_SNAPSHOT.txt` — 开工前状态快照
- `snapshot.py`
- `preflight_before.txt` — 打包前 preflight 全文
- `run_preflight.py`
- `pack.log` — `pnpm.cmd pack:win:x64` 完整合并输出（3,517 行）
- `pack_meta.json` — rc/timed_out/elapsed/start/end
- `run_pack.py`
- `postpack_evidence.json` / `postpack_evidence.txt` — 出包后取证
- `postpack_verify.py`
- `preflight_after.txt` — 打包后 preflight 全文
- `REPORT.md` — 本报告

---

# 第二轮重跑（2026-12-19，成功产出 setup）

> 首轮失败原因已由上游修复：`build/nsis-installer.nsh:25-29` 增加 `!ifndef INSTALL_REGISTRY_KEY / !define INSTALL_REGISTRY_KEY "Software\${APP_GUID}"` 兜底（preflight 新增断言）；源 `provider_contract.json` 恢复 1000000（sha256 `dee9a630…40155`）。本轮新建 `attempt2/` 证据子目录。

## R2-1. 归档首轮 dist（`attempt2/dist_archive_record.txt`）

- 移动前：`D:\eureka_agent\cherry-studio-v1.9\dist` 存在，2,311 files / 3,226,837,157 B，顶层 5 项（`Eureka Agent-1.0.0-a-x64-setup.exe` 186,844 B、`Eureka Agent-1.0.0-a-x64-setup.__uninstaller.exe` 164,705 B、`EurekaAgent-1.0.0-a-x64.nsis.7z` 805,927,775 B、`builder-debug.yml`、`win-unpacked`）。
- 移动：`os.rename` → `D:\eureka_agent\test_reports\packaging_run_20261218\attempt1_dist`（同盘移动，全部保留，2,311 files / 3,226,837,157 B）。
- 移动后：源 `dist` 不存在（`exists=false`）；随后以空 dist 重跑。

## R2-2. preflight before（`attempt2/preflight_before.txt`）

- `node scripts/packaging-preflight.js`（Python subprocess，cwd=`cherry-studio-v1.9`）
- rc=0，elapsed=1.27s
- **汇总：PASS=312 WARN=0 FAIL=0** ✅

## R2-3. 正式打包（`attempt2/pack.log` / `attempt2/pack_meta.json`）

- 命令与环境同首轮：`pnpm.cmd pack:win:x64`（Python Popen，no-window `0x08000000`，shell=False，cwd=`cherry-studio-v1.9`，timeout 1800s；`EUREKA_SPECTRUM_OFFSET`/`EUREKA_SKIP_RUNTIME_STAGE`/`EUREKA_INSTANCE_TAG` 均未设置）。
- 开始 2026-12-19T13:20:31 → 结束 2026-12-19T13:24:44；**rc=0**，timed_out=false，**elapsed=253.61s**，pack.log 3,406 行。
- 阶段：`generate:openapi` → `electron-vite build`（✓）→ `pnpm rebuild selection-hook`（`node-gyp-build` Done，`.node` 仍为 2026-09-11 旧件未刷新）→ before-pack staging PASS（12 模块 / 500 文件 / 11.15MB；镜像 20 模块 / 784 文件 / 30.34MB；4202 files / 1810.5MB；GNU bash 5.3.20；manifest 生成）→ `win-unpacked` → **NSIS 编译成功** → artifact rename。
- 末尾关键日志：`[artifact build completed] rename file D:\...\dist\Eureka Agent-1.0.0-a-x64-setup.exe to D:\...\dist\Eureka-Agent-1.0.0-a-x64-setup.exe`。
- 非致命警告：npm `Unknown env config` ×4；vite `[EVAL] Warning: Use of direct eval`（@protobufjs/inquire）；node DEP0190；`dependency not found on disk`（非 win32 sharp-libvips 包，排除项）。

## R2-4. 成功产物与取证（`attempt2/postpack_evidence.json` / `.txt`）

### dist 顶层（仅 3 项；无 nsis.7z/uninstaller 残留）

| 条目 | 类型/字节 | mtime | sha256 |
|---|---|---|---|
| `D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-a-x64-setup.exe` | 文件 / **806,499,899 B** | 2026-12-19T13:24:44 | `cad7a4c89a7f79ac79f9fefb0dd9c8502d060f718a2853554a0b2caeb9f640b6` |
| `D:\eureka_agent\cherry-studio-v1.9\dist\builder-debug.yml` | 文件 / 18,013 B | 2026-12-19T13:24:44 | `42dc7a15314c30aedc15609986b2abc7eb91cd64dc12367675cfb9f4e74943c2` |
| `D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked` | 目录 / **2,307 files / 2,420,540,233 B** | — | — |

- 最终 setup 文件名实际为 **`Eureka-Agent-1.0.0-a-x64-setup.exe`**（连字符形式，rename 后），806,499,899 B；**不再是 186KB 残留**。
- 对照首轮：attempt1 的 `win-unpacked` 为 2,307 files / 2,420,539,820 B；attempt2 为 2,307 files / 2,420,540,233 B；`app.asar` sha256 由 attempt1 `f1c623bc3d7360077899eb2d74d6d98e99c4ab2e8aa2bdd47d9a417f3631c863` 变为 `4383d7c0…3d4608`（**已替换为新构建**）。

### win-unpacked 关键核验

| 项 | 结果 |
|---|---|
| `resources\runtime\modules\模块i_EurekaProkaryon\contracts\provider_contract.json` | EXISTS，3,977 B，sha256 **`dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`**（与期望一致），`deepseek-flash.limit.context = 1000000` ✅；win-unpacked/resources 全树仅此 1 份 `provider_contract.json`（无其它副本） |
| `resources\eureka-tui\eureka-tui.exe` | EXISTS，2,949,632 B，sha256 **`571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb`**（与源/staged 一致）✅ |
| `resources\app.asar` | EXISTS，224,096,007 B，sha256 `4383d7c0184d3f91c6613c038ff61ba47e90671bcdee8c96289d54fb003d4608`；只读原始字节扫描含 **`model_context_overflow` = true** ✅ |
| `resources\runtime\modules\模块i_EurekaProkaryon\session\{execution,model_runner,provider_runner_pool}.py` | 三文件 source == staged == win-unpacked hash 全部相等：`execution.py` 477,280 B `c89d1ed929ff39be186321db7f8b7863c214cee22ef5bc79a090223faaaedb37`（标记 `last_prompt_tokens`/`MAX_AUTO_COMPACTION_PER_TURN`/`model_context_overflow` 均 true）；`model_runner.py` 82,789 B `1c96d50813419a068f813729e515babbf86dd5ccb879a3bfdb9dfe0f3cb23bbf`；`provider_runner_pool.py` 35,143 B `5f0a5331e1dc66359ae5a4c2da6ccee38feb46fa946cb19f2b9dec111894b6a1` ✅ |
| `resources\runtime\manifest.json` | 12,174 B，sha256 `0f7b466f57fd26757541188a1bb9eb1094151eb517511f773e5823387febd208`；`generatedAt=2026-12-19T05:20:59.500Z`；components 10 项；`modulesMirror` = 只读镜像 / 20 模块 / 784 文件 / 30,336,406 B（与 staged manifest 同 hash） |
| `resources\runtime\python\python313._pth` | 内容 `python313.zip\n.\nLib\\site-packages\n`（无绝对盘符）✅ |
| 关键运行时文件 | `python\python.exe`、`node\node.exe`、`git\cmd\git.exe`、`git\usr\bin\bash.exe`（= sh.exe 同 hash `3fdb5db6…acbef`）、`git\usr\bin\msys-2.0.dll`、`llama\{cpu,cuda,vulkan}\llama-server.exe`、模型 432,041,824 B、`bin\vc_redist.x64.exe` 25,635,768 B、`templates\eureka\{rules,skills,agents}`、模块17 两文件均在位 |
| `test_context_*.py` / 污染 | win-unpacked 与 staged resources 下命中 **0**；win-unpacked runtime 中 `__pycache__`=0、`.pyc/.pyo`=0 |
| `out/main/index.js` | 27,258,941 B，mtime 2026-12-19T13:20:38，sha256 `b4c46f99fecf00775c857141a6702705abc3b06affbe06f5f4464770d86468bf`；含 `model_context_overflow` = true |
| `src/main/apiServer/generated/openapi-spec.json` | 前后 sha256 均 `4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef`（未变） |
| `selection-hook.node` | 未变：270,848 B，mtime 2026-09-11T13:55:29，sha256 `de79b2b0…658b1c` |

### 观察 / 残余（未修改源码/配置）

1. **空目录 `runtime/git/tmp` 未随包**：staged `resources\runtime\git\tmp` 存在（空目录），但 `dist\win-unpacked\resources\runtime\git\` 下只有 `tmp` 缺失（`etc` 存在，含 13 项）；attempt1 同样缺失。推测 electron-builder extraResources 不保留空目录；需由上游决定运行期是否补建或随包放占位文件（本叶未改）。
2. **preflight after**（`attempt2/preflight_after.txt`，rc=1）：**PASS=310 WARN=0 FAIL=2**；2 条 FAIL 仍为 `旧 dist/win-unpacked 已归档（不存在）` 与 `旧 dist/builder-debug.yml 已归档（不存在）`（仅因打包后 dist 非空；与首轮同一断言，不是本轮新增缺陷）。
3. `selection-hook.node` 经 `pnpm rebuild selection-hook`（node-gyp-build）后仍未刷新（旧 mtime/sha）。
4. 未运行安装器、未做首启/干净机/asar 完整清单审计；不宣称安装或干净机闭合。
5. 未删除成功产物；`attempt1_dist` 保留原失败产物。

### attempt2 证据文件

- `attempt2/dist_archive_record.txt`
- `attempt2/preflight_before.txt`、`attempt2/preflight_after.txt`
- `attempt2/pack.log`（3,406 行）、`attempt2/pack_meta.json`
- `attempt2/postpack_evidence.json`、`attempt2/postpack_evidence.txt`
- 脚本：`attempt2_archive_dist.py`、`attempt2_run_pack.py`、`attempt2_postpack.py`（根证据目录）

---

# 第三轮最终重跑（2026-12-19，修复 `git/tmp` 空目录丢弃后成功）

> 上游已在 `scripts/before-pack.js:1043-1047` 写入 `git/tmp/KEEP.txt` 占位（`node --check` rc=0）；本轮将第二轮成功 dist 先整体备份，再从空 dist 重跑，确认 `KEEP.txt` 随包并产出最终安装包。

## R3-1. 备份第二轮成功 dist（`attempt3/dist_archive_record.txt`）

- 移动前：`D:\eureka_agent\cherry-studio-v1.9\dist` 存在，2,309 files / 3,227,058,145 B，顶层 `Eureka-Agent-1.0.0-a-x64-setup.exe`、`builder-debug.yml`、`win-unpacked`。
- `os.rename` → `D:\eureka_agent\test_reports\packaging_run_20261218\attempt2_dist_success`（同盘，全部保留）。
- 移动后：源 `dist` 不存在；随后空 dist 重跑。

## R3-2. preflight before（`attempt3/preflight_before.txt`）

- `node scripts/packaging-preflight.js`（Python subprocess），rc=0
- **汇总：PASS=312 WARN=0 FAIL=0** ✅

## R3-3. 正式重跑（`attempt3/pack.log` / `attempt3/pack_meta.json`）

- `pnpm.cmd pack:win:x64`（Python Popen，no-window `0x08000000`，shell=False，cwd=`cherry-studio-v1.9`，timeout 1800s；三个 EUREKA 环境变量均未设置）
- 开始 2026-12-19T13:30:36 → 结束 2026-12-19T13:34:59；**rc=0**，timed_out=false，**elapsed=262.40s**（pack.log 共 3,407 行）。
- staging：`runtime bundle 校验通过`；`runtime bundle 总体积（暂存态）: 4203 files / 1810.5MB`（较第二轮 +1 文件 = KEEP.txt）；无 `git/tmp` 缺失错误，错误扫描（`⨯`/`ERR_`/`failedTask`/`Error output`/`ELIFECYCLE`/`warning 6000`）命中 **0**。
- 末尾日志确认 artifact rename：`dist\Eureka Agent-1.0.0-a-x64-setup.exe` → `dist\Eureka-Agent-1.0.0-a-x64-setup.exe`。
- 非致命警告同前（npm Unknown env ×4；vite direct eval；DEP0190；非 win 平台 sharp-libvips 依赖不在盘）。

## R3-4. 最终产物与取证（`attempt3/postpack_evidence.json` / `.txt`）

### dist 顶层（仅 3 项；无残留）

| 条目 | 类型/字节 | mtime | sha256 |
|---|---|---|---|
| `D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-a-x64-setup.exe` | 文件 / **806,492,200 B** | 2026-12-19T13:34:59 | `e2035d0accacbcaf3f7391c321c1dc9164d05685abc05704b0703928ed119760` |
| `D:\eureka_agent\cherry-studio-v1.9\dist\builder-debug.yml` | 文件 / 18,013 B | 2026-12-19T13:34:59 | `b085eb75667f38b2ae4a761ae45f75268452d4fd2ecd08e273dbe523aff4c99a` |
| `D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked` | 目录 / **2,308 files / 2,420,539,853 B** | — | — |

- 对照：attempt2 为 2,307 files / 2,420,540,233 B（少 KEEP.txt）；attempt3 = +1 文件（`git\tmp\KEEP.txt`）。`app.asar` sha256 由 attempt2 `4383d7c0…` 变为 `cef3f21c…`（新构建替换）。
- dist 总计 2,310 files / 3,227,050,066 B。

### KEEP.txt（关键新验证）

| 项 | 结果 |
|---|---|
| `dist\win-unpacked\resources\runtime\git\tmp` | **目录存在**（`tmp_entries = ['KEEP.txt']`；`win-unpacked\resources\runtime\git` 条目现含 `tmp`）✅ |
| `dist\win-unpacked\resources\runtime\git\tmp\KEEP.txt` | EXISTS，**47 B**，mtime 2026-12-19T13:31:03，sha256 **`2281ce5679fb86301bc4d611d3e464d5cadb7a73d1c02c6db34bd344e4a7f373`**，内容 `MSYS/Git Bash /tmp 目录占位，请勿删除\n` |
| staged `cherry-studio-v1.9\resources\runtime\git\tmp\KEEP.txt` | EXISTS，47 B，sha256 同上，`win_keep_matches_staged = true` ✅ |
| pack.log | 无 `git/tmp` 缺失错误；错误扫描命中 0；staging 总文件 4203（+1）✅ |

### win-unpacked 复核

| 项 | 结果 |
|---|---|
| `resources\runtime\modules\模块i_EurekaProkaryon\contracts\provider_contract.json` | sha256 `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`，`deepseek-flash.limit.context = 1000000`；全树仅此 1 份 ✅ |
| `resources\eureka-tui\eureka-tui.exe` | 2,949,632 B，sha256 `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb`（源/staged/win 同 hash）✅ |
| `resources\app.asar` | 224,095,580 B，sha256 `cef3f21ccedb7e325db9db530070e46917a505837b508fed444d7ab49ed2cd68`；原始字节只读扫描含 `model_context_overflow` = true（另含 `EUREKA_SPAWN_UNSUPPORTED_PACKAGED` = true）✅ |
| session 三文件（源/staged/win-unpacked 三处同 hash） | `execution.py` 477,280 B `c89d1ed929ff39be186321db7f8b7863c214cee22ef5bc79a090223faaaedb37`（三项标记 `last_prompt_tokens`/`MAX_AUTO_COMPACTION_PER_TURN`/`model_context_overflow` 全 true）；`model_runner.py` 82,789 B `1c96d508…3bbf`；`provider_runner_pool.py` 35,143 B `5f0a5331…b6a1` ✅ |
| `out/main/index.js` | 27,258,500 B，mtime 2026-12-19T13:30:44，sha256 `75ab954882ef3d7f40bc2617b44ed5e330643ee25032fad4c684d3e271f62239`；含 `model_context_overflow` = true ✅ |
| `openapi-spec.json` | 前后 sha256 均 `4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef`（未变）✅ |
| `test_context_*.py` / 污染 | 命中 0；win-unpacked runtime `__pycache__`=0、`.pyc/.pyo`=0 ✅ |
| 关键件在位 | `python\python.exe`、`node\node.exe`、`git\cmd\git.exe`、`git\usr\bin\bash.exe`（2,449,886 B，与 sh.exe 同 hash `3fdb5db6…acbef`，只读确认存在，未运行）、`git\usr\bin\msys-2.0.dll`、`llama\{cpu,cuda,vulkan}\llama-server.exe`、模型 432,041,824 B、`vc_redist.x64.exe` 25,635,768 B、`templates\eureka\{rules,skills,agents}`、模块17 两文件均在位 ✅ |
| `python313._pth` | `python313.zip` / `.` / `Lib\site-packages`（无盘符）✅ |
| manifest / modulesMirror | win manifest 12,174 B，sha256 `f87057018f3b94f78db39e965fbd5b115aaefe436318ed805cf1c4ea9ed006cd`（与 staged 同 hash），`generatedAt=2026-12-19T05:31:06.897Z`；`modulesMirror` = 20 模块 / 784 文件 / 30,336,406 B；components 10 项 ✅ |

## R3-5. 残余/说明

1. 未运行安装器、未启动 dev、未做首启/干净机/完整 asar 清单审计；不宣称安装或干净机闭合。
2. `selection-hook.node` 经 `pnpm rebuild selection-hook` 后仍为 2026-09-11 旧文件/hash（未刷新，同前轮）。
3. `attempt3/preflight_after.txt` 未要求；如复跑 preflight 仍会因「旧 dist 已归档（不存在）」两条断言在非空 dist 下报 2 FAIL（预期性质，非新缺陷）。
4. 成功产物保留原位 `dist/`；`attempt1_dist` 与 `attempt2_dist_success` 两个备份保留。

### attempt3 证据文件

- `attempt3/dist_archive_record.txt`
- `attempt3/preflight_before.txt`
- `attempt3/pack.log`、`attempt3/pack_meta.json`
- `attempt3/postpack_evidence.json`、`attempt3/postpack_evidence.txt`
- 脚本：`attempt3_archive_dist.py`、`attempt3_run_pack.py`、`attempt3_postpack.py`（根证据目录）
