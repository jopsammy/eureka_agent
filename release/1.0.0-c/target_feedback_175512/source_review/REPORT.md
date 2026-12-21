# source_review — 独立源码复核报告（target_feedback_175512）

- 角色：独立源码复核叶（general 新会话，非实现者）；未改产品源码/配置/测试/dist/resources；未打包；未调用 question；仅在本目录写报告/日志/临时脚本。
- 复核日期：2026-12-19（+08）。
- 输入：`test_reports/release_1_0_0_c/target_feedback_175512/DIAGNOSIS.md`、原诊断 zip（`test_reports/首期实施/Eureka-Diagnostics-20261219-175512.zip`）、当前工作区源码与测试。
- 方法：逐行读源码 + 独立复跑测试 + 独立边界脚本（`edge_checks.py`，日志 `logs/12_edge_checks.log`）+ 只读核对诊断 zip 原件。

## 三值结论

**结论：FINDINGS（非阻断）**

- 核心需求（目标机 8GB/avail 3.5–4.1GB：kernel spawn 硬门 3072、6144 仅警告；旧 1.0.0-c guardian 在新包打包态冷启时被精确停止后重拉；flag 不转发；非打包态不变；F34-E/F34-hang/aux 默认 3072 且 `0` 禁用；AEP/search 6144 仅规模化/性能）在**当前源码 + 单测**层面成立，未发现会阻断目标机修复的缺陷。
- 但严格按「不会误杀非本 guardian/他实例」审查，存在**非阻断逻辑缺口/残余**（F1/F2 等，见问题清单）；且**当前打包暂存区 `resources/runtime/modules` 仍是旧 6144 版本**（F5），在 re-stage/重新打包并真机验证前不能宣称目标包已闭合。因此不标纯 PASS，也不标 FAIL/UNDECIDABLE（源码可判）。

---

## 一、逐项核实

### 1. 3072 硬底 / 6144 仅警告在真实路径生效

| 层 | 证据（file:line） | 核实结果 |
|---|---|---|
| Kernel guardian spawn gate | `modules/模块0_核适配层/kernel_guardian.py:126,128,129,130`（`MIN_AVAIL_MB=3072` / `MIN_SPAWN_AVAIL_MB=3072` / `RESOURCE_WARN_MB=6144` / `RESOURCE_POLICY_VERSION=2`）；`:2644-2650` `if avail is not None and avail < MIN_SPAWN_AVAIL_MB` → emit `spawn_gate_denied`（`requiredMB=3072, warnBelowMb=6144, policyVersion=2`）并 `_record_failure("spawn_gate")`，不 spawn | 3072 硬门 + 6144 仅元数据/告警参考，成立 |
| Cherry 统一资源门 | `cherry-studio-v1.9/src/main/services/EurekaRuntimeManager.ts:46-47,1421-1441`：`avail < 3072` → blocked `resource_gate`；`3072 ≤ avail < 6144` → `ok:true` + warning `resource_tight`（`warnBelowMb=6144, blockBelowMb=3072`）；`≥6144` → ok | 3072 硬底 / 6144 仅警告在入口成立；zip `prewarm_started` 曾实发 `resource_tight` |
| Guardian record / status 兼容 | `kernel_guardian.py:1930-1958` 新增 `resourcePolicyVersion/spawnGateMb/warnBelowMb`，既有字段全保留；`:3433-3447` `status_report` 仅在 `guard` 下追加三键；旧 record 缺字段时 `resourcePolicyVersion=record.get(...) or 0`、其余 `None`（`:3444-3446`） | 既有字段不破坏；旧 record 按 legacy 0 暴露不伪造；`kernel_sidecar.schema.json` 是 lease 契约（`kind const kernel_lease`, `additionalProperties:false`），guard record 不在其校验范围，新增键未触碰 `public/schema`；lease payload/校验测试通过 |
| F34-hang / F34-E | `modules/模块0_核适配层/f34_hang_guard.py:125-126,410`（`DEFAULT_MIN_AVAIL_MB=3072`，`Config.min_avail_mb=3072`）；`:3448-3449` `avail < min_avail_mb` → stop；`:4071` parser default 3072；`f34_eureka_guard.py:179,2610-2631` `EurekaConfig(base.Config)` 继承并透传 `min_avail_mb`；`f34_eureka_guard_standalone.py:352` 转发 `--min-avail-mb`，`:748-753` `_effective_min_avail_mb` 缺省 3072，`:756-784` watch/`:943-1025` `_resource_backoff` 使用同一值；`f34_hang_guard_standalone.py:61,387` 转发/默认同为 3072；`f34_guard_supervisor.py:164-190` 用 `f34e.make_args()`（parser 默认 3072） | 默认 3072 全链路一致（含 supervisor → standalone → guard）；`RESOURCE_WARN_MB=6144` 仅警告引用常量，不参与 stop |
| Aux guardian (HSG/CUI) | `modules/模块0_核适配层/u0_aux_guardian.py:69-72,484,553,760-763`（`MIN_AVAIL_MB=3072`，`avail < min_avail_mb` → `_allow_spawn=False` + `resource_low`）；`:1003-1005` 资源不足只进 `waiting_resource` 不 spawn，不杀已活 ward；`u0_hsg_standalone.py:283` / `u0_cui_standalone.py:328` 构造 `AuxGuardian` 未传 min_avail → 用默认 3072 | 目标机 3.5–4.1GB 允许 ward spawn；现有 30 个 aux 单测全过 |
| `0` 禁用语义 | `f34_hang_guard.py:3448`：`min_avail_mb=0` 时 `avail < 0` 恒 false（`edge_checks.log`：min=0 avail=0/100 → `stop_reason None`）；`f34_eureka_guard_standalone.py:1001`：min=0 且 avail 可读 → 立即 `resource_backoff_resume`；aux `u0_aux_guardian.py:760` 同 `<` 语义 | 主语义成立（corner：若 avail_probe 返回 None，backoff 仍等到超时，见 F4） |
| 写 record/status 既有测试 | `test_u0_kernel_guardian.py` 57 passed；`test_f36_w5a_gaps` resource/A14 7 passed；`test_kernel_guardian_prokaryon.py`（含 lease 对 `public/schema/kernel/kernel_sidecar.schema.json` 校验）通过 | 未发现既有字段/契约破坏 |

### 2. 旧 guardian 替换与打包/非打包路径

- **启动判定与替换（`modules/模块0_核适配层/u0_kernel_standalone.py`）**
  - `:133-150`：读 guard record；`live_guard = old_pid && pid_alive(old_pid) && !force && _looks_like_guard(int(old_pid))`；活 guard 且 `replace_stale_policy=False` 或 `current_policy >= RESOURCE_POLICY_VERSION(2)` → `already_running`（不 stop、不 spawn）；legacy（缺失 policy=0 或 <2）且 `replace_stale_policy=True` → 进入 stop。
  - `:151-174`：调用 `kg.stop_flow`（默认 `stop_pid` 单 PID `tree=False`，不树杀/不按名；只停 lease 中 `guardPid == old guard pid` 的核）；`stop_flow` 抛异常或 `old_pid` 仍活或 `kernelPid` 仍活 → `legacy_guard_stop_failed`，**不 spawn 第二个 guard**；旧 record 在 stop_flow 中被移除。
  - `:179-237`：成功停止后取得 `launch_lock`，构造全脱离 guard 命令并 spawn；`--replace-stale-policy` 只在 `main:333-334` 解析、`main:428-434` 传入 `launch_detached`，不在 `_forward_args:270-319` 中 → 不转发给 guard（若转发 guard argparse 会拒绝）。
  - 非打包/默认：`replace_stale_policy` 默认 False，现有 `already_running` 语义不变；`--force` 仍为显式危险开关。
  - 单测：`test_u0_kernel_guardian.py:963-1133`（replace success / current policy keep / default no replace / stop fail / stop exception / CLI 不转发）全部通过；独立脚本 `edge_checks.log` 复核：legacy guard 停后 kernel 仍活 → `launched=False legacy_guard_stop_failed` 0 spawn；legacy guard 仍活 → 0 spawn；PID 复用为无关进程（cmdline 不匹配）→ 不调用 stop、正常 spawn（不误杀）；CLI `--replace-stale-policy` 仅消费不进 `guard_args`。
- **Cherry 冷启路径（`cherry-studio-v1.9/src/main/services/KernelRuntimeProvider.ts`）**
  - `:631-649` `buildColdStartArgs`：`const args=['-m', KERNEL_COLD_START_MODULE]; if (this.isPackaged()) args.push('--replace-stale-policy'); if (!target) return args; ...` → 无 target/有 target 所有 coldStart 路径均带 flag；`:459-494` 仅此一处 spawn 冷启 helper；`:328` `defaultStopOwned` 的 `--stop` 不带该 flag。
  - `isPackaged()`：`:263-266` 默认读 env `EUREKA_IS_PACKAGED/EUREKA_PACKAGED === '1'`；真实 Electron 打包路径由 `cherry-studio-v1.9/src/main/index.ts:672-674` 注入 `isPackaged: () => deps.isPackaged`，`deps.isPackaged = app.isPackaged`（`index.ts:674`），且 `packagedBootstrap.ts:122` 最早（`index.ts:4` 先于 `@main/config`）设置 `EUREKA_IS_PACKAGED=1`。测试注入 `isPackaged: () => true` / env，均按预期。
  - 非打包态：测试断言最小 argv `['-m','模块0_核适配层.u0_kernel_standalone']` 不带 flag；打包态两份测试断言追加 flag（含 target 定向 argv）。
  - vitest：`KernelRuntimeProvider.test.ts` 18 passed；`EurekaRuntimeManager.test.ts` 30 passed。

### 3. 仍存在 6144 的产品运行时位置与分类

全仓源码扫描（`modules` 排除 `_freeze/data/tests`、`cherry-studio-v1.9/src`；另核 zip/run 时不覆盖）后，剩余**产品运行时** 6144：

| 位置 | 归类 | 是否阻断启动/基本对话 | 依据 |
|---|---|---|---|
| `modules/模块i_EurekaProkaryon/aep/pool.py:142` (`PoolConfig.avail_floor_mb=6144`)，`561-575` / `1611-1612` / `1654-1688` / `1718-1723` | **规模化/扩缩节流（保持）** | **否**：`_spawn_concurrency` 在 `avail<=floor` 时仅降为串行并发 1；`decide` 强制 `min_shards`/`resource_guard:avail`；`scale` 扩前门拒绝/缩到 min；初始 spawn 不经过 `_resource_gate`，默认 `min_shards=1` 可分片服务基本对话 | 读源码 + 现有设计；env `EUREKA_AEP_AVAIL_FLOOR_MB`/settings 是否覆盖不可判定（zip 无 `D:\EurekaCache\eureka\aep\settings.json`） |
| `modules/模块i_EurekaProkaryon/aep/autoscaler.py:70,85,105,143` (`avail_floor_mb=6144`) | **规模化/扩缩节流（保持）** | **否**：`evaluate` 在 avail<floor 时 desired=min_shards、reason `resource_guard:avail`，不杀进程、不阻断单分片会话 | 同上 |
| `modules/模块i_EurekaProkaryon/session/search_manifest.py:39` (`AVAIL_MIN_MB=6144`)，`934-950` `_bg_build` 早退 | **性能/搜索节流（保持）** | **否**：`warm_manifest` 只调度 daemon 线程（`execution.py:2027-2036,2866` 包裹 try/忽略，非阻塞）；avail<6144 跳过 manifest 后搜索走 walk 回退，不阻断会话/对话 | 读源码；调用点非阻塞 |
| `modules/模块i_EurekaProkaryon/compat/proposed_schemas/prokaryon/config_keys.schema.json:68` `avail_floor_mb default 6144` | **AEP 配置 schema（跟随 AEP 保持）**；另 `contracts/architecture_contract@0.json:127`/`contracts/*.md` 仍写 `resource_gate_avail_mb>=6144` | 否（AEP 非启动门）；**文档/契约与 3072 新政策存在口径差**，若后续统一 AEP 阈值须走契约变更 | 纯配置/契约文本，不是运行时 spawn 门 |
| `modules/模块0_核适配层/f34_hang_guard.py:126`、`kernel_guardian.py:129` `RESOURCE_WARN_MB=6144`；`u0_aux_guardian.py:69-71` 注释 | **仅警告参考常量/注释** | 否：不参与 stop/spawn 比较；f34 侧 `RESOURCE_WARN_MB` 当前无运行时使用（仅测试断言） | 全文检索 |
| `modules/模块14_崔判官系统/cui/f1/concurrency/bench.py:46,620` | 非产品运行时（bench/证据 harness） | 否 | 排除 |

- `cherry-studio-v1.9/src/main/services/EurekaRuntimeManager.ts:47` 的 6144 为设计内**警告阈值**（与 3072 阻断成对），保留正确。
- **打包暂存区仍是旧值**（见 F5）：`cherry-studio-v1.9/resources/runtime/modules/模块0_核适配层/kernel_guardian.py:122,124` 仍为 6144、`u0_kernel_standalone.py` 无 `replace-stale-policy`、`u0_aux_guardian.py:70` 仍为 6144，`resources/runtime/manifest.json` generatedAt `2026-12-19T09:30:07.024Z`；这是构建产物而非源码，但打包前必须重新 stage。
- 未发现其它会阻断基本对话/启动的 6144 运行时代码（除上述 AEP/search 非阻断项）。

### 4. 独立复跑测试结果（实际）

所有 pytest 以 `python -m pytest -p no:cacheprovider` 执行（Python 3.13.5）；vitest 在 `cherry-studio-v1.9` 执行；日志在 `logs/`。

| 测试 | 结果 | 日志 |
|---|---|---|
| `test_f36_w5a_gaps.py -k "resource_policy or A14"` | **7 passed**（rc 0，2.22s） | `logs/01_f36_resource_subset.log` |
| `test_f36_w5a_gaps.py` 全量 | **28 passed, 1 failed**（rc 1） | `logs/02_f36_full.log` |
| `test_u0_kernel_guardian.py` | **57 passed**（rc 0） | `logs/03_u0_kernel_guardian.log` |
| `tests/test_f34_eureka_guard_standalone.py -k "resource or forwarded_args or build_guard"` | **10 passed**（rc 0） | `logs/04_f34_eureka_standalone_subset.log` |
| `tests/test_f34_eureka_guard_standalone.py` 全量 | **48 passed, 3 failed**（rc 1） | `logs/09_f34_eureka_standalone_full.log` |
| `test_f34_hang_guard_logic.py` | **50 passed**（rc 0） | `logs/05_f34_hang_logic.log` |
| `test_f34_hang_guard_integration.py` | **8 passed**（rc 0） | `logs/07_f34_hang_integration.log` |
| `test_u0_aux_guardian.py` | **30 passed**（rc 0） | `logs/06_u0_aux_guardian.log` |
| 额外：`test_hsg_cui_guardian_integration.py` + `test_u0_aux_guardian_no_kill.py` + `test_f34_guard_resilience.py` | **25 passed**（rc 0） | `logs/08_hsg_cui_integration.log` |
| 额外：`test_kernel_guardian_prokaryon.py` + `test_kernel_guardian_no_kill.py` + `test_u0_kernel_guardian_p3_deep_health.py` + `test_f34_guard_supervisor.py` | **46 passed**（rc 0） | `logs/10_kernel_guardian_extra.log` |
| vitest `KernelRuntimeProvider.test.ts` | **18 passed**（rc 0） | `logs/11_vitest_KernelRuntimeProvider.log` |
| vitest `EurekaRuntimeManager.test.ts` | **30 passed**（rc 0） | `logs/13_vitest_EurekaRuntimeManager.log` |

**失败独立判断**
- `test_f36_w5a_gaps.py::test_A10f_resolve_shared_kernel_port_static_no_runtime_ports`（`:507-510`）：静态断言 `resolveSharedKernelPort` 函数体必须含字面 `resolveLeaseKernelPort`；当前 `cherry-studio-v1.9/src/main/apiServer/portSpectrum.ts:465-475` 已重构为 `tryResolveSharedKernelPort(deps)` + `resolveKernelLeasePath()` 告警，字面不再存在。**与本次资源门/guardian/launcher 改动无关**（端口解析静态检查；改动清单不含 portSpectrum），但全量套件因此非绿。
- `tests/test_f34_eureka_guard_standalone.py` 3 失败：
  - `test_stop_terminates_exact_pid`（`:212`）：测试用 `python -c time.sleep(30)` 当 guard，现 `f34_eureka_guard_standalone._terminate_recorded` / `_pid_identity_confirmed` 要求 cmdline 含 guard 标记（`:206-211,226-238,292-320`）→ 拒绝杀、`stop incomplete`。
  - `test_launch_detached_live_pidfile_already_running`（`:570`）：pidfile 写 `os.getpid()`（pytest 进程，cmdline 非 guard）→ 身份不匹配视为陈旧并尝试 spawn。
  - `test_stop_stops_supervisor_before_guard`（`:634`）：假 PID 1000/1001 + monkeypatch `terminate_pid`，但身份确认仍走 cmdline 探测 → `stopped=false`。
  三者均为**既有 stop/身份安全契约与测试夹具漂移**（无任何 `min_avail_mb`/资源阈值断言，失败点不在本次阈值改动路径），独立判定**与本次资源门对齐改动无关**；但该文件当前并非全绿（48/51），不应掩盖。

### 5. 诊断 zip 原件复核（只读）

从 zip 解包读取（未改原件）确认构建期事实：
- `eureka/kernel/kernel_standalone_guard.json`：pid `10292`、state `degraded`、`leaseId:null`、`actualPort:null`、无 `resourcePolicyVersion/spawnGateMb/warnBelowMb` 任何 policy 字段（key 集与 DIAGNOSIS 一致）。
- `eureka/kernel/kernel_guardian_events.log`：5 次 `spawn_gate_denied`（avail 3692/3628/3629/3604/3628，`requiredMB:6144`）、5 次 `respawn_fail`；`startup_scan count:0`；无 `spawn/spawn_ok/adopt`；`f34_guard_degraded lastReason=kernel_not_ready`。
- 无 `kernel_stdout.log` / `kernel_stderr.log`（核未 spawn），与当前源码路径吻合。

---

## 二、问题清单（FINDINGS）

> 无阻断核心修复的 FAIL；以下为逻辑缺口/残余，供主线程/打包前评估。

- **F1（P2，安全边界 · 非阻断）自动替换的 `_looks_like_guard` 在 cmdline 取不到时 fail-open 为 True，可能误杀被 PID 复用的无关进程**
  - 证据：`modules/模块0_核适配层/kernel_guardian.py:3466-3471`（`cmdline` 为 None 直接 `return True`，"取不到不作为否决"）；`kernel_guardian.py:649-655` `get_process_cmdline` 仅用 psutil，失败（未装/权限/瞬态）返回 None；`u0_kernel_standalone.py:136-174` 在自动 `--replace-stale-policy` 路径仅凭 `_looks_like_guard` 即调用 `stop_flow` → `stop_pid` 单 PID `taskkill /F`（`kernel_guardian.py:349-372,3495`）。若旧 record 的 pid 已被无关进程复用且 cmdline 不可读，自动冷启可能停止该无关 PID（同用户进程可被杀；kernel 侧还要求 lease.guardPid 匹配，误杀面较小）。
  - 边界事实：打包 runtime 实际已带 psutil 7.2.2（`cherry-studio-v1.9/resources/runtime/python/Lib/site-packages/psutil` 存在），正常同用户进程 cmdline 可读，实际风险低于无 psutil 情形；`edge_checks.log` 验证 `_looks_like_guard_unavailable -> True`、`_looks_like_guard_other -> False`。
  - 建议（不实现于本叶）：自动替换路径要求正向身份确认（cmdline 命中或 heartbeat/lease 归属证据），身份未知时返回 `legacy_guard_identity_unconfirmed` 且不杀、不 spawn；仅保留人工 `--stop` 的旧宽容语义。

- **F2（P2，并发逻辑缺口 · 非阻断）`stop_flow` 在取 `launch_lock` 之前执行且重读当前 record，缺"期望 pid/policy"复核**
  - 证据：`u0_kernel_standalone.py:133-174` 先读 record 并 stop，`:179-190` 才 acquire `launch_lock`；`stop_flow`（`kernel_guardian.py:3480-3484`）重新读 `paths.guard_record`，不比对调用方先前看到的 `old_pid/policy`。两个并发 `--replace-stale-policy` launcher（或读后停前恰好已有新 policy-2 guard 启动并写 record）时，较晚的 `stop_flow` 可停止**新 guard 及其 kernel**，虽不会出现双活 guard（因 still_alive 检查与锁），但会产生误停新策略 guard/核的抖动。
  - 当前触发面有限：`KernelRuntimeProvider.ensure` 单飞（`:275-280`）+ `EurekaRuntimeManager` 按 key 单 op（`EurekaRuntimeManager.ts:764-823`），`installEurekaRuntimeProviders` 由首屏 watcher 仅触发一次；但 CLI 手工并发或未来多入口仍可触发。
  - 建议：把 `launch_lock` 移到读 record/替换之前，或给 `stop_flow` 增加 expected `pid`/`policyVersion` 复核（record 不再匹配则中止不杀）。
  - 另：`--force` + replace 会跳过 live guard 判断并直接 spawn（`u0_kernel_standalone.py:136-138,175-177`），属既有显式危险开关，provider 不传 force；记录以供知情。

- **F3（P3，可观测性）launcher 的 `legacy_guard_stop_failed` / 退出码与 stdout 对 provider 不可见**
  - 证据：`u0_kernel_standalone.py:435-442` 打印 JSON、返回 0/3/4/2（`legacy_guard_stop_failed` → 2）；`KernelRuntimeProvider.ts:475-493` 以 `stdio:'ignore'` spawn 且不检查退出码，失败只表现为 120s 后 `kernel_start_timeout`（`KernelRuntimeProvider.ts:508-570`）。诊断难以及时看到具体停止失败原因；非新引入但影响新路径排障。建议后续将 launcher 结果落文件/读取或缩短失败暴露时间。

- **F4（P3，corner）F34-E `min_avail_mb=0` 禁用时，`avail_probe()` 返回 None 仍会在 `_resource_backoff` 等到超时**
  - 证据：`f34_eureka_guard_standalone.py:943-1025`：`if avail is not None and int(avail) >= min_mb`（`:1001`）→ min=0 且 avail 可读时立即 resume（`edge_checks.log`）；但 avail=None 时无法命中，最终 `resource_backoff_timeout`。guard 侧 min=0 已禁用 `avail<0` stop（`f34_hang_guard.py:3448`），仅在 guard 因其它资源原因（如 RSS）停止后由 watch 进入 backoff 时出现。另：0 只禁用 avail 门，不禁用 RSS 门（预期语义）。低影响。

- **F5（P2，发布/打包残余 · 必须处理后方可宣称目标机修复）暂存 runtime 模块仍是旧 6144 / 无 flag 版本**
  - 证据：`cherry-studio-v1.9/resources/runtime/modules/模块0_核适配层/kernel_guardian.py:122,124` 仍 `MIN_AVAIL_MB=6144`/`MIN_SPAWN_AVAIL_MB=6144`；`u0_kernel_standalone.py` 无 `replace-stale-policy`；`u0_aux_guardian.py:70` 仍 `MIN_AVAIL_MB=6144`；`resources/runtime/manifest.json` modules 1.0.0-c（generatedAt `2026-12-19T09:30:07.024Z`）；`dist` 未检/未改（本叶禁写）。本叶未执行打包；若直接以现暂存区出包，目标机仍会被旧 6144 逻辑/旧 guardian 卡住。必须重新 stage 源码并重建/重打后，再做真机冷启验证。

- **F6（P3，告警口径）guardian/F34 在 3072–6144 警告带不额外发告警事件**
  - 证据：`kernel_guardian.py:2644-2650` 仅在拒绝时写 `warnBelowMb`；`_write_guard_record:1954-1956`/`status_report:3444-3446` 仅元数据；`f34_hang_guard.py:126` `RESOURCE_WARN_MB` 仅常量。实际用户可见告警来自 Cherry `EurekaRuntimeManager.ts:1429-1440` `resource_tight`（zip 已见 `prewarm_started` warning）。满足“6144 仅警告不阻断”，但若期望 guardian/F34 自身也有警告事件/日志，需另加。

- **F7（P3，测试非绿现状）**
  - 全量 `test_f36_w5a_gaps.py` 1 失败（A10f 静态 portSpectrum 检查；与本改动无关但未修）；全量 `tests/test_f34_eureka_guard_standalone.py` 3 失败（stop/identity 夹具漂移；与本改动无关但未修）。本改动相关的定向/新增测试全部通过，但不能宣称相关文件全量绿。

---

## 三、关键 file:line 索引

- 资源策略常量/门：`modules/模块0_核适配层/kernel_guardian.py:126-130,2644-2650`
- guard record/status：`kernel_guardian.py:1930-1958,3433-3447`
- 旧 guard 提及身份/停止：`kernel_guardian.py:320-385,649-655,3466-3524`
- launcher 替换逻辑/flag/CLI：`modules/模块0_核适配层/u0_kernel_standalone.py:103-237,270-319,333-334,428-442`
- 打包冷启 argv/isPackaged：`cherry-studio-v1.9/src/main/services/KernelRuntimeProvider.ts:263-266,475-493,631-649`；`cherry-studio-v1.9/src/main/index.ts:672-674`；`packagedBootstrap.ts:122`
- F34-F 门：`modules/模块0_核适配层/f34_hang_guard.py:125-126,410,3448-3449,4071`；`f34_eureka_guard.py:179,2610-2631`；`f34_eureka_guard_standalone.py:352,748-753,756-784,848-853,943-1025`；`f34_hang_guard_standalone.py:61,387`；`f34_guard_supervisor.py:164-190`
- Aux 门：`modules/模块0_核适配层/u0_aux_guardian.py:69-72,484,553,760-763,1003-1005`
- Cherry 3072/6144 分级：`cherry-studio-v1.9/src/main/services/EurekaRuntimeManager.ts:46-47,1421-1441`
- 剩余 6144 产品运行时：`modules/模块i_EurekaProkaryon/aep/pool.py:142,561-575,1611-1612,1654-1688,1718-1723`；`aep/autoscaler.py:70,85,105,143`；`session/search_manifest.py:39,934-950`；调用点 `session/execution.py:2027-2036,2866`；schema `compat/proposed_schemas/prokaryon/config_keys.schema.json:68`；契约 `contracts/architecture_contract@0.json:127`
- 测试失败点：`modules/模块0_核适配层/test_f36_w5a_gaps.py:507-510`；`tests/test_f34_eureka_guard_standalone.py:212,570,634`
- 暂存旧 runtime：`cherry-studio-v1.9/resources/runtime/modules/模块0_核适配层/kernel_guardian.py:122,124`；`u0_kernel_standalone.py`（无 flag）；`u0_aux_guardian.py:70`

## 四、残余 / 未闭合（不可判定项）

1. **未做真机打包态 live 验证**：本叶禁止打包/改 resources/dist/启停进程；旧 guardian 10292 存活场景下新包冷启的实机替换仅由源码 + 单测 + 模拟边界覆盖，尚需 re-stage/打包后的真机 P0–P3 验证（并确认打包 runtime 仍带 psutil）。
2. AEP 覆盖配置 `D:\EurekaCache\eureka\aep\settings.json` 是否存在/覆盖 `avail_floor_mb` 未知（zip 未含）；不影响启动门结论。
3. F1/F2 并发/身份 fallback 路径未被现有测试覆盖；建议作为后续加固/测试项，不阻断本轮目标机修复主路径。
4. 本叶未验证 `dist/` 产物；`resources/runtime` 旧的暂存态已如实记录（F5）。
