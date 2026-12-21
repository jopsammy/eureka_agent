# f24 · 通道 A · known_diffs 白名单（A-07/A-08 前置）

> **锚位**：f24 包圆攻坚批 · 白名单编制（A-07 覆盖审计 / A-08 全量复跑的前置输入）｜ **分类权威** = [close_gap_ledger.md](file:///d:/eureka_agent/.trae/specs/f24-dual-channel-suite/ledger/close_gap_ledger.md)（下称「台账」）｜ **输入** = channelA L0/L1/L2/L3/L5 summary + `attribution_notes.json` + `flake_rerun_results.json` + `CG/**`。
> **编写时点**：2026-10-19 00:05（+0800）｜ **写面**：仅本文件（未改测试/产品/其他证据；未调 question / GN-004）。
> **路径缩写**：`A/` = `test_reports/f24/channelA/`；`CG/` = `test_reports/f24/close_gap/`；「台账」= 上列 close_gap_ledger.md。

---

## 一、口径与判定规则

### 1.1 对照物

- **R-00**：`test_reports/f24/baseline/baseline_snapshot_20261017.md`（含 env fingerprint / counts / 静态近似说明）。
- **T18.1 / f13 链**：T18.1（2026-10-13）运行数字链 + f13 B0/B2/B6/T9 系列证据链。
- 「差异」= 本次运行相对上述基线的新增红或计数变化；「劣化」= 不能归因到既有登记 / 测试资产滞后 / 环境条件的新增红。

### 1.2 判定三值

| 判定 | 含义 | 白名单处理 |
|---|---|---|
| **白名单差异** | 已归因差异：a 假阳性/器械/夹具/方法（隔离或复跑转绿）；b 测试资产滞后（W1-W8 待落地）；c 中经人类显式批准保持红的活账（FV-2） | 已白 / 待 b 类落地后白 |
| **真劣化信号** | 真实产品缺陷（c），无人类「保持红」批准 | **不放行**（保留在 A-08 劣化观察面） |
| **环境条件** | 仅在特定环境（共享核在场 / 并发负载）下按原判据为红；隔离窗口或单点复跑为绿 | 已白（环境条件），§三 单列 |

### 1.3 白名单准入（三条同时满足）

1. **分类证据**：台账 A-CG 编号 + 原始报告行/序号 + 证据文件路径；
2. **可复算命令**：可直接复跑的 pytest / vitest / runner 命令；
3. **复跑记录**：隔离窗口重跑、单点复跑、shadow/验证器复核或跨层独立复跑（至少其一；纯静态项以复核记录替代并注明）。

- **已白** = 三条全满足，且复跑/隔离已转绿（或差异经复核证实为非产品面）。
- **待 b 类落地后白** = 分类证据与复算命令在案，但原测试仍红（b 类，W1-W8 未落地）；W 落地并复跑转绿后入白，并按 §五 更新本表。
- **不放行** = c 类真缺陷且无人类「保持红」批准；不得白化，但**不等于未归因**（根因已定位）。

### 1.4 b 类落地状态（编写时点实测）

- **W1-W8 全部未落地**：`CG/presnap/MANIFEST.txt`（2026-10-18 23:53:56，11 文件改前哈希）已生成，但目标文件仍为旧值（实查：`tests/contract/blackbox/test_blackbox_contract.py` 仍钉旧版本族；`cherry-studio-v1.9/vitest.config.ts` 仍含 ghost 条目；`test_u0_timing.py` fake 仍缺 `server`；`EurekaInstanceLauncher.r8.test.ts` 仍断言字面 `base_no_offset`；`GN-004_config.json` 仍 `write * deny`）。
- 输入清单提及的 `w_batch_*` / `gn004_sync` / `cherry_sync` 结果文件**在本编写时点不存在**（`CG/` 全树实查）——与「W 未落地」一致。
- 因此：本表所有 b 类条目保持「待 b 类落地后白」，当前无「W-x 已落地」行；落地后的更新规则与预期复跑值见 §五。

### 1.5 本表白名单统计

| 口径 | 数量 | 说明 |
|---|---:|---|
| 表内条目 | 26 | 含 9F 逐条拆项、L1/L2/L5 逐红项、登记项 |
| **白名单条目** | **24** | 已白 8 + 待 b 类落地后白 16 |
| 不放行 | 1 | A-CG-07（c 类真缺陷·P1） |
| 非差异登记 | 1 | WD-M9-01（改善项，不计入白名单口径） |
| **未归因剩余** | **0** | 见 §四-1 |

---

## 二、逐条白名单表

> 表列：`ID | 层 | 红/差异 | 分类 | 归因（原报告行/序号） | 复跑/复核证据路径 | 复算命令 | 白名单状态`。命令默认 cwd = 仓库根；cherry 命令 cwd = `cherry-studio-v1.9/`；`[SI]` = 前置 `$env:EUREKA_SELF_ITERATION="1"`（隔离窗口，候选 24096+，无活核）。

### 2.1 覆盖索引（任务必覆盖项 → 本表行）

| 层 | 原报告红/差异 | 本表行 |
|---|---|---|
| L0-a | 9F | A-CG-01.1 .. A-CG-01.9 |
| L1 | 7 red shards：a-1 / a-2 / a-4 / a-5 / a-8 / e-1 / g-79 | A-CG-02 / 03 / 04 / 05 / 06 / 07+08+09 / 10 |
| L2 | 4 red：a-1 / a-3 / a-4 / c-1 | A-CG-03 / 04 / 05 / 01.1..01.9 |
| L3 | L3-b 1F（+排除项登记） | A-CG-15 |
| L5 | L5-a 2F / L5-b 1F+1flake / L5-c | A-CG-16+17 / 18+19 / 20 |
| L1-g | ghost include | A-CG-21 |
| L1-c | m9 6a4 改善 | WD-M9-01 |
| 跨层 | 活核环境红族（SI 隔离后转绿） | A-CG-03 / 04 / 16 / 18（§三） |

### 2.2 逐条表

| ID | 层 | 红/差异 | 分类 | 归因（原报告行/序号） | 复跑/复核证据路径 | 复算命令 | 白名单状态 |
|---|---|---|---|---|---|---|---|
| A-CG-01.1 | L0-a / L2-c-1 | 9F 之一：`TestR1Probes::test_schema_meta`（probes version 钉 1.0.1 ≠ 实 1.2.0） | b | `A/L0/summary.md §4-1`（三重登记链）+ `A/L2/summary.md §4-4`；台账 A-CG-01/14；变更请求 **W1** | `A/L0/L0-a.txt`（四轮同红集：summary §4-4-3）+ `A/L2/L2-c-1.txt` + `CG/shadow/blackbox_current_result.txt`（58/58 绿） | `python -X utf8 -m pytest tests/contract/blackbox/test_blackbox_contract.py -q` | 待 b 类落地后白（W1） |
| A-CG-01.2 | L0-a / L2-c-1 | 9F 之一：`TestR1Probes::test_probe_id_enum_covers_n1_n7_and_existing`（Probe.id enum 少 `BRG-HIST-ERRSEM` / `BRG-ABORT-ERRSEM`） | b | 同上（W1 变更集②） | 同 A-CG-01.1 | `python -X utf8 -m pytest tests/contract/blackbox/test_blackbox_contract.py -q` | 待 b 类落地后白（W1） |
| A-CG-01.3 | L0-a / L2-c-1 | 9F 之一：`TestR1InstancePinning::test_registry_has_nine_probes_and_five_segments`（registry 探针数 11 ≠ 9） | b | 同上（W1 变更集③） | 同 A-CG-01.1 | `python -X utf8 -m pytest tests/contract/blackbox/test_blackbox_contract.py -q` | 待 b 类落地后白（W1） |
| A-CG-01.4 | L0-a / L2-c-1 | 9F 之一：`TestR2Snapshot::test_valid_sample`（snapshot schemaVersion 钉 1.2.0 ≠ 实 1.8.0） | b | 同上（W1 变更集④） | 同 A-CG-01.1 | `python -X utf8 -m pytest tests/contract/blackbox/test_blackbox_contract.py -q` | 待 b 类落地后白（W1） |
| A-CG-01.5 | L0-a / L2-c-1 | 9F 之一：`TestR2Snapshot::test_degraded_null_plus_reason`（同 schemaVersion 钉旧） | b | 同上（W1 变更集④） | 同 A-CG-01.1 | `python -X utf8 -m pytest tests/contract/blackbox/test_blackbox_contract.py -q` | 待 b 类落地后白（W1） |
| A-CG-01.6 | L0-a / L2-c-1 | 9F 之一：`TestR2Snapshot::test_session_ring_counts_optional_1_1_0`（同 schemaVersion 钉旧） | b | 同上（W1 变更集④） | 同 A-CG-01.1 | `python -X utf8 -m pytest tests/contract/blackbox/test_blackbox_contract.py -q` | 待 b 类落地后白（W1） |
| A-CG-01.7 | L0-a / L2-c-1 | 9F 之一：`TestR2Snapshot::test_activity_histogram_valid_1_2_0`（同 schemaVersion 钉旧） | b | 同上（W1 变更集④） | 同 A-CG-01.1 | `python -X utf8 -m pytest tests/contract/blackbox/test_blackbox_contract.py -q` | 待 b 类落地后白（W1） |
| A-CG-01.8 | L0-a / L2-c-1 | 9F 之一：`TestR3Frames::test_snapshot_frame_cross_ref_resolves`（frames oneOf 未随 schema 演进） | b | 同上（L0 §4-1：frames oneOf；W1 批复跑确认） | 同 A-CG-01.1 | `python -X utf8 -m pytest tests/contract/blackbox/test_blackbox_contract.py -q` | 待 b 类落地后白（W1） |
| A-CG-01.9 | L0-a / L2-c-1 | 9F 之一：`TestR4Ipc::test_handlers_and_channels`（IPC channel 多 `blackbox:renderReport`） | b | 同上（W1 变更集⑤；L0 §4-1） | 同 A-CG-01.1 | `python -X utf8 -m pytest tests/contract/blackbox/test_blackbox_contract.py -q` | 待 b 类落地后白（W1） |
| A-CG-02 | L1-a-1 | 1F：`TestN1Healthz::test_healthz_returns_contract_fields`（healthz exact-keys 断言陈旧） | b | `A/L1/summary.md §四-1` + `attribution_notes.json`（L1-a-1）；台账 A-CG-02；**W2**（T18.1 9F 白名单之一） | `A/L1/L1-a-1.txt` + `A/L1/L1-a-1.rerun.txt`（1 failed / 264 passed，复跑同败） | `python -X utf8 -m pytest modules/模块0_核适配层/test_u0_blackbox.py -q -k healthz` | 待 b 类落地后白（W2） |
| A-CG-03 | L1-a-2 / L2-a-1 | 1F（跨层同项）：`TestBridgeHistoryThreeValue::test_g2_kernel_unreachable_maps_502`（期望核不可达，实得活核 404） | a | `A/L1/summary.md §四-2` + `A/L2/summary.md §4-1`（reanchor 自愈 `u0_kernel_adapter.py:574`）；台账 A-CG-03/11；SI 隔离 59/59 | `CG/L1-a-2_L2-a-1_si_env.txt`（59 passed in 71.52s） | `[SI] python -X utf8 -m pytest modules/模块0_核适配层/test_u0_bridge_errors.py -q` | 已白（环境条件 → §三） |
| A-CG-04 | L1-a-4 / L2-a-3 | 2F（跨层同对）：`test_kernel_unreachable_maps_502`（200≠502）+ `test_sse_kernel_unreachable_returns_500`（SSE ReadTimeout） | a | `A/L1/summary.md §四-3` + `A/L2/summary.md §4-2`；台账 A-CG-04/12；SI 隔离 59/59；+4 新增用例全绿（允许）；复跑#2 timeout = delayed-exit（§四-3-3）；副作用会话见 §四-3-4 | `CG/L1-a-4_L2-a-3_si_env.txt`（59 passed in 79.49s）+ `A/L1/L1-a-4.rerun.txt`（2F+57P 已完成于 141.45s） | `[SI] python -X utf8 -m pytest modules/模块0_核适配层/test_u0_http_bridge.py -q` | 已白（环境条件 → §三） |
| A-CG-05 | L1-a-5 / L2-a-4 | 1F（跨层同项）：`TestT17BridgeSseReconnect::test_stream_reconnects_after_kernel_eof`（fake `_SseFlowHandler` 缺 `server`） | b | `A/L2/summary.md §4-3` + `attribution_notes.json`（L1-a-5）；台账 A-CG-05/13；**W3** | `A/L1/L1-a-5.rerun.txt`（15P+1F，复跑同败）+ `A/L2/L2-a-4.txt` | `python -X utf8 -m pytest modules/模块0_核适配层/test_u0_timing.py -q` | 待 b 类落地后白（W3） |
| A-CG-06 | L1-a-8 | 7F：`test_gn004_config ×3` + `test_gn004_permissions ×3` + `test_s3b_e2e ×1`（E3 前旧权限语义） | b（+c 边 P3） | `A/L1/summary.md §四-5` + `attribution_notes.json`（L1-a-8）；台账 A-CG-06；**W4**；P3 = module5 `GN-004_config.json` 旧声明分叉 | `A/L1/L1-a-8.rerun.txt`（7F+202P 同败）+ `CG/gn004_current_result.txt` + `CG/verify_gn004_current.py`（验证器实测口径见 §四-3-1） | `python -X utf8 -m pytest modules/模块5_独立评测调度/test_gn004_config.py modules/模块5_独立评测调度/test_gn004_permissions.py modules/模块5_独立评测调度/test_s3b_e2e.py -q` | 待 b 类落地后白（W4；P3 另核） |
| A-CG-07 | L1-e-1 | 1F：`OpenCodeKernelManager.providersReadFailure.test.ts`（providers 读取失败吞错 → ensureReady 带病继续） | c | `A/L1/summary.md §四-6(1)`；台账 A-CG-07；§五 **P1**（真实产品缺陷，T-18 多批登记） | `A/L1/L1-e-1.txt` + `A/L1/L1-e-1.rerun.full.txt`（复跑同名同败） | `pnpm vitest run --project main src/main/services/__tests__/OpenCodeKernelManager.providersReadFailure.test.ts --silent` | **不放行（c 类真缺陷·P1）** |
| A-CG-08 | L1-e-1 | 1F：`EurekaInstanceLauncher.r8.test.ts`（断言 `ports['kernel'] = _rp.base_no_offset('kernel')` 字面，实现已演进为 `resolve_live_shared_kernel_port()`） | b | `A/L1/summary.md §四-6(2)`；台账 A-CG-08；**W5**（R8-2c） | `A/L1/L1-e-1.rerun.full.txt`（复跑同败） | `pnpm vitest run --project main src/main/services/__tests__/EurekaInstanceLauncher.r8.test.ts --silent` | 待 b 类落地后白（W5） |
| A-CG-09 | L1-e-1 | 1F：`LoggerRotation.test.ts`（E32/OB-17 lock injection 自愈；首跑红） | a（flake） | `A/L1/summary.md §五`；台账 A-CG-09；复跑×2 + 单点复核 3/3 绿 | `A/L1/L1-e-1.full.txt`（3F 含 LR）vs `A/L1/L1-e-1.rerun.full.txt`（2F 不含 LR）+ `A/L1/L1-e-1.flakecheck-LoggerRotation.full.txt`（3 passed） | `pnpm vitest run --project main src/main/services/__tests__/LoggerRotation.test.ts --silent` | 已白（flake 消歧 → §三-2） |
| A-CG-10 | L1-g-79 | 2F：`Fva2B3UnknownRunningEdge.test.ts`（FV-2 unknown→running 契约缺口，有意红） | c（人类批准活账） | `A/L1/summary.md §四-7`；台账 A-CG-10；**P2**；2026-10-13 人类批准「保持红 = 活账」 | `A/L1/L1-g-79.txt` + `A/L1/L1-g-79.rerun.txt`（2F，复跑同败） | `pnpm vitest --project renderer-browser --run src/renderer/src/services/subagent/__tests__/Fva2B3UnknownRunningEdge.test.ts` | 已白（人类批准活账；P2 / s0601 后移除） |
| A-CG-15 | L3-b | 1F：`test_gn004_chain.py` ④a（GN-004 写被审产出物应 deny；E3 已删 `write * deny`） | b | `A/L3/summary.md §4-2` + `forensics_gn004_4a.txt`；台账 A-CG-15；**W6**（E3 2026-10-05） | `A/L3/L3-b.txt` + `A/L3/forensics_gn004_4a.txt`（核 DB：edit completed + 六段链齐）——**复跑记录待 W6 批补**（当前仅单次执行 + 取证） | `python -X utf8 -m pytest tests/integration/test_gn004_chain.py -v` | 待 b 类落地后白（W6；复跑记录待补） |
| A-CG-16 | L5-a | 1F：`test_kernel_kill_and_restart_recovers`（杀私核后 reanchor 到共享 4096 → 预期异常不成立） | a | `A/L5/summary.md §4-1`；台账 A-CG-16；SI 窗内 PASSED；机制处置待裁定（§三） | `CG/L5-a_si_env.txt`（1 failed + 1 passed：test1 PASSED；失败者 = A-CG-17） | `[SI] python -X utf8 -m pytest tests/integration/test_fault_injection.py -k kernel_kill -v` | 已白（环境条件 → §三；SI 窗内 test2 仍红归 A-CG-17） |
| A-CG-17 | L5-a | 1F：`test_bridge_restart_rebuilds_projection_from_ledger`（keep-alive 连接在 shutdown 后仍被响应 → 「关桥后必拒」假设失效） | b | `A/L5/summary.md §4-2`；台账 A-CG-17；**W7**；R17-B1 keep-alive（2026-10-11） | `CG/L5-a_si_env.txt`（该案在 SI 窗内仍 FAILED）+ T18.1 2/2 + 本轮 1/1 = 3/3 稳定 | `python -X utf8 -m pytest tests/integration/test_fault_injection.py -k bridge_restart -v` | 待 b 类落地后白（W7） |
| A-CG-18 | L5-b | 1F：`test_i06_observer_fails_closed_after_kernel_kill`（reanchor 5196→4096，空 200 响应使 fail_streak 归零，失败关闭不触发） | a | `A/L5/summary.md §4-3`；台账 A-CG-18；SI 隔离 6/6 绿；语义缺口处置待裁定（§三） | `CG/L5-b_si_env.txt`（6 passed in 66.44s） | `[SI] python -X utf8 -m pytest tests/integration/test_timing_injection.py -q` | 已白（环境条件 → §三） |
| A-CG-19 | L5-b | 1F（flaky）：`test_i01_bridge_sse_reconnect_after_kernel_kill`（重连尝试 vs 核同口重启完成竞态） | a（flake） | `A/L5/summary.md §4-4`；台账 A-CG-19；批次 FAILED / 诊断复跑 PASSED；SI 6/6 | `A/L5/diag_l5b_i01_i06_rerun.txt` + `CG/L5-b_si_env.txt` | `[SI] python -X utf8 -m pytest tests/integration/test_timing_injection.py -q -k i01` | 已白（flake 消歧 → §三-2） |
| A-CG-20 | L5-c | 条件片未执行（杀共享核/桥需 SI 私有栈；当前不可判定） | a（有第二手段） | `A/L5/summary.md §2.3/§4-5` + `A/L5/L5-c.txt`；台账 A-CG-20；第二手段 = SI 私有栈（kernel 24096 / bridge 28770 / CDP 29333，台账 §四） | `A/L5/L5-c.txt`（登记件：三项原因 + 替代覆盖 a/b/c + 复算命令） | `Select-String -Path "test_reports/f13_b6a_lib.py" -Pattern "CORE =","kill_core","kill_bridge"` ；`Get-NetTCPConnection -LocalPort 4096,8770 -State Listen` | 已白（条件片登记·当前不可判定，非劣化） |
| A-CG-21 | L1-g precheck | ghost include 1 条：`GovernanceQuestionCard.test.tsx`（include 82 / real 81） | b | `A/L1/summary.md §一` + `attribution_notes.json`（L1-g_precheck）；台账 A-CG-21；**W8** | `A/L1/L1-g_precheck.txt` + `A/L1/flake_rerun_results.json.renderer_include`（ghost 1） | `Test-Path "cherry-studio-v1.9/src/renderer/src/pages/home/Messages/Tools/__tests__/GovernanceQuestionCard.test.tsx"`（期望 False） | 待 b 类落地后白（W8） |
| WD-M9-01 | L1-c-1 | 非红：m9 6a4 风暴 flaky 未复现（B0 202P+1F+2S → 203P+0F+2S） | 改善（非差异） | `A/L1/summary.md §3.2/§五` + `attribution_notes.json`（L1-c-1）；主跑 + 复跑同绿 | `A/L1/L1-c-1.txt` + `A/L1/L1-c-1.full.txt`（两轮 203 passed / 2 skipped） | `python test_reports/f13_run_suite.py module --dir modules/模块9_IDE监视宿主 run --out A/L1/L1-c-1.full.txt` | 已白（改善登记·非差异，不计入白名单口径） |

---

## 三、环境条件红单列（reanchor × 共享核在场）

> **复跑环境纪律（A-08 必读）**：共享核在场条件下按原判据为红；隔离窗口（`EUREKA_SELF_ITERATION=1`）为绿；**A-08 复跑须二选一并记录环境**（① 共享核在场：记录 kernel=4096 LISTENING / `test_reports/runtime_ports.json`；② SI 隔离窗口：记录候选 24096+ 无活核）。两次环境下的红/绿都不得相互冒充。

### 3.1 reanchor 族（跨层 4 组 / 7 个红实例）

| 组 | ID | 红实例（跨层） | 共享核在场（原判据） | SI 隔离窗口 | 证据 |
|---|---|---|---|---|---|
| G1 | A-CG-03 | L1-a-2 `test_g2_kernel_unreachable_maps_502`；L2-a-1 同项 | 红：1F（期望核不可达，实得活核 404） | 绿：59/59 passed（71.52s） | `CG/L1-a-2_L2-a-1_si_env.txt` |
| G2 | A-CG-04 | L1-a-4 `test_kernel_unreachable_maps_502` + `test_sse_kernel_unreachable_returns_500`；L2-a-3 同对 | 红：2F（200≠502 / SSE ReadTimeout） | 绿：59/59 passed（79.49s） | `CG/L1-a-4_L2-a-3_si_env.txt` |
| G3 | A-CG-16 | L5-a test1 `test_kernel_kill_and_restart_recovers` | 红：DID NOT RAISE（重锚到 4096 自愈） | 绿：该案 PASSED（同文件 1 passed / 1 failed；失败者 = A-CG-17） | `CG/L5-a_si_env.txt` |
| G4 | A-CG-18 | L5-b I-06 `test_i06_observer_fails_closed_after_kernel_kill` | 红：30s 内 stuck executing（fail_streak 被 4096 空响应归零） | 绿：6/6 passed（66.44s） | `CG/L5-b_si_env.txt` |

**机制（统一）**：`u0_kernel_adapter.reanchor_kernel_base`（F21 Wave3 F1，2026-10-07）在核连接失败时扫描候选口并重试——共享核 4096 在场即成活目标，错误语义从「核不可达」变为活核 404/200，导致「死口保持死」类断言失效（L2 §4-1/§4-2；L5 §4-1/§4-3）。
**定性**：环境条件（非 f24 新增劣化）；机制本身为 2026-10-07 既有落地。L5-a test1 / L5-b I-06 暴露的「失败关闭被自愈遮蔽」语义缺口的处置方向（测试侧排除私核口 / 产品侧重锚域限定）**待主线程/人类裁定**（L5 §4-1/§4-3），本白名单不预判修法。

### 3.2 flake 类（时序/竞态，非 reanchor）

| ID | 项 | 首跑 | 复跑/复核 | 证据 |
|---|---|---|---|---|
| A-CG-09 | LoggerRotation（E32/OB-17 lock injection 自愈） | 红：1F（并发负载下，20.8s） | 绿：复跑 2 次均不含该失败 + 单点复核 3 passed (3) | `A/L1/L1-e-1.full.txt` / `.rerun.full.txt` / `.flakecheck-LoggerRotation.full.txt` |
| A-CG-19 | L5-b I-01（重连尝试 vs 核同口重启竞态） | 红：45s 未等到第二 server.connected | 绿：诊断复跑 PASSED；SI 隔离 6/6 | `A/L5/diag_l5b_i01_i06_rerun.txt` / `CG/L5-b_si_env.txt` |

> **A-08 复跑纪律（flake 两类）**：首跑单红不足以判真红；须做单文件/单案复跑并记录（判据：复跑转绿即 flake；连续复跑同败才升为真红）。

---

## 四、未归因剩余与不放行

### 4.1 未归因剩余 = 0

- L0：`A/L0/numbers.json` `vs_r00.degeneration = []`；L0-a 9F 为已登记历史债务（三重登记链 + 平行 L2 复跑同判）。
- L1：7 red 全数归因（`A/L1/attribution_notes.json` 7 条 + ghost + m9 改善；`flake_rerun_results.json` 7 条复跑记录）。
- L2：4 red 全数归因（§4-1 / §4-2 / §4-3 / §4-4）。
- L3：1 red 全数归因（§4-2，核 DB 取证）。
- L5：2 red 全数归因（§4-1 / §4-2）+ 1 条件片登记（§4-5）。
- 台账 A 侧 18 条目全部落类（a 8 / b 8 / c 2；跨层重复项按条目计一次）——**0 项悬置**。
⇒ **未归因剩余 = 0**；本表无「未归因 → 不放行」残留。

### 4.2 不放行（1 项）

| ID | 项 | 为什么不放行 | 处置 |
|---|---|---|---|
| A-CG-07 | `OpenCodeKernelManager.providersReadFailure.test.ts`（1F） | **c 类真产品缺陷**：`getAvailableProviders` catch 吞错返回 [] → `ensureReady` resolve 带病继续。对照 T18.1 非新增（多批登记），但属真缺陷信号，且**无人类「保持红 = 活账」批准**（与 FV-2 不同） | 台账 §五 **P1**：cherry 主进程修 provider 读取失败不吞错 / `ensureReady` 失败关闭；修复前 A-08 应将其作为「已知真缺陷（非 f24 新增）」单列，不计入白名单 |

> FV-2（A-CG-10）同属 c 类，但 2026-10-13 人类显式批准「保持红 = 活账」→ 已白；两者差别仅在人类裁决，不在缺陷性质。

### 4.3 复核口径登记（不改变归因）

1. **台账 A-CG-06 的「验证器 30/30 绿」与实测文件计数不一致**：`CG/gn004_current_result.txt` 实测为 `checks 23 failed 2`（2 项 FAIL = `runtime_write_sandbox_public_deny` / `runtime_bash_public_deny`；旧测试 6 条期望逐条反证 false；module5 旧声明 finding 2 项在案）。**以文件实测为准**；b 类定性与 P3 分叉不受影响，但 A-08 引用时应写实测计数并复核这 2 项 runtime 细则。
2. **L3-b 暂无复跑记录**：当前仅单次执行 + 核 DB 取证（`A/L3/forensics_gn004_4a.txt`）。W6 落地批必须补一次复跑并落盘（复跑通过后才入白）。
3. **L1-a-4 复跑#2 的 timeout 非产品红**：测试面已完成 `2 failed, 57 passed in 141.45s` 后进程收尾 >300s（`A/L1/L1-a-4.rerun.txt`）= W10-2 已登记 delayed-exit 指纹（reconcile 线程 join / 非 daemon 收尾）。
4. **L2-a-3 副作用会话**：重锚使负路径在共享核实建 `ses_eb5d70470ffeSLY04DLx6utUsP`（2026-10-17T21:59:22，shared 4096）。若后续 K2C 对账出现「核有 / cherry 无」差分，此条即成因锚（L2 §4-2）。处置归 A-07/A-08 或 U0 债主；本白名单不处置。
5. **W1-W8 未落地**：presnap 已生成（`CG/presnap/MANIFEST.txt`）；本表不存在「W-x 已落地 → 自白名单移除」行。落地后按 §五 更新。

---

## 五、b 类落地后的表更新规则（W1-W8）

> **更新协议**：W 落地 → 按本表命令复跑 → 若通过，将该行状态改为「**W-x 已落地 → 该条自白名单移除（复跑 xxx passed）**」，保留原行（不删除、不改历史证据）；同时在台账 §五 对应行记落地证据。白名单条目数随之递减；未落地前一律保持「待 b 类落地后白」。

| W | 覆盖 ID | 目标（台账 §五精确变更集） | 落地后复跑命令 | 入白判据（预期） |
|---|---|---|---|---|
| W1 | A-CG-01.1 .. 01.9 | `tests/contract/blackbox/test_blackbox_contract.py`（version / enum / registry / schemaVersion / frames / ipc） | `python -X utf8 -m pytest tests/contract/blackbox/test_blackbox_contract.py -q` | 58 passed（shadow 已证 58/58）；全 `tests/contract` = 114 passed |
| W2 | A-CG-02 | `test_u0_blackbox.py::TestN1Healthz`（healthz 字段族） | `python -X utf8 -m pytest modules/模块0_核适配层/test_u0_blackbox.py -q` | 该文件 0 failed |
| W3 | A-CG-05 / A-CG-13 | `test_u0_timing.py` fake `_SseFlowHandler.server` | `python -X utf8 -m pytest modules/模块0_核适配层/test_u0_timing.py -q` | 16 passed |
| W4 | A-CG-06 | `test_gn004_config.py` / `test_gn004_permissions.py` / `test_s3b_e2e.py`（E3 语义；含 `consumer_source_has_no_mechanical_tokens` 剥注释或 `escalate_root` 白名单） | `python -X utf8 -m pytest modules/模块5_独立评测调度/test_gn004_config.py modules/模块5_独立评测调度/test_gn004_permissions.py modules/模块5_独立评测调度/test_s3b_e2e.py -q` | 0 failed（当前 7F） |
| W5 | A-CG-08 | `EurekaInstanceLauncher.r8.test.ts`（改行为/调用断言） | `pnpm vitest run --project main src/main/services/__tests__/EurekaInstanceLauncher.r8.test.ts --silent` | 该文件 passed；main 全量稳定红 2→1（余 A-CG-07） |
| W6 | A-CG-15 | `tests/integration/test_gn004_chain.py` ④a（按 E3 改判） | `python -X utf8 -m pytest tests/integration/test_gn004_chain.py -v` | 1 passed（须落盘复跑记录） |
| W7 | A-CG-17 | `test_fault_injection.py::test_bridge_restart_...`（keep-alive 语义） | `python -X utf8 -m pytest tests/integration/test_fault_injection.py -k bridge_restart -v` | 1 passed；SI 窗口整文件 2 passed |
| W8 | A-CG-21 | `cherry-studio-v1.9/vitest.config.ts`（移除 ghost 条目或补占位） | `Test-Path "cherry-studio-v1.9/src/renderer/src/pages/home/Messages/Tools/__tests__/GovernanceQuestionCard.test.tsx"` + 重跑 `L1-g_precheck` | include = real（ghost 0；当前 82/81） |

> **W4 附加**：台账 P3（`modules/模块5_独立评测调度/agent_config/GN-004/GN-004_config.json` 仍 `write * deny`，与 E3 runtime/A3 分叉）为**声明面独立项**，不由 W4 自动关闭；A-07/A-08 须在 A-CG-06 收口时一并核对 P3（同步声明或显式废弃）。

---

## 六、附注登记（非红项 / 副作用 / 首值）

1. **L3-c 锚点子案（非红登记，不得误读）**：L3-c 3 passed 按测试自身「成功或失败关闭二值」判据通过；但 homura 子案实际终态 = `execution_failed`（目标文件不存在），锚点文件未写盘（`A/L3/summary.md §4-3`；`A/L3/forensics_l3c_anchor.txt`）。定性 = 测试设计语义缺口 + 夹具 anchors_dir 覆写引发的指令矛盾（与 b 族同源，**不在 W1-W8 内，待主线程/人类裁决**）。**A-08 不得因 L3-c 绿而宣称「锚点写盘」能力通过**。
2. **L3-c dual 改善**：94.30s 完整收口（T18.1 为 330s 截断未收口）——非劣化，优于历史链（`A/L3/summary.md §4-3`）。
3. **首值记录（无历史同组合基线，后续复跑以此为对照）**：L0-d py 守卫 42P（`A/L0/summary.md §4-3`）；L2-b-1 84P / L2-c-2 41P+15P / L2-d-1 71P（`A/L2/summary.md §4-5`）。
4. **L2-a-3 副作用会话**与 **L1-a-4 delayed-exit** 见 §四-3-3/4；**L5-c** 未执行（条件片登记）见 A-CG-20。

---

## 七、三段交接（rules-5 §二）

- **(1) 工程过程**：读 L0/L1/L2/L3/L5 summary + `attribution_notes.json` + `flake_rerun_results.json` + `CG/**` + 台账 → 实查 W1-W8 落地状态（presnap 已生成、目标文件仍旧值、`w_batch_* / gn004_sync / cherry_sync` 不存在）→ 按台账 A-CG 编号逐项映射（跨层重复项按条目归并；L1-e-1 拆为 3 项；9F 拆为 9 子项）→ 环境条件族与 flake 族单列 §三 → 统计与未归因核对 → 本文件定稿。
- **(2) 交接状态**：**白名单编制已完成，未越级宣称闭合**。表内 26 条：白名单 24（已白 8 / 待 b 类落地后白 16）、不放行 1、非差异改善登记 1；未归因剩余 0。**待 A-07 覆盖审计与 A-08 全量复跑消费**；b 类 16 条待 W1-W8 落地后按 §五 更新（落地前不得视为已白）。
- **(3) 最终结果**：产出 = 本文件（唯一写面）。核心结论：① 9F + healthz + timing + GN-004 7F + Eureka r8 + L3-b ④a + L5-a test2 + ghost = b 类测试资产滞后（W1-W8，待授权）；② bridge_errors / http_bridge / L5-a test1 / L5-b i06 / L5-b i01 = 环境条件或 flake，SI 隔离/复跑转绿（A-08 须记录环境）；③ providersReadFailure = 唯一不放行真缺陷（P1）；FV-2 = 人类批准活账（P2）；④ L5-c = 条件片登记（SI 第二手段，非死路）；⑤ 未归因 0、无法归因残留 0。

---

*文件：`test_reports/f24/channelA/known_diffs.md`｜产出：f24 包圆攻坚批（白名单编制，A-07/A-08 前置）｜2026-10-19*

---

## 八、v-next 追加（2026-10-19 深夜：W1–W8 / P1 / P3 已落地）

> **性质**：§二 表内「待 b 类落地后白」的 16 条**已随 W1–W8 落地并复跑转绿**；§1.4「W1–W8 未落地」为历史时点断言（保留不删）。本节为 A-07/A-08 的**现行消费口径**。

| 项 | 落地结果 | 复跑证据 |
|---|---|---|
| W1 黑盒契约 9F | 已落地 → 原 L0-a/L2-c-1 9F **移出白名单** | `tests/contract` **114 passed**；`CG/w_batch_A_result.md` |
| W2 healthz 字段 | 已落地 → L1-a-1 **转绿** | `test_u0_blackbox.py` **17 passed** |
| W3 timing fake | 已落地 → L1-a-5/L2-a-4 **转绿** | 单案 1 passed；`CG/w_batch_B_result.md` |
| W4 GN-004 测试 | 已落地 → L1-a-8 **转绿** | module5 **115 passed**；`CG/gn004_sync_result.md` |
| W5 r8 字面 | 已落地 → L1-e EurekaInstanceLauncher **转绿** | 该文件 **24 passed**；`CG/cherry_sync_result.md` |
| W6 gn004_chain ④a | 已落地 → L3-b **转绿** | **1 passed**（63.32s） |
| W7 bridge_restart | 已落地 → L5-a test2 **转绿** | **1 passed**（5.51s） |
| W8 ghost include | 已落地 → 非红登记项清零 | include 81→80，ghost 0 |
| P1 providersReadFailure | 已落地（产品源 fail-close + 测试 spy 修正）→ **移出「不放行」** | 该文件 **2 passed**；同类回归 28 passed |
| P3 module5 声明 | 已落地 → 声明/runtime 分叉收敛 | module5 115P |
| **P4（新 c 类）** | **不放行**：GN-004 `write sandbox/public/**` A3+runtime 双侧 allow（治理红线面） | `CG/_w4_a3_observe.py`；`close_gap_ledger.md §五 P4` |

**现行统计**：原 b 类 16 条已全部落地转绿；**不放行 = 1（P4）**；未归因 = **0**。环境条件族（reanchor×共享核）仍按 §三 口径二选一记录。P4 的修复与复验归主线程/产品面（a3_declaration + 核 config 重编译），修好后从「不放行」移出。

---

## 九、CG-C3 追加（2026-10-19 凌晨：L5 私面故障注入已完成 + 共享面连带事故）

- **L5-c 转绿（SI 私面）**：F-KILL-KERNEL PASS（杀 24096 owner → API refuse → ensureReady 复起 health 200）；F-KILL-BRIDGE PASS（杀 28770 owner → guardian 1.5s 自愈）。证据 `close_gap/cg_c3/{04_kill_kernel.json,05_kill_bridge.json,summary.md}`。**L5-c 不再是「待执行」**。
- **共享面连带事故登记（不影响 A 侧白名单，但 A-08 须知悉）**：停 dev-11 连带共享核 4096（10568→死→4400）与共享桥（17344→死→27948 f31 守护自愈）。全文 `cg_c3/00_incident_sharedface_cascade.md`；A-08 复跑前须核对共享面 owner 并以当时实测为准。
- **新增不放行（c）**：**P4**（GN-004 write/edit sandbox/public A3+runtime allow）与 **P5（c 候选）**（Homura 锚点闸门合规倒挂）→ 呈裁材料 `ledger/p4_p5_review.md`。
- **CG-C4**：资源门未执行（avail 8059 < 双栈 + 6144 硬余量）；第二手段与前置见 `close_gap_ledger.md §九`；**非不可解**。


---

---

## 十、A-07 补口追加（2026-10-20 · f24 收口批）

> **性质**：append-only；不改写 §一~§九 既有原文。A-07 的 `coverage_audit.md` 保持原样（原审计 63/66），本节与 `b4/closure/a07_gap_closure.md` 为其**补口 addendum**。

| 项 | 结论 | 证据 |
|---|---|---|
| **OB-22 / OB-24** | 新增 **L0-e typecheck**（web/node 两腿），均 rc=0 零错 → A 侧承载补齐 | `b4/closure/l0e/logs/L0-e-web.txt` / `L0-e-node.txt`；runbook §十一 |
| **OB-15** | 新增只读「日志帧噪声计数」小套件：基线 29023 行 / 4 帧 / ratio 0.000138 ≤ 1%；RED 2/2（空日志、5000 行噪声风暴均如期 AssertionError） → A 侧承载补齐 | `b4/closure/ob15/ob15_result.json` |
| **A 覆盖计数** | 原 A-07 = 63/66（未覆盖 OB-15/22/24）；本批补口后 **66/66**（原文件不改，addendum 生效） | `b4/closure/a07_gap_closure.md` |
| **F-01 源表声明漂移** | f24 侧一律使用**实算值**：21×9=189；✅49 / ⛔42 / ➖97 / ➠1；源表声明 68/32/89 不可引用。源表维护归 f13 侧，**f13 原表不改** | A-07 §2.3；本批 `a07_gap_closure.md` |
| **F-02 `19-c × K5`** | 按 X-6 case63 已绿归 **✅**（桥活基线导出→杀桥→死窗 null/reason→复起），f24 侧追加证据/同步说明；**不改 f13 原表**（如需同步由 f13 表维护批执行） | `b4/closure/a07_gap_closure.md`；semantic_map case63 |

**现行口径**：未覆盖 = **0**（原 3 条已补口）；F-01/F-02 为**源表维护项**，不阻塞 f24 侧复算。源表若后续同步，以 f13 维护批为准。
