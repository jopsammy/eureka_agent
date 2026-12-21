# W53 leaf1 · 画布放大（独立复现）— merge summary

claim cap: model-conditional (v3 declared latent-risk crash model); no real-world / product / causal claim; not closed

种子：canvas 11,12,13（n=1600 用 11,12）；对照组 group lead 用 1,2,3。本文件由 `merge_leaf1.py` 只读四份 `w53_leaf1_results.json` 生成。

## 每档执行事实（status / elapsed / RSS / instrument）
| n | status | elapsed_s | wall_ok | RSS(MB) | instrument_ok | inst Δclean(bytes/graded) | canvas_seeds | crash_seeds | null / boot |
|---:|---|---:|---|---:|---|---|---|---:|---|
| 19 | completed | 3.44 | True | 40.3 | **True** | 5.319 / 7.092 | [11, 12, 13] | 40 | 500 / 500 |
| 100 | completed | 16.98 | True | 41.1 | **True** | 5.319 / 7.092 | [11, 12, 13] | 40 | 500 / 500 |
| 400 | completed | 65.586 | True | 41.9 | **True** | 5.319 / 7.092 | [11, 12, 13] | 40 | 500 / 500 |
| 1600 | completed | 184.251 | True | 43.9 | **True** | 5.319 / 7.092 | [11, 12] | 30 | 500 / 500 |

## 主表：Δclean vs null（rho=0, tier=high, k=1, d=1）
| n | arm | Δclean(mean pp) | boot95 | null_p95 | null_p99 | detect |
|---:|---|---:|---|---:|---:|---:|
| 19 | bytes | +4.17 | [+0.75,+7.87] | 5.14 | 5.14 | 0/3 |
| 19 | graded | +5.60 | [+0.33,+10.53] | 6.38 | 6.57 | 0/3 |
| 100 | bytes | +2.14 | [+0.20,+4.12] | 1.64 | 2.11 | 3/3 |
| 100 | graded | +2.53 | [+0.43,+4.58] | 2.10 | 2.53 | 2/3 |
| 400 | bytes | +1.75 | [+0.69,+2.80] | 0.94 | 1.25 | 3/3 |
| 400 | graded | +1.83 | [+0.84,+2.89] | 0.68 | 0.99 | 3/3 |
| 1600 | bytes | +1.51 | [+1.00,+2.06] | 0.17 | 0.30 | 2/2 |
| 1600 | graded | +1.64 | [+1.05,+2.25] | 0.10 | 0.27 | 2/2 |

## MDE 曲线：null_p95(n)（可检测性阈值 = null_p95）
| n | bytes null_p95 | bytes null_p99 | graded null_p95 | graded null_p99 |
|---:|---:|---:|---:|---:|
| 19 | 5.14 | 5.14 | 6.38 | 6.57 |
| 100 | 1.64 | 2.11 | 2.10 | 2.53 |
| 400 | 0.94 | 1.25 | 0.68 | 0.99 |
| 1600 | 0.17 | 0.30 | 0.10 | 0.27 |

## rho 扫描 @ n=1600（rho∈{0,0.5,1} × arm，Δclean vs null）
| rho | arm | Δclean | null_p95 | null_p99 | detect |
|---:|---|---:|---:|---:|---:|
| 0.00 | bytes | +1.51 | 0.17 | 0.30 | 2/2 |
| 0.00 | graded | +1.64 | 0.10 | 0.27 | 2/2 |
| 0.50 | bytes | +1.61 | 0.22 | 0.37 | 2/2 |
| 0.50 | graded | +1.80 | 0.14 | 0.28 | 2/2 |
| 1.00 | bytes | +2.74 | 0.41 | 0.57 | 2/2 |
| 1.00 | graded | +2.94 | 0.03 | 0.23 | 2/2 |

## 红先证（n=1600 会话内置换 hazard）— 『置换后效应消失？』
- **bytes**: true Δclean=+1.21 pp; 置换 perm_mean∈[-0.30,-0.04] pp, perm_p95_max=+0.31 pp; 落在 null 带且 < 半数真效应 → all_ok=**True**，effect_vanishes_after_permutation=**True**
- **graded**: true Δclean=+1.19 pp; 置换 perm_mean∈[-0.20,-0.15] pp, perm_p95_max=+0.20 pp; 落在 null 带且 < 半数真效应 → all_ok=**True**，effect_vanishes_after_permutation=**True**

## 冻结规则判决（n=1600, rho=0）— 含『中间态』如实登记
| arm | Δclean | null_p95 | null_p99 | branch | 中间态 | >p95 | >p99 | 距 +3pp |
|---|---:|---:|---:|---|---|---|---|---:|
| bytes | +1.51 | 0.17 | 0.30 | **middle_true_small_below_3pp** | **是**（真但小：越过 null 带（>p95，且 >p99）但 < +3pp 实用阈；不得压成 noise/real） | True | True | +1.49 |
| graded | +1.64 | 0.10 | 0.27 | **middle_true_small_below_3pp** | **是**（真但小：越过 null 带（>p95，且 >p99）但 < +3pp 实用阈；不得压成 noise/real） | True | True | +1.36 |

> 契约 §2：real = Δclean>null_p99 且 ≥+3pp；noise = Δclean≤null_p95；『能压过 null 但 <+3pp』必须登记为『真但小、越过 null 带、未达 +3pp 实用阈』，不得硬压进任一伪分支。

## 诚实边界
- model-conditional（v3 声明式 latent-risk 崩溃模型）；不推真实世界 / 产品 / causal / 闭合。
- 画布 = 真实 S3 模板独立重采样（新 session_id → 新 v3 hash；bytes 从合并经验分布重抽）；real n=19 在 instrument_check 中作 W51 锚点，不进缩放曲线。
- 三值：[已证实]=脚本直算（本器械内）；[推断]=机理归因；[当前不可判定]=缺数据/越界。
