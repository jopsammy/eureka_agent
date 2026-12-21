# W72-B 独立核验报告（INDEP_VERIFY_W72B）

> 角色：W72-B 独立核验叶（只读复算，未 import `cui.f1.signal_v2` / `w72b_signal_v2`）

> 数据源：`C:\Users\jopsa/.local/share/opencode/opencode-dev.db`（mode=ro）

> 冻结模块：`F1Policy(kappa=20, lam=1.0)` + `FeatureAccumulator` + `split_by_session(seed=20261201, val_frac=0.2)` + `evaluate`；策略版本 `f1-policy/1.0.0`

> 生成脚本：`D:\eureka_agent\test_reports\f38\f38b_w72b_signal\20261201T062817Z\indep_verify_w72b.py`


## 逐项对比

| 项 | expected | observed | diff | verdict |
|---|---|---|---|---|
| S2 | 174 | 174 | +0 | 已确认 |
| S3 | 6212 | 6212 | +0 | 已确认 |
| S5 | 4085 | 4085 | +0 | 已确认 |
| S6 | 35 | 35 | +0 | 已确认 |
| step_start_total | 20430 | 20430 | +0 | 已确认 |
| sessions_step_start | 7787 | 7787 | +0 | 已确认 |
| sessions_with_tools | 6817 | 6817 | +0 | 已确认 |
| pos_rate_val | 0.463560 | 0.463559 | -0.000001 | 已确认 |
| auc | 0.643340 | 0.643343 | +0.000003 | 已确认 |
| ece | 0.020648 | 0.020648 | +0.000000 | 已确认 |
| E_p | 0.475480 | 0.475480 | +0.000000 | 已确认 |
| S3_heal | 98 | 98 | +0 | 已确认 |
| S3_refail | 1484 | 1484 | +0 | 已确认 |
| S3_switch | 197 | 197 | +0 | 已确认 |
| S3_terminal | 4433 | 4433 | +0 | 已确认 |
| dur_anom | 752 | 752 | +0 | 已确认 |
| edit_anom | 58 | 58 | +0 | 已确认 |
| deny_retry | 16 | 16 | +0 | 已确认 |
| refail | 1484 | 1484 | +0 | 已确认 |
| files_step | 22 | 22 | +0 | 已确认 |
| test_fail | 1 | 1 | +0 | 已确认 |
| test_run | 8 | 8 | +0 | 已确认 |
| compacting | 0 | 0 | +0 | 已确认 |
| revert | 1 | 1 | +0 | 已确认 |

## 三值汇总

- 已确认：24 / 24
- 存疑：0
- 当前不可判定：0
- **总 verdict：支持**

## 口径说明

- S5 = `MessageAbortedError` 消息的最后一条 part，仅统计含 >=1 个 step-start 的会话，无 part 的 abort 消息自然剔除（`last_by_msg.get(mid) is None`）。
- S2/S3/S6 互斥：S2=status!=error 且 metadata.exit!=0；S6=status==error 且 error 含 `rule which prevents` 且 command 含 `public`；S3=其余 status==error。
- 锚点标签 y=S2∪S3∪S5∪S6 落在 part 索引窗口 `(step_part, last]`（last=n_parts-1）。
- 三值口径：已确认/存疑/当前不可判定；数值项容差 float=1e-4（ece=1e-5），计数项要求 diff==0。不伪绿。
