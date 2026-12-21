# 1-01a · build_log（本轮授权 build window 实测）

> 叶 F702 面-A · run=`20261124T_faceA_build01` · 人类 2026-11-24 授权「一轮超墙 build window（仅本轮）」
> 所有命令经代码级 watchdog（`tools/run_build_watchdog.py`：spawn 前资源门 avail≥8192MB、1800s 硬时间墙、进程树 RSS 采样、finally 精确按 PID 树清理）。
> **未改 `cherry-studio-v1.9/` 任何源文件**；构建产物落 `out/`、`dist/`（生成目录，非源）。

---

## 零、环境预检（spawn 前）

| 项 | 结果 |
|---|---|
| `node_modules/.bin` 是否含 electron-builder / electron-vite / dotenv / tsgo / tsx | **有**（共 135 个 bin；`electron-builder.CMD`/`electron-vite.CMD`/`dotenv.CMD`/`tsgo.CMD`/`tsx.CMD` 均在） |
| `.env` | **MISSING**（dotenv-cli 无 `.env` 仍 rc=0 且正常执行被包裹命令——已实测） |
| `src/main/apiServer/generated/openapi-spec.json` | EXISTS（已生成过） |
| `out/`（构建前） | MISSING |
| `electron-builder.yml` target/arch（只读，未改） | `win.target = nsis + portable`；arch 由脚本 `--x64`（本轮走 `--dir` 默认当前平台 x64） |
| node / npm | v24.18.0 / 11.16.0 |
| 系统 avail（spawn 前） | ≈18250MB（≥8192MB 门，满足） |

---

## 一、Run #1 —— 规范脚本 `npm run build:unpack`（`dotenv npm run build && electron-builder --dir`）

- 命令原文：`npm run build:unpack`
- watchdog 结果：`evidence/build_unpack.result.json`
  - **rc = 1**，verdict = **FAILED**，timed_out = false
  - **实际总时长 = 12.1 s**，**峰值 RSS = 2540.2 MB**，avail_start 18250.7 MB → avail_end 18184.2 MB
- 日志：`evidence/build_unpack.log`
- **失败点（真实）**：`typecheck:web`（`tsgo --noEmit -p tsconfig.web.json`）报 **TS6133**：
  ```
  ../modules/模块12_集群树可视化/src/view/ClusterTreeNode.tsx(41,3):
  error TS6133: 'canTerminateLifecycle' is declared but its value is never read.
  [web] npm run typecheck:web exited with code 2
  ```
  - `typecheck:node` = code 0；`aicore` typecheck = code 0；**仅 web typecheck 因 module12 源缺陷 red**。
  - 该缺陷属 eureka 模块12（renderer alias `@eureka/cluster-tree` 消费其 `src`）**既有问题**，**不在本叶写面**（本叶禁改 cherry/modules 源），故**不修**，如实登记为 build gate 阻塞。
- 结论：**规范构建门 = FAILED（typecheck:web / module12 TS6133）**，`build:unpack` 未产出安装目录。

> 说明：`generate:openapi` 与 `typecheck:node`/`aicore` 均通过；`electron-vite build` 在本次链中未被执行（typecheck 先红短路）。

---

## 二、Run #2 —— 最小产物路径 `electron-vite build && electron-builder --dir`（跳过 typecheck 门）

> 依据人类「若必须先 electron.vite build，按 package.json 实有脚本走」：`electron-vite` 为 `build` 脚本内显式调用的真实工具（非臆造名）；此 run **仅用于取得可复现产物基线**，**明确标注「typecheck 门绕过」，不冒充规范门已绿**。

- 命令原文：`.\node_modules\.bin\electron-vite.CMD build && .\node_modules\.bin\electron-builder.CMD --dir`
- watchdog 结果：`evidence/build_artifact.result.json`
  - **rc = 1**，verdict = **FAILED**，timed_out = false
  - **实际总时长 = 50.3 s**，**峰值 RSS = 3582.6 MB**，avail 18181.8 → 17770.5 MB（全程 ≫ 8192 门，无告警）
- 日志：`evidence/build_artifact.log`
- **阶段结果（真实）**：
  1. `electron-vite build` = **SUCCESS**（日志 `built in 9.02s`）→ 产出 `out/{main,preload,renderer,proxy}`（**3001 文件 / 114,934,803 字节**）。
  2. `electron-builder --dir` = **FAILED** 于原生模块 rebuild：
     ```
     @electron/rebuild electronVersion=41.2.1 arch=x64 buildFromSource=false
     gyp: deps\winpty\src\winpty.gyp not found (.../@homebridge/node-pty-prebuilt-multiarch)
     Error: `gyp` failed with exit code: 1
     node-gyp failed to rebuild '@homebridge/node-pty-prebuilt-multiarch'
     ```
  - 另：`rtk` 二进制下载失败（`https://github.com/rtk-ai/rtk/releases/download/v0.30.1/rtk-x86_64-pc-windows-msvc.zip`，connection reset/timeout）——**non-fatal**，沿用仓内既有 `resources/binaries/win32-x64/rtk.exe`。
- 结论：bundle（`out/`）产出成功；`dist/win-unpacked` 因 node-pty 原生 rebuild 失败而未产出。

---

## 三、Run #3 —— `electron-builder --dir -c.npmRebuild=false`（跳过不必要 rebuild）

> 依据：`electron-builder.yml` 第 83-85 行项目自述 node-pty 为 **N-API ABI 中立、Electron 免 rebuild**；即 rebuild 本身非必需。此 run 以 electron-builder 官方配置覆盖 `npmRebuild=false` 跳过该步，**未改 yml 文件**。

- 命令原文：`.\node_modules\.bin\electron-builder.CMD --dir -c.npmRebuild=false`
- watchdog 结果：`evidence/build_pack_norebuild.result.json`
  - **rc = 0**，verdict = **COMPLETED**，timed_out = false
  - **实际总时长 = 158.7 s**，**峰值 RSS = 913.0 MB**，avail 17860.9 → 17508.9 MB
- 日志：`evidence/build_pack_norebuild.log`
- 关键行：
  ```
  skipped dependencies rebuild  reason=npmRebuild is set to false
  packaging  platform=win32 arch=x64 electron=41.2.1 appOutDir=dist\win-unpacked
  dependency not found on disk  dependencies=[<跨平台可选包：darwin/linux/arm64 + pump@3.0.3>]
  signing with signtool.exe  path=dist\win-unpacked\Eureka Agent.exe   (→ WIN_SIGN 未置，钩子 no-op，实际未签)
  ```
- **产出（真实）**：`dist/win-unpacked/` = **267 文件 / 764,008,107 字节**，含 `Eureka Agent.exe`（222,939,136 字节）。
- 注意（诚实登记）：
  - `skipped dependencies rebuild` 意味 node-pty 等原生件**沿用 node_modules 现有二进制**（未按 Electron ABI 重建）；本机 dev 环境可接受，**干净机 ABI 正确性 = 1-01g/cleanroom 域**，本轮不判。
  - `dependency not found on disk` 列出跨平台可选包（darwin/linux/arm64）**属 win-x64 构建的正常排除**；但含 `pump@3.0.3`——**存疑项，如实登记**（打包 rc=0，未中断）。
  - `signing with signtool.exe` 行 = electron-builder 调用 sign 钩子；因 `WIN_SIGN` 未置，`win-sign.js` 早退 **no-op** → 产物**实际未签名**（1-01e 盘点已证：NotSigned=19 / UnknownError=56 / Valid=6 第三方预签）。

---

## 四、时长 / 资源汇总（本轮 = 一次授权 window）

| Run | 命令 | rc | 时长(s) | 峰值RSS(MB) | avail起→止(MB) | verdict |
|---|---|---|---|---|---|---|
| #1 | `npm run build:unpack` | 1 | 12.1 | 2540.2 | 18250.7→18184.2 | FAILED(typecheck:web) |
| #2 | `electron-vite build && electron-builder --dir` | 1 | 50.3 | 3582.6 | 18181.8→17770.5 | FAILED(node-pty rebuild) |
| #3 | `electron-builder --dir -c.npmRebuild=false` | 0 | 158.7 | 913.0 | 17860.9→17508.9 | COMPLETED |

- 本轮累计 wall ≈ **221.1 s**；**单 run 均 <300s**，1800s 硬墙**未触发**；人类授权的「超墙」窗口实际**未被消耗到 300s 以上**（如实记录，不虚报用满）。
- 资源门：全程 avail ≥ 17.5GB（≫ 8192MB 硬门）；峰值 RSS 3582.6MB << 1GB×N 无越界告警（构建属合法多进程）。
- 清理：三 run 均由 watchdog `finally` 按自身 PID 树精确清理（`_kill_tree`：recursive children terminate→8s→kill + 根 terminate），**未按进程名**，**未留后台构建进程**。

---

## 五、网络依赖项与来源（实测）

| 依赖 | 来源/触发 | 本轮结果 |
|---|---|---|
| Electron 41.2.1 运行时 | `electronDownload.mirror = https://npmmirror.com/mirrors/electron/` | 未观察到下载（已缓存），`packaging electron=41.2.1` 成功 |
| rtk 二进制 | `https://github.com/rtk-ai/rtk/releases/download/v0.30.1/rtk-x86_64-pc-windows-msvc.zip`（`scripts/download-rtk-binaries.js`，before-pack 调用，**non-fatal**） | **下载失败**（github 443 reset/timeout），沿用仓内既有 `rtk.exe` |
| node-gyp / @electron/rebuild | 本地（node_modules 内），无网络 | Run#2 因缺 `winpty.gyp` 失败；Run#3 跳过 |
| winCodeSign / nsis 工具 | electron-builder 缓存 | 未观察到下载（`--dir` 不产 NSIS installer，未触发 nsis 打包工具） |

> 结论：本轮产物不依赖任何**新**网络下载成功（除 rtk 失败但不阻断）；electron 已缓存。

---

## 六、未改源声明（含一处必须披露的脚本副作用）

- 本叶**未手改** `cherry-studio-v1.9/` 源、`modules/**` 源、`public/**`。
- 产物落生成目录：`cherry-studio-v1.9/out/**`、`cherry-studio-v1.9/dist/**`（role=`artifact`；源目录不参与产物 sha256）。生成目录**未清理**（保留供复现基线/签名）；回滚可整删 `out/`、`dist/`（无源影响）。
- **⚠️ 必须披露的副作用（非手改，属规范脚本行为）**：Run#1 `npm run build:unpack` 的规范链内含 `generate:openapi`：
  ```
  > tsx scripts/generate-openapi-spec.ts && biome format --write src/main/apiServer/generated/openapi-spec.json
  ... Formatted 1 file in 11ms. Fixed 1 file.
  ```
  即 **`cherry-studio-v1.9/src/main/apiServer/generated/openapi-spec.json` 被脚本重新生成并由 biome 重写格式**（日志实证 "Fixed 1 file"）。该文件是**由代码派生的生成物**（非手写源），且部分内容是 main API 契约投影；但因其位于 `src/` 下，**按「不改源」纪律须显式上报**，不静默。
  - 本工作区 `git` 未跟踪 `cherry-studio-v1.9/`（整树 `??`），**无提交基线可 diff/回滚**；该文件为确定性生成（由脚本从代码重生成），但格式归一可能改变字节。
  - **处置建议（闸门 G-2c）**：人类确认「接受重生成形态」或「提供原基线以恢复」；本叶不擅自二次改它（再改反而是手改源）。
