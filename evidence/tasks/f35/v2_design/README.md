# f35 V2 候选音景 · 证据目录

> 日期：2026-11-09｜角色：F35「V2 声音设计 + 资产生成叶」
> **V2 = candidate**：V1 逐字节不变、运行期仍指 V1、本批未接线。**不代 W9 审批、不宣称 F35 闭合。**

## 产物

| 文件 | 内容 |
|---|---|
| `metrics_v1_v2.csv` / `.json` | 20 个 V1 + 22 个 V2 的 duration / peak / RMS / spectral centroid / attack / decay / SHA（脚本实算） |
| `v1_unchanged_proof.json` | 20 个 V1 WAV 的 manifest 期望 SHA vs 实际 SHA；`allUnchanged=true` |
| `v2_sha256.csv` | 22 个 V2 WAV 的 SHA-256 |
| `two_run_sha_diff.json` | 两次完整复跑（F40 run1/run2）的 FULL + INDEP SHA 逐音对比；22/22 全等 |
| `f40_repro_run1/`、`f40_repro_run2/` | F40 唯一入口适配器证据（每案 result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans） |
| `audition_v2.html` | V1↔V2 并排试听页（相对路径引用真实 WAV），供人类 W9 裁决 |
| `collect_metrics.py` | 指标采集脚本（独立于生成器重算） |
| `build_audition.py` | 试听页生成脚本 |

## 复现结论

- **全量两跑**：22/22 SHA 一致（F40 `PASS`，run1 28.8s / run2 27.8s，case 120s / whole 120s）。
- **逐音独立两跑**：22/22 SHA 一致。
- **V1 未变**：20/20 SHA 与 `modules/模块15_音景资产/assets/audio/manifest.json` 一致。

## 复现命令

```powershell
$env:PYTHONPATH='C:\Users\jopsa\AppData\Local\Temp\opencode\pytheory_inspect\site'
& D:\miniconda3\python.exe modules\模块15_音景资产\scripts\gen_soundscape_v2.py --out modules\模块15_音景资产\assets\audio\v2
& D:\miniconda3\python.exe modules\模块15_音景资产\scripts\verify_repro_v2.py
& D:\miniconda3\python.exe test_reports\f35\v2_design\collect_metrics.py --out-dir test_reports\f35\v2_design
& D:\miniconda3\python.exe test_reports\f35\v2_design\build_audition.py
```

> 正式复跑须经 F40 唯一入口：`test_reports/_harness/test_entry_adapter.py --script <verify_repro_v2.py> --case-timeout-s 120 --whole-timeout-s 120`。

## 设计说明

见 `.trae/specs/f35-ux-soundscape/ledger/v2_design_brief.md`。
