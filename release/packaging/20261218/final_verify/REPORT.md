# 最终打包产物独立复核报告（attempt3）

- 复核角色：独立复核叶（`general`，非构建/修复实现者）
- 复核对象：`D:\eureka_agent\cherry-studio-v1.9\dist\`（第三轮 `pnpm pack:win:x64` 最终产物）与 `D:\eureka_agent\test_reports\packaging_run_20261218\attempt3\` 证据
- 执行约束：仅只读检查；未修改源码/配置/dist/resources/out，未启动或停止进程，未运行安装器/构建；仅在 `test_reports\packaging_run_20261218\final_verify\` 写报告与复算证据
- 复核方法：独立重算文件大小、mtime、SHA-256、PE magic、VersionInfo、JSON 字段、日志模式匹配与原始字节扫描，不预信任何回报
- **结论：通过**（针对最终产物与证据复算；未发现题列阻断项。存在 1 项非阻断观察与未验证项，见 §4/§5）

---

## 1. `dist` 顶层与 setup 产物

### 1.1 顶层条目

`dist` 顶层实际仅有 3 项，无多余失败中间残留（无空格版 setup、无 186KB 残留、无旧 attempt 产物）：

| 条目 | 类型 | 字节数 | mtime（本地） |
|---|---|---:|---|
| `builder-debug.yml` | file | 18,013 | 2026-12-19T13:34:59 |
| `Eureka-Agent-1.0.0-a-x64-setup.exe` | file | 806,492,200 | 2026-12-19T13:34:59 |
| `win-unpacked` | dir | — | 2026-12-19T13:32:05 |

### 1.2 setup 文件复算

| 检查项 | 实测结果 | 判定 |
|---|---|---|
| 文件名 | `Eureka-Agent-1.0.0-a-x64-setup.exe`（与预期一致） | PASS |
| 字节数 | 806,492,200 bytes（预期 806,492,200；`>700MB` = true） | PASS |
| mtime | 2026-12-19T13:34:59（与预期一致） | PASS |
| SHA-256 | `e2035d0accacbcaf3f7391c321c1dc9164d05685abc05704b0703928ed119760`（与预期一致） | PASS |
| Magic | 首 2 字节 `4D 5A`（`MZ`） | PASS |
| VersionInfo | `FileVersion=1.0.0-a`；`ProductVersion=1.0.0-a`；`ProductName=Eureka Agent`；`CompanyName=Eureka Agent` | PASS |

补充：`pack.log` 第 3396 行 electron-builder 目标文件名为含空格的 `Eureka Agent-1.0.0-a-x64-setup.exe`，第 3401 行由 artifact rename 步骤改名为最终无空格名 `Eureka-Agent-1.0.0-a-x64-setup.exe`；当前 `dist` 顶层仅存在最终无空格名，改名结果已落在最终产物上。

---

## 2. 打包日志、meta、preflight 与 NSIS 校验

### 2.1 `attempt3/pack.log` 与 `pack_meta.json`

- `pack.log`：294,068 bytes，3,407 行，mtime `2026-12-19T13:34:59`
- 结束段原文：`# rc: 0`（第 3404 行）、`# timed_out: False`、`# elapsed: 262.40s`、`# end: 2026-12-19T13:34:59`
- `pack_meta.json`：`attempt=3`、`start=2026-12-19T13:30:36`、`end=2026-12-19T13:34:59`、`rc=0`、`timed_out=false`、`elapsed_sec=262.4`
- `building target=nsis`：第 3396 行匹配（原文 `building        target=nsis file=dist\Eureka Agent-1.0.0-a-x64-setup.exe archs=x64 oneClick=false perMachine=true`）
- 目标 artifact 改名：第 3401 行匹配并指向最终 `Eureka-Agent-1.0.0-a-x64-setup.exe`

日志失败/告警模式独立扫描：

| 模式 | 命中数 | 说明 |
|---|---:|---|
| `warning 6000` | 0 | NSIS 编译告警未出现 |
| `Error:` | 0 | 无错误前缀行 |
| `⨯` / `✖` | 0 | 无交叉错误标记 |
| `Exit code: 1` / `exit code` | 0 | 无退出码 1 |
| 宽泛 `\berror\b` 或 `\bfailed\b` | 0 | 未见错误/失败词 |

日志中有 12 行包含 `warn/warning`，均非构建失败或 NSIS 编译告警：4 行 npm 未知 env config warn、2 行 esbuild/rolldown `[EVAL] Warning`、5 行 `out/renderer/assets/*-warning-*.js` 资源文件名、1 行 Node deprecation 提示。

### 2.2 `attempt3/preflight_before.txt`

- 第 4 行：`# rc: 0`
- 第 379 行汇总：`汇总: PASS=312 WARN=0 FAIL=0`（PASS=312 / WARN=0 / FAIL=0）
- 独立扫描无 `[FAIL]` 行
- 关键 PASS 行：
  - 第 148 行：`nsis: INSTALL_REGISTRY_KEY 兜底定义（同值 / !ifndef / 早于首次使用）`
  - 第 169 行：`before-pack: assertRuntimeBundle 必检 provider_contract.json`
  - 第 317/318 行：provider 契约种子来源存在（源仓库 / staged runtime）
  - 第 339/345/351 行：`before-pack` 创建 `runtime/git/tmp`、`assertRuntimeBundle` 必检 `git/tmp`、`runtime/git/tmp` 目录存在

说明：本次只读核验未运行 preflight/postpack，不把“dist 已存在导致 2 条 postpack 断言 FAIL”误报为 attempt3 失败；仅核验 `attempt3/preflight_before.txt` 为 312/0/0，且无 FAIL 行。

### 2.3 `build/nsis-installer.nsh` 与 preflight 断言

`build/nsis-installer.nsh` 已含兜底且顺序正确：

- 第 27 行：`!ifndef INSTALL_REGISTRY_KEY`
- 第 28 行：`!define INSTALL_REGISTRY_KEY "Software\${APP_GUID}"`
- 第 29 行：`!endif`
- 首次使用：第 312 行 `ReadRegStr $R0 HKLM "${INSTALL_REGISTRY_KEY}" InstallLocation`
- 顺序满足 `ifndef(27) < define(28) < first_use(312)`；preflight 输出第 148 行 PASS 也确认此断言。

`scripts/packaging-preflight.js` 中对应断言存在：INSTALL_REGISTRY_KEY 兜底检查（第 331–339 行，含 `ifndefIdx`/`defineToken`/`useIdx`）、provider contract 断言（第 498–502 行）、`runtime/git/tmp` 检查（第 988/998/1012 行）；`scripts/before-pack.js` 中 `KEEP.txt` 占位写入（第 1044 行）存在。这些断言在 `preflight_before.txt` 均呈 PASS（见 §2.2）。

---

## 3. `dist\win-unpacked\resources\` 逐项复算

### 3.1 `provider_contract.json`（防回写核验）

| 位置 | 字节数 | SHA-256 | `providers/deepseek/models/deepseek-flash.limit.context` |
|---|---:|---|---:|
| 源仓库 `modules\模块i_EurekaProkaryon\contracts\provider_contract.json` | 3,977 | `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155` | 1,000,000 |
| staged `cherry-studio-v1.9\resources\runtime\...\provider_contract.json` | 3,977 | `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155` | 1,000,000 |
| win-unpacked `dist\win-unpacked\resources\runtime\...\provider_contract.json` | 3,977 | `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155` | 1,000,000 |

- 期望 SHA-256：`DEE9A6307EF940379308CF6B52613A83A97CE20B758347138D5EB8AC39740155`，实测一致。
- 递归扫描 `dist\win-unpacked\resources`，文件名 `provider_contract.json` 仅 1 份，无重复；源文件仍为 `1000000` 且 hash 未变（pack 后未被外部回写）。

### 3.2 `runtime\git\tmp` 与 KEEP.txt 修复

- `dist\win-unpacked\resources\runtime\git\tmp` 是目录；目录内仅 `KEEP.txt`。
- `KEEP.txt`（win-unpacked）：47 bytes，SHA-256 `2281ce5679fb86301bc4d611d3e464d5cadb7a73d1c02c6db34bd344e4a7f373`，内容 `MSYS/Git Bash /tmp 目录占位，请勿删除\n`。
- staged `cherry-studio-v1.9\resources\runtime\git\tmp\KEEP.txt`：47 bytes，sha256 `2281ce5679fb86301bc4d611d3e464d5cadb7a73d1c02c6db34bd344e4a7f373`，与 win-unpacked 完全一致；hash 前缀 `2281ce56` / 后缀 `a7f373` 与预期一致。
- 关键 Git 文件全部在位：
  - `runtime\git\cmd\git.exe`：43,864 bytes，sha256 `eb67dcd0f977339831558d5cbd0e8896c3b3b78eef50f707df403830e2c6e696`
  - `runtime\git\usr\bin\bash.exe`：2,449,886 bytes，sha256 `3fdb5db63b4182ae86a531fdcd26493dc3df92577c1f09a47bcf7a3f804acbef`
  - `runtime\git\usr\bin\sh.exe`：2,449,886 bytes，同 sha256 `3fdb5db63b4182ae86a531fdcd26493dc3df92577c1f09a47bcf7a3f804acbef`（bash/sh 同 hash）
  - `runtime\git\usr\bin\msys-2.0.dll`：3,396,703 bytes，sha256 `a0cd88f95779f6729dbc01414d8aefdb56f7ebcbdcd045986909f9b968efcfe1`

### 3.3 TUI 二进制

`dist\win-unpacked\resources\eureka-tui\eureka-tui.exe`：

- 字节数：2,949,632（预期 2,949,632）
- SHA-256：`571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb`（与预期一致）
- 源 `modules\模块16_TUI终端面\target\release\eureka-tui.exe` 与 staged `resources\eureka-tui\eureka-tui.exe` 同 size/hash。

### 3.4 `app.asar`

`dist\win-unpacked\resources\app.asar`：

- 字节数：224,095,580（预期 224,095,580）
- SHA-256：`cef3f21ccedb7e325db9db530070e46917a505837b508fed444d7ab49ed2cd68`（前缀 `cef3f21c`、后缀 `cd68` 与预期一致）
- mtime：2026-12-19T13:32:01
- 原始字节扫描 `model_context_overflow`：命中 2 次，首偏移 110,210,666，确认存在。

### 3.5 Prokaryon session 三文件与 execution 标记

`runtime\modules\模块i_EurekaProkaryon\session\` 下：

| 文件 | 源 == win-unpacked | 字节数 | SHA-256（源与 win 相同） |
|---|---|---:|---|
| `execution.py` | 是 | 477,280 | `c89d1ed929ff39be186321db7f8b7863c214cee22ef5bc79a090223faaaedb37` |
| `model_runner.py` | 是 | 82,789 | `1c96d50813419a068f813729e515babbf86dd5ccb879a3bfdb9dfe0f3cb23bbf` |
| `provider_runner_pool.py` | 是 | 35,143 | `5f0a5331e1dc66359ae5a4c2da6ccee38feb46fa946cb19f2b9dec111894b6a1` |

`execution.py`（win-unpacked）内容标记：`last_prompt_tokens` 11 次、`MAX_AUTO_COMPACTION_PER_TURN` 2 次、`model_context_overflow` 4 次，均存在。

### 3.6 禁止入包项（scope = `dist\win-unpacked\resources\**`）

- `test_context_*.py`：0
- `__pycache__` 目录：0
- `.pyc` / `.pyo` 文件：0

### 3.7 `runtime\manifest.json` 镜像声明

- 文件存在且可解析，顶层 keys：`model, backends, llamaCppRelease, schemaVersion, generatedAt, platform, components, modulesMirror`
- `generatedAt = 2026-12-19T05:31:06.897Z`
- `modulesMirror.mode = read-only-runtime-form-mirror`
- `moduleCount = 20`、`totalFiles = 784`、`totalBytes = 30,336,406`
- `modules` 数组长度 20；各模块 `files` 求和 = 784；各模块 `size` 求和 = 30,336,406 —— 与声明一致。

### 3.8 `out/main/index.js` 与 OpenAPI spec 未变核验

| 文件 | 字节数 | mtime（本地） | SHA-256 | 对照 attempt3 证据 |
|---|---:|---|---|---|
| `cherry-studio-v1.9\out\main\index.js` | 27,258,500 | 2026-12-19T13:30:44 | `75ab954882ef3d7f40bc2617b44ed5e330643ee25032fad4c684d3e271f62239` | 与 attempt3 `postpack_evidence.json` 的 size/mtime/sha256 完全一致 |
| `cherry-studio-v1.9\src\main\apiServer\generated\openapi-spec.json` | 90,317 | 2026-12-19T13:04:26 | `4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef` | 与 attempt3 证据 `before_sha256` 及 pack 后 sha256 均一致（未变） |

---

## 4. 未处理阻断检查与观察

### 4.1 题列阻断项

| 检查项 | 结果 | 证据 |
|---|---|---|
| setup 文件名/大小/版本/哈希/PE 头 | PASS | `Eureka-Agent-1.0.0-a-x64-setup.exe`，806,492,200B，`1.0.0-a`，hash 一致，`4D5A` MZ |
| 失败残留 | PASS | `dist` 顶层仅 `builder-debug.yml` / 最终 setup / `win-unpacked`；无其他 setup 或中间产物 |
| 重复 `provider_contract` | PASS | win resources 递归 count = 1；源与 win 同 hash、context 均为 1,000,000 |
| NSIS 编译告警 `warning 6000` | PASS | 命中 0；日志无 `Error:`/`⨯`/`Exit code: 1`/宽泛 error/failed |
| 缺失 `KEEP.txt` / `runtime\git\tmp` | PASS | 目录存在；win 与 staged 同为 47B 且同 sha256，内容含指定占位语 |
| 严重错误日志 | PASS | 0 错误/失败行；12 行 warn 均为 npm/EVAL/资源文件名/deprecation 非阻断信息 |
| provider seed 被回写 | PASS | win/source/staged 均 `1000000` 且同 hash，源未被外部回写 |
| `test_context_*.py` / `__pycache__` / `.pyc` | PASS | 计数均 0 |

### 4.2 非阻断观察（`.gitkeep` 占位件）

- staged `resources\runtime\modules` 实际为 20 个模块目录 / 784 个文件，与 manifest 的 `20/784` 声明一致。
- 最终 `dist\win-unpacked\resources\runtime\modules` 实际为 19 个模块目录 / 773 个文件；与 staged 差异为 **11 个文件，全部是 `.gitkeep`**（分布在模块 0/1/2/3/5/6/7 及 `模块5p_Subagent治理域`）。`模块5p_Subagent治理域` 在 staged 中本身仅含 `.gitkeep` 占位件，因此该空目录未在 win-unpacked 出现。
- 判定为非阻断观察：未发现任何运行时代码/资产文件缺失；该差异符合 electron-builder 对点文件占位件不复制的结果。若后续要求最终树的 `modules` 物理文件数与 manifest 严格相等（含空模块占位），需另以非点文件占位或后处理补齐；本轮不改变最终产物/证据复算的“通过”结论。

---

## 5. 未验证项（诚实标注）

本复核受只读约束，**未验证**以下内容：

- 安装器实际执行/安装过程（setup 未运行）
- 安装后首启、UI、运行时交互
- 干净机（clean machine）安装与环境依赖行为
- 代码签名证书信任链验证（仅核验日志中的 signtool 步骤存在，未验证签名有效性）

另：`attempt3` 的 `preflight_before.txt` 已按题要求核验为 312/0/0；本次未执行 `preflight_after` 或 `postpack_verify.py`，不宣称这些后置步骤结果。安装/首启/干净机仍应由后续受控阶段补验。

---

## 6. 复核产物

- 报告：`D:\eureka_agent\test_reports\packaging_run_20261218\final_verify\REPORT.md`
- 复算证据 JSON：`D:\eureka_agent\test_reports\packaging_run_20261218\final_verify\evidence.json`
- setup VersionInfo：`D:\eureka_agent\test_reports\packaging_run_20261218\final_verify\setup_versioninfo.json`
- 复算脚本（只读采集）：`D:\eureka_agent\test_reports\packaging_run_20261218\final_verify\verify_collect.py`
