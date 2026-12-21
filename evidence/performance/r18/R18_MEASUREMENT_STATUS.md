# R18 测量状态与里程碑（完成）

> 2026-11-24 · R18 leader（中层）· 真相源：本文 + `R18_FIX_ARM_RESULT.json`（root）+ `R18_FIX_CHILD_RESULT.json`（child）+ `R18_REPORT.{md,html}`（实测定稿）
> 召回：lelouch=G0 / popper-sword-coding（红先证·四值）/ mdlt-machinery（F40 hard）；TSL·M4 单线不适用

## 1. 冻结基线（不复跑旧核）
| 臂 | n | p50 | p95 | mean |
|---|---:|---:|---:|---:|
| 旧核+新桥 root（V16 10n） | 21 | 993.5 | 1144.8 | 960.9 |
| 新核+新桥 root（未修） | 21 | 1179.6 | 1357.7 | 1175.2 |
| 新核 R18 修复 root（async join） | 21 | 811.4 | 976.0 | 823.2 |
| 旧核 child-stop | 21 | 417.6 | 692.8 | — |
| R17 P5 child-stop（参照） | 21 | 207.3 | 258.6 | — |
| R18 修复 child-stop（正式） | 21 | 209.8 | 2049.1 | 430.2 |

## 2. 红先证消融（root，SYNC join=0）——**方向性证据，非正式 PASS**
- 跑法：新核代码 + `EUREKA_INTERRUPT_JOIN_SYNC=1` + `EUREKA_INTERRUPT_JOIN_MS=0`；dev-70 真实 CDP 指针（`pointer_mode=real`、`t_ui_basis=state:cancelled`、`max_node=10`、`terminal_reason=interrupted`）。
- round2：attempts 25 / valid_n 19 / p50 808.7 / p95 1012.0 / mean 809.1；round1：valid_n 11 / p50 745.2 / p95 863.1。
- 判定：**BLOCKED(insufficient_n<21, resource_pressure)** —— 不升格 PASS。
- 方向性 bootstrap（vs 旧 21 样本，4000 resample）：p50 差 −184.8，95% CI [−281.6, −102.1]；mean 差 −151.8，95% CI [−229.3, −71.0]。
- 结论：**join 承重成立**。证据：`test_reports/r17_rerun_v4_20261122/runs/_R18_driver/abl_round2_partial_valid19/{SUMMARY.json,samples.jsonl,REPORT.md}`。

## 3. root 修复落点（已落地，产品级）
- `modules/模块i_EurekaProkaryon/session/execution.py`：`interrupt()` 默认把 worker 回收移到**守护线程后台**（202 在 terminal durable 后立即返回，不再等 `_join_worker`）；`EUREKA_INTERRUPT_JOIN_SYNC=1` 保留旧同步（消融/回退）；`shutdown()` 同步 join 不变。
- `test_cancel.py`：断言改为人类授权语义「202 时 terminal 已 durable + worker 在 bounded 后台窗口完成回收 + 无 post-terminal」；不弱化取消语义。`py_compile` OK；`test_cancel.py`+`test_terminal_route.py`+`test_run_revival.py` = 20 passed。
- 变更档：`.trae/documents/20261124_模块0_R18停止时延内核join异步化.md`。

## 4. 正式 root fix-arm n≥21：已完成（PASS）
- **R18_FIX_ROOT**：attempts 21 / valid_n 21 / verdict **PASS** / `identity_scope=instrument_consistency(t_ui-t_stop)` / product_anomaly_n=0 / invalid_n=0。
- D_total（ms）：p50 **811.4** / p95 **976.0** / mean 823.2 / min 684.4 / max 1020.8。
- DECOMP（mean）：A_kernel 268.7 / B_bridge 481.0 / C_render 73.5（p50 A272.9/B494.4/C78.3；p95 A304.6/B618.3/C105.2）。
- 证据：`test_reports/r17_rerun_v4_20261122/runs/R18_FIX_ROOT/{SUMMARY.json,DECOMP.json,samples.jsonl}`；汇总 `test_reports/r18/R18_FIX_ARM_RESULT.json`。
- 历史：本轮早期曾因平台内存压力记录 BLOCKED(resource_pressure)；环境恢复后按同一 F40 hard 口径完成正式 n≥21。

## 5. 正式 child fix-arm n≥21：已完成（FAIL · p95 回归，如实报）
- **R18_FIX_CHILD2**（recipe `r17add_dtotal_child_stop_n21`，F40 adapter + `--mdlt-gate hard`，dev-70，真实指针，同 target child-stop）：attempts **23** / valid_n **21** / invalid_n 2（`tree_short_model`×1、`pointer_not_real`×1，均非器械）。
- D_total（ms）：p50 **209.8** / p95 **2049.1** / mean 430.2 / min 180.2 / max 2814.1。
- **verdict = FAIL**：valid_n≥21 ✅、p50<300 ✅、**p95 ≥ 300 ❌**。全部 valid 样本 `terminal_kernel_scope=child`。
- **尾样本 3/21（D_total≥300ms）**：**392.3 / 2049.1 / 2814.1**；均为窗口内真实 `state:cancelled` 目标 DOM flip、`trusted_n=2`、`flip_late_rescued=false`（非器械救回，如实报）。
- **对照 R17 P5**：p50 207.3 → **209.8（Δ+2.5ms，中枢一致）**；p95 258.6 → **2049.1（尾部回归，FAIL p95）**。
- 证据：`test_reports/r17_rerun_v4_20261122/runs/R18_FIX_CHILD2/{SUMMARY.json,samples.jsonl,REPORT.md}`；汇总 `test_reports/r18/R18_FIX_CHILD_RESULT.json`。
- **未闭合项**：3 个尾样本（0.39–2.81s）的尾部延迟机制**待归因**（非器械、非产品红判定，但成因未定）。

## 5b. child 器械修复（非产品）+ 红先证
- **器械修复**：`test_reports/r17/_harness/stop_pilot_r17.py` child 模式改用**目标 child** 的 kernel `session.terminal`（原误用 root）；root 路径不变；`product_semantics_changed=false`；py_compile OK。
- **红先证（old red → new green）**：
  - old：旧 pilot 正确样本 → `selfcheck_failed`（`terminal_kernel_scope=root`、`terminal_count=0`）；旧 5/5 见 `runs/R18_FIX_CHILD/samples.jsonl`；同条件 AB red = UNDECIDABLE/selfcheck_failed（`test_reports/r18/_ab/red/`）。
  - new：pilot green ×3 均 **PASS**、`terminal_kernel_scope=child`、`terminal_count=1`（D_total 140.5 / 154.2 / 159.5；`test_reports/r18/_ab/green_smoke{1,2,3}`）。

## 5c. child 尾因归因（popper）+ 残余风险
- **逐样本分段（leader 复算）**：18/21 快（A_ker≈34 / B_render≈176 ms）；3 尾**跨进程分裂**：

| 尾样本 | seg | seg_pos | D_total | A_ker | B_render | avail@case(MB) | 分裂侧 |
|---|---:|---:|---:|---:|---:|---:|---|
| P5SSV4-S3-03 | 3 | 3 | 392.3 | 44.6 | 347.7 | 7332.8 | renderer(B) |
| P5SSV4-S3-04 | 3 | 4 | 2049.1 | 1869.3 | 179.8 | 7457.7 | kernel/main(A) |
| P5SSV4-S4-04 | 4 | 3 | 2814.1 | 27.7 | 2786.4 | 7714.3 | renderer(B) |

- **跨进程分裂**：一例 A 内核/main、两例 B renderer；全在**每段第 3–4 例（热身之后）**。
- **host 相关**：tail avail 中位 **7457.7** vs fast **7677.0**（≈−219MB；tail min-case 7322 vs 7478）。
- **CHILD3 佐证（非正式分布，n≥21 未达）**：attempt4 ~12.2GB：n=17 / p95 **266.9** / 0 tail；attempt2：n=18 / p95 **241.2**；跨 4 attempts / 52 valid 仅 1 例 ≥300（334.8ms @ high avail 7721.6MB，无跨进程分裂）；CHILD2 的 2049/2814 分裂**未复现**。
- **CHILD3 直阻**：未能一次达 n≥21 = 独立 **UI 指针/anchor 回归** `pointer_step_select:hit_not_in_anchor`（HUD/治理面板覆盖命中点；`rp_v3.py:538-543`、`stop_pilot_r17.py:2193/227/235`），~7GB 与 ~13GB 均发生（**与 RAM 无关**）。
- **结论（尾因）**：= **宿主可用内存/事件循环抖动 + 段内累积**（低 avail 带 ~7.3–7.7GB、段位 3–4 易发；跨进程分裂方向真实但不与 avail 成比例；高 avail 下尾消失、p95 回落 266.9/241.2）。**不是确定性产品逻辑缺陷；不是 child-terminal 器械**（已修且红先证绿）。
- **产品侧**：child-stop 中心 p50 稳定（209.8 ≈ R17 P5 207.3；CHILD3 181–209）；B_render≈176ms 为真实渲染成本（候选优化，**未修**，design 面），**非尾因**。
- **器械侧**：child-terminal 已修；**另有一 UI 指针/anchor overlay 器械回归未修**（`hit_not_in_anchor`，file:line 见上，非 RAM/非产品时延）。
- **残余风险**：宿主 avail <~7.5GB 时，child-stop p95 可能偶发 2–3s 抖动尖峰（环境，非产品逻辑）；建议时延 KPI 在宿主 avail ≥~9–10GB 下测（与资源门一致）。
- 证据：`test_reports/r18/R18_CHILD3_RERUN.json`、`runs/R18_FIX_CHILD3/{SUMMARY,samples}.jsonl`、`runs/R18_FIX_CHILD2/samples.jsonl`。

## 6. root 显著性（bootstrap，5000 resample，seed 20261124；new(R18 fix) vs old）
- p50 差 = **−182.1**，95% CI **[−286.6, −98.2]**（上界 <0）。
- mean 差 = **−137.7**，95% CI **[−219.5, −50.5]**。
- 判读：root p50 811.4 < 993.5 且 p50 CI 上界 <0 → **显著优于旧核**；p95 976.0 < 1144.8。

## 7. 泛化（来自分析叶 B + 代码）
- **共享链路**：tool.call / 文本 / step / subagent-start 与 root-stop 共用「桥 ingest → 20ms 合并写 → 单 SSE → delta 合并(控制帧先冲 pending) → IPC → renderer store」。
- **同修**：`interrupt` join（本次修）作用于**全部停止路径**（root/subtree 级联/subagent 停止）。
- **未修（候选，理由）**：主进程 `sessionStreamDelivery.ts` 的 delta 队头阻塞（控制帧先冲 pending，可几十~百 ms）；停止确证 50ms 量化 + 双层 TTL（root/subagent stop 专属）。二者涉及 cherry 受控写面（§4.2.1）与顺序契约，属需人类裁决的设计面，本波未改。

## 8. 报告状态（实测定稿）
- `test_reports/r18/{make_r18_report.py,R18_REPORT.md,R18_REPORT.html,R18_DATA.json,R18_BASELINE.csv,charts/fig1..4}` 已按真实测量值重建。
- Fig1 child 曲线（R1–R17 沿用 + **R18 正式 n=21：p50 209.8 / p95 2049.1 · FAIL(p95)**，尾样本 392/2049/2814）；Fig2 root 旧/未修/修复（811.4/976.0）；Fig3 B_bridge 分段 A/B/C；Fig4 全局同构（`execution.py` join 修复 + bridge→SSE→delta→IPC→renderer）。
- 禁用词计数=0；HTML 自包含（无外链，4 张内嵌图）。
- **root 结论保持**：811.4/976.0（n=21 PASS，p50 CI 上界<0）。
- **child 尾因归因（popper）已写入**：尾因=宿主抖动+段内累积（高 avail p95≤266.9、分裂未复现）；child-terminal 已修；UI pointer overlay 未修（残余风险见 §5c）。

## 9. task_id 台账（rules-7-a）
| 叶 | task_id | 产物 |
|---|---|---|
| 分析叶 A（终止/桥/SSE/主进程/IPC） | `ses_df6ad2838ffeKwGb0KJa7xdgBT` | B_bridge 七段根因 + 探针计划 |
| 分析叶 B（tool/调度/subagent/UI 同构） | `ses_df6acfa39ffegOlaac6uFOcAzt` | 同构链路图 + 修复候选 F1–F8 |
| 盲复算叶 C | `ses_df6acd193ffePKnY3hYD7YWNms` | 两臂 294+98 项 0 差异 |
| 测量叶（dev-70 root） | `ses_df686c198ffeSC2RAy7H0tvV27` | root fix-arm n=21 PASS |
| 测量叶（dev-70 child 器械+正式） | `ses_df686c198ffeSC2RAy7H0tvV27` | child 器械修复 + 正式 n=21 FAIL(p95) |
| 报告脚手架叶 | `ses_df6867d4bffeobB2KEdwJ4WqYm` | `test_reports/r18/**` |

## 10. 安全（P0）
- 扫描 `test_reports`/`.dbg`/`evidence`/根级日志：命中 `sk-` 64 + `DEEPSEEK_API_KEY` 60；**已脱敏 20 处令牌，残留 0**；清单 `.trae/documents/20261124_模块0_R18密钥脱敏清单.json`。
- **建议轮换该 DeepSeek key**；repo 外工具输出日志需人工清除（未再读取以避免再次暴露）。本波未打印任何密钥明文。
