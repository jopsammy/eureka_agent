# 1.0.0-c 独立复核报告（final_verify）

- 执行者：独立复核叶（`general` 新会话，非实现者）
- 日期：2026-12-19（本地）
- 写面：仅 `test_reports/release_1_0_0_c/final_verify/**`（测试临时 cwd = `final_verify/tmp`、`final_verify/smoke_kernel`）
- 未做：未改源码/配置/dist/resources/out；未运行安装器；未启动 dev/UI；未发 `question`
- 证据目录：`D:\eureka_agent\test_reports\release_1_0_0_c\final_verify\`

## 0. 三值结论

| 范围 | 结论 | 依据 |
|---|---|---|
| **本次独立复核范围**（最终 1.0.0-c 安装包产物、根因修复入包、诊断/UI/安装器源码与入包、关键测试独立复跑、win-unpacked Python 实测与隔离 kernel 烟测） | **已闭合（PASS）** | 第 1–5 节逐项独立实算/实跑全部符合；详见各证据文件 |
| **完整发布验收**（运行安装器实机安装、首启、干净机、签名核验、UI 实机） | **未闭合** | 按复核边界未执行，见 §6 残余 |

> 独立复核结论仅覆盖本叶实测到的对象；不替代人类终验/签收。

---

## 1. 最终产物（实算，`final_scans.json`）

`D:\eureka_agent\cherry-studio-v1.9\dist` 顶层恰为 3 项（无 `.7z`、无 uninstaller、无旧版残留）：

| 条目 | 类型 / 大小 | 实测 |
|---|---|---|
| `Eureka-Agent-1.0.0-c-x64-setup.exe` | 文件 / **806,520,283 B** | mtime UTC `2026-12-19T09:34:55.312Z`（本地 17:34:55）；sha256 **`7c1908ea7eafb82a718405fbe4c28950308e5d65ffc254fa8a414d07f1bb8d00`**；magic `MZ` |
| `builder-debug.yml` | 文件 / 18,013 B | 存在 |
| `win-unpacked` | 目录 / **2,309 files / 2,420,642,142 B** | 与预期一致 |

- **VersionInfo**：`ProductName=Eureka Agent`、`FileVersion=1.0.0-c`、`ProductVersion=1.0.0-c`。
- **manifest（raw 扫描，独立复算）**：`requireAdministrator`（ASCII）= true；`level="requireAdministrator"`（UTF-8）= true；UTF-16LE 未命中（与既有记录一致，PE manifest 为 UTF-8/ASCII 字节）。
- **8GB 文案**：setup raw 中中文 `系统最小内存建议为 8GB`（UTF-8 / UTF-16LE）**未命中**（NSIS 压缩，未从二进制确认；raw 中 `8GB` ASCII 字节序列命中仅为偶然字节串，不作为文案证据）。源码与 NSIS 探针页证据见 §4。
- **`package.json` version**：`1.0.0-c`。

### 归档核对（未覆盖）

| 归档 | 内容 |
|---|---|
| `test_reports/release_1_0_0_c/dist_1.0.0-b_archive` | `win-unpacked`、`builder-debug.yml`、`Eureka-Agent-1.0.0-b-x64-setup.exe`（806,497,246 B，ver `1.0.0-b`，sha256 **`faf52d3cdc4c1fc867e216ad68b5d7549fa5a1332defb5a099c1caa05f552f2a`** = 预期 faf52d3c…）✅ |
| `test_reports/release_1_0_0_c/dist_failed_c_missing_bridge_guardian` | `win-unpacked`、`builder-debug.yml`、`Eureka-Agent-1.0.0-c-x64-setup.exe`（806,505,960 B，ver `1.0.0-c`，sha256 `e5bec41a4500c564de7049b907cca4de4e5ee5d619ebd5a91d86f67dd41b4b47`，≠ 最终包 `7c1908…`）→ 旧失败包未被覆盖 ✅ |

---

## 2. 根因修复入包（实读/实算）

| 项 | 实测值 | 判定 |
|---|---|---|
| `win-unpacked/resources/runtime/python/python313._pth` | 内容 `python313.zip` / `.` / `Lib\site-packages` / `..\modules`；含 `..\modules`、**无盘符绝对路径**；sha256 `fff5da5992a84e3fab910e015b29e1b5a509b99cd6f5e858a47464e53b5d9cd9`，与源 `cherry-studio-v1.9/resources/runtime/python/python313._pth` 完全一致 | ✅ |
| `win-unpacked/resources/runtime/bridge_guardian.py` | 存在，61,635 B，sha256 `8bec36e0289c716c008f84809530280e42720c8fa6ee2aace4a60ec8c1e5a399`，与 `D:\eureka_agent\bridge_guardian.py` 一致 | ✅ |
| manifest `components.bridge_guardian` | `version=1.0.0-c`、`sha256=8BEC36E0289C716C008F84809530280E42720C8FA6EE2AACE4A60EC8C1E5A399`、`size=61635`、`paths=["bridge_guardian.py"]`；manifest 整体 sha256 `77b73c5f794c69d8e3948c3c9cf3f53e38f85ee41612aa0e50f6b520e525ca55`；与实文件 size/sha 匹配 | ✅（字段名是 `paths` 数组） |
| `win-unpacked/resources/runtime/modules/模块i_EurekaProkaryon/aep/pool.py` | sha256 `4b329984907ba97b9c55591e88b278021beb929a4c8538e2055095a6ef28970c`，与源 `modules/.../aep/pool.py` 一致；命令为 `模块i_EurekaProkaryon.aep.shard_worker` | ✅ |
| `electron-builder.yml` | `from: resources/runtime/bridge_guardian.py` → `to: runtime/bridge_guardian.py` 存在（文件 171–175 行） | ✅ |
| preflight clean 基线 | `test_reports/release_1_0_0_c/build/preflight_before_attempt2.txt`：**PASS=332 WARN=0 FAIL=0**（本叶直接读该文件确认；未重跑，因 dist 已存在会导致存量 FAIL） | ✅ |

---

## 3. win-unpacked Python 实测（独立，`check_*.py` / `smoke_kernel_result.json`）

环境：`dist\win-unpacked\resources\runtime\python\python.exe`（Python 3.13.5）；cwd=`final_verify\tmp`（或 `final_verify\smoke_kernel`）；移除 `PYTHONPATH`/`PYTHONHOME`；设 `PYTHONDONTWRITEBYTECODE=1`。

| # | 动作 | rc | 实测 |
|---|---|---|---|
| ① | `find_spec('模块0_核适配层')` / `find_spec('模块i_EurekaProkaryon.aep.shard_worker')` | 0 | 均非 None：origin 分别指向 `win-unpacked\resources\runtime\modules\模块0_核适配层\__init__.py`、`...\模块i_EurekaProkaryon\aep\shard_worker.py`；`sys.path` 末项为 `win-unpacked\resources\runtime\modules`（经 `..\modules`）✅ |
| ② | `-m 模块0_核适配层.u0_kernel_standalone --status` | 0 | 输出状态 JSON（`guardPresent=false`、`lease=null`、`f34Guard.state=absent`）✅ |
| ③ | `-m 模块i_EurekaProkaryon.aep.shard_worker --help` | 0 | 输出 usage（`--shard-id/--host/--port`）✅ |
| ④ | `sys.path.insert(0, <win runtime>); import bridge_guardian` | 0 | `bridge_guardian.__file__ = D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked\resources\runtime\bridge_guardian.py` ✅ |
| ⑤ | 隔离 kernel 烟测（复用 `runtime_pth_fix_1_0_0_c` 方法，对 **win-unpacked runtime**）：`u0_kernel_standalone --backend prokaryon --port 24456 --truth-db <smoke>/truth_eureka.db --provider-contract <win runtime>/modules/.../provider_contract.json` + 全临时 lease/guard/lock/events/stdout 路径，无 PYTHONPATH/PYTHONHOME | — | **PASS**：launch rc=0、guardPid=8692、`/healthz` 200（6.47s）、`POST /session` **201**、`GET /session/status` **200**；分片子进程 `shard_like_children=1`；`--stop` rc=0、无 fallback kills、停后端口不监听、残留自有进程=0 ✅ |

### 副作用与清理（如实记录）

- 该 kernel 烟测中 **f34 守卫默认状态目录**落在 `win-unpacked\resources\runtime\test_reports\f34\f34e\`，新增 7 个文件（`eureka_guard.log`、`events.jsonl`、`events.jsonl.stderr.log`、`events.jsonl.stdout.log`、`f34_shared.lock`、`guard_state.json`、`heartbeat.json`）。
- 通过前后文件快照（2033 → 2040）精确识别，确认该目录下仅这 7 个文件后**按精确清单删除**并移除新建空目录；`cleanup_f34_artifacts.json` 记录逐文件移除与目录移除。
- 清理后：win-unpacked **2,309 files / 2,420,642,142 B**、runtime **2,033 files**、`__pycache__`=0、`.pyc/.pyo`=0、`runtime\test_reports` 不存在；`win-unpacked` 内 smoke 启动后新 mtime 文件数=0。
- 备注（供后续烟测）：`u0_kernel_standalone` 未传 f34 guard 目录参数时默认写入 runtime 下 `test_reports/f34/f34e`；后续若要零副作用烟测需显式覆盖 f34 目录或按本清单清理。
- 未发现遗留进程：停后自有进程=0、端口 24456 已释放；仅当前 shell 自身命中检索。

---

## 4. 诊断 / UI / 安装器源码与入包（实读/实算）

| 项 | 实测 | 判定 |
|---|---|---|
| `src/main/services/EurekaDiagnostics.ts` | 通道 `eureka-diagnostics:export` / `eureka-diagnostics:reveal`（L28–32）；`AdmZip` 写 zip（L733–737），默认 `Downloads/Eureka-Diagnostics-<YYYYMMDD-HHMMSS>.zip`；`provider_keys.json`/`.provider_keys.json` 排除（L129–136、L532），JSON/环境变量脱敏 `redactSensitiveFields`/`isSensitiveFieldName`（L122–127、L189–214、L302）；`ipcMain.handle` 注册两通道（L762–792），reveal 仅允许已导出路径（L758–760） | ✅ |
| IPC / preload 一致 | `src/main/ipc.ts` L74 导入、L1153 `registerEurekaDiagnosticsHandlers()`；`src/preload/index.ts` L1630 `export: () => ipcRenderer.invoke('eureka-diagnostics:export')` | ✅ |
| `prewarmLamp.ts` | `case 'degraded'` 与 `case 'failed'` 均返回 `{ phase: 'degraded', tone: 'failed', operationId, sawPrewarming }`（L96–99） | ✅ |
| `app.asar` | 224,135,432 B，sha256 `1443910a910f80cda5e90c1d6b67d2be05954765992e14bf0e43ec3e9b07ce6a`；raw 扫描（UTF-8）`eureka-diagnostics:export` / `Eureka-Diagnostics` / `EurekaDiagnostics` / `导出诊断包` / `预热未完成` / `resource_tight` / `model_context_overflow` / `EUREKA_SPAWN_UNSUPPORTED_PACKAGED` **全 true** | ✅ |
| `out/main/index.js` | 27,285,341 B，sha256 `050112f9bccb0eef5b21d1135ed3c5faf86edf11538a6c529c14ef2397416860`；同上 8 个 needle 全 true | ✅ |
| renderer bundle（`out/renderer`） | `assets/i18n-DFuimMvv.js` 含 `导出诊断包`/`预热未完成`/`resource_tight`/`诊断`；`assets/dnd-CNVikUzz.js` 含 `resource_tight`；`assets/index-BHjfCsEY.js` 含 `resource_tight`；`assets/dist-BzTQ7ddh.js` 含 `诊断` | ✅ |
| NSIS 源码 | `build/nsis-installer.nsh`（24,418 B）：白底 `SetCtlColors ... "FFFFFF"`、钢蓝 `#3F6E8C` 小标题、8GB 文案（`系统最小内存建议为 8GB；低于 8GB 可能无法启动或运行受限。`） | ✅ |
| 安装器页截图/证据 | `test_reports/installer_pages_1_0_0_c/`：`welcome.png`(56,709 B)、`notice.png`(80,566 B)、screen-check PNG 全存在；`verification.json` `ok=true`、`failures=[]`，两页控件 `overflow_x_px=0 / overflow_y_px=0 / fits=true`，页面内文本断言（含 notice 内存要求文案）全 ok | ✅（为 NSIS 探针页证据，非真机安装） |
| setup raw 8GB 文案 | 未命中（NSIS 压缩；见 §1 说明） | 说明项 |
| NSIS 编译日志 | `build/pack_attempt2.log`：`building target=nsis file=dist\Eureka Agent-1.0.0-c-x64-setup.exe` → `[artifact build completed] rename ... to dist\Eureka-Agent-1.0.0-c-x64-setup.exe`；`warning 6000` / `warning 6001` 命中 0 | ✅ |

---

## 5. 关键测试独立复跑（Python subprocess 调 node/vitest，cwd=`cherry-studio-v1.9`）

| 套件 | 结果 | rc | 耗时 | 证据 |
|---|---|---|---|---|
| `src/main/services/__tests__/EurekaDiagnostics.test.ts --project main` | **1 file / 5 passed** | 0 | 3.10s | `vitest_diag_main.txt`（+ `.meta.json`） |
| `prewarmLamp.test.ts` + `PrewarmIndicator.test.tsx` + `BasicDataSettings.diagnostics.test.tsx`（`--project renderer`） | **3 files / 40 passed**（16 + 16 + 8） | 0 | 10.91s | `vitest_diag_renderer.txt` |
| `src/main/services/__tests__/EurekaRuntimeManager.test.ts --project main` | **1 file / 30 passed** | 0 | 2.86s | `vitest_runtime_manager.txt` |

### 源/包一致性核查（`scan_artifacts.json`、`source_and_misc.txt`、`final_scans.json`）

| 项 | 实测 |
|---|---|
| provider_contract（源 与 win-unpacked） | 同 sha256 `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`；`providers.deepseek.models.deepseek-flash.limit.context=1000000` ✅ |
| TUI | `win-unpacked/resources/eureka-tui/eureka-tui.exe` 2,949,632 B，sha256 `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb` ✅ |
| `runtime/git/tmp/KEEP.txt` | 存在，47 B，sha256 `2281ce5679fb86301bc4d611d3e464d5cadb7a73d1c02c6db34bd344e4a7f373` ✅ |
| openapi-spec | `src/main/apiServer/generated/openapi-spec.json` sha256 `4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef`（mtime UTC 2026-12-19T05:04:26Z）未变 ✅ |
| session 三文件（src / staged / win） | `execution.py` 三处同 sha `c89d1ed9…edb37`；`model_runner.py` 同 `1c96d508…3bbf`；`provider_runner_pool.py` 同 `5f0a5331…b6a1` ✅ |
| 污染扫描 | `test_context_*.py`=0；runtime `__pycache__`=0、`.pyc/.pyo`=0 ✅ |
| `selection-hook.node` | `resources/app.asar.unpacked/node_modules/selection-hook/build/Release/selection-hook.node` 270,848 B，sha256 `de79b2b0ae4935f1794aca91b7cab3e37947cdeb13e89e74c12b9b9628658b1c`（旧件沿用，未与上游基线比对） |

---

## 6. 残余 / 未闭合项（完整发布验收）

1. **未运行安装器**：未做 1.0.0-c 实机安装、首启、卸载验证；`win-unpacked` 未被运行，未验证真实首启/预热 UI 行为。
2. **未做干净机测试**：未在无历史环境的目标机验证。
3. **未核验签名**：未执行 `signtool`/签名校验（仅验证 PE/VersionInfo/manifest 字节）。
4. **UI 实机未验证**：诊断按钮、`PrewarmIndicator` 失败态、设置页导出等仅经源码/bundle/单测确认，未在真实 Electron 渲染进程点选验证；`app.asar` 检查只证明字节入包。
5. **8GB 文案无法从 setup raw 确认**：仅源码 `nsis-installer.nsh` + NSIS 探针页渲染/截图/`verification.json`（探针 exe，非真机安装器）。
6. **`selection-hook.node` 沿用旧件**（见 §5），本叶未追溯其来源基线。
7. **旧注释/文档未逐项清理核验**：本范围未做全仓注释/文档扫尾。
8. **f34 守卫默认状态目录副作用**：本次 kernel 烟测观察到 `u0_kernel_standalone` 默认在 runtime 下写 `test_reports/f34/f34e`（已按精确清单清除并复原）；后续烟测需注意覆盖该路径或清理。
9. **非致命构建警告**（承接打包报告，本叶未重打）：npm Unknown env ×4、vite direct eval ×2、DEP0190、非 win sharp 排除。

---

## 7. 证据文件清单（`test_reports/release_1_0_0_c/final_verify/`）

- `REPORT.md`（本文件）
- `scan_artifacts.json`、`final_scans.json`、`source_and_misc.txt`
- `check_findspec.py`、`check_bridge_import.py`（位于 `tmp/` 的探针脚本/输出见下）
- `tmp/check_findspec.py`、`tmp/check_bridge_import.py`、`tmp/pollution_check.py`、`tmp/final_scans.py`、`tmp/source_and_misc.py`、`tmp/cleanup_f34_artifacts.py`
- `smoke_kernel_win_unpacked.py`、`smoke_kernel_result.json`、`cleanup_f34_artifacts.json`、`smoke_kernel/`（隔离烟测临时目录与日志）
- `run_vitest_independent.py`、`vitest_diag_main.txt(.meta.json)`、`vitest_diag_renderer.txt(.meta.json)`、`vitest_runtime_manager.txt(.meta.json)`
- 临时 cwd：`final_verify/tmp/`（无窗旗标未涉及外部进程残留）
