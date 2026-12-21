# R15.5f · RUN4 A/B（相机 bail 实验开关：`__eureka_camera_bailout` OFF vs ON）

> 角色：RUN4 叶。只交同实例同输入 A/B 数据；**不下产品结论、不自闭合**。
> 口径：seg-only（未开 prof）；五分量 = `D_total / A_main / B_render / D_commit / D_DOM`；另报 `t_ui→paint`（产品 `paint` 标记 − `t_ui`）。
> 数据源（可复算）：`analysis/run4_ab.json` ← `arms/clean/out/cNN/timeline.json` + `arms/clean/cases/cNN/case.json`。

## 1. A/B 主表（逐值 + p50 + 均值 + 相对差）

| 指标 | OFF 逐值 | OFF p50 | OFF 均值 | ON 逐值 | ON p50 | ON 均值 | p50 相对差 | 均值相对差 |
|---|---:|---:|---:|---|---:|---:|---:|---:|
| D_DOM | [186.5, 132.2, 237.4] | 186.5 | 185.4 | [137.6, 143.4, 138.5, 148.6] | 140.9 | 142.0 | -24.5% | -23.4% |
| D_total | [441.4, 369.4, 481.2] | 441.4 | 430.7 | [372.7, 373.7, 753.2, 423.0] | 398.4 | 480.6 | -9.7% | 11.6% |
| A_main | [119.2, 125.0, 119.7] | 119.7 | 121.3 | [125.6, 103.6, 493.5, 161.3] | 143.4 | 221.0 | 19.8% | 82.2% |
| B_render | [322.2, 244.4, 361.5] | 322.2 | 309.4 | [247.1, 270.1, 259.7, 261.7] | 260.7 | 259.6 | -19.1% | -16.1% |
| D_commit | [132.7, 104.7, 119.4] | 119.4 | 118.9 | [106.0, 122.7, 115.7, 109.9] | 112.8 | 113.6 | -5.5% | -4.5% |
| t_ui→paint(ms) | [144.1, 274.8, 287.4] | 274.8 | 235.4 | [414.4, 315.8, 280.3, 275.6] | 298.1 | 321.5 | 8.5% | — |

> 单位 ms；p50 = 线性插值分位（redfirst.percentile）。相对差 = (ON−OFF)/OFF。
> **离群**：ON `c26` 的 `D_total=753.2 / A_main=493.5` 明显偏离（其余 ON 样本 D_total 372.7–423.0）→ 该样本拉高 ON 的 `D_total/A_main` 均值；p50 不受其主导。原样保留，不剔除。

## 2. 逐样本五分量 + 器械自检（仅 valid）

| case | 臂 | D_DOM | D_total | A_main | B_render | D_commit | t_ui→paint | 臂回读(bailout) | seg 自检 |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| c02 | OFF | 186.5 | 441.4 | 119.2 | 322.2 | 132.7 | 144.1 | absent | PASS |
| c03 | OFF | 132.2 | 369.4 | 125.0 | 244.4 | 104.7 | 274.8 | absent | PASS |
| c17 | OFF | 237.4 | 481.2 | 119.7 | 361.5 | 119.4 | 287.4 | absent | PASS |
| c22 | ON | 137.6 | 372.7 | 125.6 | 247.1 | 106.0 | 414.4 | True | PASS |
| c25 | ON | 143.4 | 373.7 | 103.6 | 270.1 | 122.7 | 315.8 | True | PASS |
| c26 | ON | 138.5 | 753.2 | 493.5 | 259.7 | 115.7 | 280.3 | True | PASS |
| c27 | ON | 148.6 | 423.0 | 161.3 | 261.7 | 109.9 | 275.6 | True | PASS |

## 3. 红/绿判据跨阈（原文数值，仅报告是否成立）

| 判据 | 口径 | 结果 |
|---|---|---|
| 基线 RED（OFF） | D_DOM p50 > 100 | True（OFF p50=186.5, n=3） |
| 基线 RED（ON） | D_DOM p50 > 100 | True（ON p50=140.9, n=4） |
| 实验 GREEN（ON） | D_DOM p50 ≤ 100 | False（ON p50=140.9） |

## 4. 「未显著」量化口径（ON 未跨过 100）

- D_DOM：OFF p50=186.5 (n=3) → ON p50=140.9 (n=4)；差值 = **-45.6 ms**，相对 = **-24.5%**；**两臂均 >100，ON 未跨过 100ms 线**。
- 冻结判据旁证（CONTRACT §2 clean 带）：p50 ∈ [36,100] = CONTAMINATION，≥300 = PRODUCT_PATH，(100,300) = UNDECIDABLE_AMBIGUOUS_BAND。本轮 OFF/ON 的 D_DOM p50 均落在 (100,300) 区间 → 按冻结判据属 ambiguous band，既非 clean 带也非 product 路径（**仅陈述落区，不作产品裁决**）。
- 防「只挪测量点」：`t_ui→paint` OFF p50=274.8 → ON p50=298.1（相对 8.5%）；ON 的 D_DOM 下降未伴随 paint 提前，反而 paint 更晚（数据，非结论）。

## 5. attempted / valid / invalid（原文 reason）

- **OFF**：attempted=6，valid=3（c02,c03,c17）。invalid=3。
  - c01：status=TIMEOUT，f40=PASS，sample_reason=sample_wall_55.0s，f40_reason=completed_exit_0，arm_applied=True，seg_ok=False
  - c16：status=UNDECIDABLE，f40=PASS，sample_reason=ui_anchor_zero_no_render_defect_claim，f40_reason=completed_exit_0，arm_applied=True，seg_ok=False
  - c18：status=None，f40=STALL，sample_reason=None，f40_reason=stall_no_heartbeat:30.0s，arm_applied=False，seg_ok=False
- **ON**：attempted=12，valid=4（c22,c25,c26,c27）。invalid=8。
  - c04：status=UNDECIDABLE，f40=PASS，sample_reason=route_mismatch:None!=chunk，f40_reason=completed_exit_0，arm_applied=True，seg_ok=False
  - c05：status=UNDECIDABLE，f40=STALL，sample_reason=ui_anchor_zero_no_render_defect_claim，f40_reason=stall_no_heartbeat:30.0s，arm_applied=False，seg_ok=False
  - c06：status=TIMEOUT，f40=PASS，sample_reason=sample_wall_55.0s，f40_reason=completed_exit_0，arm_applied=True，seg_ok=False
  - c19：status=None，f40=STALL，sample_reason=None，f40_reason=stall_no_heartbeat:30.0s，arm_applied=False，seg_ok=False
  - c20：status=None，f40=STALL，sample_reason=None，f40_reason=stall_no_heartbeat:30.0s，arm_applied=False，seg_ok=False
  - c21：status=UNDECIDABLE，f40=PASS，sample_reason=ui_anchor_zero_no_render_defect_claim，f40_reason=completed_exit_0，arm_applied=True，seg_ok=False
  - c23：status=TIMEOUT，f40=PASS，sample_reason=sample_wall_55.0s，f40_reason=completed_exit_0，arm_applied=True，seg_ok=False
  - c24：status=UNDECIDABLE，f40=PASS，sample_reason=ui_anchor_zero_no_render_defect_claim，f40_reason=completed_exit_0，arm_applied=True，seg_ok=False

## 6. 复算（独立核对入口；本叶数字为自算，未独立复算 → 待上游/GN-004 盲复算）

```
python test_reports/r15_5f/analysis/run4_ab.py   # 重算并覆写 run4_ab.json + cases/cNN/r155f_seg.json
```

> 未把探测候选写成结论；不产产品红/绿。RUN4 批次外的旧样本 c07–c15 未纳入本表。