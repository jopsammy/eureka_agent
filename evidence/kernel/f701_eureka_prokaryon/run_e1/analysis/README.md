# run_e1/analysis — E1 分析草稿

角色 `E1-ANALYSIS`（draft，不判定）。本目录只承载数值汇总、归一化、证据回链与诚实标注；不写 verdict/met，不改 `run_e1/**` 证据、manifest 或旧 verdict。

## 文件

| 文件 | 用途 |
|---|---|
| `E1_ANALYSIS.md` | 人读：四指标表（原始+归一化）、fake vs real、SEM、AEP、流式/工具、H1–H16、未决项 |
| `e1_table.json` | 机读：全量数值 + 每项 `source` 回链 + `superseded` 清单 |
| `consistency_check.py` | 回读 `e1_table.json` 与全部源 JSON/DB，重算派生值并核对；只读，内置代码级墙 |
| `README.md` | 本文件：复算命令与口径 |

## 复算

```powershell
# 从 run_e1/analysis 目录或任意目录执行均可（脚本用绝对路径定位 ROOT）
python "D:\eureka_agent\test_reports\f701_eureka_prokaryon\run_e1\analysis\consistency_check.py"
```

- 期望输出：`CONSISTENCY: PASS 118/118 checks`，退出码 **0**；任一不符退出码 **1**；硬墙超时退出码 **124**。
- 墙：`HARD_DEADLINE_S=120`、`CHECK_DEADLINE_S=90`（代码级 watchdog，`os._exit(124)`）。
- 只读：`sqlite3` 以 `mode=ro` 打开 `treatment.db`；不写回任何证据文件。

## 口径说明

- **原始值**：直接取 `M1/M2/M3/M4.json#value`（M2 的 queue/outcomes/warmup 取 `evidence.detail`）。
- **归一化（M2）**：`events_total/completed_sessions`、`effective_events/completed_sessions`、`completed_sessions/effective_events`、`effective_events_in_window/window_s`、`completed_sessions/total_elapsed_s`。
- **门限**：`threshold_manifest.json#metrics`；AEP 次级门限取 `threshold_manifest.secondary_aep.json`。
- **作废臂**：`real_fixed_r1/r2`、`real_adaptive_r1` 不进入判定输入；`m_fixed_M4` 仅沿用 M4 值（表内标注 `pre-manifest（沿用；无 post 对应臂）`）。
- **缺失值**：N=50/100 记录为“未跑”字符串，**不写 0**；BLOCKED/未测不折算。
- **证据自述状态**：`status_quote` / `sem_quote` 只是引用源 JSON 的字段，不是分析结论。

## 边界

- 写面仅本目录；未修改 `run_e1/threshold_manifest*.json`、`prereg_e1/**`、各臂 JSON/DB 或任何旧 verdict。
- 若本脚本结果要作为正式闭合证据，须按 AGENTS §4.13/§4.16 经唯一测试入口 `test_reports/_harness/test_entry_adapter.py` 执行；本目录当前运行仅为分析产物自校验。
