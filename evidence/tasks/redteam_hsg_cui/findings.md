# HSG / CUI 守护红队审计 — findings

**角色**：独立红队（只读源码；不修改任何产品代码）。
**审计日期**：2026-12-04。
**唯一证据落点**：`D:\eureka_agent\test_reports\redteam_hsg_cui\`。
**判定值**：`VULNERABLE` / `SAFE` / `UNDECIDABLE`（严格四值语义；不把 UNDECIDABLE 写成 SAFE）。

---

## 0. 审阅时快照（重要：审计期间实现方在并行改动）

首次读取时 `u0_aux_guardian.py` = `086E32DB…`、`u0_cui_standalone.py` = `EE7EF501…`；
审计过程中两文件被实现方改写（`086E→37FE→8EB9`、`EE7E→17BD`）。**本报告结论以最终冻结快照为准**：

| 文件 | 审阅时快照 SHA256 |
|---|---|
| `modules/模块0_核适配层/u0_aux_guardian.py` | `8EB9CFEB53AC3B6E2F88A8849E2DE0A876C02964AE1DEE293E1E740A14C6598A` |
| `modules/模块0_核适配层/u0_cui_standalone.py` | `17BD298F8EB45AE7C471E94729A95DD2BC52AF449FBAD83011BE302A0BFE5A78` |
| `modules/模块0_核适配层/u0_hsg_standalone.py` | `516373B0D14863C6C72BB9E114253A26A4395376E60668BC2322ED31DEA745CA` |
| `modules/模块0_核适配层/u0_parent_watchdog.py` | `1AD6A4F9DD256CEB35E30D95F6D3EFE47698966243E037D46B2980C50AC4F4D0` |
| `modules/模块0_核适配层/u0_cui_producer.py` | `6A886C0B1A3093235E3C51A183B9F9EA64C052EE6F0AD343F71029A27F5D8CCB` |
| `modules/模块14_崔判官系统/cui/producer.py` | `588810AD93379574D48F8E885E7A3F31136374AC5C2C2529BFFDEDFF7621CB59` |
| `…/b4/process_learner.py` | `8973AD5332FCBCA30C6C61FDD2A89395C215205EEA2CBC01D427AAFDD03E8351` |
| `…/b4/learner_process.py` | `EA81189E1578DE53555E2C3087C01FE79CC8C196A71E7C60E20220EE4C4E3534` |
| `start_dev.py` | `0453FEB32A2B7E287E87630073EC0CA58E2C92A883CE6E558BB34BBB588425B1` |
| `cherry-studio-v1.9/src/main/services/EurekaAuxServices.ts` | `CA647C3B7BB81960C16E23905F358B6FCCA24A3D617ED6159FFB9F4CD218A79E` |
| `cherry-studio-v1.9/scripts/before-pack.js` | `7BF3FF41DE44071FB8E50163978B9E8FB7F34E65721B3985E4C1CC005526F646` |
| `modules/模块13_Homura-s-gun锚点契约/ui/serve.py` | `7484B4E7E6E0F40F1A909B0352C29A2A7EFC1BD0AEB66E6B43F2C92708E832E2` |

冻结副本：`test_reports/redteam_hsg_cui/snapshot/`；`snapshot_manifest.json` 由 `run_all.py` 生成。
**注意**：审计中实现的 S1/S2/S3/S4/S7 修复在本快照已生效；早期版本（`086E`/`EE7E`）确实存在对应的未加固漏洞。下列 `SAFE` 仅指**本快照**。

---

## 1. 结论汇总（按严重度）

| 场景 | 结论 | 严重度 | 一句证据 |
|---|---|---|---|
| **S8 Job 不可用兜底** | **VULNERABLE** | **高** | 守护被硬杀 → ward 被 parent-pid 看门狗杀死，但 B4 learner 孙进程存活（`learner_alive_after_guardian_kill=true`）。 |
| **S5 legacy lease 口变更** | **VULNERABLE** | **高** | `lease_refresh_every=12 poll` 复读，但 `miss_threshold=3` 先判核死 → 核换口后**误杀健康 ward**。 |
| **S10 packaged** | **VULNERABLE** | 中 | packaged CUI 写 `<userData>/eureka/cui`，桥 standalone 默认 `EUREKA_CUI_DATA_DIR` 到随包 modules 目录 → 不同源；守护文件随包但 `assertRuntimeBundle` 不校验。 |
| **S9 非 Windows** | **VULNERABLE(static) / UNDECIDABLE(runtime)** | 中 | POSIX `creationflags=0` 且无 `setsid/start_new_session` → “detached” 守护仍在 launcher 进程组，可被 SIGHUP；Job 不可用。 |
| **S3 PID 复用（--stop）** | **SAFE(CLI) / 库默认盲杀** | 中 | CUI/HSG CLI 传入 `ward_marker` → 拒绝误杀；但 `stop_flow()` 不传 marker 时仍按裸 PID 杀。 |
| **S4 核身份冒用** | **SAFE(当前 enforce) / 潜在缺口** | 低-中 | `probe_kernel_base` 仍只看 2xx；但 CUI/HSG `enforce_kernel_identity=True`，外部 200 服务被 fail-closed 拒绝。 |
| **S1 CUI learner 孤儿（ward 死→重启）** | **SAFE（本快照）** | — | `reap_fn` 先于 dead-pid 早退执行；6 次 spawn 的 learner 全部收割（0 残留）。 |
| **S1b mp daemon 子进程存活** | **VULNERABLE（根因）** | 高（支撑 S8） | 父进程硬杀后 `multiprocessing` daemon child 仍活（`mp_child_alive_after_parent_kill=true`）。 |
| **S2 spawn→Job assign 竞态** | **SAFE（本快照）** | — | `CREATE_SUSPENDED → assign → resume`；失败回退 parent-pid。 |
| **S7 守护重启窗口被杀** | **SAFE（守护活着时）/ 残余=S8** | — | reap 已在 `_on_ward_death` 同步执行；仅守护先死且无 Job 时漏（=S8）。 |
| **S6 双启动** | **SAFE_WITH_LAUNCHER_TOCTOU** | 低 | launcher 可瞬时拉起 2 个 guard，但跨进程 runtime lock 保证只 1 个存活（`ACQ 1 / ACQ 0`），不会双 ward。 |
| **JOB 语义** | **SAFE_WITH_RACE** | — | assign 后创建的子进程在 Job 内（关 Job 即杀）；assign 前创建的子进程**不会**被追溯加入（竞态窗口）。 |

---

## 2. 确认的 leak 路径（file:line）

### L1 — S8：守护死亡 + 无 Job → B4 learner 孤儿（**高**）
- `modules/模块0_核适配层/u0_aux_guardian.py:1082` `_shutdown()` 只在守护**正常退出**时关闭 Job；硬杀不走。
- `modules/模块0_核适配层/u0_parent_watchdog.py:68,84` ward 侧看门狗用 `os._exit(0)` 退出：**绕过 multiprocessing atexit**。
- `modules/模块14_崔判官系统/cui/f1/concurrency/b4/process_learner.py:229-249` learner 是 `mp.Process(daemon=True)` 子进程。
- `modules/模块14_崔判官系统/cui/f1/concurrency/b4/learner_process.py:132` 退出条件只有 `stop_flag.value`；父死不会置位，`wake_conn.poll` 仅得 EOF，循环继续。
- 结果：Job 可用时守护死亡→关 Job→全杀（安全）；**Job 不可用（`create_kill_on_close_job→None`）时 → ward 死、learner 活**。
- 复现：`python test_reports/redteam_hsg_cui/repro_8_job_fallback.py` + `repro_1b_mp_child_survival.py`（`raw_s8_result.json` / `raw_s1b_result.json`）。

### L2 — S5：legacy lease 换口误杀健康 ward（**高**）
- `modules/模块0_核适配层/u0_aux_guardian.py:766` 仅在 `_ticks % lease_refresh_every == 0` 复读 lease；`lease_refresh_every` 默认 `12`（`:515`/`:507`）。
- `modules/模块0_核适配层/guardian_config.py:108` CUI `miss_threshold=3`、`poll_interval_s=5.0` → **15s 判死，60s 才复读**；换口后先 `kernel_dead`，把健康 ward 杀掉。
- 复现：`repro_5_lease_stale.py`（`fresh_resolve_points_B=true`，但 guardian `state=kernel_dead`、ward 被杀）。

### L3 — S10：packaged CUI data-dir 不同源（中，非孤儿）
- `cherry-studio-v1.9/src/main/services/EurekaAuxServices.ts:205-208` packaged → `path.join(getUserDataDir(),'eureka','cui')`，并作 `--data-dir` 传给守护。
- `EurekaAuxServices.ts:199-203` 自述：桥侧 `EUREKA_CUI_DATA_DIR` 对齐为 F44-E 残余（不重启共享桥）。
- `modules/模块0_核适配层/u0_bridge_standalone.py:161-167` 桥未显式给定 `EUREKA_CUI_DATA_DIR` 时回落到 `gc.cui_data_dir()`（随包 modules 目录）。
- `cherry-studio-v1.9/scripts/before-pack.js:172-183` 整个 `模块0_核适配层` / `模块13` 被复制（守护文件在包内），但 `assertRuntimeBundle`（`:298-340`）不点名校验这些守护文件。
- 结论：**守护文件进包 OK；packaged CUI 数据目录与桥不一致**（checkpoint / f1_status / 消费面可能对不上）。

### L4 — S9：POSIX “detached” 不成立（中，静态）
- `u0_aux_guardian.py:54-59` POSIX `_DETACHED_FLAGS=0`；`build_detached_popen_kwargs`（`:1116`）未设置 `start_new_session/setsid`。
- → 守护仍在 launcher 进程组；launcher/终端退出可致 SIGHUP；Job 恒 None → 只剩 parent-pid（孙进程同样无保护）。
- 本机无法运行 POSIX → 运行时判定 `UNDECIDABLE`；静态实现判定 `VULNERABLE`。

---

## 3. 逐条场景

### S1 CUI B4 learner 孙进程（ward 死→重启）— **SAFE（本快照）**
- 现快照 CUI 注入 `reap_fn=reap_orphan_children`、`terminate_ward_fn=stop_pid(tree=True)`（`u0_cui_standalone.py:336-337`），`_terminate_ward` 在 dead-pid 早退**之前**调 `reap_fn`（`u0_aux_guardian.py:705` vs `:708`）。
- 实测：6 次 ward 崩溃/重启，6 个真实 `mp.Process` learner **全部被收割**（`learner_count=6, learners_alive=[]`）；直接证明 dead pid 上 `reap_fn` 仍被调用（`reap_before_early_return=true`）。
- **守护被 kill 时**：Job 可用 → 关 Job 全杀；Job 不可用 → 见 S8（VULNERABLE）。
- **核死时**：`_kernel_dead`→`_terminate_ward`（reap+tree kill）→守护 `_shutdown` 关 Job → 全杀。
- 复现：`repro_1_learner_orphan.py`。

### S2 spawn→Job assign 竞态 — **SAFE（本快照）**
- 现快照 `_spawn_ward`：`suspend=(job and nt)` → `CREATE_SUSPENDED` spawn → `_bind_job` → `resume_fn`；失败则硬杀并以非挂起重启（`u0_aux_guardian.py:997-1024`；CUI `_spawn_ward` 加 `_CREATE_SUSPENDED`）。
- 加 `--parent-pid` 兜底（parent flag 在 CUI/HSG 均启用）。
- 残余：若某 spawner 忽略 `suspended`（旧 fake/legacy），会回退为“已运行再 assign”的旧窗口；真实 CUI/HSG 已支持。
- 证据：`raw_job_semantics.json` 显示“assign 后创建的子 = 在 Job 内；assign 前创建的子 = 不在”。

### S3 PID 复用（--stop）— **SAFE(CLI) / 库默认盲杀**
- 现快照 `stop_flow` 有 `ward_marker` 参数，不匹配即拒绝（`u0_aux_guardian.py:1308-1314`）；CUI CLI 传 `u0_cui_producer`（`:477`），HSG CLI 传 `serve.py`（`u0_hsg_standalone.py:381,393`）。
- 实测：带 marker → `ward_identity_mismatch`，无辜进程存活；**不带 marker（库默认）→ 直接杀无辜 PID**。
- 残余：
  - `looks_like_guard` 在 cmdline 取不到时 **fail-open**（返回 True），与 `looks_like_ward` 的 fail-closed 不对称 → 复用 guard PID 且 cmdline 不可读时仍可能被 `--stop` 杀。
  - 自有 ward 的 `_terminate_ward` 只对 **adopted** ward 校验身份（`:689-694`）；自 spawn 的 ward 若在“退出→下一次 poll”间 PID 被复用，`_on_ward_death` 可能误杀（窗口 ≤ poll_interval，静态推断，未动态复现）。
- 复现：`repro_3_pid_reuse.py`。

### S4 核身份冒用 — **SAFE(当前 enforce) / 潜在缺口**
- `probe_kernel_base` 仍是 health-only（任意 2xx）——单独用会被冒用。
- 但 CUI/HSG 现快照 `enforce_kernel_identity=True`（`u0_cui_standalone.py:345`、`u0_hsg_standalone.py:298`），`kernel_identity_ok` 校验端口 owner 的 cmdline 含核入口 + lease pid 一致（`u0_aux_guardian.py:259-301`）。
- 实测：外部 200 假服务 → `probe=True`、`identity=False` → guardian 判 `kernel_dead`（fail-closed），不再“误判核活而永不退出”；若不设 enforce（旧调用/自测）→ `probe_only_would_follow_foreign=true`（潜在缺口）。
- 残余：`_cmdline_has_kernel_marker` 只认 substring（`opencode` / `session/server.py` / `模块i_eurekaprokaryon`）；同机**另一个本类核**占同口时可能通过身份（lease pid 不一致可挡，但 lease 缺失/陈旧时放行）。

### S5 legacy lease 口变更 — **VULNERABLE（高）**
- 复读节奏与判死节奏错配（见 L2）。`fresh_resolve_now` 已指向新口 B 且 B 健康，但 guardian 仍判 `kernel_dead` 并杀 ward。
- 复现：`repro_5_lease_stale.py`（`lease_port_A=5041,B=5042`，`false_kernel_death=true`）。
- 建议：换口检测频率 ≥ 判死频率（或每次 probe 失败先复读 lease 再计数）；`kernel_base` 变更时重置 `_consec_miss`。

### S6 双启动 — **SAFE_WITH_LAUNCHER_TOCTOU（低）**
- `launch_detached` 在 guard 尚未写 record 前，两次调用都会 spawn（`toctou_double_spawn=true, spawn_count=2`）。
- 但 `AuxGuardian.run()` 顶部跨进程 runtime lock 保证仅 1 个 guard 存活（两进程实测 `ACQ 1 / ACQ 0`），**不会双 ward**。
- 残余：`wait_ready_s=0`（CUI/HSG launch 默认、EurekaAuxServices 未传 `--wait-ready`）时，调用方会看到两次 `launched=true`（瞬时多一个将被锁淘汰的 guard 进程）；`wait_ready_s>0` 时才走 `already_running` 修正（`:1196-1207`）。
- 另：若两条启动路径的 **guard 路径 env 不同**（full 隔离 vs shared），锁也不同 → 可产生两个 guard/两个 CUI producer 写同一 data-dir（部署面风险，本机未构造出确证环境 → 记 UNDECIDABLE）。

### S7 守护重启窗口被杀 — **SAFE（守护活着）/ 残余=S8**
- reap 在 `_on_ward_death` 同步执行（`u0_aux_guardian.py:921` 调 → `:705` reap），旧 learner 在重启前已收割。
- 唯一漏洞：守护在“轮询到 ward 死亡之前”就被杀；此时未 reap，Job 可用则关 Job 收养，Job 不可用 → S8。

### S8 Job 不可用兜底 — **VULNERABLE（高）**
- 见 L1。`raw_s8_result.json`：`orphanProtection=parent_pid`、`jobBound=false`、ward 死后 `learner_alive_after_guardian_kill=true`。
- Ward 本体由 parent-pid 看门狗正确杀死（`ward_alive_after_guardian_kill=false`）——**“父死 ward 死”成立，“孙进程死”不成立**。
- 建议：ward 退出路径必须显式收割子进程（producer 在 watchdog 退出前先 `close_learner()`/杀子，或使用 Job/进程组），不能只依赖 `os._exit` + guardian 侧 reap（守护已死时 reap 不存在）。

### S9 非 Windows — **VULNERABLE(static) / UNDECIDABLE(runtime)**
- 见 L4。未在本机臆造 POSIX 运行结果。

### S10 packaged — **VULNERABLE（数据目录）/ 包含 OK**
- 见 L3。另：`psutil` 是 reap/identity/resume 的隐式依赖，存在于 F702 embed payload，但 `modules/模块0_核适配层/requirements.txt` 只声明 `httpx`；换 payload 会静默丢失 reap（→ 孤儿）与 identity（fail-closed → 误判核死）。

---

## 4. 残余风险（中低）

1. **自有 ward PID 复用误杀**（静态，窄窗口）：`_terminate_ward` 仅对 adopted ward 校验身份。
2. **guard 身份 fail-open**：`looks_like_guard` cmdline 不可读时返回 True。
3. **S4 同口同类核**：身份仅 substring + lease 佐证；lease 缺失时对“另一个本类核”放行。
4. **S6 env 不同源双实例**：full 隔离与 shared 路径混用时可能双 producer（UNDECIDABLE，需部署环境）。
5. **psutil 未在 requirements 声明**：打包/换 payload 风险。

---

## 5. 复现命令

```powershell
# 全量（内建 deadline；每脚本独立临时目录；finally 精确清理自身 PID）
$env:PYTHONIOENCODING="utf-8"
python D:\eureka_agent\test_reports\redteam_hsg_cui\run_all.py

# 单案
python D:\eureka_agent\test_reports\redteam_hsg_cui\repro_1_learner_orphan.py
python D:\eureka_agent\test_reports\redteam_hsg_cui\repro_1b_mp_child_survival.py
python D:\eureka_agent\test_reports\redteam_hsg_cui\repro_3_pid_reuse.py
python D:\eureka_agent\test_reports\redteam_hsg_cui\repro_4_kernel_spoof.py
python D:\eureka_agent\test_reports\redteam_hsg_cui\repro_5_lease_stale.py
python D:\eureka_agent\test_reports\redteam_hsg_cui\repro_6_double_launch.py
python D:\eureka_agent\test_reports\redteam_hsg_cui\repro_8_job_fallback.py
python D:\eureka_agent\test_reports\redteam_hsg_cui\repro_job_semantics.py
python D:\eureka_agent\test_reports\redteam_hsg_cui\static_audit.py
```

产物：`combined_results.json`、`snapshot_manifest.json`、`raw_*.json`、本文件、`snapshot/`。

**纪律声明**：未杀/未重启共享核 23336、共享桥 8770；只使用隔离临时目录与自起子进程（无窗 `0x08000000`）；不按名杀；每案内建 deadline；`finally` 按自身 PID 精确清理；未修改任何产品代码或 `public/`。

---

## 复跑更新（2026-12-04 · 实现侧修复后）

> 以下为实现侧按人类裁决修复后的复跑状态；上表为**修复前快照**，保留原文不覆写。

| 场景 | 复跑判定 | 证据 |
|---|---|---|
| **S1b 产品层（真实 `ProcessLearner`）** | **SAFE(learner_watchdog)** | `repro_1b_learner_real.py` → `reaped_by_learner_watchdog=true`；`learner_process.run_learner` 内启 learner 侧 parent watchdog |
| **S1b 语言层（裸 `mp.Process(daemon=True)`）** | **VULNERABLE（Python 语言事实，非本工程缺陷）** | `repro_1b_mp_child_survival.py`；不驱动本工程 learner，仅演示 `daemon=True` 硬杀不跑 atexit |
| **S5 legacy lease 换口** | **SAFE** | `repro_5_lease_stale.py`（每 poll + 首次 miss 强制复读） |
| **S8 Job 不可用孙进程** | **SAFE** | `repro_8_job_fallback.py`（watchdog cleanup + 递归子进程 kill） |
| **S9 POSIX detached** | **SAFE(static) / UNDECIDABLE(runtime)** | `static_audit.py` `uses_setsid_or_start_new_session=true`（win32 无法 runtime） |
| **S10 packaged CUI data-dir** | **残余（F44-E）** | 未授权改 `BridgeProcessManager`，本轮不修 |
| **S3 库默认盲杀 / S4 enforce 关闭 / S6 TOCTOU** | **残余** | 见 `checklist.md` FC21 与变更档 |

**区分纪律**：`repro_1b_mp_child_survival.py` 的 VULNERABLE 是「裸 mp daemon 子进程在父被硬杀后存活」的**语言事实**，不代表本工程 learner（已加父死看门狗）。产品层以 `repro_1b_learner_real.py` 为准。
