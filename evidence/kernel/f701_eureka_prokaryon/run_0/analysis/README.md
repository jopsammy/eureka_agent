# run_0/analysis —— F701 E0 分析草稿（E0-ANALYSIS）

## 本目录是什么

`run_0` 的四指标（M1 `A_main_kernel` / M2 `throughput_queue` / M3 `memory_per_session` / M4 `crash_recovery`）**A/B 事实汇总**：

- `E0_ANALYSIS.md`：人读草稿。四指标三臂原值 + 门限 + 比较字符串、红绿并排、红先证 16/16 状态、AEP `[UNMEASURED]`、诚实标注、偏差与证据问题登记。
- `four_metric_table.json`：机读表。每指标 × `baseline|fixed|adaptive` × 原值 × 门限 × 比较字符串（**不含 A/B 结论**）。
- `evidence_index.json`：12 份适配器证据映射（`result.json` 路径 / 适配器状态 / `samples_n` / `time_wall.json` 齐备性）+ 被取代/附带运行登记。
- `consistency_check.py`：一致性自检。独立重读 manifest、`baseline_reference.json`、12 份指标 JSON、12 份 `result.json`、12 份 `time_wall.json`，逐项断言并打印 PASS/FAIL。

## 边界

- **只读输入**：`run_0/{baseline,treatment_fixed,treatment_adaptive}/**`、`run_0/threshold_manifest*.json`、`run_0/baseline_reference.json`、`metrics/**`、`modules/**`、`.eureka/**`、`public/**`。
- **只写本目录**。本目录**不含** A/B 判定结论；判定权在另一角色。
- 未测项一律 `[UNMEASURED]`；`BLOCKED` 不写成失败或通过。
- 本次未改动任何证据、门限、探针。

## 消费映射（重要）

| 指标 | 臂 | 被消费的适配器证据目录 |
|---|---|---|
| M1 | baseline / fixed / adaptive | `baseline/M1_baseline`、`treatment_fixed/M1_fixed/M1_fixed`、`treatment_adaptive/M1_adaptive/M1_adaptive` |
| M2 | baseline | `baseline/M2_baseline_v2probe/M2_baseline_v2probe`（**非** `baseline/M2_baseline`，后者为 v1 边界缺陷首跑） |
| M2 | fixed / adaptive | `treatment_fixed/M2_fixed/M2_fixed`、`treatment_adaptive/M2_adaptive/M2_adaptive` |
| M3 | 三臂 | `baseline/M3_baseline`、`treatment_fixed/M3_fixed/M3_fixed`、`treatment_adaptive/M3_adaptive/M3_adaptive` |
| M4 | baseline / adaptive | `baseline/M4_baseline`、`treatment_adaptive/M4_adaptive/M4_adaptive` |
| M4 | fixed | `treatment_fixed/M4_fixed_r2/M4_fixed_r2`（**非** `M4_fixed`，后者首跑因协同锚点自检 BLOCKED） |

被取代运行与原因见 `evidence_index.json#/superseded_or_extra_runs`。

## 如何复算（逐条命令）

```powershell
cd D:\eureka_agent\test_reports\f701_eureka_prokaryon

# 1) 一致性自检（读 12 份 JSON + 两张表；打印 204 项 PASS/FAIL，退出码 0 = 全通过）
python run_0\analysis\consistency_check.py

# 2) 红先证：静态映射（16 键 → 16 函数，13 行）
python metrics\redfirst.py --dry-run

# 3) 红先证：两跑制（合成夹具，非 live；16 键逐键 RED-OK/GREEN-OK）
python metrics\redfirst.py

# 4) 单指标从已落盘证据复算（确定性、无网络）
python metrics\recompute.py --run run_0 --metric A_main_kernel --arm baseline
python metrics\recompute.py --run run_0 --metric A_main_kernel --arm fixed
python metrics\recompute.py --run run_0 --metric A_main_kernel --arm adaptive
python metrics\recompute.py --run run_0 --metric throughput_queue --arm baseline
python metrics\recompute.py --run run_0 --metric throughput_queue --arm fixed
python metrics\recompute.py --run run_0 --metric throughput_queue --arm adaptive
python metrics\recompute.py --run run_0 --metric memory_per_session --arm baseline
python metrics\recompute.py --run run_0 --metric memory_per_session --arm fixed
python metrics\recompute.py --run run_0 --metric memory_per_session --arm adaptive
python metrics\recompute.py --run run_0 --metric crash_recovery --arm baseline
python metrics\recompute.py --run run_0 --metric crash_recovery --arm fixed
python metrics\recompute.py --run run_0 --metric crash_recovery --arm adaptive
```

## 关键门限（只读自 `run_0/threshold_manifest.json`）

- M1：`m1_ratio=0.820174`，baseline p50=461.0 ms → 处理臂 p50 ≤ 378.1 ms。
- M2：`m2_ratio=1.691802`，baseline eps=12.0411 → 处理臂 eps ≥ 20.3711；`queue_bound=10`。
- M3：`mem_threshold` = N1 `8.0767` / N10 `1.0` / N50 `1.0` / N100 `1.0` MB/session（R4：`max(0,base)+max(3σ/N,1MB)`）。
- M4：三分量 `affected_ratio ≤ 基线` ∧ `fail_closed` ∧ `recovery_bounded`（基线 = 1.0 / true / true）。

## 已知未测

AEP 轴四子项（`scale_events` / `migration` / `oom` / `split_brain`）与语义 / 诚实性两键在 `run_0` 下**无证据文件** → 全部 `[UNMEASURED]`；`secondary_aep` manifest 因此无法派生。细节见 `E0_ANALYSIS.md` §5 / §8。
