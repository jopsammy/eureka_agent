# E2 · N=50 / N=100：**NOT_RUN**（不推测、不硬算比值）

## 状态
| N | 状态 | 依据 |
|---|---|---|
| 1 / 10 | **部分实测**（仅 M3 的 N 点） | M3 扫描：baseline {1:0.0098,10:0.311,20:0.230,50:0.140,100:-0.813}；fixed {2.914,0.568,0.280,0.113,0.058} |
| **20** | **完整实测（解锁门）** | W1/W2 各 3 reps + M1/M3/M4 + SEM 3/3 + AEP |
| **50** | **NOT_RUN** | 需该轮 `--human-approved --approval-ref`（≤480s/轮 × 臂 × reps）且 N=20 全门通过；**N=20 未全门通过（W2 M1 FAIL / M4 BLOCKED / AEP UNDECIDABLE）→ 解锁条件未满足** |
| **100** | **NOT_RUN** | 同上（≤900s/轮），且解锁链未过 |

## 解锁判定（预注册）
`N=20 全门通过 = verdict met ∧ SEM pass ∧ AEP pass ∧ G1`：
- verdict **not_met**（W2 M1 4.19× 劣化）
- SEM pass（3/3）
- AEP **undecidable**（`aep_scale_events`）
→ **解锁条件不成立 → N=50/100 依规不启动**（不是"没时间"，是门未过）。

## 若解锁，所需审批（备查）
```json
{"N":50,"case_wall_s":480,"approval":"--human-approved --approval-ref e2-n50-<date>",
 "arms":["baseline(clean)","A0 fixed","A0 adaptive"],"reps":3,
 "est_runs":9,"est_wall_min":72,"est_real_calls":"~1500-2500",
 "cleanup":"arm_env/arm_env_clean 记录 PID 精确终止；端口释放；_superseded 隔离失败",
 "status":"NOT_RUN"}
{"N":100,"case_wall_s":900,"approval":"--human-approved --approval-ref e2-n100-<date>",
 "arms":["baseline(clean)","A0 fixed","A0 adaptive"],"reps":2,
 "est_runs":6,"est_wall_min":90,"est_real_calls":"~3000-5000",
 "note":"baseline 在 N≥50 的 fake 实测已 0 完成（E0b）；real 只会更慢",
 "status":"NOT_RUN"}
```
> 纪律：**不得由 N=20 外推 N=50/100**；报告中 N=50/100 一律灰色 NOT_RUN。
