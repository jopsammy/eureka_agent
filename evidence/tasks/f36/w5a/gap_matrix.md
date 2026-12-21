# f36 · W5a · 通道 A 覆盖矩阵（A-01~A-22）

> **叶**：W1-β / f36 通道 A 缺口补测叶（2026-10-21）。
> **口径**：只做测试与证据；不启动真实核/dev、不触 4096/8770、不改 `public/**`、不改产品代码。
> **判据来源**：`.trae/specs/f36-kernel-independence/checklist.md` §三（v7）。
> **红先证**：每条新增判据均有 RED（反事实 `AssertionError`）+ GREEN 两跑 →
> `red_first.json` / `red_first.log`（15 案，`allOk=true`）。
> **器械自检**：`instrumentation_selfcheck.json`（pytest 真实执行计数 + 无真实端口 API + 证据落盘）。

## 一、统计

| 类别 | 条数 | 条目 |
|---|---|---|
| **已覆盖**（通道 A；含本叶新增） | **16** | A-01/02/04/05/06/07/08/09/10/11/14/15/16/19/20/22 |
| **部分覆盖**（静态/假件已覆盖，动态承重需真机） | **4** | A-03/13/17/18 |
| **缺口**（本叶未覆盖） | **1** | A-21（动态承重需真机；静态弱证据未执行） |
| **需真实环境**（未覆盖） | **1** | A-12（B2-0 前置 RED） |
| 合计 | 22 | — |

> 说明：A-07/A-08 的承载证据在 TS vitest（W3 交付），本叶按任务范围未复跑 node/vitest；
> A-10a~A-10d 的 TS 部分同属 W8 证据。本叶新增的纯 fake 用例共 **16** 条（`test_f36_w5a_gaps.py`）。

## 二、逐条矩阵

| ID | 现有测试文件 / 用例 | 状态 | 缺口 / 备注 | 需真机 |
|---|---|---|---|---|
| A-01 | `test_u0_kernel_guardian.py::test_A01_env_sanitize` | ✅ 已覆盖 | env 消毒 + 核口/config 强制；`EUREKA_KERNEL_PORT_SOURCE` 亦在剔除名单 | 否 |
| A-02 | `...::test_A02_lease_atomic_and_corruption` | ✅ 已覆盖 | 原子写、坏 JSON→None、冻结字段集 | 否 |
| A-03 | `...::test_A19a_single_guard_cross_process_lock` / `test_A19a_run_refuses_when_lock_busy` / `test_launcher_*` pidfile 用例 | ⚠️ 部分覆盖 | 同文件双锁 + pidfile 单实例已机械覆盖；**真实双进程 guard → 双核**未测（需真机/dev 树） | 是（双进程侧） |
| A-04 | **`test_f36_w5a_gaps.py::test_A04_attach_does_not_spawn`**（新增） | ✅ 已覆盖 | 有效 lease → `attach`；零 spawn / 零 kill / leaseId+pid 不变 | 否 |
| A-05 | `...::test_A05_respawn_only_after_three_misses` / `test_respawn_does_not_spawn_when_old_kernel_still_owns_port` | ✅ 已覆盖 | 3 连失才 respawn；旧核仍占口 → 阻断（不产生第二核） | 否 |
| A-06 | `...::test_A06_quiesced_alert_emitted_every_poll` / `test_A06_quiesced_recovers_after_ten_minutes_healthy` / `test_A06_exhaustion_quiesces_without_spawn` / `test_manual_reset_flag_clears_quiesce` | ✅ 已覆盖 | quiesce 后每 poll 告警、600s 恢复、`--reset` 消费；42 次集成由 A-20 补强 | 否 |
| A-07 | `cherry-studio-v1.9/src/main/services/__tests__/OpenCodeKernelManager.u4b.test.ts`（W3） | ✅ 已覆盖（B/vitest） | manager 非 SI attach-only、零 spawn/kill；本叶未复跑 vitest | 否（已由 W3 跑） |
| A-08 | 同上（W3 vitest：config changed → `/config/reload`，不 kill+spawn；含 baseline） | ✅ 已覆盖（B/vitest） | 同 A-07 | 否 |
| A-09 | **`test_f36_w5a_gaps.py::test_A09_port_scan_unavailable_fails_loud`**（新增）+ `test_reports/f36/w3/test_w3_attach_only.py`（`--require-kernel` / 无 guard WARN）+ W3 manager 可行动错误 | ✅ 已覆盖 | guard 侧扫描不可得 → `fail_loud`、不兜底 spawn；实例侧 fail-loud 由 W3 TS 承载 | 否 |
| A-10a | `test_reports/f36/w8/test_w8_lease_ports.py::StartDevSingleSourceTests::test_lease_priority_ignores_tampered_runtime_ports` + TS `portSpectrum.r8c.test.ts` | ✅ 已覆盖 | offset 读 lease.actualPort（不读 runtime_ports） | 否 |
| A-10b | TS `portSpectrum.r8c.test.ts`（baseline offset=0 与 offset 同一入口）+ W8 `test_build_instance_env_injects_*` | ✅ 已覆盖 | 核在 4096 时解析 4096（不落 4097） | 否 |
| A-10c | TS `portSpectrum.r8c.test.ts`（`buildRuntimePorts`：lease == actualPort；lease 不可用 ⇒ `null`，不回落 canonical） | ✅ 已覆盖 | 单一出口（`null` 为确定输出） | 否 |
| A-10d | TS r8c（stale lease → canonical 单次）+ W8 `test_stale_lease_pid_does_not_win` + 本叶 A-17 | ✅ 已覆盖 | lease pid≠owner / healthz 失败不采用 | 否 |
| A-10e | W8 `test_w8_lease_ports.py::test_static_judgement_zero_forbidden_tokens` / `test_static_judgement_red_first_presnap_hits_one` / `test_build_instance_env_*` + **本叶 `test_A10e_start_dev_static_single_source` + `scan_a10e.py`** | ✅ 已覆盖 | 正则 0 / 三 token 0 / 改前命中 1；动态注入 lease·canonical·absent 三态由 W8 Python 覆盖 | 否 |
| A-10f | **`test_f36_w5a_gaps.py::test_A10f_resolve_shared_kernel_port_static_no_runtime_ports`**（新增，静态弱证据）+ TS r8c `resolveSharedKernelPort 同样 lease 优先` | ⚠️ 已覆盖（静态弱）→ 动态身份校验归 W6/TS | 静态只证「函数体不直读 runtime_ports/不 readFileSync」；canonical 身份谓词完整性属 W6 | 否（静态）/ 是（端到端） |
| A-11 | `...::test_A11_freshness_boundaries` + **`test_f36_w5a_gaps.py::test_A11_boundaries_missing_and_future_clock` / `test_A11_guard_heartbeat_is_the_only_blind_source`**（新增） | ✅ 已覆盖 | `d==2×` fresh / `d==3×` stale_warn / `>3×` blind；heartbeat 缺失⇒blind；asOf 唯一源（sidecar.asOf 不参与 blind） | 否 |
| A-12 | —（B2-0 前置 RED，`test_reports/f36/pre/**`） | ❌ 需真实环境 | 停 offset 实例 → 核 owner 不变；RED 语义=杀共享核，须协同窗口（§4.15 / cross-branch-coordination） | **是** |
| A-13 | `...::test_launcher_detached_flags_and_env`（`DETACHED_PROCESS` / `CREATE_NEW_PROCESS_GROUP` / `CREATE_NO_WINDOW` / stdin DEVNULL / close_fds） | ⚠️ 部分覆盖 | 旗标静态已覆盖；**真实窗口枚举**（2min 无新窗）属 B-08 | 是（枚举侧） |
| A-14 | **`test_f36_w5a_gaps.py::test_A14_spawn_gate_denies_when_available_memory_low` / `test_A14_guard_rss_abort_denies_spawn`**（新增） | ✅ 已覆盖 | avail<6144 / guard RSS>1024 ⇒ 不 spawn + 事件；循环 deadline 由既有 `_wait_healthy` 双有界保证 | 否 |
| A-15 | `...::test_A15_canonical_first` + **`test_A15_canonical_wins_even_when_higher_ports_occupied`**（新增） | ✅ 已覆盖 | canonical 空闲即绑 4096（高口被占不影响）；`fallback.used=false` | 否 |
| A-16 | `...::test_A16_non_kernel_occupant_fallback` / `test_A16_first_free_is_ascending_not_plus_one` / `test_A16_foreign_kernel_occupant_is_not_adopted` + **`test_A16_ascending_first_free_does_not_skip_to_occupied_higher` / `test_A16_ours_on_fallback_is_adopted_not_replaced_on_canonical`**（新增） | ✅ 已覆盖 | 升序首个空闲（4097 空闲时不得跳到 4098）；回退口本工程核 → 收养而非另起 | 否 |
| A-17 | `...::test_A17_stale_lease_reclaimed` / `test_A17_lease_owner_mismatch_is_stale` + **`test_A17_lease_healthz_failure_without_listener_is_reclaimed`**（新增） | ⚠️ 部分覆盖 | **产品缺口 F-W5A-1**：lease healthz 失败但**本工程核仍占口** → `fail_loud:ours_unhealthy`，**不回收/不重建**（与 C-f36-8「回收并重建」口径冲突）→ `probe_a17_unhealthy_ours.json` | 否（fake 已证） |
| A-18 | W8 `test_w8_lease_ports.py`（start_dev/adapter 篡改投影不传导）+ TS r8c（投影 4097/null 不影响 lease 投影） | ⚠️ 部分覆盖 | 解析值与 fake 连通已覆盖；**真实实例重启后按 lease 连通**属 B-11 | 是（端到端） |
| A-19 | `...::test_A19_ownership_matrix` / `_row4_row6` / `test_A19a_*` / `test_A19c_undecidable_occupant_fail_closed` / `test_A19d_periodic_second_kernel_anomaly` + **`test_A19d_second_kernel_detected_within_two_scan_cycles`**（新增） | ✅ 已覆盖 | a 单 guard / b 外来核不收养 / c 不可判定 fail-closed / d 有效 lease 下第二核 ≤2 周期检出、不杀/不改 lease | 否（d 的真机延迟归 B） |
| A-20 | `...::test_A20_retry_budget_42_strict_sequence` / `test_A20_retry_reset_after_ten_minutes` / `test_A06_quiesced_*` + **`test_A20_42_attempts_strict_schedule_via_poll_loop`**（新增，集成级） | ✅ 已覆盖 | 42 次真实尝试（经 `poll_once`）；间隔 `[2,5,10,30] + 37×300`（首次立即 = 序列 0）；quiesce 后每 poll 告警；540s 不归零 / 600s 归零 | 否 |
| A-21 | —（静态扫描面：`test_reports/f36/**` + `.trae/specs/**` 的 MDLT 段；动态：基线不在场的 offset MDLT） | ❌ 缺口 | 本叶未执行静态扫描；**动态承重证据需真机**（O-14：静态仅弱证据） | **是**（动态） |
| A-22 | `...::test_A22_adoption_uses_birth_cert_and_real_predicate` / `test_A22_adopt_fallback_port_without_spawn` + **`test_A22_guard_restart_adopts_fallback_4097`**（新增，lease 缺失/损坏两分支） | ✅ 已覆盖 | 出生证+F1/F3 收养；lease 缺失/损坏 → 4097 收养，新 leaseId、`adopted=true`、核数=1、不 spawn 4098 | 否 |

## 三、本叶新增测试 ↔ 判据

| 测试（`modules/模块0_核适配层/test_f36_w5a_gaps.py`） | 判据 |
|---|---|
| `test_A20_42_attempts_strict_schedule_via_poll_loop` | A-20 / A-06 |
| `test_A22_guard_restart_adopts_fallback_4097[missing/corrupt]` | A-22 / C-f36-8 / C-f36-10 |
| `test_A19d_second_kernel_detected_within_two_scan_cycles` | A-19d / C-f36-10 |
| `test_A11_boundaries_missing_and_future_clock` | A-11 |
| `test_A11_guard_heartbeat_is_the_only_blind_source` | A-11（OB-2 唯一源） |
| `test_A10e_start_dev_static_single_source` | A-10e（O-1） |
| `test_A10f_resolve_shared_kernel_port_static_no_runtime_ports` | A-10f（W-2，静态弱） |
| `test_A15_canonical_wins_even_when_higher_ports_occupied` | A-15 / C-f36-6 |
| `test_A16_ascending_first_free_does_not_skip_to_occupied_higher` | A-16 / C-f36-7（O-6） |
| `test_A16_ours_on_fallback_is_adopted_not_replaced_on_canonical` | A-16 / A-22（W-1） |
| `test_A17_lease_healthz_failure_without_listener_is_reclaimed` | A-17 / C-f36-8 |
| `test_A04_attach_does_not_spawn` | A-04 |
| `test_A09_port_scan_unavailable_fails_loud` | A-09 |
| `test_A14_spawn_gate_denies_when_available_memory_low` | A-14（§4.16 spawn 门） |
| `test_A14_guard_rss_abort_denies_spawn` | A-14 |

## 四、真机 / 外部证据依赖

| 项 | 依赖 | 现状 |
|---|---|---|
| A-12 | 真实 dev 实例 + 共享核 4096 + B2-0 协同窗口 | 未执行（本叶禁止） |
| A-03 双进程侧 | 两个真实 guard 进程 | 未执行 |
| A-13 窗口枚举 | 真实桌面窗口枚举（B-08） | 未执行 |
| A-17 真实核回收 | 真实核 + guard 重启 | 未执行（fake 分支已证 F-W5A-1） |
| A-18 端到端 | 真实实例按 lease 连通（B-11） | 未执行 |
| A-21 动态 | offset 实例 MDLT（基线不在场） | 未执行 |
| A-07/A-08/A-10a~d TS 侧 | node + vitest | 引用 W3/W8 证据，本叶未复跑 |
