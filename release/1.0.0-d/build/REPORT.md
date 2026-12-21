# 1.0.0-d 打包执行报告（2026-12-19）

- 执行叶：打包执行叶（general 新会话）；未改动源码/配置/版本（`package.json` = `1.0.0-d`）。
- 结论：**归档 1.0.0-c 成功；preflight 332 PASS / 0 WARN / 0 FAIL；`pnpm.cmd pack:win:x64` 首次尝试 rc=0（373.19s）；1.0.0-d 安装包产出；修复件入包/阈值/VersionInfo/manifest/资产/Python 实测/隔离 smoke 全部通过。** 不宣称安装器/首启/UI 验收闭合。
- 写面：`cherry-studio-v1.9/dist`（打包自动产物）、`test_reports/release_1_0_0_d/**`；未触碰 `test_reports/release_1_0_0_c/**`、`release_1_0_0_b/**`。

## 1. 归档旧 dist 与环境（`build/env_and_archive_record.txt` / `env_snapshot.json`）

- 时间：2026-12-19T18:34:01；内存 avail=**10,258MB** / total=28,356MB（≥6144MB 门 PASS）；端口 23333/23336/8770/4096/5173/9334/24456/24457/24458 均 closed；匹配进程仅 MCP node 与本执行 python（无 electron/nsis/makensis）。
- 包装 env：`EUREKA_SPECTRUM_OFFSET` / `EUREKA_SKIP_RUNTIME_STAGE` / `EUREKA_INSTANCE_TAG` / `PYTHONPATH` / `PYTHONHOME` 均为未设置。
- 归档前 `dist`：2,311 files / 3,227,180,438 B；顶层 `Eureka-Agent-1.0.0-c-x64-setup.exe`（806,520,283 B，mtime 2026-12-19T17:34:55，sha256 `7c1908ea7eafb82a718405fbe4c28950308e5d65ffc254fa8a414d07f1bb8d00`，与现状一致）、`builder-debug.yml`（sha256 `a0fdd0aa…f4d84a`）、`win-unpacked`（2,309 files / 2,420,642,142 B）。
- `os.rename` 同盘 → **`D:\eureka_agent\test_reports\release_1_0_0_d\dist_1.0.0-c_archive`**（2,311 files / 3,227,180,438 B，逐字节规模一致保留）；归档后源 `dist` 不存在（`AFTER_SRC.exists=false`）。

## 2. preflight（`build/preflight_before.txt`）

- `node scripts/packaging-preflight.js`（Python subprocess，no-window，cwd=`cherry-studio-v1.9`，timeout 120s，env 清空上述 5 个变量）
- rc=0，elapsed=2.42s；**汇总：PASS=332 WARN=0 FAIL=0**。

## 3. 正式打包（`build/pack_attempt1.log` / `build/pack_meta.json`）

- `pnpm.cmd pack:win:x64`（Python Popen，no-window `0x08000000`，shell=False，cwd=`cherry-studio-v1.9`，timeout 1800s；5 个环境变量已移除）
- 开始 2026-12-19T18:34:13 → 结束 2026-12-19T18:40:26；**rc=0**，timed_out=false，**elapsed=373.19s**（输出 3,396 行；日志文件共 3,407 行）。
- staging：`python313._pth` 规范化为 `python313.zip | . | Lib\site-packages | ..\modules`；`bridge_guardian.py 已暂存（61635 bytes）`；modules 12 模块/500 文件/11.15MB；模块镜像 20 模块/784 文件/30.34MB；manifest components 含 `bridge_guardian`；`runtime bundle 校验通过`；总计 `4204 files / 1810.5MB`。
- NSIS：`building target=nsis file=dist\Eureka Agent-1.0.0-d-x64-setup.exe archs=x64 oneClick=false perMachine=true` → 签名 uninstaller/setup → rename 为 `Eureka-Agent-1.0.0-d-x64-setup.exe`。
- 日志扫描：`warning 6000`=**0**、`warning 6001`=**0**、`Error:`=**0**、`⨯`=**0**、`Exit code: 1`=**0**；无跳过暂存证据。
- 非致命警告（照实）：npm `Unknown env config` ×4、vite `[EVAL] Warning: Use of direct eval` ×2、node DEP0190、`dependency not found on disk`（非 win 平台 sharp-libvips 排除项）。

## 4. 最终 dist 与安装包（`build/postpack_evidence.json` / `.txt`）

### dist 顶层（仅 3 项，无残留）

| 条目 | 类型 / 字节 | mtime | sha256 |
|---|---|---|---|
| `D:\eureka_agent\cherry-studio-v1.9\dist\Eureka-Agent-1.0.0-d-x64-setup.exe` | 文件 / **806,530,825 B** | 2026-12-19T18:40:26 | **`dcd788b8a23dab1e901b666f92c066e5fe1c412f54821cbb25a0f61b0b586076`** |
| `D:\eureka_agent\cherry-studio-v1.9\dist\builder-debug.yml` | 文件 / 18,013 B | 2026-12-19T18:40:26 | `65876fcec87ccee609f428e8dccab4a274097be0b50fccef48458835c85ba5e9`（仅 patterns 配置） |
| `D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked` | 目录 / **2,309 files / 2,420,646,316 B** | — | — |

- dist 总计 2,311 files / 3,227,195,154 B；`top_matches_expected=true`、`unexpected_top=[]`、`nsis_7z_present=false`、`uninstaller_present=false`、`old_version_entries=[]`。
- **PE / VersionInfo**：`MZ`=true；`FileVersion=1.0.0-d`、`ProductVersion=1.0.0-d`、`ProductName=Eureka Agent`、`FileDescription=A powerful AI assistant for producer.`、`CompanyName=Eureka Agent`（`file_version_is_1_0_0_d=true`、`product_version_is_1_0_0_d=true`、`product_name_is_eureka_agent=true`）。
- **manifest（UAC）**：setup exe raw 扫描 `level="requireAdministrator"`（UTF-8）= **true**、ASCII `requireAdministrator` = true（UTF-16LE 未命中）。
- **`package.json`**：version=`1.0.0-d`（is_1_0_0_d=true）。

## 5. 修复入包核验

### 6 个修复文件（win-unpacked vs 源 `D:\eureka_agent\modules\模块0_核适配层\`；均存在、sha256 三方一致）

| 文件 | size | sha256 |
|---|---|---|
| `kernel_guardian.py` | 168,609 | `b3a7b35ae31688c97f89632e652cab183dd18d320b744d1f4097a06ae6374fba` |
| `u0_kernel_standalone.py` | 20,100 | `cd5bd6e5dd2623f13864a82ca9b6d78c1fac7f62e406eb75bf1f0d0619b4051e` |
| `f34_hang_guard.py` | 177,152 | `40376a8b7dff58dd965a2b42e16e82a285df7abe2ef516d8596db9c13d2ce2a0` |
| `f34_hang_guard_standalone.py` | 18,582 | `c017bb13b01021b77bdc482a92f07850fffa0ebf40e040b2d82c2161c8a2c1fd` |
| `f34_eureka_guard_standalone.py` | 45,285 | `027db41518e9af255a9332ca47a161869728eaa1aa7ffd9aabcf6b112165e0c4` |
| `u0_aux_guardian.py` | 57,734 | `893b40419c65a82de29f4bc27d66e3e02c6cd565d84262c0d33e620c5783736d` |

- `win_exists=true`、`win_matches_source=true`、`staged_matches_source=true`（6/6）。
- `kernel_guardian.py` 文本：`MIN_AVAIL_MB = 3072`=true、`MIN_SPAWN_AVAIL_MB = 3072`=true、`RESOURCE_WARN_MB = 6144`=true、`RESOURCE_POLICY_VERSION = 2`=true。
- `u0_kernel_standalone.py` 文本：`--replace-stale-policy`=true、`legacy_guard_stop_failed`=true。
- F34/aux：`has_old_6144_default=false`（4 个文件全部）；`f34_hang_guard.py` `DEFAULT_MIN_AVAIL_MB = 3072`；`u0_aux_guardian.py` `MIN_AVAIL_MB = 3072`；两个 standalone 均引用 `DEFAULT_MIN_AVAIL_MB`（默认 3072）。

### 其他入包项

| 项 | 结果 |
|---|---|
| `resources/runtime/manifest.json` | win-unpacked 与更新后 staging 同 sha `ba71f15e204f2b774889b2eaaf81bc4819375c22c8aad21dc47b5e67845660a2`（12,445 B）；sha/size/components/schemaVersion/generatedAt/modulesMirror 全 equal；`schemaVersion=1.0.0`、`generatedAt=2026-12-19T10:34:52.514Z`；components 版本 `bridge_guardian/templates/modules/public = 1.0.0-d`；`bridge_guardian` sha `8BEC36E0289C716C008F84809530280E42720C8FA6EE2AACE4A60EC8C1E5A399`（size 61635）与文件一致且仍为 `8bec36e0…a399`；modulesMirror 20 模块 / 784 文件 / 30,341,431 B |
| `python313._pth` | `python313.zip\n.\nLib\site-packages\n..\modules\n`；含 `..\modules`、无盘符 |
| `aep/pool.py` | win-unpacked = 源 = 1.0.0-c 归档同 sha `4b329984907ba97b9c55591e88b278021beb929a4c8538e2055095a6ef28970c`（unchanged_vs_1_0_0_c=true） |
| `app.asar` | 224,135,100 B，sha256 `889c62a9dbc215f9653cdc1766a4ddaa1af976d25fd7f7c233f2276816365cc6`，mtime 2026-12-19T18:36:15；raw 扫描：`--replace-stale-policy`=true、`eureka-diagnostics:export`=true、`导出诊断包`=true、`预热未完成`=true、`resource_tight`=true、`model_context_overflow`=true（另有 `Eureka-Diagnostics`/`EurekaDiagnostics`/`系统内存偏紧`/`EUREKA_SPAWN_UNSUPPORTED_PACKAGED`=true）；asar 内 `package.json` 解析 version=**1.0.0-d**（name=EurekaAgent） |
| `out/main/index.js` | 27,285,009 B，mtime 2026-12-19T18:34:23，sha256 `ca9392c269f0733f1956e8f2bf779a4d15eb27b084db7ee70f553a9564503517`；raw 扫描 `--replace-stale-policy`=true、`eureka-diagnostics:export`=true、`导出诊断包`=true、`预热未完成`=true、`resource_tight`=true、`model_context_overflow`=true |
| `out/renderer` | 3 个命中文件：`dnd-CNVikUzz.js`（`resource_tight`）、`i18n-DFuimMvv.js`（`导出诊断包`/`预热未完成`/`resource_tight`）、`index-BHjfCsEY.js`（`resource_tight`） |
| provider seed | 仅 1 份 `provider_contract.json`，sha256 `dee9a6307ef940379308cf6b52613a83a97ce20b758347138d5eb8ac39740155`，context=1000000 |
| TUI | 2,949,632 B，sha256 `571b21009d5caea838468bd2d31bccc1562a48eb8a315ee5cd1e82dffe3f83bb` |
| KEEP.txt | `git/tmp` 为目录；`KEEP.txt` 47 B，sha256 `2281ce5679fb86301bc4d611d3e464d5cadb7a73d1c02c6db34bd344e4a7f373` |
| session 三文件 | 源 / staged / win-unpacked 三处同 hash：`execution.py` `c89d1ed9…edb37`、`model_runner.py` `1c96d508…3bbf`、`provider_runner_pool.py` `5f0a5331…b6a1` |
| openapi-spec | sha256 `4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef`（未变） |
| 污染扫描 | `test_context_*.py`=0；win-unpacked runtime `__pycache__`=0、`.pyc/.pyo`=0 |

## 6. win-unpacked Python 实测（`build/postpack_evidence.json.smoke`）

环境：`dist\win-unpacked\resources\runtime\python\python.exe`；cwd=`build\smoke_cwd`（临时）；移除 `PYTHONPATH`/`PYTHONHOME`/`EUREKA_*`；`PYTHONDONTWRITEBYTECODE=1`；无窗；每项 timeout 30s。

| 测试 | rc | 结果 |
|---|---|---|
| `find_spec('模块0_核适配层')` / `find_spec('模块i_EurekaProkaryon')` | 0 | 两者均非 None（ModuleSpec origin 指向 win-unpacked runtime\modules）✅ |
| `-m 模块0_核适配层.u0_kernel_standalone --help` | 0 | 输出含 `--replace-stale-policy` ✅ |
| 常量导入 `kernel_guardian` / `f34_hang_guard` / `u0_aux_guardian` | 0 | `KG 3072 3072 6144 2 \| F34 3072 \| AUX 3072` ✅ |
| `import bridge_guardian`（sys.path 插 runtime） | 0 | 解析到 `win-unpacked\resources\runtime\bridge_guardian.py` ✅ |
| `-m 模块i_EurekaProkaryon.aep.shard_worker --help` | 0 | 输出 usage（`--shard-id`/`--host`/`--port`）✅ |
| `-m 模块0_核适配层.u0_kernel_standalone --status` | 0 | 只读 JSON：`guardPresent=false`、`leasePresent=false`、`f34Guard.state=absent`；未启动真 guard、未杀非本进程 |
| 测试后 win-unpacked | — | 2,309 files 前后一致；added/removed/changed 均 `[]`；runtime `__pycache__`=0、`.pyc/.pyo`=0、`test_context`=0 |

## 7. 隔离 smoke（`smoke_tmp/smoke_kernel_result.json` / `smoke_tmp/cleanup_record.json`）

- 脚本：`test_reports/release_1_0_0_d/smoke_kernel_win_unpacked.py`（复用 c 轮隔离方法；运行 `win-unpacked` runtime Python；临时端口 **24457**；truth/lease/guard/locks/logs 全在 `release_1_0_0_d/smoke_tmp/kernel`；未改 `D:\EurekaCache`；未传 `--replace-stale-policy`；60s healthz deadline）。
- **verdict=PASS**：launch_rc=0；guardPid=13548；`/healthz` 200（6.75s）；`POST /session` **201**（session_id `ses_ysrmvnzklhdxybz5h5afgsbm`）；`GET /session/status` 200；lease 与 guard 文件 `state=ready`（guard 记录 `resourcePolicyVersion=2` / `spawnGateMb=3072` / `warnBelowMb=6144`）；`--stop` rc=0；fallback_kills=[]；端口 24457 停止后 closed；own_after=0。
- 清理：该 smoke 的 f34e guard 在 `win-unpacked\resources\runtime\test_reports\f34\f34e\` 下创建了 7 个运行文件（mtime 18:44:00–18:44:01；smoke 前 2,033 runtime files → 后 2,040，新增列表精确为这 7 个，此前该目录不存在）。已精确移除仅该 `runtime\test_reports` 目录并复核：win-unpacked 恢复 **2,309 files / 2,420,646,316 B**，runtime **2,033 files**，pycache/pyc/test_context=0，无残留 smoke 进程、端口 24457 closed。

## 8. 残余 / 说明

1. 未运行安装器、未做首启/干净机/UI 活测；不宣称安装/首启/UI 验收闭合。
2. setup raw 扫描 8GB 文案（UTF-8/UTF-16LE）未命中（NSIS 压缩，未从二进制确认）；本项非本轮强制项。
3. 非致命构建警告照实保留（npm Unknown env ×4、vite direct eval ×2、DEP0190、非 win sharp-libvips 排除）；`warning 6000/6001`=0、`Error:`/`⨯`/`Exit code: 1`=0。
4. 隔离 smoke 期间 f34e guard 自行写入 `runtime\test_reports\f34\f34e` 7 个运行文件，已按上节精确清理并复核。
5. `--status` 显示无本地 guard/lease 残留（未启动真 guard；未对非本进程做任何操作）。

## 9. 证据文件（`test_reports/release_1_0_0_d/`）

- `build/env_snapshot.json`、`build/env_and_archive_record.txt`
- `build/preflight_before.txt`
- `build/pack_attempt1.log`、`build/pack_meta.json`
- `build/postpack_evidence.json` / `.txt`
- `build/REPORT.md`（本文件）
- 脚本：`build/archive_and_env.py`、`build/run_preflight.py`、`build/run_pack.py`、`build/postpack.py`、`smoke_kernel_win_unpacked.py`
- 归档：`dist_1.0.0-c_archive/`（1.0.0-c 产物完整保留）
- smoke：`smoke_tmp/smoke_kernel_result.json`、`smoke_tmp/cleanup_record.json`
