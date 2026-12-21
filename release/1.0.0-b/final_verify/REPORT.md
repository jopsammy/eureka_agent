# 1.0.0-b 修复与最终安装包独立复核报告

- 复核角色：独立复核叶（general，非本轮实现者）
- 日期：2026-12-19
- 复核范围：只读源码/证据 + 短时独立测试复跑（Python subprocess 调 node/vitest）+ 只读哈希/字节扫描
- 写面：仅 `D:\eureka_agent\test_reports\release_1_0_0_b\final_verify\**`
- 边界遵守：未修改生产代码/配置/dist/resources/out；未启动/停止 dev；未运行安装器/完整打包；未使用 question

## 结论（三值）

- 本次独立复核范围（资源门代码与测试、安装器源与预检证据、最终包/版本/哈希/证据）：**已闭合**。所有可机检项与独立复跑测试均 PASS，未发现需要判定为失败或不可判定的目标项。
- 完整发布验收（安装器实际运行、首启、UI 视觉截图、干净机、代码签名验证）：**未闭合**。这些项目本轮未执行，不能据本报告宣称通过。

> 未验证项：未运行安装器、未做首启、未做 UI 视觉截图、未做干净机验证、未做签名有效性/信任链验证。

## 1. 资源门分级复核

### 1.1 源码确认（`cherry-studio-v1.9/src/main/services/EurekaRuntimeManager.ts`）

- 常量：`RESOURCE_GATE_MB = 3072`、`RESOURCE_WARN_MB = 6144`（line 46-47）。
- 门逻辑（line 1406-1442）：
  - `null` / 非有限值（含 `NaN`）：`ok:false`，`resource_gate_unmeasurable`，fail-closed（line 1413-1420）。
  - `avail < 3072`：阻断，`resource_gate`（line 1421-1428）。
  - `3072 <= avail < 6144`：放行，返回 `warning`，`code: 'resource_tight'`，message 为 `系统内存偏紧，可继续启动，但规模化推进可能受限（可用内存 ...MB < 6144MB）`，含 `availableMemoryMb` / `warnBelowMb` / `blockBelowMb`，可选 `totalMemoryMb`（line 1429-1439）。
  - `avail >= 6144`：放行，无 warning（line 1441）。
  - 边界核对：`=3072` 放行（`<` 判定），`=6144` 无 warning（`<` 判定），与目标一致。
- warning 保留：
  - `snapshot()` 显式复制 `op.handle.warning`（line 1510-1521）。
  - `ready` 幂等分支直接返回 `snapshot`（line 789-792）；prewarmed/ready 的 waiter 由 `snapshot` 解析（line 1550-1564）。
  - `applyResourceWarning()` 在门不再 warning 时删除旧 warning（line 1454-1475）。
- retry 清理：仅在 failed/blocked retry 时删除旧 operation 并新建（line 783-787、794-799）；新 operation 无旧 warning；测试已覆盖内存恢复后 warning 消失（`EurekaRuntimeManager.test.ts:225-242`）。
- 各门不阻断：`drive`（line 1004-1018）、`runSteps`（line 1163-1167）、`runPrewarmPhase`（line 1212-1221）、`retryPrewarmDependencies`（line 1298-1300）均只在 `!gate.ok` 时阻断/跳过；`warning` 分支保持 `ok:true`，并在各门调用 `applyResourceWarning`。

### 1.2 前端提醒与三语 i18n

- `PrewarmIndicator.tsx`：popover 在存在 `runtimeStatus.handle.warning` 时渲染 `data-prewarm-warning="1"` 警告区，标题 `eureka.prewarm.warning.title`，正文优先 `warning.message`，回退 `eureka.prewarm.warning.resource_tight`（line 437-438、481-486）。无占位文案。
- `useRuntimeStatus.ts`：`RuntimeStatusWarning` 字段齐全（code/message/availableMemoryMb/totalMemoryMb/warnBelowMb/blockBelowMb），`sameHandle` 对 warning 的 code/message/avail/total 参与变化判定（line 23-38、81-84），warning 变化会触发订阅刷新。
- `useEurekaEngage.ts`：`ready` 且存在 `handle.warning` 时调用 `notifyRuntimeResourceWarning` 显示 `window.toast.warning`，然后继续 `setActiveAgentId` 并返回 agent（非阻断）；toast 不可用或抛错时安全降级（line 182-195、66-85）。message 来自 `eureka.runtime.resource_tight`，带真实默认文案。
- 三语 i18n（`src/renderer/src/i18n/locales/`）：`zh-cn.json`、`zh-tw.json`、`en-us.json` 均存在 `eureka.prewarm.warning.title`、`eureka.prewarm.warning.resource_tight`、`eureka.runtime.resource_tight`，均为真实文案（含“系统内存偏紧/可继续启动/规模化推进可能受限”或对应英文/繁体），无占位文案（各文件 line 2168-2174）。

## 2. 测试独立复跑

执行方式：Python subprocess 调用 `node.exe` 执行 `vitest.mjs`，cwd = `D:\eureka_agent\cherry-studio-v1.9`，单次均 <5min；原始输出与 meta 已落盘。

| 套件 | 命令 | rc | 结果 |
|---|---|---|---|
| main | `vitest run --project main src/main/services/__tests__/EurekaRuntimeManager.test.ts` | 0 | **1 file / 30 passed** |
| renderer | `vitest run --project renderer` 4 个指定文件 | 0 | **4 files / 32 passed**（prewarmLamp 16、PrewarmIndicator 11、useEurekaEngage.resourceWarning 4、useRuntimeStatus.warning 1） |

证据文件（`final_verify/`）：

- `test_main_EurekaRuntimeManager.stdout.txt` / `.stderr.txt` / `.meta.json`
- `test_renderer_resource_warning.stdout.txt` / `.stderr.txt` / `.meta.json`
- 复跑脚本：`run_tests.py`

测试内容核对（非假绿）：

- `EurekaRuntimeManager.test.ts:147-243` 已覆盖：`1024 < 3072` blocked；`3072` 放行并带 warning（prewarmed + ready 快照保留）；`4096` 放行并带 warning；`6144` 无 warning；`null/NaN` fail-closed；failed 后 retry 新 operation 清理旧 warning。
- 旧 `avail<6144 → blocked` 测试逻辑已更新为新分级；若仍使用旧 6144 门，3072/4096 用例会失败，不构成假绿。
- 非阻塞观察：`EurekaRuntimeManager.test.ts:9` 文件头注释仍写着旧口径 `avail<6144 → blocked`；`EurekaRuntimeManager.ts:11` 文件头注释也仍写 `avail >= 6144MB`。仅注释陈旧，不影响常量/逻辑/测试结论。

## 3. 安装器页面、8GB 提示与预检

源码 `cherry-studio-v1.9/build/nsis-installer.nsh`：

- 页面顺序：`customWelcomePage` 内先 `Page custom EurekaWelcomePageCreate`，后 `Page custom EurekaNoticePageCreate`（line 458-459）。
- 主寄语逐字保留：`我们想做世界上最好用的Agent。愿您的事业在这个智能膨胀的时代永远坦途`（line 493，仅 `$\r$\n` 换行）。
- 内测提醒逐字保留：`本次为内测运行安装包，没有任何更新能力。内测后建议彻底卸载旧版本后，再按新版本安装。`（line 506）。
- 8GB 提醒逐字存在：`系统最小内存建议为 8GB；低于 8GB 可能无法启动或运行受限。`（line 540），位于三条说明之前且使用高亮配色。
- 三条说明逐字保留：1./2./3. 原文均在说明页函数内（line 546 / 551 / 556），去掉 `$\r$\n` 后与基线文本逐字匹配。
- 字体变量 guard：4 个 `Var EurekaUiFontHero / AlertTitle / Notice / Body` 均在 `!ifndef BUILD_UNINSTALLER ... !endif`（line 451-456）内，避免卸载器 pass 的 warning 6001。

预检与编译证据：

- `scripts/packaging-preflight.js` 存在 8GB 文案、欢迎页布局、字体创建、以及干净 dist 归档断言（line 248-249、377-493）。
- `build/preflight_before_attempt2.txt`：独立统计 `[PASS]` 320 / `[WARN]` 0 / `[FAIL]` 0，文件尾为 `PASS=320 WARN=0 FAIL=0`。
- 说明：该基线是在打包前干净 `dist` 状态下取得；当前 `dist` 已含最终产物，因此未重新运行 preflight（其中“旧 dist/win-unpacked、builder-debug.yml 不存在”的干净态断言按设计会失败）。
- `build/pack_attempt2.log`：`# rc: 0`、`# timed_out: False`；扫描 `warning 6000` / `warning 6001` / `Error` / `ERR_ELECTRON` / `ELIFECYCLE` / `Exit code` / `failedTask` 均 0 命中；日志包含 `building target=nsis`、`__uninstaller.exe` 签名、`setup.exe` 签名、`[artifact build completed] rename file ...`（line 3397-3408）。`pack_attempt2_meta.json` 同记 rc=0。

## 4. 最终包 / 版本 / 证据独立复算

### 4.1 dist 顶层与 setup

- `cherry-studio-v1.9/dist` 顶层仅 3 项：`Eureka-Agent-1.0.0-b-x64-setup.exe`、`builder-debug.yml`、`win-unpacked/`。
- 无 1.0.0-a 顶层残留、无 `*.7z`、无 `__uninstaller.exe`、无空格旧名 `Eureka Agent-*.exe`。
- setup：
  - size = **806,497,246** B
  - mtime = **2026-12-19T14:41:02**（本地时间，微秒 `.439670`）
  - sha256 = **faf52d3cdc4c1fc867e216ad68b5d7549fa5a1332defb5a099c1caa05f552f2a**
  - PE MZ = true（magic `4d5a`）
  - VersionInfo：`FileVersion=1.0.0-b`、`ProductVersion=1.0.0-b`、`ProductName=Eureka Agent`、`CompanyName=Eureka Agent`
- `win-unpacked`：**2,308 files / 2,420,546,668 B**（独立遍历统计，与预期一致）。

### 4.2 新代码入包与关键资产

- `win-unpacked/resources/app.asar`：size 224,102,395 B，sha256 `66860d0da2249e0e31b1d4414b825c840841fce9c76aa4268351b6011ff933b7`；原始字节流扫描：`resource_tight` = true、`model_context_overflow` = true、`系统内存偏紧`（UTF-8）= true（UTF-16LE = false，与既有记录一致）、`EUREKA_SPAWN_UNSUPPORTED_PACKAGED` = true。
- `out/main/index.js`：size 27,262,198 B，mtime 2026-12-19T14:36:57，sha256 `fb593e92fe412ae3711117fd2b54811f7265b2e2b818c294b77d66b27c0a0e89`；含 `resource_tight`、`model_context_overflow`、`系统内存偏紧`（UTF-8）= true。源 `EurekaRuntimeManager.ts` mtime 14:19:24 早于该构建输出。
- `provider_contract.json`：
  - 源：`modules/模块i_EurekaProkaryon/contracts/provider_contract.json`，size 3,977 B，mtime 13:11:48（早于 pack 开始 14:36:50），sha256 `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`，`providers.deepseek.models.deepseek-flash.limit.context = 1000000`。
  - win 包：`resources/runtime/modules/模块i_EurekaProkaryon/contracts/provider_contract.json`，同 size/sha/context；`win-unpacked/resources` 全树仅这一份。源文件 pack 后未被回写。
- `resources/eureka-tui/eureka-tui.exe`：size 2,949,632 B，sha256 `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb`（匹配 `571B2100...F83BB`）。
- `resources/runtime/git/tmp/KEEP.txt`：存在，size 47 B，sha256 `2281ce5679fb86301bc4d611d3e464d5cadb7a73d1c02c6db34bd344e4a7f373`，内容 `MSYS/Git Bash /tmp 目录占位，请勿删除\n`；`git/tmp` 为目录。
- `resources/runtime/manifest.json`：size 12,174 B，sha256 `8e83a8395f654d5d9e54a77fe3895098dcd2748e42777559f6e54bf7b7bd07a8`，`generatedAt=2026-12-19T06:37:17.206Z`，`modulesMirror` = 20 模块 / 784 files / 30,336,406 B。
- 污染扫描（`win-unpacked` 全树）：`test_context_*.py` = 0；`__pycache__` 目录 = 0；`.pyc/.pyo` = 0。
- `openapi-spec.json`：size 90,317 B，sha256 `4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef`（未变）；独立执行 `generate-openapi-spec.ts --check` rc=0，输出 `openapi:check passed`（`final_verify/openapi_check.*`）。
- `package.json` version = `1.0.0-b`。

### 4.3 打包日志、预检与归档

- `pack_attempt2.log` rc=0、timed_out=False（日志尾与 `pack_attempt2_meta.json` 一致），无错误标记，NSIS installer/uninstaller 编译与签名均见日志记录。
- `preflight_before_attempt2.txt`：PASS=320 / WARN=0 / FAIL=0。
- 归档保留：
  - `test_reports/release_1_0_0_b/dist_1.0.0-a_archive/` 存在，含 `Eureka-Agent-1.0.0-a-x64-setup.exe`（806,492,200 B，sha256 `e2035d0accacbcaf3f7391c321c1dc9164d05685abc05704b0703928ed119760`）、`builder-debug.yml`、`win-unpacked/`。
  - `test_reports/release_1_0_0_b/dist_failed_attempt1_fontvars/` 存在，含 `EurekaAgent-1.0.0-b-x64.nsis.7z`、`builder-debug.yml`、`win-unpacked/`。

## 5. 未验证项与边界说明

- 未运行安装器：欢迎页/说明页实际渲染、字体效果、8GB 提醒视觉位置、安装/升级/卸载流程均未实际执行。
- 未做首启验证：安装后首次启动、运行时资源门 warning 在真实桌面会话中的实际显示未做人工/截图验证。
- 未做 UI 视觉截图：PrewarmIndicator popover 与 toast 的真实界面观感、三语文案渲染未做视觉截图。
- 未做干净机验证：未在无开发环境/无预装依赖的干净 Windows 机器上验证安装与运行。
- 未做签名验证：未校验签名证书信任链/时间戳；仅确认打包日志出现 `signing with signtool.exe`。
- 测试为独立复核复跑（Python subprocess→node vitest），未生成 MDLT 正式 manifest/案卷，不构成正式 MDLT 证据。
- 仅注释陈旧：`EurekaRuntimeManager.ts:11` 与 `EurekaRuntimeManager.test.ts:9` 仍描述旧 6144 门；常量、逻辑与测试断言均为新分级。

## 6. 复核证据文件（均在 `D:\eureka_agent\test_reports\release_1_0_0_b\final_verify\`）

- `REPORT.md`（本报告）
- `evidence.json`（独立脚本生成的全部复算值）
- `verify_final.py`（源码/产物/证据复算脚本）
- `run_tests.py`
- `test_main_EurekaRuntimeManager.stdout.txt` / `.stderr.txt` / `.meta.json`
- `test_renderer_resource_warning.stdout.txt` / `.stderr.txt` / `.meta.json`
- `run_openapi_check.py`、`openapi_check.stdout.txt`、`openapi_check.stderr.txt`、`openapi_check.meta.json`
