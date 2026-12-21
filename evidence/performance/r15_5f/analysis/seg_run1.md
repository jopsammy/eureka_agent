# R15.5f · RUN1 分段探针数据（A_clean，`--r155f-seg on`）

> 角色：RUN1 叶（红测执行）。**本文件只交测量与候选段标签**；不含产品红/绿结论。
> 归因与修复归本中层 + FIX 叶；候选标签只按数据形态给，不写原因结论。
> 源数据：`analysis/seg_run1.json`（脚本 `analysis/seg_run1.py`，可复算）· 逐样本原文 `arms/clean/cases/cNN/r155f_seg.json` · 器械自检 `analysis/seg_health.json`。

## 1. 计数

| 项 | 值 |
|---|---|
| attempted | 7 |
| valid | 6 |
| invalid | c03(UNDECIDABLE(seg_instrumentation_install_ok,wraps_setAttribute,wraps_removeAttribute,seg_present,seg_attrs_gt0,t_commit_present,t_ui_present,d_dom_matches_t_ui_minus_commit)) |

有效样本 p50（本臂，seg 开启）：`D_DOM=235.0` · `D_commit=194.75` · `A_main=157.15` · `B_render=443.0` · `D_total=630.2`

> ⚠️ 口径警告（不作结论，只作使用约束）：本批 **全部五分量同时高于 R15.5e A_clean p50**（R15.5e: D_DOM 165.65 / D_commit 134.0 / A_main 125.2 / B_render 294.2 / D_total 422.65）。跨轮绝对水平不可直接对比；本批的可用输出是**同批内结构**（commit 后各段形状），不是总门判定。差异是否来自 seg 插桩副作用 / 机器负载 / 会话状态，本轮**未分离**（无 seg-off 同批对照）。

## 2. 逐样本主表

| case | D_DOM | D_commit | A_main | B_render | D_total | t_commit | t_ui |
|---|---:|---:|---:|---:|---:|---:|---:|
| c01 | 298.3 | 261.7 | 147.2 | 567.3 | 714.5 | 1795013615818.0 | 1795013616116.2998 |
| c02 | 223.9 | 188.2 | 408.9 | 426.2 | 835.1 | 1795013685452.2998 | 1795013685676.2 |
| c04 | 229.2 | 133.2 | 125.6 | 367.8 | 493.4 | 1795013789705.5999 | 1795013789934.7998 |
| c05 | 188.1 | 168.7 | 167.1 | 362.7 | 529.8 | 1795013858659.5999 | 1795013858847.7 |
| c06 | 274.4 | 201.3 | 203.7 | 478.9 | 682.6 | 1795013928499.5 | 1795013928773.9 |
| c07 | 240.8 | 213.9 | 118.0 | 459.8 | 577.8 | 1795014086576.0 | 1795014086816.7998 |

## 3. 分段结构（相对 commit，ms）

| case | commit→vm（passive 首打点） | vm→t_ui（承重段） | commit→t_ui = D_DOM | t_ui→paint | paint 相对 commit |
|---|---:|---:|---:|---:|---:|
| c01 | 8.9 | 289.4 | 298.3 | 233.8 | 532.1 |
| c02 | 6.0 | 217.9 | 223.9 | 412.6 | 636.5 |
| c04 | 5.9 | 223.3 | 229.2 | 407.5 | 636.7 |
| c05 | 6.4 | 181.7 | 188.1 | 437.8 | 625.9 |
| c06 | 7.9 | 266.5 | 274.4 | 472.0 | 746.4 |
| c07 | 7.9 | 232.9 | 240.8 | 461.2 | 702.0 |

## 4. commit 后的属性写

窗口 = `[t_commit-60, t_ui+80]`。`pre_commit` = 写时刻 ≤ commit；`in_task` = commit < t ≤ t_ui；`after_task` = t > t_ui（提交任务已让出主线程后的下一任务）。

| case | 窗口内写数 | by_name | 首写(ms) | 末写(ms) | pre/in/after | `data-cluster-state` 写时刻 | `data-cluster-terminated` 写时刻 |
|---|---:|---|---:|---:|---|---|---|
| c01 | 1 | data-cluster-zoom-percent×1 | 293.3 | 293.3 | 0/1/0 | **窗口内无** | **窗口内无** |
| c02 | 16 | data-cluster-action-notice×1, data-cluster-bucket×2, data-cluster-rail-state×1, data-cluster-stat-running×1, data-cluster-stat-terminated×1, data-cluster-state×1, data-cluster-terminated×1, data-cluster-tree-breathing×1, data-cluster-tree-tip-text×1, data-cluster-tree-trigger×1, data-cluster-zoom-percent×1, data-frame-id×1, data-node-activity×1, data-state×1, data-terminal-record×1 | -26.3 | 274.3 | 12/1/3 | [-25.1] | [-25.1] |
| c04 | 16 | data-cluster-action-notice×1, data-cluster-bucket×2, data-cluster-rail-state×1, data-cluster-stat-running×1, data-cluster-stat-terminated×1, data-cluster-state×1, data-cluster-terminated×1, data-cluster-tree-breathing×1, data-cluster-tree-tip-text×1, data-cluster-tree-trigger×1, data-cluster-zoom-percent×1, data-frame-id×1, data-node-activity×1, data-state×1, data-terminal-record×1 | -15.9 | 259.4 | 12/1/3 | [-14.7] | [-14.6] |
| c05 | 16 | data-cluster-action-notice×1, data-cluster-bucket×2, data-cluster-rail-state×1, data-cluster-stat-running×1, data-cluster-stat-terminated×1, data-cluster-state×1, data-cluster-terminated×1, data-cluster-tree-breathing×1, data-cluster-tree-tip-text×1, data-cluster-tree-trigger×1, data-cluster-zoom-percent×1, data-frame-id×1, data-node-activity×1, data-state×1, data-terminal-record×1 | -21.1 | 214.0 | 12/1/3 | [-19.7] | [-19.6] |
| c06 | 16 | data-cluster-action-notice×1, data-cluster-bucket×2, data-cluster-rail-state×1, data-cluster-stat-running×1, data-cluster-stat-terminated×1, data-cluster-state×1, data-cluster-terminated×1, data-cluster-tree-breathing×1, data-cluster-tree-tip-text×1, data-cluster-tree-trigger×1, data-cluster-zoom-percent×1, data-frame-id×1, data-node-activity×1, data-state×1, data-terminal-record×1 | -33.2 | 306.7 | 12/1/3 | [-31.3] | [-31.3] |
| c07 | 16 | data-cluster-action-notice×1, data-cluster-bucket×2, data-cluster-rail-state×1, data-cluster-stat-running×1, data-cluster-stat-terminated×1, data-cluster-state×1, data-cluster-terminated×1, data-cluster-tree-breathing×1, data-cluster-tree-tip-text×1, data-cluster-tree-trigger×1, data-cluster-zoom-percent×1, data-frame-id×1, data-node-activity×1, data-state×1, data-terminal-record×1 | -28.1 | 271.9 | 12/1/3 | [-26.2] | [-26.2] |

### 4.1 pre_commit 批（mutation phase）与 in_task / after_task 明细

- **c01** in_task: `data-cluster-zoom-percent=145@293.3` · after_task: `—`
- **c02** in_task: `data-cluster-zoom-percent=145@220.6` · after_task: `data-terminal-record=true@274.1, data-frame-id=trm_98b75bdc-e04e-409f-83f4-94d2@274.1, data-cluster-action-notice=true@274.3`
- **c04** in_task: `data-cluster-zoom-percent=145@225.3` · after_task: `data-terminal-record=true@259.2, data-frame-id=trm_05701f79-17af-43f0-9bcd-0043@259.2, data-cluster-action-notice=true@259.4`
- **c05** in_task: `data-cluster-zoom-percent=145@184.6` · after_task: `data-terminal-record=true@213.8, data-frame-id=trm_91300882-3e15-48d7-94be-f02e@213.8, data-cluster-action-notice=true@214.0`
- **c06** in_task: `data-cluster-zoom-percent=145@269.3` · after_task: `data-terminal-record=true@306.4, data-frame-id=trm_dd2a9d74-db62-4e8d-9aa1-1634@306.5, data-cluster-action-notice=true@306.7`
- **c07** in_task: `data-cluster-zoom-percent=145@236.0` · after_task: `data-terminal-record=true@271.7, data-frame-id=trm_fd8b72a9-c231-4c18-84d9-daaf@271.7, data-cluster-action-notice=true@271.9`

## 5. 5ms 写批次（top 10，bucket 原点 = commit）

- **c01**: +290ms×1
- **c02**: -30ms×10, +270ms×3, -25ms×2, +220ms×1
- **c04**: -15ms×8, -20ms×4, +255ms×3, +225ms×1
- **c05**: -20ms×8, -25ms×4, +210ms×3, +180ms×1
- **c06**: -35ms×12, +305ms×3, +265ms×1
- **c07**: -30ms×12, +270ms×3, +235ms×1

## 6. 最慢 10 条读（窗口内）


**c01**（窗口读 96 条；窗口内读时合计 46.4 ms；其中落在 [commit,t_ui] 的仅 7.9 ms = 2.6% of D_DOM）

| # | dur(ms) | t0 相对 commit | id | tag | sel |
|---:|---:|---:|---|---|---|
| 1 | 38.5 | -38.8 | — | DIV | — |
| 2 | 4.5 | 229.1 | — | DIV | — |
| 3 | 2.3 | 5.6 | — | DIV | — |
| 4 | 0.7 | 293.9 | — | DIV | — |
| 5 | 0.1 | 13.4 | — | DIV | — |
| 6 | 0.1 | 244.4 | — | DIV | — |
| 7 | 0.1 | 58.0 | — | DIV | — |
| 8 | 0.1 | 235.0 | — | DIV | — |
| 9 | 0.0 | -0.1 | session_1795013603606_k879nf7qx | DIV | — |
| 10 | 0.0 | 0.0 | — | DIV | — |

**c02**（窗口读 99 条；窗口内读时合计 12.4 ms；其中落在 [commit,t_ui] 的仅 5.1 ms = 2.3% of D_DOM）

| # | dur(ms) | t0 相对 commit | id | tag | sel |
|---:|---:|---:|---|---|---|
| 1 | 6.9 | -7.2 | — | DIV | — |
| 2 | 2.7 | 178.1 | — | DIV | — |
| 3 | 1.5 | 3.8 | — | DIV | — |
| 4 | 0.6 | 221.0 | — | DIV | — |
| 5 | 0.3 | 274.5 | — | DIV | — |
| 6 | 0.1 | 180.8 | session_1795013672913_qdq16ovlj | DIV | — |
| 7 | 0.1 | 185.6 | — | DIV | — |
| 8 | 0.1 | 186.2 | — | DIV | — |
| 9 | 0.1 | 274.9 | — | — | — |
| 10 | 0.0 | -0.2 | session_1795013672913_qdq16ovlj | DIV | — |

**c04**（窗口读 98 条；窗口内读时合计 13.0 ms；其中落在 [commit,t_ui] 的仅 5.4 ms = 2.4% of D_DOM）

| # | dur(ms) | t0 相对 commit | id | tag | sel |
|---:|---:|---:|---|---|---|
| 1 | 3.9 | -4.2 | — | DIV | — |
| 2 | 3.4 | 267.4 | — | DIV | — |
| 3 | 3.0 | 187.4 | — | DIV | — |
| 4 | 1.8 | 3.3 | — | DIV | — |
| 5 | 0.6 | 225.9 | — | DIV | — |
| 6 | 0.1 | 232.5 | — | DIV | — |
| 7 | 0.1 | 232.7 | — | DIV | — |
| 8 | 0.1 | 232.6 | — | DIV | — |
| 9 | 0.0 | -0.2 | session_1795013780486_knwsyo7jo | DIV | — |
| 10 | 0.0 | -0.1 | — | DIV | — |

**c05**（窗口读 98 条；窗口内读时合计 13.5 ms；其中落在 [commit,t_ui] 的仅 5.5 ms = 2.9% of D_DOM）

| # | dur(ms) | t0 相对 commit | id | tag | sel |
|---:|---:|---:|---|---|---|
| 1 | 4.6 | -4.9 | — | DIV | — |
| 2 | 3.3 | 221.3 | — | DIV | — |
| 3 | 3.0 | 149.7 | — | DIV | — |
| 4 | 1.9 | 3.7 | — | DIV | — |
| 5 | 0.6 | 185.0 | — | DIV | — |
| 6 | 0.1 | 191.5 | — | DIV | — |
| 7 | 0.0 | -0.2 | session_1795013847111_sox7mm3fj | DIV | — |
| 8 | 0.0 | -0.1 | — | DIV | — |
| 9 | 0.0 | -0.1 | — | DIV | — |
| 10 | 0.0 | 0.0 | — | DIV | — |

**c06**（窗口读 98 条；窗口内读时合计 18.8 ms；其中落在 [commit,t_ui] 的仅 7.5 ms = 2.7% of D_DOM）

| # | dur(ms) | t0 相对 commit | id | tag | sel |
|---:|---:|---:|---|---|---|
| 1 | 8.4 | -8.7 | — | DIV | — |
| 2 | 4.1 | 213.6 | — | DIV | — |
| 3 | 2.8 | 315.1 | — | DIV | — |
| 4 | 2.2 | 4.8 | — | DIV | — |
| 5 | 0.7 | 269.9 | — | DIV | — |
| 6 | 0.1 | 1.4 | — | DIV | — |
| 7 | 0.1 | 217.8 | session_1795013919650_jq42mlp0l | DIV | — |
| 8 | 0.1 | 218.6 | — | DIV | — |
| 9 | 0.1 | 270.6 | session_1795013919650_jq42mlp0l | DIV | — |
| 10 | 0.1 | -0.3 | session_1795013919650_jq42mlp0l | DIV | — |

**c07**（窗口读 98 条；窗口内读时合计 16.9 ms；其中落在 [commit,t_ui] 的仅 7.7 ms = 3.2% of D_DOM）

| # | dur(ms) | t0 相对 commit | id | tag | sel |
|---:|---:|---:|---|---|---|
| 1 | 6.4 | -6.7 | — | DIV | — |
| 2 | 4.9 | 186.8 | — | DIV | — |
| 3 | 2.8 | 279.9 | — | DIV | — |
| 4 | 2.2 | 4.6 | — | DIV | — |
| 5 | 0.6 | 236.6 | — | DIV | — |
| 6 | 0.0 | -0.2 | session_1795014078625_9yutivw9c | DIV | — |
| 7 | 0.0 | -0.1 | — | DIV | — |
| 8 | 0.0 | -0.1 | — | DIV | — |
| 9 | 0.0 | -0.1 | — | DIV | — |
| 10 | 0.0 | 0.1 | — | DIV | — |

## 7. storage / events / mut / longtask / dropped

| case | storage | events（相对 commit） | mut 批 / MO 记录数 | longtask（start 相对 commit, dur） | raf | dropped |
|---|---|---|---|---|---|---:|
| c01 | 0 | eureka:cluster-terminal@307.6, eureka:session-terminal@307.8 | 1 / 92 | (308.9,221) | 5 | 0 |
| c02 | 0 | eureka:cluster-terminal@231.8, eureka:session-terminal@232.1, eureka:cluster-terminal@233.3, eureka:session-terminal@233.4 | 1 / 91 | (233.6,214) | 5 | 0 |
| c04 | 0 | eureka:cluster-terminal@237.4, eureka:session-terminal@237.5, eureka:cluster-terminal@272.8, eureka:session-terminal@273.1 | 2 / 96 | (273.3,205) | 5 | 0 |
| c05 | 0 | eureka:cluster-terminal@196.2, eureka:session-terminal@196.3, eureka:cluster-terminal@226.2, eureka:session-terminal@226.4 | 2 / 95 | (226.3,236) | 5 | 0 |
| c06 | 0 | eureka:cluster-terminal@284.0, eureka:session-terminal@284.2, eureka:cluster-terminal@319.7, eureka:session-terminal@319.7 | 2 / 97 | (319.4,249) | 5 | 0 |
| c07 | 0 | eureka:cluster-terminal@249.5, eureka:session-terminal@249.7, eureka:cluster-terminal@284.7, eureka:session-terminal@284.8 | 2 / 96 | (284.9,213) | 5 | 0 |

## 8. 记账（overlap 到 [commit, t_ui] 的同步调用时长）

| case | read 在窗内(ms) | attr(ms) | storage(ms) | accounted(ms) | unaccounted(ms) | unaccounted% of D_DOM |
|---|---:|---:|---:|---:|---:|---:|
| c01 | 7.9 | 0.0 | 0 | 7.9 | 290.4 | 97.4% |
| c02 | 5.1 | 0.0 | 0 | 5.1 | 218.8 | 97.7% |
| c04 | 5.4 | 0.0 | 0 | 5.4 | 223.8 | 97.6% |
| c05 | 5.5 | 0.0 | 0 | 5.5 | 182.6 | 97.1% |
| c06 | 7.5 | 0.0 | 0 | 7.5 | 266.9 | 97.3% |
| c07 | 7.7 | 0.1 | 0 | 7.8 | 233.0 | 96.8% |

## 9. 候选段标签（仅形状；原因结论不在本叶）

判据：`W1` = 终态属性（`data-cluster-state`/`data-cluster-terminated`）写 ≤ commit+3ms；`W2` = 同类写 > commit+3ms；`R` = 窗内读累积 ≥ 60% D_DOM；`S` = 窗内有 storage 或 eureka 事件；`U` = 未被包裹调用覆盖的时长 > 20% D_DOM。

| case | 标签 |
|---|---|
| c01 | `S_storage_or_event`, `U_unaccounted` |
| c02 | `W1_write_before_commit`, `S_storage_or_event`, `U_unaccounted` |
| c04 | `W1_write_before_commit`, `S_storage_or_event`, `U_unaccounted` |
| c05 | `W1_write_before_commit`, `S_storage_or_event`, `U_unaccounted` |
| c06 | `W1_write_before_commit`, `S_storage_or_event`, `U_unaccounted` |
| c07 | `W1_write_before_commit`, `S_storage_or_event`, `U_unaccounted` |

标签分布：`S_storage_or_event`×6, `U_unaccounted`×6, `W1_write_before_commit`×5

## 10. 器械自检（逐样本）

| case | 自检 | 失败项 | 结果 |
|---|---|---|---|
| c01 | PASS | — | DATA_ONLY(no_product_conclusion) |
| c02 | PASS | — | DATA_ONLY(no_product_conclusion) |
| c03 | FAIL | install_ok, wraps_setAttribute, wraps_removeAttribute, seg_present, seg_attrs_gt0, t_commit_present, t_ui_present, d_dom_matches_t_ui_minus_commit | UNDECIDABLE(seg_instrumentation_install_ok,wraps_setAttribute,wraps_removeAttribute,seg_present,seg_attrs_gt0,t_commit_present,t_ui_present,d_dom_matches_t_ui_minus_commit) |
| c04 | PASS | — | DATA_ONLY(no_product_conclusion) |
| c05 | PASS | — | DATA_ONLY(no_product_conclusion) |
| c06 | PASS | — | DATA_ONLY(no_product_conclusion) |
| c07 | PASS | — | DATA_ONLY(no_product_conclusion) |

## 11. 不可判定 / 未闭合

1. `c03`：探针在 `measure_start` 阶段 `BLOCKED(kernel_face_mismatch:prokaryon)`，证据字段 `session_http_code=0`（GET `/session/<sample_sid>` 抛异常，详见 `arms/clean/f40/c03/01_probe_r155c.py/stdout.log`）。该次无 `r155f_seg`、无 `t_commit/t_ui`；**器械自检 FAIL（seg 未安装）→ D-T2/D-T3 类，不作产品红/绿**。
2. `c03` 的替代样本编号已前移（未做同号 retry），后续 c04–c07 均 valid。
3. 本轮**没有** seg-off 同批对照样本：插桩副作用与真实回归**未分离** → 「D_DOM 高于 R15.5e」**当前不可判定**归因（不写成本轮结论）。
4. `c01` 窗口内**无** `data-cluster-state`/`data-cluster-terminated` 写（仅 `data-cluster-zoom-percent@+293.3`），故 c01 无 W1/W2 标签；该样本不能用于判「第一次 commit vs 第二次 commit」的终态写位置。

