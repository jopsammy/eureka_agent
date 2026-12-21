# 2026-12-18 打包前准备产出 — 独立复核报告

- 复核角色：独立复核叶（general，只读；写面仅 `test_reports/packaging_prep_20261218/independent_verify/**`）
- 复核时间：2026-12-18（复核命令经 Python subprocess 调 node；未运行 electron-builder / makensis 完整构建 / 安装器 / 重建 / 杀进程）
- 结论：**PASS**（针对 4 项待核事实与文档所称 prep 产出，独立复算未发现虚报或实质不一致；真打包相关未执行项如实属残余阻塞/人类窗口，不构成本轮 prep 事实的 FAIL）

## 0. 复核产物（本目录）

- `verify.py`：独立复核脚本（只读盘点/哈希/解析/端口与进程只读检查）
- `verify_result.json`：逐项实测结果
- `preflight_rerun.txt`：本次独立重跑 `scripts/packaging-preflight.js` 原始输出
- `REPORT.md`：本报告

## 1. 预检重跑（核心项）

- 命令：Python subprocess → `C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe scripts/packaging-preflight.js`，cwd=`D:\eureka_agent\cherry-studio-v1.9`，timeout=240s。
- 实测：`rc=0`，`timed_out=false`，耗时 2.0s，stdout 28600 bytes，stderr 0 bytes。
- 汇总行：`汇总: PASS=306 WARN=0 FAIL=0`；输出中 `[PASS]` 行计数=306，`[FAIL]`=0，`[WARN]`=0。
- 与证据 `hygiene_fix/preflight_after.txt`（`PASS=306 WARN=0 FAIL=0`）一致；与文档 `20261218_模块0_打包内容卫生修复.md` 一致。
- 未独立重算“修复前基线 281 / 新增 25 条”：`scripts/packaging-preflight.js` 在 cherry git 为未跟踪文件（`??`），无历史版本可 diff；当前 306 条全 PASS 已实测确认。

## 2. Staging 产物独立抽查

### 2.1 数量与关键路径

| 项 | 实测 | 与证据/文档 |
|---|---|---|
| `resources/runtime` 总文件/字节 | **4202 files / 1,810,403,960 bytes** | 一致（summary.json / verify_report / 文档） |
| 顶层分布 | `.`(manifest.json) 1/12171；bin 1/25635768；git 333/130678807；llama 158/1051113815；models 1/432041824；modules 784/30290138；node 2174/103255168；public 92/1071311；python 533/34694883；templates 125/1610075 | 与 summary.json 逐项一致（summary 将根 manifest.json 单列；本脚本记在 `.`，同一文件） |
| `git/usr/bin/bash.exe` sha256 | `3FDB5DB63B4182AE86A531FDCD26493DC3DF92577C1F09A47BCF7A3F804ACBEF` | 一致 |
| `git/usr/bin/sh.exe` sha256 | 同上，**bash==sh 相等=true**（均 2,449,886 B） | 一致 |
| `resources/eureka-tui/eureka-tui.exe` | sha256 `009D6DBB78195FF5FFF3F02521D64FB9946848B56564665860C34F39FE96C75B`，2,937,344 B | 与 `modules/模块16_TUI终端面/target/release/eureka-tui.exe` 完全一致（hash_equal=true, size_equal=true） |
| 模型 `models/qwen2.5-0.5b-instruct-q3_k_m.gguf` | **432,041,824 B**；sha256 `590D2479D401DB206FE12A4562294D2DE6211E06338A6E34FBAD64B32F1469D0` | 与 manifest.model 一致 |
| `manifest.json` | 12,171 B，合法 JSON；schemaVersion=`1.0.0`，platform=`win32-x64`，backends=cpu/cuda/vulkan(staged=true)，llamaCppRelease=`b12921`；components 含 python/node/git/llama/models/templates/modules/public/vc_redist/tui；`components.tui` 内容与 TUI hash 一致 | 一致 |
| manifest `modulesMirror` | moduleCount=20 / totalFiles=784 / totalBytes=30,290,138；`modulesMirror.modules[].name` 20 项与实际 `runtime/modules` 20 个目录集合完全相等；实测镜像 784 files / 30,290,138 B | 一致（注：原始 manifest 用 `modules` 数组，`summary.json` 的 `moduleNames` 为证据脚本派生的平铺列表，非矛盾） |
| `python/python313._pth` | 37 B；行=`python313.zip` / `.` / `Lib\site-packages`；无盘符绝对路径、无 `D:`、无 tmp 路径 | 一致 |
| templates agents 5 件 | `Geass/prompt.md`(5540)、`Homura/prompt.md`(8951)、`GN-004/prompt.md`(10179)、`lelouch-a.md`(2642)、`schneizel-b.md`(2618) 全部存在且非空 | 一致 |
| python import yaml/pydantic | 用 staged `python/python.exe`（`PYTHONDONTWRITEBYTECODE=1`）实测 `rc=0`：`3.13.5 ...` / `6.0.3 2.13.4` | 一致 |
| staged `bash.exe --version` | rc=0，`GNU bash, version 5.3.20(1)-release (x86_64-pc-cygwin)` | 一致 |
| 模块13 `ui/data` 在 staged runtime | 存在，**8 files / 317,017 B**（real_snapshot.json、relations_demo.json、snapshot.json、repos/* 5 件） | 与文档一致（未被误删） |
| 模块13 镜像整体 | 93 files / 1,982,050 B | 与 manifest/summary 一致 |

### 2.2 禁入/清单扫描（独立全树遍历）

- `__pycache__` 目录=0；`*.pyc`=0；`X6-eureka-packaging-intent`=0；`*.db/.db-wal/.db-shm/.sqlite`=0；`out-offset`=0；`test_reports`=0。
- `tests` 目录=4，且仅为 Python 第三方 vendored 包：`python/Lib/site-packages/{certifi,jsonschema,jsonschema_specifications,referencing}/tests`。
- 白名单 data 存在：`modules/模块3_控制面闸门/data/capability_semantics.projection.json`=true；`modules/模块14_崔判官系统/cui/f1/snapshots/cold_start_v2.json`=true。

### 2.3 Staging 证据日志一致性

- `staging/summary.json` 的 total 与实测一致；`verify_report.txt` 含 `runtime total: 4202 files / 1810403960 bytes`、`modulesMirror.moduleCount=20 totalFiles=784 totalBytes=30290138`、forbidden counts（0/0/0/4 tests）与 TUI hash，均与实测/证据一致。
- `before_pack.stdout.log` 存在，含 `runtime bundle 校验通过`、`4202 files / 1810.4MB`、`Staged eureka-tui binary`、`RUNNER_OK elapsedMs=19096`；stderr=0 bytes；`node_runner_result.json` ok=true / elapsedMs=19096 / mirror 20-784-30290138 / violations=[]。
- 微小观察（非不一致）：`before_pack_run.json` 记录 `stdout_bytes=4026`，磁盘日志文件大小 4080 B——差 54 B 恰为 54 处 CRLF 换行转换（去掉 `\r` 后为 4026），非内容差异。
- 文档列出的 staging 证据文件（含 `before_pack_run.json`）均实际存在。

## 3. NSIS / 工具链缓存独立核验

- 缓存路径存在：
  - `C:\Users\jopsa\AppData\Local\electron-builder\Cache\nsis\nsis-3.0.4.1-nsis-3.0.4.1`（343 files / 7,280,179 B）
  - `...\Cache\nsis\nsis-resources-3.4.1-nsis-resources-3.4.1`（22 files / 2,998,788 B）
- `Bin\makensis.exe /VERSION` 实测 `rc=0`，stdout=`v3.04`。
- 关键文件：`Bin/makensis.exe`、`Bin/zlib1.dll`、`elevate.exe` 存在；`Plugins/x86-unicode` 16 个 DLL；`nsis-resources/plugins/{x86-unicode,x86-ansi,x64-unicode}/nsis7z.dll` 均存在。
- 两个 7z 独立计算 sha512(base64)：
  - `nsis-3.0.4.1.7z`（1,287,512 B）→ `VKMiizYdmNdJOWpRGz4trl4lD++BvYP2irAXpMilheUP0pc93iKlWAoP843Vlraj8YG19CVn0j+dCo/hURz9+Q==`
  - `nsis-resources-3.4.1.7z`（730,800 B）→ `Dqd6g+2buwwvoG1Vyf6BHR1b+25QMmPcwZx40atOT57gH27rkjOei1L0JTldxZu4NFoEmW4kJgZ3DlSWVON3+Q==`
  - 二者与 `toolchain/summary.json` / `nsis_checksum_verify.json` 一致，且与 `app-builder-lib@26.8.1/out/targets/nsis/nsisUtil.js` 第 35、51 行 `getBinFromUrl(...)` 第 3 参数常量**逐字一致**（直接读取源码核对）。
- Electron：`package.json` devDependencies electron=`41.2.1`、electron-builder=`26.8.1`；`node_modules/electron/package.json` version=`41.2.1`；`node_modules/electron/dist/electron.exe` 存在（222,962,176 B），`electron.exe --version` → `v41.2.1` rc=0；缓存 `C:\Users\jopsa\AppData\Local\electron\Cache\electron-v41.2.1-win32-x64.zip` 存在（142,577,070 B），zip 75 项含 `electron.exe` 与 `version`。
- 工具链证据 `toolchain/summary.json` / `preflight_result.json` / `logs/*.log`：electron-builder 26.8.1、electron-vite 5.0.0、tsx 4.21.0、pnpm 10.27.0、node v24.18.0、`pnpm openapi:check` rc=0 且日志含 `openapi:check passed`；watch 文件前后 hash 不变（evidence 记录）。**本轮未重跑这些版本/openapi 命令**（任务只要求复核缓存/版本/checksum/Electron 存在性；已核对证据日志存在且内容与 summary 一致）。

## 4. 内容卫生修复独立核验

- `electron-builder.yml`：独立 node `yaml` 解析成功（rc=0），appId=`com.eurekaagent.app`、productName=`Eureka Agent`、files 条目数=70；`hasTesseractExclude=false`（无任何 `tesseract.js-core` / `tesseract-core-lstm` / `tesseract-core-simd-lstm` 排除）；三条临时排除 `!electron.vite.config.*.mjs`、`!_tmp_*`、`!opt_env.json` 均存在；root manifest check 与 `hygiene_fix/verify_after.json` 一致。
- `tesseract.js-core@6.1.2` 包存在（`node_modules/.pnpm/tesseract.js-core@6.1.2/node_modules/tesseract.js-core`）；原被排除的 9 个核心文件（`tesseract-core{,-lstm,-simd-lstm}.{js,wasm,wasm.js}`）全部实际存在；preflight 断言的 7 个文件尺寸亦与输出一致（如 simd-lstm.wasm 2,871,377 B）。包内共 16 个文件。
- Cherry 根杂散：`0`、`opt_env.json`、`_tmp_e51_o2_verify.mts`、`electron.vite.config.*.mjs`、两条扭曲名残留均**不在** Cherry 根；`quarantine/cherry-root-stray/` 恰有 6 个文件，逐个重算 sha256/size 与 `hygiene_fix/moves.json` **全部一致**（未删除）。
- `dist/`：实际存在且 entries=[]（空）；`quarantine/dist_20261126/` 含 `win-unpacked`（实测 267 files / 822,656,554 B）与 `builder-debug.yml`（10,744 B，sha256 `6879DA86984643C02EFE403FDA6BFF764117E9481EB0D92446D5544E96709AF0`），均与 `moves.json` 一致；Cherry 根与 dist 无 setup/installer `.exe` 产物。
- 模块13 `ui/data`：源码与 staged runtime 均存在（staged 8 files / 317,017 B），未被本次修复删除或排除。

## 5. 漂移与残余阻塞核验

- 源码/配置漂移：Cherry 仓在 prep 窗口（≥2026-12-18 15:50）内被修改的非排除文件仅 2 个：`electron-builder.yml`（16:18:11）与 `scripts/packaging-preflight.js`（16:18:23，git 未跟踪新文件）；`src/**` 今日改动均发生在 00:27–03:56（早于 prep，属此前工作；非本次 prep 引入）；`public/**`、`.opencode/rules/**`、`.eureka/specs/**`、`.eureka/rules/**` 该窗口 0 改动；`modules/` 非 data 源文件该窗口 0 改动（data/ 下变动为运行中 dev 栈状态）。
- `.trae/documents/` 该窗口新增/更新 4 份：3 份目标文档 + `20261218_模块0_打包输入一致性核查.md`（16:14:53）。
- `pnpm rebuild selection-hook` 未执行佐证：`node_modules/selection-hook/build/Release/selection-hook.node` mtime 仍为 2026-09-11 13:55:29（未重建）；证据 summary 的 `NOT_RUN_BY_DESIGN` 与实际一致。
- 运行窗口实况：端口 `127.0.0.1:23336` 与 `127.0.0.1:8770` 均处于监听（open）；进程快照 electron.exe=14、node.exe=3（与声称“运行中 dev 栈/14 electron+3 node”一致）。
- 签名 env：`WIN_SIGN` / `CHERRY_CERT` / `CSC_LINK` / `CSC_KEY_PASSWORD` 均未设置（false）→ 现状为 unsigned no-op，与声称一致。
- 未发现虚报项；仅记录两点非阻断说明：
  1. 修复前 preflight 基线 281 未独立复现（因 `scripts/packaging-preflight.js` 未纳入 git）；
  2. `toolchain/summary.json` 中旧 `dist` 记录（存在）是 hygiene 归档之前的时点快照，与 hygiene 后 `dist/` 空不矛盾（时序不同）。

## 6. 未验证 / 残余（如实保留）

- 未运行 electron-builder / makensis 完整安装器编译 / 安装器执行 / asar 解包审计 / 真机测试 / 真实 OCR（`tesseract.js` OEM.LSTM_ONLY）端到端；真实安装包未产出（与四份文档“未验证项/未执行”口径一致）。
- 未运行 `pnpm rebuild selection-hook`（需人工窗口先停止/协调 dev 栈与共享核/桥；当前 23336/8770 仍监听、14 electron + 3 node 在跑）。
- 未重新执行 staging 的 `before-pack` 运行本身（本轮只复核 staged 产物与证据一致性）。
- 未独立重跑工具链版本命令与 `pnpm openapi:check`（仅核对证据结果/日志与文件一致性）。
- 残余风险（非本轮 prep 失败）：真打包前必须完成 dev 栈停/协调 → `pnpm rebuild selection-hook` → 再真实构建；`Cache\winCodeSign` 存在 24 个数字重复目录/7z（719.38MB，既有缓存卫生项）；无签名环境变量（出包为未签名，需人类决定）。
