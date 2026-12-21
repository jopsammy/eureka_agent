# E0-VERDICT — F701 E0 判定（独立裁判 · run2 证据）

> **角色**：`E0-VERDICT` —— 独立裁判。非 A0 实现包 owner、非 E0-ANALYSIS owner、非 G-M 组长。
> **写面**：仅 `run_0/verdict.json`、`run_0/verdict.md`、`run_0/verdict_selfcheck.py`。证据、阈值、analysis 草稿一律未改。
> **权威输入**：`run_0/threshold_manifest.json`（当前版）+ 12 份实测（基线 4 + fixed run2 4 + adaptive run2 4）。`run_0/analysis/**` 仅参考。
> **run1**：旧结果已改名 `M*.{fixed,adaptive}_run1.json`，仅登记、**不作判定输入**。

## 判定口径（写死）

- 判定臂 = `fixed`（对照臂）；`adaptive`（主臂）数值并列登记为 AEP 轴参考，**不并入** `met` 判定。
- 判定式（spec.md §5.5，逐条机械执行）：
  - `M1_pass = (p50_fixed/p50_base <= m1_ratio) AND additional_ok(fixed)`
  - `M2_pass = observable(throughput) AND observable(queue) AND (eps_fixed/eps_base >= m2_ratio) AND (queue_depth_max_fixed <= queue_bound)`
  - `M3_pass = forall N: mem_fixed[N] <= mem_threshold[N]`
  - `M4_pass = (affected_ratio_fixed <= affected_ratio_base) AND fail_closed AND recovery_bounded`
  - `result = "met" iff (M1 AND M2 AND M3 AND M4) else "not_met"`

## 时序门（已消除上轮违规）

依据：各 case `time_wall.json` 的 `started_at` / `finished_at`（ISO8601 +00:00）+ `threshold_manifest.json` 文件 mtime。

| 项 | 值（epoch ms） | 时刻（UTC） |
|---|---|---|
| baseline_end | 1794302987000 | 09:29:47（M2_baseline_v2probe finished_at，baseline 4 case 取 max） |
| manifest_mtime | 1794304049125 | 09:47:29（manifest 文件 mtime；内嵌 manifest_mtime_ms=1794304049123，差 ≤2ms） |
| fixed_start | 1794304384000 | 09:53:04（M1_fixed_run2 started_at，fixed run2 4 case 取 min） |
| adaptive_start | 1794304535000 | 09:55:35（M1_adaptive_run2 started_at，adaptive run2 4 case 取 min） |

- **primary gate** `baseline_end < manifest_mtime < fixed_start` → **`primary_ok = true`**（1794302987000 < 1794304049125 < 1794304384000）。
- **secondary gate** `manifest_mtime < adaptive_start` → **`secondary_ok = true`**（1794304049125 < 1794304535000）。
- `secondary_manifest = null`（secondary_aep manifest 缺失 → 次级 AEP 时序门不适用）；`secondary_manifest_timing_ok = null`。

## 四指标逐条（原值 + 门限 + pass/fail）

### M1 `A_main_kernel` — **PASS**
- 原值：`p50_fixed = 63.5 ms`，`p50_base = 461.0 ms`；`additional_ok(fixed) = true`
- 门限：`m1_ratio = 0.861453`（`require_treat_p50_ms_le = 397.13`）
- 计算：`63.5/461.0 = 0.13774403470715835 ≤ 0.861453` 且 `additional_ok=true`；`63.5 ≤ 397.13` → **true**

### M2 `throughput_queue` — **FAIL**（决定性失败项）
- 原值：`eps_fixed = 1.5757337010045303`，`eps_base = 12.041058033951836`；`throughput_observable=true`，`queue_observable=true`；`queue_depth_max_fixed = 4`
- 门限：`m2_ratio = 1.691802`（`require_treat_eps_ge = 20.3711`）；`queue_bound = 10`
- 计算：`1.5757337010045303/12.041058033951836 = 0.13086339228342542`；`≥ 1.691802` 为 **FALSE**；队列 `4 ≤ 10` 为 true → **false**

### M3 `memory_per_session` — **PASS**
- 原值（MB/session）：`N1=2.68359375`，`N10=0.546875`，`N50=0.109765625`，`N100=0.0561328125`
- 门限（MB）：`N1=8.0767`，`N10=1.0`，`N50=1.0`，`N100=1.0`
- 计算：四项全部 `≤` 门限 → **true**

### M4 `crash_recovery` — **PASS**
- 原值：`affected_ratio_fixed = 1.0`，`affected_ratio_base = 1.0`，`fail_closed = true`，`recovery_bounded = true`
- 计算：`1.0 ≤ 1.0` 且 `true` 且 `true` → **true**（区分力不足，见注）

## 最终判定

**`result = not_met`** —— M2 失败（`throughput_ratio_fixed 0.13086339228342542 < m2_ratio 1.691802`）；M1/M3/M4 通过。

### adaptive（主臂）并列参考（不并入 met）
- M1 pass（`31.5/461.0 = 0.06832971800433839 ≤ 0.861453`）
- M2 **fail**（`0.9875567845151096/12.041058033951836 = 0.08201578148120565 < 1.691802`）
- M3 pass（4 项均 ≤ 门限）；M4 pass（`1.0 ≤ 1.0`，true/true）
- 若以 adaptive 为主臂：`result = not_met`（同为 M2 失败）

## run1 vs run2 差异（逐项）

**判定结论：无差异**（M1/M3/M4 pass、M2 fail、`result=not_met`）。数值差异如下：

| 指标 | run1 | run2 | 判定 |
|---|---|---|---|
| fixed M1 p50 | 53.0 ms（0.11497） | 63.5 ms（0.13774） | 均 PASS |
| fixed M2 eps | 1.1916583912611718（0.09897） | 1.5757337010045303（0.13086） | 均 FAIL |
| fixed M3 N1 | 2.63671875 | 2.68359375 | 均 PASS |
| fixed M4 affected / kill pid | 1.0 / 27272（affected 2） | 1.0 / 11096（affected 1） | 均 PASS |
| adaptive M1 p50 | 63.5 ms | 31.5 ms | 均 PASS |
| adaptive M2 eps | 1.195695496213631 | 0.9875567845151096 | 均 FAIL |

## 红先证（16 键）

`red_green_side_by_side = true`。四指标 RED 反事实 / GREEN 正向引用 `metrics/redfirst.py` 与 `metrics/probe_manifest.json#/red_first` 的 16 键（`A_main_kernel, M1_additional, throughput_queue, memory_per_session, crash_recovery, aep_scale_events, aep_migration, aep_oom, aep_split_brain, semantic_alignment, AEP-1..AEP-5, honesty`）。逐指标引用见 `verdict.json#/per_metric.*.red_green`。

## 证据完整性（evidence_unchanged = true）

12 判定输入 sha256（截断 16；run2 8 + 基线 4）：

| 文件 | sha256[:16] |
|---|---|
| baseline/M1.baseline.json | `b7891f2165afd695` |
| baseline/M2.baseline.json | `31a2796cf5d64e5f` |
| baseline/M3.baseline.json | `4d214390f59f0e79` |
| baseline/M4.baseline.json | `f16fa5febca9b347` |
| treatment_fixed/M1.fixed.json | `4f545c153dda1378` |
| treatment_fixed/M2.fixed.json | `48052bd23f3ef0d9` |
| treatment_fixed/M3.fixed.json | `cdd7824c4c615b3d` |
| treatment_fixed/M4.fixed.json | `a8169ff5c87d34d5` |
| treatment_adaptive/M1.adaptive.json | `b0682153ea6da588` |
| treatment_adaptive/M2.adaptive.json | `144e5236fb601b1b` |
| treatment_adaptive/M3.adaptive.json | `216b3437cdb3a1aa` |
| treatment_adaptive/M4.adaptive.json | `9338d6d8e15c6f09` |

run1 8 份仅登记，**不在**上述判定输入之列。

独立自检 `verdict_selfcheck.py`：重读 12 判定输入 + manifest，`decimal.Decimal` 独立重算四指标并逐字段比对、逐文件重算 sha256、从 time_wall 重算时序门、校验 run1 未作判定输入：**PASS=64 / FAIL=0 / TOTAL=64，退出码 0**。

## 独立门（未并入 met）

- `secondary_aep = MISSING`：AEP 轴探针未跑（scale_events / migration / oom / split_brain = UNMEASURED），无法派生。
- `semantic = BLOCKED`：fake provider（无模型语义），semantic_alignment / honesty 无 live 证据，不可比。

## 产物与 wall

| 产物 | 说明 |
|---|---|
| `run_0/verdict.json` | 机读判定（含 per_metric / timing_gate / sha256 / run1 登记 / notes） |
| `run_0/verdict.md` | 本文件 |
| `run_0/verdict_selfcheck.py` | 独立重算 + sha256 + 时序门 + run1 排除（64/64 PASS，exit 0） |

- **wall**：自检 ≈ 0.20 s，远低于 5 min；未超墙。未发起任何 live、未改任何证据/阈值。
