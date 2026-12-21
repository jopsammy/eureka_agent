# R15.5f · RUN5（N++ 杠杆臂 `__eureka_r13_nplus=on`，seg-only）

> 角色：RUN5 叶。**只跑不改码**；只交同实例数据、器械自检、不可判定项；**不产产品结论、不自闭合**。
> 臂：`__eureka_r13_nplus=on`（seg-only，未开 prof）；实例 offset 66 / dev-66；端口 vite 5239 / cdp 9399 / api 23399；专属桥 8776；隔离核 23338；共享 8770/23336/23333/4096 只读不重启。
> 判定口径：seg 探针 + F40 唯一入口；五分量 = D_DOM / D_total / A_main / B_render / D_commit；另报 `t_ui→paint`。
> 数据源（可复算）：`analysis/run5_nplus.json` ← `arms/clean/{out,cases}/cNN/**`；RUN4 OFF 参照 ← `analysis/run4_ab.json`。

## 0. 一句话状态

- **同实例 valid 集 = `instance3`，n=4（满足 ≥4）**；valid cases = `c28`, `c30`, `c31`, `c33`。
- **中途重启**：`instance_restarted=true`（共 3 个实例：instance1 / instance2 / instance3）。批次 C 曾对已 `--stop` 的实例发起注入 → `BLOCKED(dedicated_bridge_not_healthy)`，重启后以**未跑过编号**续跑（c09+、c28+），无同号 retry。
- **D_DOM p50 = 118.2**（n=4）；**D_total p50 = 483.4**（n=4）。
- 只交数据；**不产产品红/绿**。

## 1. 逐样本五分量 + 器械自检（主同实例集 `instance3`，仅 valid）

| case | 臂回读 `__eureka_r13_nplus` | D_DOM | D_total | A_main | B_render | D_commit | t_ui→paint | seg 自检 |
|---|---|---:|---:|---:|---:|---:|---:|---|
| c28 | True | 113.5 | 358.4 | 117.2 | 241.2 | 125.0 | 110.9 | PASS |
| c30 | True | 118.1 | 342.3 | 132.3 | 210.0 | 89.3 | 136.9 | PASS |
| c31 | True | 118.4 | 608.5 | 390.5 | 218.0 | 97.9 | 133.1 | PASS |
| c33 | True | 127.9 | 655.8 | 428.9 | 226.9 | 95.1 | 143.3 | PASS |

## 2. 与 RUN4 OFF 批并排（`cross_batch (not paired)`）

> RUN4 OFF 参照：cases = `c02`, `c03`, `c17`，源 = `analysis/run4_ab.json (RUN4 OFF batch; cross_batch reference)`。**不同批、非逐样本配对**，只作近似对照，不作 paired 统计。

| 指标 | RUN5 逐值 | RUN5 p50 | RUN5 均值(n) | RUN4 OFF 逐值 | OFF p50 | OFF 均值(n) | p50 差(ms) | p50 相对差 | 均值相对差 |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|
| D_DOM | [113.5, 118.1, 118.4, 127.9] | 118.2 | 119.5 (4) | [186.5, 132.2, 237.4] | 186.5 | 185.4 (3) | -68.3 | -36.6% | -35.5% |
| D_total | [358.4, 342.3, 608.5, 655.8] | 483.4 | 491.2 (4) | [441.4, 369.4, 481.2] | 441.4 | 430.7 (3) | 42.0 | 9.5% | 14.0% |
| A_main | [117.2, 132.3, 390.5, 428.9] | 261.4 | 267.2 (4) | [119.2, 125.0, 119.7] | 119.7 | 121.3 (3) | 141.7 | 118.4% | 120.3% |
| B_render | [241.2, 210.0, 218.0, 226.9] | 222.4 | 224.0 (4) | [322.2, 244.4, 361.5] | 322.2 | 309.4 (3) | -99.8 | -31.0% | -27.6% |
| D_commit | [125.0, 89.3, 97.9, 95.1] | 96.5 | 101.8 (4) | [132.7, 104.7, 119.4] | 119.4 | 118.9 (3) | -22.9 | -19.2% | -14.4% |
| t_ui_to_paint | [110.9, 136.9, 133.1, 143.3] | 135.0 | 131.1 (null) | [144.1, 274.8, 287.4] | 274.8 | 235.4 (null) | -139.8 | -50.9% | null% |

> 相对差 = (RUN5 − OFF)/OFF × 100%。**`*_rel_diff_pct` 已由脚本按未取整值计算**；表内显示保留 1 位。

## 3. 判据（原文数值，仅报告是否成立）

| 判据 | 口径 | 结果 | 原文数值 |
|---|---|---|---|
| D_DOM p50 ≤ 100 | GREEN | **False** | p50=118.2（n=4） |
| D_total p50 < 352.1 | G-D 硬门 | **False** | p50=483.4（n=4） |
| 同实例 valid ≥ 4 | 样本量门 | **True** | valid=4 |

> 同表列出 A_main / B_render / D_commit / t_ui→paint（§2），用于防「只挪测量点」。

## 4. 各实例 valid 概览（同栈分实例；仅主集 `instance3` 参与 §2/§3）

| 实例 | kernel pid | valid | valid cases |
|---|---:|---:|---|
| instance1 | 31636 | 3 | `c01`, `c02`, `c06` |
| instance2 | 25956 | 3 | `c09`, `c11`, `c12` |
| instance3 (primary) | 23404 | 4 | `c28`, `c30`, `c31`, `c33` |

- `combined_all_instances_reference_only`（跨实例合并，**不作同实例证据**）：valid=10，D_DOM p50=116.6。

## 5. attempted / valid / invalid（原文 reason；全实例）

- **instance1**：attempted=8，valid=3。
  - `c03`：status=UNDECIDABLE，f40=PASS，reason=ui_anchor_zero_no_render_defect_claim，f40_reason=completed_exit_0，timeline_fresh=True，arm_applied=True(None)，seg_ok=False
  - `c04`：status=UNDECIDABLE，f40=STALL，reason=route_mismatch:None!=chunk，f40_reason=stall_no_heartbeat:30.0s，timeline_fresh=False，arm_applied=False(timeline_stale_pre_run5)，seg_ok=None，seg_reason=timeline_stale_pre_run5
  - `c05`：status=OK，f40=PASS，reason=None，f40_reason=completed_exit_0，timeline_fresh=True，arm_applied=True(None)，seg_ok=False
  - `c07`：status=UNDECIDABLE，f40=PASS，reason=route_mismatch:None!=chunk，f40_reason=completed_exit_0，timeline_fresh=True，arm_applied=True(None)，seg_ok=True
  - `c08`：status=TIMEOUT，f40=STALL，reason=sample_wall_55.0s，f40_reason=stall_no_heartbeat:30.0s，timeline_fresh=False，arm_applied=False(timeline_stale_pre_run5)，seg_ok=None，seg_reason=timeline_stale_pre_run5
- **instance2**：attempted=7，valid=3。
  - `c10`：status=UNDECIDABLE，f40=PASS，reason=ui_anchor_zero_no_render_defect_claim，f40_reason=completed_exit_0，timeline_fresh=True，arm_applied=True(None)，seg_ok=False
  - `c13`：status=UNDECIDABLE，f40=STALL，reason=route_mismatch:None!=chunk，f40_reason=stall_no_heartbeat:30.0s，timeline_fresh=False，arm_applied=False(timeline_stale_pre_run5)，seg_ok=None，seg_reason=timeline_stale_pre_run5
  - `c14`：status=OK，f40=PASS，reason=None，f40_reason=completed_exit_0，timeline_fresh=True，arm_applied=True(None)，seg_ok=False
  - `c15`：status=OK，f40=STALL，reason=None，f40_reason=stall_no_heartbeat:30.0s，timeline_fresh=False，arm_applied=False(timeline_stale_pre_run5)，seg_ok=None，seg_reason=timeline_stale_pre_run5
- **instance3**：attempted=6，valid=4。
  - `c29`：status=UNDECIDABLE，f40=PASS，reason=ui_anchor_zero_no_render_defect_claim，f40_reason=completed_exit_0，timeline_fresh=True，arm_applied=True(None)，seg_ok=False
  - `c32`：status=TIMEOUT，f40=PASS，reason=sample_wall_55.0s，f40_reason=completed_exit_0，timeline_fresh=True，arm_applied=True(None)，seg_ok=False

> 失败族：`ui_anchor_zero`（DOM 锚点 0 命中，**不判渲染缺陷**）、`route_mismatch`、`sample_wall`（TIMEOUT）、`stall_no_heartbeat`（F40 STALL → timeline 可能为旧残文，已按 `timeline_stale_pre_run5` 排除，不读旧值）；**器械自检失败**（`wraps` 缺 `setAttribute`/`removeAttribute`，虽 present+attrs>0）按规则判 UNDECIDABLE，不入 valid。

## 6. 复算

```
python test_reports/r15_5f/analysis/run5_nplus.py      # 重算 run5_nplus.json + cases/cNN/r155f_seg.json
python test_reports/r15_5f/analysis/run5_nplus_md.py   # 由 json 重生成本表
```

> 未把探测候选写成结论；不产产品红/绿。RUN4 旧样本（c16–c27）未被本轮覆盖。
