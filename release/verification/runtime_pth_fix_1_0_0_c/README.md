# 1.0.0-c 随包 Python 模块路径 / 根级依赖修复 — 证据（test_reports/runtime_pth_fix_1_0_0_c/）

时间：2026-12-19（本地）；叶：1.0.0-c 运行时打包根因修复叶（general，续接）。

## 改动（本轮续接）

- `cherry-studio-v1.9/scripts/before-pack.js`
  - `478-501`：`RUNTIME_ROOT_DEP_FILES = ['bridge_guardian.py']` + `stageRuntimeRootDeps()`（fail-loud：源缺失/非文件/<1024 bytes；仅复制真实运行依赖，不复制 dev-only 根脚本）
  - `1329-1332`：`writeRuntimeManifest` components 登记 `bridge_guardian: componentFromFile('bridge_guardian.py', {version: appVersion, license: 'project-internal (Eureka Agent)'})`
  - `1427`：`assertRuntimeBundle` 必检 `['runtime root bridge_guardian', 'bridge_guardian.py']`；`1513-1521` 非空/>=1024 bytes 校验；缺失前缀 `rootDepMissing`
  - `1595`：`stageRuntimeBundle` 中 `stagePythonRuntime()` → `stageRuntimeRootDeps()` → `stageRuntimeModules()`，manifest/assert 在全部 staging 之后
  - `1610-1611`：导出 `stageRuntimeRootDeps` / `RUNTIME_ROOT_DEP_FILES`
- `cherry-studio-v1.9/scripts/packaging-preflight.js:987-1040`：新增 6 条 `bridge_guardian` 断言（源存在/尺寸、staged 存在/尺寸、与源 sha256 一致、manifest components.bridge_guardian 已登记）；保留既有 `_pth` 4 条及全部旧断言。
- `cherry-studio-v1.9/resources/runtime/bridge_guardian.py`：经 `stageRuntimeRootDeps()` 暂存（61635 bytes，sha256 `8BEC36E0289C716C008F84809530280E42720C8FA6EE2AACE4A60EC8C1E5A399`，与源一致）。
- `cherry-studio-v1.9/resources/runtime/manifest.json`：components 新增 `bridge_guardian`（按 `componentFromFile` 同形结构；`paths:['bridge_guardian.py']`、`size:61635`、`version:1.0.0-b`）。
- 变更档 `.trae/documents/20261219_模块0_随包Python模块路径修复.md`（已更新本轮）。

## 关键结果（本轮）

| 项 | 结果 | 证据 |
|---|---|---|
| node --check 两脚本 | 均 rc=0 | `check2_*.txt`、最终运行输出 |
| preflight 最初基线（第一轮前） | PASS=318 WARN=0 FAIL=2（2 dist 存量） | `preflight_baseline.txt` |
| preflight 第一轮 _pth 修复后 | PASS=322 WARN=0 FAIL=2（+4 新 PASS） | `preflight_after.txt` |
| preflight 本轮 staging 前（红） | PASS=320 WARN=0 FAIL=7（源 2 新 PASS；staged 存在 FAIL；另有外部 NSIS 4 FAIL） | `preflight_pre_bridge_staging.txt` |
| preflight 本轮 staging 后 / final | PASS=324 WARN=0 FAIL=6；新增 6 条 bridge 断言全 PASS；剩余 FAIL=2 dist 存量 + 4 外部 NSIS | `preflight_after_staging.txt`、`preflight_final.txt` |
| staged bridge_guardian | 61635 bytes，sha256 与源一致；manifest components.bridge_guardian 已登记 | `stage_bridge_guardian_output.txt` |
| 导入验证 | 随包 python `sys.path.insert(0,<runtime>); import bridge_guardian` rc=0，`__file__` 指向 staged 文件 | `bridge_guardian_import_after_staging.json` |
| kernel smoke 轮次一（修根级依赖前） | FAIL：launcher rc=2 `lock_error: bridge_guardian 不可用`；healthz 未起；端口释放 | `smoke_result.json` |
| kernel smoke 轮次二（staging 后） | launcher rc=0，guardPid=9600；server 监听 24436；`/healthz` 60s 内持续 503；lease 未生成；guard degraded；`--stop` rc=0 但 kernelPid=null，孤儿 9428 已按 cmdline 校验精确终止，24436 释放 | `smoke_kernel_after_staging.json`、`smoke_after_staging/kernel/**`、`cleanup_orphan_kernel_server.json` |
| 分片 import 直接复现 | `python.exe -m aep.shard_worker ...`（cwd=模块i）rc=1 `ModuleNotFoundError: No module named 'aep'`；sys.path 无 cwd | `shard_worker_import_failure.json` |
| 清理 | 无残留 python 进程/24436/24470/8770 监听；本轮 runtime `__pycache__` 13 项按创建时间清理；staged 文件/manifest 保留；dist 未动 | `cleanup_own_artifacts_pass3.json`、最终进程/端口检查输出 |

## 关键文件

- `stage_bridge_guardian.js` / `stage_bridge_guardian_output.txt`
- `preflight_pre_bridge_staging.txt`、`preflight_after_staging.txt`、`preflight_final.txt`
- `kernel_smoke_after_staging.py`、`smoke_kernel_after_staging.json`、`smoke_after_staging/kernel/{guard.json,guard_events.jsonl,kernel_stdout.log,guard_stdout.log,logs/kernel.log,birth/*.json}`
- `cleanup_orphan_kernel_server.json`、`shard_worker_import_failure.json`、`verify_bridge_import.py`、`bridge_guardian_import_after_staging.json`
- `cleanup_pass3.py`、`cleanup_own_artifacts_pass3.json`

## 残余（摘要；详见变更档第四章）

1. **新真实缺口（轮次三已修复）**：`aep/pool.py` `_worker_cmd` 改为 `-m 模块i_EurekaProkaryon.aep.shard_worker`（`..\modules` 可解析、保留 cwd/env 语义）；kernel smoke 轮次三 `/healthz` 200 + `POST /session` 201 通过，7 分片 healthy，stop 后无残留。见下节。
2. `bridge_guardian.py` staging 缺口本轮已修复并验证 launcher rc=0。
3. `u0_http_bridge --help` 不支持（无 argparse；上一轮实测 60s 超时并清理）。
4. 外部并发修改 `build/nsis-installer.nsh`（mtime 16:54:19）引入 4 条 preflight FAIL；非本叶改动面。
5. 未改 1.0.0-b dist；无 win-unpacked 新产物验证；未完整打包；版本号未改，未宣称 1.0.0-c 闭合。

## 轮次三：分片入口模块全名（2026-12-19 17:12）

- 代码：`modules/模块i_EurekaProkaryon/aep/pool.py:6,483-493` 改 `Pool._worker_cmd` 为 `-m 模块i_EurekaProkaryon.aep.shard_worker`（docstring 同步；cwd/env 语义不变）；`aep/test_pool_concurrent_spawn.py` 新增 `test_worker_cmd_uses_module_qualified_entry()`（未删既有断言）。
- 暂存副本：`cherry-studio-v1.9/resources/runtime/modules/模块i_EurekaProkaryon/aep/pool.py` 与源同 sha256 `4B329984907BA97B9C55591E88B278021BEB929A4C8538E2055095A6EF28970C`（供 smoke；未动 dist）。
- 入口可行性：`python.exe -m 模块i_EurekaProkaryon.aep.shard_worker --help` 在模块 cwd 与临时 cwd 均 rc=0（`shard_worker_qualified_entry_help.json`；`_pth` 仅 `..\modules`，无 PYTHONPATH）。
- 单测：`python -m pytest modules/模块i_EurekaProkaryon/aep/test_pool_concurrent_spawn.py modules/模块i_EurekaProkaryon/aep/test_capacity.py -q` → `14 passed in 5.86s` rc=0（`test_pool_concurrent_spawn.py` 单独 6 passed in 1.11s）。
- kernel smoke 轮次三（`kernel_smoke_round3.py` / `smoke_kernel_round3.json`，端口 24436，临时目录/DB，无 PYTHONPATH）：
  - launcher rc=0，guardPid=13732；`/healthz` 200（3.29s），`ready:true`，`pool n_current=7/n_target=7`，7 分片均 `healthy`（pid/port 见 healthz body）；kernel server pid=17132。
  - `POST /session` → 201（`session_id=ses_c2a55oux3dsbhwdz63kxzewz`，`executor_shard_id=shard-1`，`state=idle`）；`GET /session/status` → 200（`type=idle`）。
  - 7 个分片命令行为 `python.exe -m 模块i_EurekaProkaryon.aep.shard_worker --shard-id shard-N --host 127.0.0.1 --port 0`（children of 17132）。
  - 日志：`kernel_stdout.log` `[exec] listening ... shards=7 state=ready`、`startup orphan reconcile ... shard_count:7`；`guard_events.jsonl` `spawn_ok pid=17132 leaseId=...`、`startup_orphan_reconcile ok=true`；`kernel_stderr.log` 仅 stop 阶段连接重置 traceback。
  - 清理：`--stop` rc=0 `guardKilled=true / kernelPid=17132 / kernelKilled=true / leaseRemoved=true / f34Guard.stopped=true`；`fallback_kills=[]`；端口 24436 释放；stop 后残留进程 0（含分片）；runtime 运行期 `test_reports/f34e` 与 `__pycache__` 已清（`cleanup_own_artifacts_pass4.json`、`cleanup_own_artifacts_pass5.json`）；无残留 24436/24470/8770 监听。bridge 未重跑（上轮 PASS）。
- 旧入口 grep 残余：`aep/pool.py` 仅 docstring 说明；`aep/shard_worker.py:3`、`session/README.md:11`、`session/server.py:8` 为文档旧写法（未改，按写面）；根 `kill_eureka_dev.py:80` / `start_dev.py:5113-5134` 子串匹配仍兼容新入口；`_freeze/**` 未动。
