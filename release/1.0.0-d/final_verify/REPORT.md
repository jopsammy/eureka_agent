# 1.0.0-d 最终包独立复核报告（final_verify）

- 执行者：独立复核叶（`general` 新会话，非实现/打包者）
- 日期：2026-12-19（本地）
- 写面：仅 `test_reports/release_1_0_0_d/final_verify/**`（隔离数据在 `final_verify/tmp`、`final_verify/smoke`）
- 未做：未改源码/配置/测试/dist/resources/version；未运行安装器；未启动 dev UI/Electron；未发 `question`
- 本文件为独立实测；不替代人类终验/签收

## 0. 三值结论

| 范围 | 结论 | 依据 |
|---|---|---|
| **本次独立复核范围**（最终 1.0.0-d 产物与归档、修复入包、win-unpacked Python 实测、隔离 kernel smoke、旧 1.0.0-c guardian 替换 E2E、目标测试独立复跑、剩余 6144 扫描） | **已闭合 / PASS** | 第 1–7 节逐项实算/实跑通过；见各证据文件 |
| **完整发布验收**（实际运行安装器、首启、干净机、真实 Electron UI、签名核验） | **未闭合 / 当前不可判定**（按复核边界未执行，见 §8） | 未进入被测路径；不能由本报告宣称通过 |

---

## 1. 产物 / dist / 归档（实算）

### 最终 dist

`D:\eureka_agent\cherry-studio-v1.9\dist` 顶层恰 3 项（无 `.7z`、无 uninstaller、无旧 c/b 残留）：

| 条目 | 大小 / 类型 | mtime | sha256 |
|---|---|---|---|
| `Eureka-Agent-1.0.0-d-x64-setup.exe` | **806,530,825 B** | 2026-12-19T18:40:26 | **`dcd788b8a23dab1e901b666f92c066e5fe1c412f54821cbb25a0f61b0b586076`** |
| `builder-debug.yml` | 18,013 B | 2026-12-19T18:40:26 | `65876fcec87ccee609f428e8dccab4a274097be0b50fccef48458835c85ba5e9` |
| `win-unpacked/` | **2,309 files / 2,420,646,316 B**（runtime 2,033 files） | — | — |

- dist 总计 **2,311 files / 3,227,195,154 B**；与打包报告一致。
- **MZ** = true；**VersionInfo**：`FileVersion=1.0.0-d`、`ProductVersion=1.0.0-d`、`ProductName=Eureka Agent`、`FileDescription=A powerful AI assistant for producer.`。
- **raw manifest**：UTF-8/ASCII `requireAdministrator` 命中 1、`level="requireAdministrator"` 命中 1、`asInvoker` 命中 0；UTF-16LE `requireAdministrator` 未命中。
- `package.json` version = **1.0.0-d**。

### 旧 c 归档

| 项 | 实测 |
|---|---|
| 路径 | `test_reports/release_1_0_0_d/dist_1.0.0-c_archive/`（存在） |
| 顶层 | `builder-debug.yml`、`Eureka-Agent-1.0.0-c-x64-setup.exe`、`win-unpacked`；共 2,311 files |
| c setup | 806,520,283 B；mtime 2026-12-19T17:34:55；VersionInfo `1.0.0-c`；sha256 `7c1908ea7eafb82a718405fbe4c28950308e5d65ffc254fa8a414d07f1bb8d00`（与预期一致） |

### 构建日志独立计数

- `pack_meta.json`：`rc=0`、`timed_out=false`、`elapsed=373.19s`、`lines=3396`。
- `pack_attempt1.log` 全文扫描：`warning 6000`=**0**、`warning 6001`=**0**、`Error:`=**0**、`Exit code: 1`=**0**。
- 日志含 `building target=nsis file=dist\Eureka Agent-1.0.0-d-x64-setup.exe archs=x64 oneClick=false perMachine=true` → `[artifact build completed] rename ... to dist\Eureka-Agent-1.0.0-d-x64-setup.exe`。
- `build/preflight_before.txt`：汇总 **PASS=332 WARN=0 FAIL=0**（rc=0，2.42s）。

证据：`final_scans.json`、`tmp/verify_package.py`、`tmp/verify_package.out.txt`。

---

## 2. 修复入包（实算/实读）

### 2.1 6 个 runtime 修复文件（win-unpacked vs 源 `modules/模块0_核适配层`，全等）

| 文件 | size | sha256 |
|---|---|---|
| `kernel_guardian.py` | 168,609 | `b3a7b35ae31688c97f89632e652cab183dd18d320b744d1f4097a06ae6374fba` |
| `u0_kernel_standalone.py` | 20,100 | `cd5bd6e5dd2623f13864a82ca9b6d78c1fac7f62e406eb75bf1f0d0619b4051e` |
| `f34_hang_guard.py` | 177,152 | `40376a8b7dff58dd965a2b42e16e82a285df7abe2ef516d8596db9c13d2ce2a0` |
| `f34_hang_guard_standalone.py` | 18,582 | `c017bb13b01021b77bdc482a92f07850fffa0ebf40e040b2d82c2161c8a2c1fd` |
| `f34_eureka_guard_standalone.py` | 45,285 | `027db41518e9af255a9332ca47a161869728eaa1aa7ffd9aabcf6b112165e0c4` |
| `u0_aux_guardian.py` | 57,734 | `893b40419c65a82de29f4bc27d66e3e02c6cd565d84262c0d33e620c5783736d` |

6/6 与源 size + sha256 一致。

### 2.2 文本阈值与 flag 实测

- `kernel_guardian.py`：`MIN_AVAIL_MB = 3072`、`MIN_SPAWN_AVAIL_MB = 3072`、`RESOURCE_WARN_MB = 6144`、`RESOURCE_POLICY_VERSION = 2`（均命中）。
- `u0_kernel_standalone.py`：`--replace-stale-policy`、`legacy_guard_stop_failed` 均命中。
- `f34_hang_guard.py`：`DEFAULT_MIN_AVAIL_MB = 3072`，无 6144 默认；`f34_hang_guard_standalone.py` 默认引用 `guard_mod.DEFAULT_MIN_AVAIL_MB`；`f34_eureka_guard_standalone.py` `_effective_min_avail_mb` 回落 `base.DEFAULT_MIN_AVAIL_MB`；`u0_aux_guardian.py`：`MIN_AVAIL_MB = 3072`，无 6144 默认。

### 2.3 其他入包项

| 项 | 实测 |
|---|---|
| `python313._pth` | 内容 `python313.zip\n.\nLib\site-packages\n..\modules\n`；含 `..\modules`、无盘符；sha256 `fff5da5992a84e3fab910e015b29e1b5a509b99cd6f5e858a47464e53b5d9cd9` |
| `runtime/manifest.json` | 12,445 B，sha256 `ba71f15e204f2b774889b2eaaf81bc4819375c22c8aad21dc47b5e67845660a2`；`schemaVersion=1.0.0`、`generatedAt=2026-12-19T10:34:52.514Z`；`components.bridge_guardian`: version `1.0.0-d` / sha `8BEC36E0…C1E5A399` / size 61,635，与实文件 `runtime/bridge_guardian.py`（61,635 B，sha `8bec36e0289c716c008f84809530280e42720c8fa6ee2aace4a60ec8c1e5a399`）一致；`templates/modules/public` 版本均 `1.0.0-d` |
| `resources/app.asar` | 224,135,100 B，mtime 18:36:15，sha256 `889c62a9dbc215f9653cdc1766a4ddaa1af976d25fd7f7c233f2276816365cc6`；raw 全命中：`--replace-stale-policy`、`eureka-diagnostics:export`、`导出诊断包`、`预热未完成`、`resource_tight`、`model_context_overflow`、`Eureka-Diagnostics`、`EurekaDiagnostics`、`EUREKA_SPAWN_UNSUPPORTED_PACKAGED`；asar 内 `package.json` = `{"name":"EurekaAgent","version":"1.0.0-d"}` |
| provider seed | 唯一 `provider_contract.json`（runtime/modules/模块i_EurekaProkaryon/contracts）3,977 B，sha256 `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`；`providers.deepseek.models.deepseek-flash.limit.context = 1000000` |
| TUI | `resources/eureka-tui/eureka-tui.exe`（及 runtime 内同件）2,949,632 B，sha256 `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb` |
| KEEP.txt | `runtime/git/tmp/KEEP.txt` 47 B，sha256 `2281ce5679fb86301bc4d611d3e464d5cadb7a73d1c02c6db34bd344e4a7f373` |
| openapi-spec | 90,317 B，sha256 `4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef`，mtime 2026-12-19T13:04:26（本地；未变） |
| 污染扫描 | runtime `__pycache__`=0、`.pyc/.pyo`=0、`test_context_*.py`=0 |

证据：`final_scans.json`。

---

## 3. win-unpacked Python 实测（独立）

环境：`dist/win-unpacked/resources/runtime/python/python.exe`（3.13.5）；cwd=`final_verify/tmp`；清空 `PYTHONPATH`/`PYTHONHOME`/`EUREKA_*`；`PYTHONDONTWRITEBYTECODE=1`；无窗；每项 ≤30s。

| 测试 | rc | 实测 |
|---|---|---|
| `find_spec('模块0_核适配层')` / `find_spec('模块i_EurekaProkaryon')` / `.aep.shard_worker` | 0 | 三者均非 None，origin 分别指向 win-unpacked `runtime\modules\...` |
| `-m 模块0_核适配层.u0_kernel_standalone --help` | 0 | usage 含 `--replace-stale-policy` |
| 常量导入 | 0 | `kernel_guardian`: 3072 / 3072 / 6144 / 2；`f34_hang_guard.DEFAULT_MIN_AVAIL_MB`: 3072；`u0_aux_guardian.MIN_AVAIL_MB`: 3072 |
| `sys.path.insert(<runtime>); import bridge_guardian` | 0 | 解析到 `win-unpacked\resources\runtime\bridge_guardian.py` |
| `-m 模块i_EurekaProkaryon.aep.shard_worker --help` | 0 | usage 含 `--shard-id/--host/--port` |
| `-m 模块0_核适配层.u0_kernel_standalone --status` | 0 | 只读 JSON：`guardPresent=false`、`leasePresent=false`、`f34Guard.state=absent`（未启动真 guard） |
| win-unpacked 前后快照 | — | `2,309 → 2,309`；added/removed/changed 均 `[]` |

证据：`py_tests.json`、`tmp/run_py_tests.py`。

---

## 4. 隔离 kernel smoke（独立重跑，非旧证据）

- 脚本：`final_verify/run_smoke_d.py`；使用最终 win-unpacked runtime；端口 **24458**；truth/lease/guard/locks/events/stdout/stderr 全在 `final_verify/smoke/kernel_d`；无 `PYTHONPATH/PYTHONHOME/EUREKA_*`；未触碰真实 `D:\EurekaCache`（检查时无真实 guard/kernel 进程；avail 10,149MB）。
- **verdict = PASS**：

| # | 项 | 实测 |
|---|---|---|
| 1 | launcher rc | **0**（guardPid=23724，lease state=ready） |
| 2 | `/healthz` | **200**，4.98s |
| 3 | `POST /session` | **201**（`ses_z4gszxylkygkyacgwwbceadi`） |
| 4 | `GET /session/status` | **200** |
| 5 | guard record | `resourcePolicyVersion=2`、`spawnGateMb=3072`、`warnBelowMb=6144`、`state=ready` |
| 6 | shard 子进程 | 1 个 `shard_worker --shard-id shard-1`（pid 26692） |
| 7 | `--stop` | rc **0**；`guardKilled/kernelKilled/leaseRemoved=true`；f34Guard stopped |
| 8 | fallback kills | **[]**（停止成功，无兜底杀） |
| 9 | 停后 | 端口 24458 关闭；自有进程残留 **0** |
| 10 | win-unpacked 副作用 | f34e 默认写入 `runtime\test_reports\f34\f34e\` 7 个文件；按精确清单移除这 7 个文件并移除新建 3 个空目录；恢复 **2,309 files / 2,420,646,316 B**、runtime 2,033 files |

证据：`smoke_kernel_d_result.json`、`smoke_kernel_d.out.txt`、`smoke/kernel_d/**`。

---

## 5. 旧 1.0.0-c guardian 替换 E2E（独立构造 + 独立重跑）

- 脚本：`final_verify/run_legacy_e2e.py`；端口 **24459**；隔离目录 `final_verify/smoke/legacy_e2e`。
- 构造：启动 dummy python 长睡进程（PID **23796**，cmdline 含 `kernel_guardian_dummy_legacy`，真实进程已验证 alive），写入 legacy guard record（`kind=kernel_standalone_guard`、`pid=23796`，**不含** `resourcePolicyVersion`，其余路径指向隔离目录）。
- 运行：最终 win-unpacked runtime 执行 `u0_kernel_standalone --backend prokaryon --port 24459 --truth-db <隔离> --provider-contract <win runtime> --replace-stale-policy --wait-ready 8` + 全部隔离路径参数。
- **verdict = PASS**：

| 项 | 实测 |
|---|---|
| launcher | rc **0**，4.44s；输出 `launched=true, reason=ready, ready=true, guardPid=4352` |
| 旧 dummy | 启动后 alive=true；launcher 后 **false**；最终 **false**（被精确停止） |
| 新 guardian | PID **4352**（≠ 23796），`kind=kernel_standalone_guard`、`state=ready`、`resourcePolicyVersion=2`、`spawnGateMb=3072`、`warnBelowMb=6144` |
| kernel `/healthz` | **200**（3.27s）；lease state=ready |
| `--stop` | rc **0**；`guardKilled/kernelKilled/leaseRemoved=true`；f34Guard stopped |
| 停后 | 端口 24459 关闭；自有进程残留 **0**；fallback kills **[]** |
| win-unpacked | 同样新增 f34e 7 个文件，已精确清理并恢复（`win_restored=true`） |

证据：`legacy_e2e_result.json`、`legacy_e2e.out.txt`、`smoke/legacy_e2e/**`。

---

## 6. 目标测试独立复跑

### 6.1 Python（系统 Python 3.13.5 + pytest 9.0.2；`-p no:cacheprovider`；TMP/TEMP 指向 `final_verify/tmp/pytest_tmp`；`F34D_EVIDENCE_DIR` 指向 `final_verify/tmp/f34d_evidence`；清空 EUREKA_*）

| 套件 | 结果 | rc | 耗时 |
|---|---|---|---|
| `test_u0_kernel_guardian.py` | **57 passed** | 0 | 4.92s |
| `test_f36_w5a_gaps.py -k "resource_policy or A14"` | **7 passed, 22 deselected** | 0 | 2.83s |
| `test_f34_hang_guard_logic.py` | **50 passed** | 0 | 3.24s |
| `test_u0_aux_guardian.py` | **30 passed** | 0 | 3.47s |
| `tests/test_f34_eureka_guard_standalone.py -k "resource or forwarded_args or build_guard"` | **10 passed, 41 deselected** | 0 | 2.92s |

证据：`pytest_summary.json`、`pytest_*.log`、`pytest_runner.out.txt`。

### 6.2 Vitest（`KernelRuntimeProvider.test.ts`，cwd=`cherry-studio-v1.9`，`--project main --no-cache`）

- **1 file / 18 tests passed**，rc=0，2.06s。
- 证据：`vitest_kernel_runtime_provider.log`、`.meta.json`、`tmp/run_vitest_krp.py`。

### 6.3 既有失败独立判定（未掩盖）

单独复跑 4 个已知失败用例（`pytest_existing_fails.json` / `pytest_existing_fail_A10f.log` / `pytest_existing_fails_standalone.log`）：

| 用例 | 实测 | 归因（独立判断） |
|---|---|---|
| `tests/test_f34_eureka_guard_standalone.py::test_stop_terminates_exact_pid` | FAIL（rc=1）：stop 返回 `stopped=false, reason="stop incomplete"`（`guardKilled=false`） | 夹具用普通 `python -c sleep` 进程充当 guard，cmdline 不含 kernel_guardian；launcher 身份校验拒绝精确终止。与 1.0.0-d 资源阈值无关（既有夹具漂移，c 轮已登记） |
| `tests/...::test_launch_detached_live_pidfile_already_running` | FAIL：`AssertionError: 活守卫时不得 spawn` | 夹具 pid 写 `os.getpid()`（pytest 进程 cmdline 不含 kernel_guardian），新 launcher 判为陈旧 pidfile 而尝试 spawn。既有夹具漂移，与阈值无关 |
| `tests/...::test_stop_stops_supervisor_before_guard` | FAIL：`rc=1`（`stopped=false`, order=[supervisor,guard] 但 guard 身份不通过） | 夹具 pid 1000/1001 非真实进程且非 guard cmdline；身份校验不通过。既有夹具漂移，与阈值无关 |
| `test_f36_w5a_gaps.py::test_A10f_resolve_shared_kernel_port_static_no_runtime_ports` | FAIL：`assert 'resolveLeaseKernelPort' in body` | 断言 cherry `portSpectrum.ts` 旧函数名；当前文件已重构为 `tryResolveSharedKernelPort` 等。静态断言漂移，与本次修复无关 |

- 说明：本次选定 `-k` 集合不包含上述 4 个用例；失败为既有问题，非 1.0.0-d 资源阈值修复引入。

---

## 7. 剩余 6144 位置独立扫描（产品运行时 + cherry 源码/bundle）

扫描对象：win-unpacked `runtime/modules/**`、`runtime` 顶层（bridge/templates 等，0 命中）、`cherry-studio-v1.9/src/**`、`out/main/index.js`、`app.asar` raw、NSIS 源码。证据：`remaining_6144_scan.json` / `.out.txt`。

| 位置 | 6144 用途（实读） | 是否阻断启动/基本对话 |
|---|---|---|
| `aep/pool.py:142` `avail_floor_mb=6144` | `_spawn_concurrency` 低于 floor 退化为串行（不失败）；`decide` 低于 floor 目标缩到 `min_shards`（默认 1，仍服务会话）；`_resource_gate` 仅扩容门，越阈缩到 `min_shards` 或保持 | **否**（仅规模化节流/缩容，`min_shards>=1` 强制；活跃 session 只标 draining，不硬停；无扩容拒绝启动） |
| `aep/autoscaler.py:70` `avail_floor_mb=6144` | 决策降为 `min_shards` / resource_guard，仅自动扩缩 | **否** |
| `session/search_manifest.py:39,938` `AVAIL_MIN_MB=6144` | 仅在 `_bg_build` 后台构建 manifest 前检查；低于阈值直接返回，查询回退 walk（非阻塞） | **否**（仅后台索引节流，搜索仍可用） |
| `f34_*` / `u0_*` / `kernel_guardian` | 6144 仅 `RESOURCE_WARN_MB` 警告参考；硬门已 3072 | **否**（已验证） |
| `EurekaRuntimeManager.ts:46-47` / `out/main` | `RESOURCE_GATE_MB=3072`、`RESOURCE_WARN_MB=6144`；仅 `avail < 3072` 阻断，3072–6144 返回 `resource_tight` 警告可继续 | **否** |
| `模块14_崔判官系统/cui/f1/concurrency/bench.py:46,620` | 压测/基准工具 `AVAIL_FLOOR_MB=6144` | **否**（非产品启动/对话路径） |
| `contracts/*.md/json`、`compat/proposed_schemas/.../config_keys.schema.json` | 契约/文档/旧 schema 默认 6144 记录 | **否**（非求值代码） |
| `模块8_IDE协同面/dist/index.js` | 命中 `6144` 位于 `61440`（字体 glyph 范围数字） | **否**（非资源门） |
| `session/config.py` / `module17 state_envelope` | `safety_avail_floor_mb` 默认 **1024**（非 6144）；仅 run 安全阀 | **否** |

- AEP 用户设置覆盖：`session/settings.py` 的 `_validate` 在 adaptive 模式经 `AutoscaleConfig.from_dict(raw)` 接受 `avail_floor_mb`（并可经 settings.json / `EUREKA_AEP_AVAIL_FLOOR_MB` 覆盖）；仅影响扩缩决策，`min_shards` 下限 1。前端 UI 是否暴露该字段未验证 → 残余项。
- 结论：除已修复的 kernel/F34/AUX 硬门及 runtime gate 外，未发现其它会阻断启动或基本对话的 6144 硬门；AEP/搜索侧均为规模化/搜索节流。
- NSIS 8GB 文案：源码 `cherry-studio-v1.9/build/nsis-installer.nsh:545` 存在“系统最小内存建议为 8GB；低于 8GB 可能无法启动或运行受限。”；setup raw 扫描中文 8GB 文案（UTF-8/UTF-16LE）**未命中**（NSIS 压缩不可从二进制确认；raw ASCII `8GB` 命中 37 为偶发字节序列，不作文案证据）。

---

## 8. 残余 / 未闭合 / 不可判定

1. **安装器未运行**：未执行 `Eureka-Agent-1.0.0-d-x64-setup.exe` 实机安装、升级/卸载、首启；完整发布验收未闭合。
2. **未首启/未启真实 Electron UI**：未验证真实首启流程、预热指示、诊断导出按钮、UI 实机；仅 win-unpacked runtime Python 与隔离 kernel smoke。
3. **未做干净机测试**；未核验二进制签名。
4. **AEP 用户 settings 覆盖未实测**：`avail_floor_mb` 可经 settings API/settings.json/env 覆盖（adaptive）；未验证前端 UI 是否暴露，及用户覆盖后的实际行为；按源码仅影响扩缩。
5. **NSIS setup raw 不命中 8GB 文案**：仅源码有；二进制为压缩包，无法从 raw 直接确认。
6. **基准工具 6144**：`模块14 ... bench.py` 仍保留 6144（非产品启动/对话路径，未改动）。
7. **既有无关测试失败**：`test_A10f`（TS 静态断言漂移）与 `tests/test_f34_eureka_guard_standalone.py` 3 个身份夹具漂移用例独立复跑仍 FAIL；与本轮阈值修复无关，未掩盖。
8. **f34e 默认状态目录副作用**：kernel smoke 期间 f34e 默认写入 `win-unpacked/resources/runtime/test_reports/f34/f34e` 7 文件；已按精确清单清理并复核 win-unpacked 恢复 2,309 files / 2,420,646,316 B；其它进程/端口无残留。
9. **`--replace-stale-policy` 仅在打包态追加**（`KernelRuntimeProvider.isPackaged()`）：非打包 dev 共享核场景不追加，按设计未覆盖。
10. **未跑全量测试**（仅目标集 + 已知失败 4 例）；全量既有失败不属本次复核目标。

---

## 9. 证据文件（`test_reports/release_1_0_0_d/final_verify/`）

- `REPORT.md`（本文件）
- `final_scans.json`、`tmp/verify_package.py`、`tmp/verify_package.out.txt`
- `py_tests.json`、`tmp/run_py_tests.py`
- `run_smoke_d.py`、`smoke_kernel_d_result.json`、`smoke_kernel_d.out.txt`、`smoke/kernel_d/**`
- `run_legacy_e2e.py`、`legacy_e2e_result.json`、`legacy_e2e.out.txt`、`smoke/legacy_e2e/**`
- `pytest_summary.json`、`pytest_*.log`、`pytest_existing_fails.json`、`tmp/run_pytest_targets.py`、`tmp/run_existing_fails.py`
- `vitest_kernel_runtime_provider.log`、`vitest_kernel_runtime_provider.meta.json`、`tmp/run_vitest_krp.py`
- `remaining_6144_scan.json`、`remaining_6144_scan.out.txt`、`tmp/scan_remaining_6144.py`
- `tmp/pytest_tmp/**`、`tmp/f34d_evidence/**`（隔离临时数据）
