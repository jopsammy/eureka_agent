# Leaf B — 核内 Windows Job Object 根治 aep shard 孤儿（证据）

> 角色：Leaf B（叶）。**不宣称 f48 全局闭合**；本目录只交 B 的闭合证据，最终验收归上级/人类。
> 外部在跑栈（共享核 pid 13200 / 端口 23336 / shard pid 17812）**全程未触碰**：本叶只按
> **自己 spawn** 的 PID 精确 `taskkill /PID /F`（**不带 /T**），未按名/端口杀。

## 1. 改动清单
| 文件 | 说明 |
|---|---|
| `modules/模块i_EurekaProkaryon/aep/job_object.py`（新） | Windows ctypes Job Object 封装：`CreateJobObjectW` + `SetInformationJobObject(JobObjectExtendedLimitInformation=9, KILL_ON_JOB_CLOSE=0x2000)` + `AssignProcessToJobObject`；`create_kill_on_close_job()` / `assign_process()` / `close_job()`；非 Windows no-op；任何 ctypes 失败只返回 None/False 不抛。 |
| `modules/模块i_EurekaProkaryon/aep/pool.py`（改） | `__init__` 建 `self._job` / `self.job_assign_failures`；新增 `_ensure_job()`（惰性、每 Pool 一次）/ `_bind_proc_to_job()`；`_spawn_shard_proc` 在 Popen 成功后**立即** assign（早于等就绪）；`shutdown()` 末尾（stop 全部 shard 后）关 job。 |
| `modules/模块i_EurekaProkaryon/session/server.py`（改） | 新增 `_install_shutdown_fallbacks(pool)`：`atexit.register` + `SIGINT/SIGTERM/SIGBREAK` handler 调 `pool.shutdown()`（幂等、吞异常、抛 `KeyboardInterrupt` 保持既有退出语义）；`main` 中 build_runtime 后调用。优雅路径本已存在：`app.stop()`→`router.shutdown()`→`pool.shutdown()`（router.py:2466）。 |
| `modules/模块i_EurekaProkaryon/aep/test_job_object.py`（新） | 通道 A：真进程 job 语义 GREEN / 红先证反事实 / pool 绑定集成（假 Popen）。 |

写边界内，未改 `start_dev.py` / `public/` / `.eureka/` / `current-note`；未改变更档（非本叶写面，交中层补结果）。

## 2. Job 嵌套降级策略（实际实现）
- 默认 `CreateJobObjectW(NULL attr)` → 句柄**不可继承**（实测 `HANDLE_FLAG_INHERIT=0`），子进程不持 job 句柄，避免「父死子持句柄 → job 不关 → 不杀」。
- Windows 8+ 支持**嵌套 job**：核若已在祖先 job 内，`AssignProcessToJobObject` 正常成功（子进程纳入本 job 形成嵌套）。
- 若仍 `ERROR_ACCESS_DENIED(5)`：对本 job 追加 `JOB_OBJECT_LIMIT_BREAKAWAY_OK(0x0800)` 后**重试 assign 一次**；仍失败 → `assign_process` 返回 False，pool 计 `job_assign_failures` 但 **spawn 继续**（fail-open spawn + fail-closed 计数）。
- **不**在 Popen 注入 `CREATE_BREAKAWAY_FROM_JOB`：祖先 job 不允许 breakaway 时该 flag 会让 CreateProcess 失败，把「缺保护」升级成「起不来」，违背 fail-open spawn。

## 3. 通道 A 结果（RED → GREEN 两跑）
- `green_run.log`：`test_job_object.py` **6 passed**。
- `red_first_two_run.log`（同一判据 `child_died` 两跑）：
  - **RED 臂（无 job）**：helper=34996 / child=33648，强杀 helper 后 `child_died=False`（child 存活）→ 断言「child 应死」**失败**。
  - **GREEN 臂（有 job）**：helper=24204 / child=32924，强杀 helper 后 `child_died=True`（child 随死）→ 断言**通过**。
  - 结论：判据非恒真（no_job=False, with_job=True）。
  - 备注（红先证当场抓到）：首次 GREEN 因**测试 helper 模板** `_use_job=(1 == "1")` 恒 False（YAML 替换把 `1` 写成裸整数）导致 GREEN 假失败；红先证暴露后修正为 `True/False`。这本身证明两跑制有效。
- `job_flags_probe.log`（OS 原语探针）：`LimitFlags=0x2000`、`HANDLE_FLAG_INHERIT=False`、显式 `close_job` 后 child(18244) `DEAD`。
- 回归（全绿）：
  - `regression_aep.log`：`test_pool_concurrent_spawn` + `test_capacity` + `test_autoscaler` = **24 passed**。
  - `regression_aep_server.log`：`test_aep` + `test_server_system_hint` = **20 passed**。
  - 未跑：session 中需真实 provider 的用例（避免真实模型/密钥触发），以及需要真实 gateway 的 shard_worker 端到端（本叶用假 Popen 隔离，属受控范围）。

## 4. 「强杀父→shard 随死」实测
- GREEN 臂：`taskkill /PID 24204 /F`（**不带 /T**，不连带子进程）后，job 句柄随 helper 进程终止关闭 → OS 杀 child 32924；轮询 `child_died=True`。
- 原语探针：显式 `close_job` 等价持有者死亡，child 18244 `DEAD`。
- 即：核被 `taskkill /F`/崩溃（无优雅路径）时，OS 级兜底杀 shard。**根因修复成立**（非仅 atexit 兜底）。

## 5. 残余 / 风险
- **job 嵌套**：Win8+ 默认成功；旧系统 / 祖先 job 禁止时走降级（见 §2），spawn 不破但缺 OS 级保护 → 依赖 `pool.shutdown()` 优雅路径 + Leaf A 死父扫描。
- **非 Windows**：`job_object` 全 no-op（返回 None/False），孤儿防护依赖进程组/atexit/server 兜底（现状；本叶未改 POSIX 语义）。
- **assign 失败**：计入 `pool.job_assign_failures`，shard 仍可用但缺 job 保护。
- **shutdown 关 job 边界**：仅在 `pool.shutdown()`（真正收尾、全部 stop 之后）关 job；池复用期间不关。shutdown 后 Pool 不应复用（现状即如此）。
- **atexit/signal 不覆盖 `taskkill /F`/崩溃**：这正是 job 才是根因的原因；兜底只覆盖能跑到 Python 收尾的退出路径。

## 6. 证据文件清单（本目录）
- `README.md`（本文件）
- `redfirst_two_run.py` / `red_first_two_run.log`（红先证两跑）
- `job_flags_probe.py` / `job_flags_probe.log`（OS 原语：LimitFlags/继承/close 杀子）
- `green_run.log`（test_job_object 6 passed）
- `regression_aep.log`（24 passed）
- `regression_aep_server.log`（20 passed）
