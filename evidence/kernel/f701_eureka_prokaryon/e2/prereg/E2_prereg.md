# E2 预注册（可读版）

> **机器可读正本**：`E2_prereg.json`（本文件为同内容的可读映射，**冲突时以 JSON 为准**）。
> **角色**：E2-DESIGN。**本轮只设计与预注册，不开跑**。
> **判据来源**：`spec.md §4.1`（15 字段）、`§4.2`（阈值 manifest / 时序门）、`§5.1/§5.5`（M1–M4 定义与判定式）、`AGENTS §4.13 v46`（时间墙 / 六值 / 唯一入口）、`test_reports/_harness/README.md`（F40 审批门）。
> **硬约束**：`thresholds` 必须是字符串 `"UNMEASURED"`，**不得出现任何阈值数字**；阈值只能由基线后 `threshold_manifest` 派生。

---

## 0. 一句话

**在 pristine opencode 1.19.0 + `deepseek-flash` 下，用两个互不拼接的 workload（W1 fake 核微基准 / W2 real 端到端），验证 eureka prokaryon 的 M1/M2 超越、M3/M4 不劣化，并统一 O3 completion 口径、修正 O2 等分母、以 pristine 二进制替换 dirty dev 树基线。**

---

## 1. 15 字段（`spec §4.1`）→ 本文件落点

| # | 字段 | 本预注册取值要点 |
|---|---|---|
| 1 | `exp_id` / `round` | `E2` / `2` |
| 2 | `hypothesis` | 单句、可证伪：两 workload 上 A_main_kernel 与吞吐/队列**超越**、M3/M4 **不劣化**、语义门通过 |
| 3 | `baseline` | **pristine opencode 1.19.0 预编译二进制**（`opencode-ai@1.19.0`，`binary_sha256=bb731f31…f7ab1a`，实测来源 `e2/clean_baseline/fingerprint.json`，由并行支线 E2-CLEAN-BASELINE 实测、本支线只读引用）；隔离 XDG；密钥 env-only；**dirty dev 树只作 provenance（`excluded_from_ab=true`）** |
| 4 | `treatment` | eureka prokaryon（四平面 + AEP）；两变体 `fixed`（对照）/ `adaptive`（主臂）；`build_fingerprint` 在 preflight 记录 |
| 5 | `load` | 两 workload（W1 fake / W2 real）；`N_sweep=[1,10,20,50,100]`、`N_declared=100`；`W_ms=200`；`completion_rounds=24`；closed-loop；`merge_across_workloads_allowed=false` |
| 6 | `metrics` | 9 项指标 + `metrics_by_workload`（W1 判 4 项；W2 判 M1/M2/SEM；**W2 的 M3/M4 声明为 `[UNMEASURED]`**） |
| 7 | `thresholds` | **`"UNMEASURED"`**（字面，无数字）+ `threshold_source_plan`（派生规则） |
| 8 | `samples` | `n_min=40 ≥ n_min_design=40`；每臂每 N ≥3 rep（N=100 允许 2 并披露）；bootstrap 10000 / seed 固定；Holm family = 4 指标 × workload |
| 9 | `time_wall` | `case 120 / whole 300 / step 30 / stall 30`；N=50 → 480s、N=100 → 900s，**必须 `--human-approved --approval-ref`** |
| 10 | `evidence` | `e2/run_e2/**` 九件证据 + F40 适配器 + 六值；清理只按 PID 树 |
| 11 | `red_first` | **16 键**（9 指标 + `M1_additional` + `AEP-1..5` + `honesty`），每键 RED=期望 `AssertionError` / GREEN=期望通过 |
| 12 | `go_no_go` | 机判：`verdict met ∧ SEM pass ∧ AEP pass`；含 **G1–G5 时序门**（G1 = prereg→baseline，**E2 新增必检**）；N=20 解锁门 |
| 13 | `stop_conditions` | stall / resource / redline / no_progress / aep_anomaly / **overrun_unapproved** |
| 14 | `independence` | `verdict_owner=E2-VERDICT` ∉ {`A1.x`, `E2-ANALYSIS`, `E2-METER`}；W1/W2 各有 METER owner；异手盲核 `E2-INDEP` |
| 15 | `non_goals` | 7 条（渲染层 / 8GB-100 / >100 规模 / process-per-agent / secondary_aep 不 gate GN / 禁拼接 / 禁"替代旧核"） |

---

## 2. 两个 workload 的指标分表（摘要）

| 指标 | W1（fake） | W2（real flash） |
|---|---|---|
| M1 `A_main_kernel` | ✅（核路径停止确证） | ✅（**主 turn**，非 title 流） |
| M2 `throughput_queue` | ✅ `total_events_per_s` + `effective_events_per_s` + queue | ✅ `completed_sessions_per_s` + `turn_p50/p95` + `error_rate` + queue |
| M3 `memory_per_session` | ✅（全 N 扫描，进程树 RSS） | ❌ `[UNMEASURED]` |
| M4 `crash_recovery` | ✅（等分母） | ❌ `[UNMEASURED]` |
| AEP 五不变量 + scale/migration/oom/split-brain | ✅（`secondary_aep`，不 gate GN） | ❌ |
| SEM 6 维 + honesty | ❌（fake 不代理语义） | ✅ |

> **不拼接**：`W1.M2` 与 `W2.M2` 是两个量；禁止合成单一倍数，禁止跨 workload 乘除。

---

## 3. 门槛规则（`thresholds="UNMEASURED"` 的派生计划）

| 指标 | 规则（数值由本轮 baseline 派生） |
|---|---|
| M1 | `noise_frac ← max(CV_base, (p95−p50)/p50 × half)`；`m1_ratio ← one − max(floor, noise_frac)` |
| M2 | `m2_ratio ← one + max(floor, CV_base(throughput))`；`queue_bound ← max(ceil(two × p50(queue_depth_max)), floor_min)` |
| M3 | `mem_threshold[N] ← max(zero, base[N]) + max(three_sigma_noise / N, mb_floor)`；`relative_threshold ← null` |
| M4 | 三分量 + **两臂 `total_sessions` 相等**；`relative_threshold ← null` |
| AEP | `secondary_aep` 派生（`thrash_max` / `scale_events_total` 上界 / `boolean_invariants`） |

**manifest 侧断言（prereg 只声明）**：`mem_threshold` 的键集合 **必须等于** `set(load.N_sweep)`；`m1_ratio == relative_threshold`；`m2_ratio == relative_threshold` 且 `queue_bound > 0`；M3/M4 的 `relative_threshold == null`；**W1 与 W2 各自一份 primary manifest，m2 门槛不可互换**。

---

## 4. 时序门（写死；G1 为 E2 新增）

```text
G1  prereg.mtime            < baseline.start
G2  baseline.end            < manifest_primary.mtime
G3  manifest_primary.mtime  < fixed.start
G4  fixed.end               < manifest_secondary_aep.mtime
G5  manifest_secondary_aep.mtime < adaptive.start
```

- `verdict.json` **必须**带 `gates.G1.pass=true`；G1 为 false 时 `result` 不得为 `met`。
- 两 workload 各一条链（`G*.W1` / `G*.W2`）；任一条不过 → 该 workload `UNDECIDABLE`。
- 交错随机化只交换 `fixed`/`adaptive` 顺序，**不越过** manifest 时序门；若某 block 违反 → 该 block 作废重跑。

---

## 5. 统计口径（写死）

- 每臂每 N ≥3 rep（N=100 允许 2，必须披露）。
- 点估计 = ratio（或 Δ）；CI = **bootstrap 95%，10,000 resamples，seed 固定**，按 rep 块分层。
- 效应量 = ratio + **Cliff's delta** 或 **Hodges–Lehmann**（同指标内统一）。
- 检验 = **Wilcoxon signed-rank** 或**配对 bootstrap**；两臂 n<6 时只报 CI 与效应量，不报 p。
- **Holm 校正**，family = **4 指标 × workload**（名义 8；实测 6，W2 的 M3/M4 不入 family）。
- **报原始分布与样本量**。

---

## 6. 自检（`E2_prereg_selfcheck.py`）

```text
python test_reports/f701_eureka_prokaryon/e2/prereg/E2_prereg_selfcheck.py
python test_reports/f701_eureka_prokaryon/e2/prereg/E2_prereg_selfcheck.py --negative-test
```

- 正常跑：逐条机判 15 字段与 §1–§5 全部约束；任一不过 → exit 1。
- `--negative-test`：施加 **27 个反事实变异**，每个必须使**指定 check id** 变红；全部命中才 `RED-OK`。
- 脚本自带 60s 代码级 watchdog（`threading.Timer` 语义），无 live、无网络、无实例。
- **C55**：断言 `e2/run_e2/` **不存在** —— 这是"本轮未开跑"的机械证据。

---

## 7. 未决（本预注册不掩盖）

| # | 项 | 状态 |
|---|---|---|
| U1 | `build_fingerprint`（处理臂）具体值 | `TO_BE_MEASURED_AT_PREFLIGHT`（E2 开跑前采集；baseline 二进制指纹已实测：`bb731f31…f7ab1a`，来源 `e2/clean_baseline/fingerprint.json`） |
| U2 | `approval_ref` 具体引用 | `TO_BE_FILLED_AT_RUN`（N=50/100 开跑时填） |
| U3 | `E2-VERDICT` owner 指派 | 未指派（须独立于实现者 / ANALYSIS / METER） |
| U4 | `E2-INDEP` 盲核 | 本轮已外置并留 task_id（见设计文档 §12.1） |
| U5 | 契约文本与 v47 模型纪律冲突（`architecture_contract@1 §三` 默认 v4-pro） | 登记为待 A0-ARCH 走 s 流程的 MINOR 修订；本轮不改契约 |
| U6 | 独立审查（GN-004）与人类 `[V]` | 未做；本预注册**不自我闭合** |
