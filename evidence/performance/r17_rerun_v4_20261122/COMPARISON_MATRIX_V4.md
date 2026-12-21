# COMPARISON_MATRIX_V4 — R17-RERUN-V4 独立比较叶（CMP）

> 角色：独立比较叶（只读证据 + 测试域报告；非执行者、非自审）。
> 契约：`test_reports/r17_rerun_v4_20261122/COMPARISON_CONTRACT_V4.md`（下称 CONTRACT_V4）。
> 写面：仅 `test_reports/r17_rerun_v4_20261122/**`；未改样本 / SUMMARY 原始字段 / 产品 / public / current-note / dev-77 / 共享面 / Cherry；未启停栈。
> **本矩阵不作产品性能回归、F701-a、全局闭合、人类活测结论。**

## 0. 逐条契约引用（比较前置）

| 契约 | 内容（本矩阵遵守） |
|---|---|
| §0 | R17 = root composer pause；P5 = child terminate + confirm；真实指针 = CDP `mouseMoved → mousePressed(left,clickCount=1) → mouseReleased(left,clickCount=1)`，DOM `element.click()` 不计 |
| §1 | R17 与 P5 不是等值量，只作 scope 对照；跨 target 的 D_total 差异不构成任一方回归证据 |
| §2 | P0 gate：3 次 smoke，`pointer_mode=real`、`trusted_n>=2`、`hit.inAnchor=true`、内核 terminal / root 状态证据；≥2/3 成立；DOM click 不得进 KPI |
| §3 | 仅三组允许比较：C1 R17(V4)×R17-hist、C2 P5-canon×P5-ss、C3 同 target 公共分解；禁止 R17×P5 等值/比值、root 样本并入 P5、DOM-click 进 KPI |
| §4 | C2 容差 `max(±50ms, ±20%)`；identity ≤2ms；每组 n≥21；root-stop 无 `<300ms` 门 |
| §5 | valid 冻结谓词：PASS + real + 非 DOM click + trusted_n≥2 + inAnchor + t_stop_from_trusted + terminal_count==1 + D_total 非空 + (R17 max_node≥10) + identity≤2 |
| §6 | 四值 PASS / FAIL / BLOCKED / UNDECIDABLE；n<21 且预算耗尽 = UNDECIDABLE；STALL/TIMEOUT 折叠，无第五值；适配器 rc 非产品结论 |
| §7 | 比较结论由独立比较叶复核原始 samples / identity / scope 后给出；执行者不自审 |
| §8 | 只回答本轮分布与三组允许比较；不回答产品回归 / F701-a / 全局闭合 / 人类活测 |

## 1. 独立复算 vs SUMMARY / SUMMARY.recomputed

方法：直接从各组 `samples.jsonl` 逐行读取，`valid_n = sum(sample.valid)`（不改 valid 标志）；分位数 nearest-rank（`rank=ceil(q/100*n)`，index=rank-1）。原始复算件：`_harness/independent_recompute_v4.py` / `independent_recompute_v4.json`。

| 组 | attempts | valid_n | D_total n | p50 | p95 | min | max | mean | identity n / ≤2ms | 与 SUMMARY 差异 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| R17_ROOT_N21V4 | 39 | 7 | 7 | 763.4 | 845.9 | 679.6 | 845.9 | 762.485714 | 7 / 7（均 0.0ms，instrument_consistency） | **无**（SUMMARY/ recomputed 数值一致；mean 762.5 为四舍五入） |
| R17_ROOT_N21_PROBE | 6 | 1 | 1 | 645.8 | 645.8 | 645.8 | 645.8 | 645.8 | 1 / 1（0.0ms） | **无** |
| P5_SS_N21V4 | 34 | 0 | 0 | — | — | — | — | — | 0 / 0 | **无** |

复算的 invalid 分类也与 SUMMARY 逐项一致：

- R17_ROOT_N21V4：`invalid(dom_flip_missing)=9`、`invalid(gate_not_reached)=14`、`invalid(other:preflight_failed:bridge_healthy)=1`、`invalid(other:preflight_failed:kernel_api_200)=1`、`invalid(other:selfcheck_failed)=1`、`invalid(wall_artifact)=4`、`invalid(other:probe_total_wall_exceeded_100.0s)=2`（合计 32）。
- R17_ROOT_N21_PROBE：`invalid(gate_not_reached)=3`、`invalid(dom_flip_missing)=1`、`invalid(wall_artifact)=1`（合计 5）。
- P5_SS_N21V4：`invalid(gate_not_reached)=22`、`invalid(wall_artifact)=3`、`invalid(other:selfcheck_failed)=3`、`invalid(pointer_not_real)=2`、`invalid(cdp_unstable)=1`、`invalid(other:root_not_resolved)=1`、`invalid(other:preflight_failed:kernel_api_200)=1`、`invalid(other:probe_total_wall_exceeded_100.0s)=1`（合计 34）。

valid 标志审计：三组 `valid` 与 CONTRACT_V4 §5 谓词逐行比对，**mismatch=0**；样本未被改动（sha256：R17 `d1253f05…3855d`；P5 `b0653a12…5ca29`；PROBE `ca6fe268…3d021`）。

## 2. 真实指针合规审计

| 组 | 统计面 | pointer_mode=real | trusted_n≥2 | hit.inAnchor=true | dom_click_used=false | pointer_not_real |
|---|---|---:|---:|---:|---:|---:|
| R17_ROOT_N21V4 | 全部 39 attempts | 33 | 17 | 17 | 33 | 6（均为 null，未执行） |
| R17_ROOT_N21V4 | 7 valid | 7 | 7 | 7 | 7 | 0 |
| R17_ROOT_N21_PROBE | 全部 6 attempts | 5 | 2 | 2 | 5 | 1（null） |
| R17_ROOT_N21_PROBE | 1 valid | 1 | 1 | 1 | 1 | 0 |
| P5_SS_N21V4 | 全部 34 attempts | 29 | 3 | 3 | 29 | 5（均为 null） |
| P5_SS_N21V4 | 0 valid | 0 | 0 | 0 | 0 | 0 |

**KPI 中来自 DOM click 的样本 = 0**（所有 valid 行均 `pointer_mode=real`、`dom_click_used=false`；`pointer_not_real` 行均为未执行/无 pointer 的 invalid 样本）。

### 2.1 harness 关键点 file:line 证据（独立读码复核）

| 动作 | 证据 |
|---|---|
| 真实指针实现 | `test_reports/r17/_harness/rp_v3.py:601` `real_click()`；`:583-590` `_dispatch_click` 发 `mouseMoved/mousePressed(left,clickCount=1)/mouseReleased(left,clickCount=1)`；`:399-420` 先装 trusted capture listener；`:274-279` `hit.inAnchor`；`:643-649`/`:678-685` real-pointer gate |
| root-stop pause | `stop_pilot_r17.py:844`（重试 `:850`）`rp.real_click(cdp, rp.PAUSE_SEL, note="root-stop pause")`；gate `:856-860`。`build_tree_r17.py:450` 同；`:201-206` `PAUSE_JS_CONTRAST_ONLY` 已退役为仅对照 |
| child select | `stop_pilot_r17.py:767` `rp.real_click(cdp, node_sel, note="child select")`；gate `:770-774` |
| child terminate | `stop_pilot_r17.py:785` `rp.real_click(cdp, act_sel, note="child terminate")`；gate `:788-792` |
| terminate confirm | `stop_pilot_r17.py:812` `_pick_confirm_selector`；`:817` `rp.real_click(cdp, confirm_sel, note="terminate confirm")`；gate `:820-824` |
| probe send / new_chat / terminate / confirm | `probe_r17.py:1448` `_real_click_proof → rp.real_click`；`:1479 node_select_real`、`:1489 terminate_action_real`、`:1501 confirm_real_click`、`:1542 new_chat_real`、`:1555 hardened_send_real`；`:1988-1995` `bind_active_root → new_chat_real` |
| fs / scene 非 KPI 视图切换 | `probe_r17.py:1789-1800`（fs toggle）与 `:2392-2405`（scene tab）均为 DOM click，显式标注 `pointer_mode=dom_click / counts_for_user_path=false / non_kpi_view_toggle=true`；`stop_pilot_r17.py:486-497` scene switch 同标注 |
| 已退役为对照 | `probe_r17.py:897-908`（send）、`:1158-1160`（node_click_js）、`:1237-1241`（confirm）；`probe_r17.py:1246-1248` `CLOSE_MODAL` 为 `non_kpi_cancel` |

> 结论（审计范围）：KPI pause / select / terminate / confirm / send / new_chat 均走 `rp.real_click`；fs / scene / modal-cancel 是非 KPI 视图/取消动作，已显式标注，不进入 KPI。未发现 KPI 路径上的 DOM-click fallback。

**静态红先证**：`static_red_first_result.json` → `overall_static=PASS`、`pair_ok=true`（DOM-click 反事实可红；KPI 函数无 DOM `.click()`；退役标记存在）。该文件内的 `runtime_red_first.status=UNDECIDABLE(no_stack_yet)` 记录于 **14:35:44 local（早于 P0 smoke）**，是该字段的过期值；本轮运行期真实指针证据以 `P0_ACTION_PROOFS.json` 的 2/3 gate 为准（不是专门的 runtime RED/GREEN 对）。

## 3. 三组允许比较（C1 / C2 / C3）

| # | 比较 | 本轮结论 | 依据 / 边界 |
|---|---|---|---|
| **C1** | R17(V4) vs R17-hist | **insufficient/absent** | C1 要求历史 **root-stop** 样本（同 root target / pause real pointer / root terminal+DOM oracle）。提供的 `r17_historical/**` 与 `r17_historical21/**` 经结构化扫描均为 **child-stop**（0 条 root-stop 记录）；`r17_historical/REPORT.md §5` 提到的单个 `1098.3ms` 来自 `r17_clean3` root-stop，是单点引用而**不是数据集**，未用于比较 |
| **C2** | P5-canon(dev-77) vs P5-ss(dev-70) | **无法比较（P5-ss valid_n=0）** | P5-ss 无 valid 样本 → 无 p50/p95，`max(±50ms, ±20%)` 容差不可评估。canonical 参考分布：n=21，p50=207.3、p95=258.6、min=156.6、max=488.3（**不同栈，仅上下文**，未合并） |
| **C3** | 公共分解 A_main / B_render / D_commit / D_DOM（仅同 target） | **no_data** | R17(V4) 有 7（主跑）+1（probe）有效样本；样本中实际存在的字段：`D_total`(8)、`identity_ms`(8，instrument_consistency)、`max_node`(8)、`terminal_count`(8)；`A_main/B_render/D_commit/D_DOM` **ABSENT** → 公共分解 no_data。P5-ss valid_n=0 → no_data；禁止跨 target 分解比较 |

**禁止项遵守**：未做 R17×P5 等值/比值；未把 root 样本并入 P5；未用 DOM-click 结果进入任何 KPI。

## 4. 四值裁定（独立）

| 组 / 对象 | 四值 | 判据（CONTRACT_V4） | 为什么不是 FAIL | 为什么不是 BLOCKED |
|---|---|---|---|---|
| REAL-POINTER-P0 | **PASS** | §2：2/3 ≥ 阈值 2；case1/case3 全布尔成立（real、trusted_n=2、inAnchor=true、dom_click=false、terminal=interrupted 且 interrupt_id 非空）；case2 = case-level `UNDECIDABLE(root_idle_before_gate)`，非 FAIL | case2 是未执行（无 click、无 terminal），不是「器械成立且判据不满足」 | P0 前置（CDP `/json/version`、`/json/list`、端口 offset、kernel `/session` 200）均通过；有 2/3 成立 |
| R17 root-stop | **UNDECIDABLE(insufficient_valid_samples)** | §6：valid_n=7<21 且预算耗尽（attempts 39/60、segments 8/8、wall 3127.0/3600s） | n 不足，不能判 FAIL；分类器修复后 `product_anomaly_n=0`，无器械成立的产品红 | 前置/资源未失败（preflight ok；avail_min=7832.2MB、RSS_peak=57.1MB）；CDP 仅间歇且每段恢复成功；停止原因是预算 |
| P5 same-stack | **UNDECIDABLE(insufficient_valid_samples)** | §6：valid_n=0<21 且预算耗尽（attempts 34/60、segments 8/8、wall 3372.5/3600s、stop reason=wall_budget） | n=0；`product_anomaly_n=0`；3 个 target_terminal=1 的样本均因 `selfcheck_failed` 无效，不是产品红 | 前置/资源未失败（preflight ok；avail_min=7706.5MB、RSS_peak=56.7MB）；CDP 间歇但 `cdp_dead_segments_consecutive=2<3` 且段间恢复成功 |

## 5. 差异矩阵（全列）

> 所有数字标 n 与来源；P5-canon 为历史参考（不同栈，不合并）；R17-hist 为 child-stop 历史参考（非 C1，不合并）。

| 组 | target | 动作 | n | valid_n | p50 | p95 | min | max | identity | 四值 | 可比较性 | 证据路径 |
|---|---|---|---:|---:|---:|---:|---:|---:|---|---|---|---|
| REAL-POINTER-P0 | root | pause (real) | 3 | 2（gate pass） | — | — | — | — | n/a | **PASS** | 仅 gate，非分布 | `runs/P0_SMOKE/{P0_ACTION_PROOFS.json,closeout.json}` |
| R17_ROOT_N21V4 | root | pause (real) | 39 | 7 | 763.4 | 845.9 | 679.6 | 845.9 | 7/7 ≤2ms（instrument_consistency） | **UNDECIDABLE(insufficient_valid_samples)** | C1 hist 缺失；不做跨 target | `runs/R17_ROOT_N21V4/{samples.jsonl,SUMMARY.json,SUMMARY.recomputed.json,REPORT.md}` |
| R17_ROOT_N21_PROBE | root | pause (real) | 6 | 1 | 645.8 | 645.8 | 645.8 | 645.8 | 1/1 ≤2ms（instrument_consistency） | **UNDECIDABLE(insufficient_valid_samples)** | 仅复现证据，不并入分布 | `runs/R17_ROOT_N21_PROBE/{samples.jsonl,SUMMARY.json,REPORT.md}` |
| P5_SS_N21V4 | busy child | terminate+confirm (real) | 34 | 0 | — | — | — | — | 0 | **UNDECIDABLE(insufficient_valid_samples)** | C2 无法比较；C3 no_data | `runs/P5_SS_N21V4/{samples.jsonl,SUMMARY.json,SUMMARY.recomputed.json,REPORT.md}` |
| P5_CANON_REFERENCE | busy child（dev-77） | terminate+confirm | 22（21 valid） | 21 | 207.3 | 258.6 | 156.6 | 488.3 | 21/21（跨进程 `|D-(A_main+B_render)|≤2ms`） | PASS（canonical 报告） | **不同栈，仅上下文，不合并** | `test_reports/f701a/p5_20261121_final/{REPORT.md,samples.jsonl}` |
| R17_HIST_ROOTSTOP_C1 | root（C1 要求） | pause（C1 要求） | 0 | 0 | — | — | — | — | n/a | **insufficient/absent** | **C1 缺失**；不得以 child-stop 替代 | `test_reports/r17_historical/REPORT.md`；`r17_historical21/**`（扫描无 root-stop） |
| R17_HIST_CHILDSTOP_REFERENCE | busy child（历史） | select+terminate+modal+confirm | 4 | 4 | 440.9 | 539.7 | 390.3 | 556.3 | 未在 4 样本聚合中报告 | 参考报告：BLOCKED（n=4<21；recipe 未注册） | **仅参考；child-stop；非 C1/C2；不合并** | `test_reports/r17_historical/REPORT.md`；`r17_historical21/samples.jsonl`（27 行/3 valid，D=489.5/546.1/611.7，identity 3/3） |

## 6. 红归因锚（全部为候选，不是产品结论）

> 每条给三件套；状态一律 `candidate, not confirmed`，不作产品判据。

| id | 候选 | 缺陷栈 | 日志/样本行 | 状态快照 | 状态 |
|---|---|---|---|---|---|
| R1 | DOM flip observation gap | 无异常（无 stack） | `reason=no_terminal_dom_flip_observed`（root 9/39、probe 1/6、P5 1/34） | R17 S1-01/S2-06 等 `max_node=10/13`、`terminal_count=1` 但 `t_ui=null`、`D_total=null` | candidate, not confirmed |
| R2 | gate 未达 / root_idle_before_gate | `DIAGNOSIS_NODEGROWTH.md §3 C1` 指向 `execution.py:37,1284-1426`、`session/config.py:91`（默认 30000ms） | R17：`invalid(root_idle_before_gate)=13` + `gate_not_reached_while_busy=1`；P5：15 + 7 | DIAGNOSIS §1.1 root `idle{lease_expired}` @ +30.559s；`aep_lease` span=30000ms；`_STAB/STAB_SUMMARY.json`：租约 180000 时 busy_span=74.5s，root pilot `max_node=10` | candidate, not confirmed（root V4 未逐案复算租约归因） |
| R3 | CDP 间歇 / 未恢复 | 无异常；CDP gate `TimeoutError:timed out`（约 5013ms） | SUMMARY 段 `stop_reason=post_case_cdp_unrecovered / pre_case_cdp_unrecovered`（R17 seg 6/8；P5 seg 3/4） | `cdp_dead_segments_consecutive`：R17=1、P5=2（阈值 3 未达）；后续段 `readiness_ok=true` | candidate, not confirmed（基础设施；非持续，不判 BLOCKED） |
| R4 | DOM 节点数低于核/登记树 | 无异常（只读跨源计数） | DIAGNOSIS §1.1/§1.2：P5 S1-01 DOM 2 vs 核 3；S6-04 DOM 2 vs 核 4 | DIAGNOSIS §2：聚类 A 核/登记/DOM = 3/3/2；聚类 B = 10–12/7–10/2–4 | candidate, not confirmed |
| R5 | P0 无 click 案例仍带默认 `pointer_mode=real` | 无异常（字段默认） | P0-2 `stop_pilot.json`：`pointer_mode=real`、`dom_click_used=false`、`trusted_n=null`、`t_stop=null` | `P0_ACTION_PROOFS.json` P0-2：`pointer_mode=null`、`click_performed=false`、`trusted_n=0`、`gate_ok=false` | candidate, not confirmed（器械字段歧义；P0 gate 不受影响） |
| R6 | P5 `selfcheck_failed` 但 truth DB 后来有 target terminal=1 | 无异常（selfcheck 时序/ingress） | P5 S2-01/S5-01/S7-01：`reason=selfcheck_failed`、`target_terminal_count=1`、D=204.8/216.8/258.4 | 对应 `stop_pilot.json`：`selfcheck.terminal_ingress_gt0=false`、`terminal.count=0`、`waited_ms≈16062–16204`；样本行后由 truth DB 补到 target terminal=1 | candidate, not confirmed（不改 valid 标志；P5 valid_n 仍 0） |

## 7. 差异与不一致（不得静默采信）

| id | 类型 | 内容 | 数字影响 |
|---|---|---|---|
| D1 | 原 verdict vs 复算 verdict | R17 `SUMMARY.json/REPORT.md` 原文 `FAIL`（1 例器械成立异常）；`SUMMARY.recomputed.json` → `UNDECIDABLE(insufficient_valid_samples)`。原文保留；变更由 `CLASSIFIER_FIX.md`（`v4_common.py` product_anomaly 修复）+ `_harness/redfirst_v4.json`（product_anomaly pair_ok=true）解释；valid_n 仍 7、samples sha256 未变 | 仅 run-level verdict；D_total/identity 无变化 |
| D2 | 文档复制痕迹 | P5 `REPORT.md §复算` 误复用 root 的「分类器缺陷使 verdict 变 FAIL」措辞；P5 原 verdict 本来就是 UNDECIDABLE、`product_anomaly_n_old=0` | 无 |
| D3 | 器械字段默认 | P0-2 `stop_pilot.json` `pointer_mode=real`/`dom_click_used=false` 但无 click；`P0_ACTION_PROOFS.json` 为 `null/false/trusted_n=0` | 无（P0 gate 仍 2/3） |
| D4 | P5 near-valid 时序 | 3 个样本样本行 `target_terminal_count=1`，但 `stop_pilot.json` selfcheck `terminal_ingress_gt0=false`/terminal=0 → invalid(selfcheck_failed) | P5 valid_n 仍 0 |
| D5 | 观测缺失 | P5 34 样本行 vs 33 个 case 目录；`P5SSV4-S4-02-20261122T082338Z` 无 case dir/stop_pilot.json，`verdict=null`、`invalid(cdp_unstable)` | invalid_n 仍 34；按 cdp_unstable 折叠 |
| D6 | identity 口径差异 | R17 V4 `identity_ms` 是 `instrument_consistency(|D_total-(t_ui-t_stop)|)`（非跨进程独立）；P5-canon 是跨进程 `|D-(A_main+B_render)|` | 不影响已报分布；但不可跨臂比较 identity |
| D7 | wall 分类拆分 | R17 原始 `probe_total_wall_exceeded_100.0s=6`，class 拆为 `wall_artifact=4` + `other:probe_total_wall_exceeded_100.0s=2`（同 6 行） | 无 |
| D8 | 静态红先证文件的运行期字段过期 | `static_red_first_result.json` 的 `runtime_red_first=UNDECIDABLE(no_stack_yet)` 记录于 14:35:44 local，早于 P0 smoke；该文件作为静态证明有效（`overall_static=PASS`），运行期字段不代表后续 P0 gate | 无（P0 gate 另证 2/3） |

## 8. 未闭合项与不宣称

- C1 缺失（无 root-stop 历史数据）；C2 无法比较（P5-ss valid_n=0）；C3 no_data（V4 样本无 A_main/B_render/D_commit/D_DOM；P5-ss 无 valid）。
- R17 root-stop valid_n=7、P5-ss valid_n=0，均 <21；分布不足以判 PASS/FAIL。
- 全部红/异常项均为 candidate，未确认；未作产品结论。
- 不宣称：产品性能回归、F701-a、全局闭合、人类活测。
- 未改样本 / SUMMARY 原始字段 / 产品 / public / current-note / dev-77 / 共享面 / Cherry；未启停栈。

---

# V6 追加（oracle 版本标签 **v4b**）— `R17_ROOT_N21V6`

> 属性：独立比较叶 **CMP2** 对 V6 root-stop 的独立复核（只读证据 + 写 V4 测试域报告；不自审、不采样、不启停栈）。
> 本节**追加**，上方 V4 段原文一字未改。数据源：`runs/R17_ROOT_N21V6/{samples.jsonl,SUMMARY.json,RECOMPUTE_V6.json,REPORT.md,N21V6_FAILURE_CLASSES.md}`。复算件：`_harness/cmp2_recompute_v6.{py,json}`。
> 契约：`COMPARISON_CONTRACT_V4.md` §4/§5/§6/§1/§3。结论边界同 §8：**不宣称产品性能回归 / F701-a / 全局闭合 / 人类活测；跨 target 不判回归**。
>
> 元纪律（逐判定节点显式召回，未向下委派）：G0（Zero/lelouch 元纪律）→ popper-sword / popper-sword-coding（先布探针后判定；探测模式只产候选；红归因锚三件套）→ mdlt-machinery（rules-MDLT；hard；四值；run-scoped）。本叶为单一只读闭合，无共享写面/装置窗口，无需建中层或扩叶。
>
> 观测层与参照通道：**探针** = 逐行独立复算 + 逐样本 §5 审计；**参照通道** = `RECOMPUTE_V6/SUMMARY`（数值对账）+ `stop_pilot.json` 第二证据源字段（`truth_at_gate_end` / `selfcheck` / `root_dom_*` / `failure`）；**模式** = 探测（只登记候选，不把候选写成结论）。

## V6-1. 独立复算 vs RECOMPUTE_V6 / SUMMARY

方法：逐行读 `samples.jsonl`，`valid_n = sum(sample.valid)`（不改 valid 标志）；nearest-rank（`rank=ceil(q/100*n)`，index=rank-1）。另以 CONTRACT_V4 §5 谓词逐行审计 valid 标志，**mismatch=0**。

| 项 | 独立复算（CMP2） | RECOMPUTE_V6 | SUMMARY | 差异 |
|---|---:|---:|---:|---|
| attempts | 32 | 32 | 32 | 无 |
| valid_n | 13 | 13 | 13 | 无 |
| invalid_n | 19 | 19 | 19 | 无 |
| D_total n | 13 | 13 | 13 | 无 |
| p50 | 1093.6 | 1093.6 | 1093.6 | 无 |
| p95 | 2355.3 | 2355.3 | 2355.3 | 无 |
| min | 781.3 | 781.3 | 781.3 | 无 |
| max | 2355.3 | 2355.3 | 2355.3 | 无 |
| mean | 1241.346154 | 1241.3 | 1241.3 | **仅精度呈现**（1 位小数） |
| identity n / ≤2ms | 13 / 13 | 13 / 13 | 13 / 13 | 无 |
| max_node p50/p95/min/max | 10 / 13 / 10 / 13 | 10 / 13 / 10 / 13 | 10 / 13 / 10 / 13 | 无 |
| max_node mean | 10.692308 | 10.7 | 10.7 | 仅精度呈现 |

**D_total 13 值（ms，升序）**：781.3 / 808.4 / 857.8 / 921.2 / 944.8 / 1077.9 / 1093.6 / 1119.6 / 1137.1 / 1288.8 / 1752.0 / 1999.7 / 2355.3。

**identity**：13/13 均 0.0ms，`identity_basis=|D_total-(t_ui-t_stop)|`、`identity_scope=instrument_consistency(t_ui-t_stop)`（**非跨进程**，不作跨臂 identity 比较）。

**max_node 分布**：非 null 26 条（6 条 `step_timeout:inject_prompt` 为 null）`{10:14, 13:5, 1:2, 6:2, 8:1, 5:1, 2:1}`；有效 13 条 `{10:10, 13:3}`（均 ≥10，符合 CONTRACT_V4 §5 R17 代表门）。

**invalid 逐类（19）**：`invalid(other:tree_short_model)=7`、`invalid(other:step_timeout:inject_prompt)=6`、`invalid(dom_flip_missing)=3`、`invalid(gate_not_reached)=2`、`invalid(other:selfcheck_failed)=1`。raw：`tree_short_model=7 / step_timeout:inject_prompt=6 / no_terminal_dom_flip_observed=3 / gate_not_reached_while_busy=2 / selfcheck_failed=1`。`dom_flip_missing` 子类 `A_run_not_terminated|root_dom_state=None = 3/3`。

## V6-2. oracle 版本隔离（V4 修复前 ≠ V6 修复后）

| 维度 | V4（`R17_ROOT_N21V4`，修复前） | V6（`R17_ROOT_N21V6`，修复后 **v4b**） |
|---|---|---|
| t_ui 来源 | 样本无 `t_ui_basis` 基据字段（无法据此证明来源；修复前 oracle） | **唯一来自 root DOM terminal flip（`t_ui_basis` 逐样本可核）** |
| `t_ui_basis` 全样本 | `None × 39`（字段缺失） | `state:cancelled × 14` / `None × 18` |
| `t_ui_basis` 有效样本 | `None × 7` | **`state:cancelled × 13`** |
| `root_dom_state_at_flip` 全样本 | `None × 39` | `cancelled × 14` / `None × 18` |
| valid_n | 7 | 13 |

**隔离结论**：两者是**不同器械版本**。V4 的 7 个 valid 与 V6 的 13 个 valid **不得合并成 20**；不产出任何 pooled 分布。
**R17 内部趋势（仅描述、不同器械）**：V4 `p50=763.4 / p95=845.9` → V6 `p50=1093.6 / p95=2355.3`（V6/V4 比 p50≈1.43×、p95≈2.78×）；因 oracle 版本与 n 均不同，**只作描述，非趋势结论**。

## V6-3. 真实指针合规（V6）

| 统计面 | pointer_mode=real | trusted_n≥2 | hit.inAnchor=true | dom_click_used=false | pointer_not_real |
|---|---:|---:|---:|---:|---:|
| 全部 32 attempts | 26 | 17 | 17 | 26 | 6（均 null） |
| 13 valid | **13** | **13** | **13** | **13** | **0** |

- **KPI 中来自 DOM click 的样本 = 0**；13/13 有效样本满足 `pointer_mode=real` + `trusted_n=2` + `inAnchor=true` + `dom_click_used=false`。
- `pointer_mode=real` 但 `trusted_n=0` 的 invalid 行（tree_short_model / gate_not_reached）是**未执行 pause 的非 KPI 行**，不进分布（字段默认歧义，见 V6-D6）。
- 6 条 `pointer_mode=null` 全部是 `step_timeout:inject_prompt`（注入步超时，未到指针动作）。

## V6-4. scope 对照（不是等值；不判回归）

| 臂 | target / 动作 / oracle | n valid | p50 | p95 | min | max | mean |
|---|---|---:|---:|---:|---:|---:|---:|
| R17(V6) root-stop | root / composer pause / root DOM flip（v4b） | 13 | 1093.6 | 2355.3 | 781.3 | 2355.3 | 1241.346154 |
| P5-canon child-stop（仅引用，dev-77 异栈） | busy child / terminate+confirm / child DOM flip | 21 | 207.3 | 258.6 | 156.6 | 488.3 | 218.1952 |

**root/child 比值（CONTRACT_V4 §4 scope 量级检查）**：p50 **5.2754×**、p95 **9.1079×**、min 4.9891×、max 4.8235×、mean 5.6892×。

**判读**：p50 与 p95 均 **>2×** → 与 §4「root D_total 预期为该栈 child 的 >2×」的 **scope 差异表现**一致；**不 <1.2×** → 无 target/oracle 混淆信号；**跨 target 不判回归**（§1/§3/§4），比值**不是**改进/退化证据。
**C2（P5-canon vs P5-ss）**：`P5_SS_N21V4 valid_n=0`（预算耗尽，wall_budget）→ **仍无法比较**；V6 不是 P5-ss 的替代。
**C3（公共分解）**：V6 样本行仅有 `D_total / identity_ms / max_node / terminal_count / t_ui_basis`；`A_main/B_render/D_commit/D_DOM` **ABSENT** → 仍 `no_data`；禁跨 target 分解。

## V6-5. 四值裁定（独立）

**`UNDECIDABLE(insufficient_valid_samples)`**

- 依据：`valid_n=13<21` 且预算耗尽（attempts 32/60、segments 8/8、wall 3060.7s/3600s、stop reason=`wall_budget`）。CONTRACT_V4 §4/§6：`n<21` 且预算耗尽 = UNDECIDABLE。
- **非 FAIL**：`product_anomaly_n=0`；19 个 invalid 全部属步骤/模型/观测/selfcheck 类，无「器械成立的产品红」；`FAIL` 须「器械自检成立且某逐环判据确实不满足且样本量足够判」。
- **非 BLOCKED**：preflight `ok=true`（own_stack_guard / ports / thread / kernel / bridge 全 true）；资源 `avail_min=6801.3MB ≥6144`、`RSS_peak=58.4MB ≤1024`；seg2–seg7 每次受控重启 `readiness_ok=true`；CDP 有界恢复；停止原因是**预算**而非前置/资源/实例失败。

## V6-6. 失败分类矩阵（观测分类，非产品结论）

| class | n | raw reason | 关键证据 | 红锚 | 状态 |
|---|---:|---|---|---|---|
| `invalid(other:tree_short_model)` | 7 | `tree_short_model` | `stop_pilot.tree_short_model=true`、`gate_class=root_k_pending`、`gate_subreason=gate_tree`、`last_poll.db_nodes=1`（S2-02）、`inject.ok=true`；max_node ∈{1,1,6,6,8,5,2}、trusted_n=0 | R8 | candidate |
| `invalid(other:step_timeout:inject_prompt)` | 6 | `step_timeout:inject_prompt` | `failure.step=inject_prompt/kind=step_timeout/err=timeout_30.0s/elapsed_ms=30004.1`、`gate_class=wall`；`partial_rec` 显示 bind 后注入步挂起；max_node=null、pointer_mode=null；adapter_wall 44.923–49.228s | R7 | candidate |
| `invalid(dom_flip_missing)` | 3 | `no_terminal_dom_flip_observed` | `root_dom_no_flip=true`、`root_dom_state_at_flip=null`、`t_ui=null`、`terminal.count=1(interrupted)`、`selfcheck.ok=true`、观察窗 30s；`root_dom_at_end`=succeeded（S2-06/S3-03）/TimeoutError（S6-04） | R9 | candidate |
| `invalid(gate_not_reached)` | 2 | `gate_not_reached_while_busy` | `gate_class=root_completed`、`gate_subreason=completed`、`truth_at_gate_end.terminal_reason=completed`、`busy=false`、`last_poll.root_busy=false`、max_node=13、trusted_n=0 | R10 | candidate |
| `invalid(other:selfcheck_failed)` | 1 | `selfcheck_failed` | `selfcheck.ok=false`、`terminal_ingress_gt0=false`、`terminal.count=0`、`waited_ms=16001.5`，但 `t_ui_basis=state:cancelled` 且 D=1132.2 已计算 → 按 §5 排除 | R11 | candidate |

> 逐条红归因锚（三件套：defect_stack / log_line / state_snapshot）见 `COMPARISON_MATRIX_V4.json` → `red_attribution_candidates` R7–R11；**全部为 candidate, not confirmed**（本叶只读，未执行新注入/红先证）。

## V6-7. 差异与不一致（不静默采信）

| id | 内容 | 数字影响 |
|---|---|---|
| V6-D1 | V4（修复前）与 V6（v4b）器械版本不同（`t_ui_basis` 全 None vs 13/13 `state:cancelled`）→ 禁 pool（7+13≠20） | 无（禁合并） |
| V6-D2 | `gate_not_reached_while_busy`（2）与第二证据源矛盾：truth `terminal_reason=completed`、`busy=false`（与 GATE_ANALYSIS §1.1 误标模式一致） | 无（valid_n 不变） |
| V6-D3 | S2-05 `D=1132.2` 已算出但 `terminal_count=0`（ingress=0 / waited 16.0s）→ §5 排除，不入分布 | valid_n 仍 13 |
| V6-D4 | D_total mean 精确 1241.346154 vs 存储 1241.3（1 位小数） | 仅精度 |
| V6-D5 | `N21V6_FAILURE_CLASSES` 的 44.9–49.2s 对应 `adapter_wall_actual_s`（44.923–49.228），非 `samples.wall_actual_s`（43.967–48.295） | 无 |
| V6-D6 | 部分 invalid 行 `pointer_mode=real` 但 `trusted_n=0`（未 click）；非 KPI | 无 |
| V6-D7 | `CLEANUP_V6.json aggregate_verdict=FAIL` 源于 8779（本实例自有 HSG）与 record-only 基线比较；`residue=[]`、端口全释放 | 无 |

## V6-8. 未闭合项与不宣称

**未闭合**：① V6 valid_n=13<21，分布不作 PASS/FAIL 裁决；② C2 仍 `cannot_compare`（P5-ss valid_n=0）；③ C3 仍 `no_data`；④ oracle 版本隔离，V4/V6 不 pool；⑤ R7–R11 均为 candidate，未做新注入/红先证。

**不宣称**：产品性能回归、F701-a、全局闭合、人类活测、R17×P5 等值/回归、V4+V6 合并、DOM-click 进入 KPI。

**只读声明**：本节只读原始证据并只写 `test_reports/r17_rerun_v4_20261122/**`；未改样本/SUMMARY 原始字段、未启停栈、未触碰产品/public/current-note/dev-77/共享面/Cherry。

---

# V7 追加（prompt 标签 **parallel_v4**；oracle 同 **v4b**）——`R17_ROOT_N21V7` + `R17_PAR_SMOKE8`

> 角色：独立比较叶 **CMP3**（只读证据 + 只写 V4 测试域报告；不自审、不采样、不启停栈）。
> 输入：`runs/R17_ROOT_N21V7/{samples.jsonl(30),SUMMARY.json,REPORT.md,LEAF_P_N21V7_ATTRIBUTION.md,LEAF_P_CASE_ATTRIBUTION.json,cdp_health.jsonl}`；`runs/R17_PAR_SMOKE8/{samples.jsonl(8),SUMMARY.json,PAR_SMOKE8.md,cdp_health.jsonl}`；V6 仅作器械/方法学对照。
> 复算件：`_harness/cmp3_recompute_v7.{py,json}`、`_harness/cmp3_attribution_probe.{py,json}`。契约：`COMPARISON_CONTRACT_V4.md` §4/§5/§6。
> 上方 V4/V6 段原文保留；本节只追加 V7 + smoke8。**不宣称产品性能回归 / F701-a / 全局闭合 / 人类活测；跨 target 不判回归。**
> 元纪律（逐判定节点显式召回）：G0（Zero/lelouch）→ popper-sword / popper-sword-coding（先布探针后判定；探测模式只产候选；红归因锚三件套）→ mdlt-machinery（rules-MDLT；hard；四值；run-scoped）。本叶单一只读闭合，无共享写面/装置窗口，未向下委派。
> 观测层与参照通道：**探针** = 逐行独立复算 + 逐样本 §5 谓词审计；**参照通道** = `SUMMARY/ATTRIBUTION`（数值对账）+ `stop_pilot.json` 第二证据源（`root_dom_at_end` / `terminal` / `reveal_probe` / `prompt_variant`）+ `cdp_health.jsonl`（器械自检）。

## V7-1. 独立复算 vs SUMMARY / ATTRIBUTION

方法：`valid_n = sum(sample.valid)`（不改 valid 标志）；nearest-rank（`rank=ceil(q/100*n)`，index=rank-1）；另以 CONTRACT_V4 §5 谓词逐行独立审计 valid 标志。

| 项 | 独立复算（CMP3） | `SUMMARY.json` | 差异 |
|---|---:|---:|---|
| attempts | 30 | 30 | 无 |
| valid_n | 6 | 6 | 无 |
| invalid_n | 24 | 24 | 无 |
| §5 谓词 vs valid 标志 | mismatch=0 | — | 无 |
| p50 / p95 | 1072.2 / 1228.4 | 1072.2 / 1228.4 | 无 |
| min / max | 709.9 / 1228.4 | 709.9 / 1228.4 | 无 |
| mean | **1061.483333** | 1061.5 | **仅 1 位小数呈现** |
| identity n / max | 6 / 0.0 | 6 / 0.0 | 无（`instrument_consistency`，非跨进程） |
| max_node p50/p95/min/max | 10 / 11 / 10 / 11 | 10 / 11 / 10 / 11 | 无 |

- **D_total 6 值（ms，升序）**：709.9 / 1017.4 / 1072.2 / 1140.9 / 1200.1 / 1228.4。
- invalid 逐类：`dom_flip_missing` 11、`gate_not_reached` 5、`tree_short_model` 4、`injection_not_established` 2、`step_timeout:inject_prompt` 1、`preflight_failed:port_owner_consistent` 1 —— 与 SUMMARY/ATTRIBUTION **逐类一致**。
- ATTRIBUTION 数字对照：`D_total`（1072.2/1228.4/709.9）、`identity` 6×0.0、`max_node` p50 10 / max 11、`dom_flip_missing` 细分 **7 CDP 读超时 + 4 DOM succeeded（其中 3 例 reveal 后补到 cancelled）** 均独立复现。
- 唯一差异 = `mean` 呈现精度（1061.483333 → 1061.5，1 位小数），与 V6-D4 同型；不影响任何判据。

## V7-2. V6 vs V7 方法学隔离（V4 / V6 / V7 各自标签）

| 批次 | tree prompt | oracle | inject 处理 | attempts / valid | 标签 |
|---|---|---|---|---|---|
| `R17_ROOT_N21V4` | v3 顺序 | 修复前（`t_ui_basis` 缺失） | — | 39 / 7 | V4 |
| `R17_ROOT_N21V6` | **v3 顺序**（stop_pilot 无 `prompt_variant`；PAR_SMOKE8.md §4「v3 顺序树」） | **v4b** | 3s focus/type 墙 | 32 / 13 | V6 |
| `R17_ROOT_N21V7` | **parallel_v4**（28/30 `prompt_variant=parallel_v4`；2 例缺字段为注入前失败：S2-03 step_timeout、S3-05 preflight） | **v4b** | `no_resend_after_submit`；3s 墙 | 30 / 6 | V7 |
| `R17_PAR_SMOKE8` | parallel_v4（8/8） | v4b | 同上 | 8 / 6 | smoke8（非 n21） |

**隔离结论**：V6 与 V7 的 oracle 同 v4b，但 tree prompt 不同（顺序 vs 并行）⇒ **不同 workload 建立方式，不得合并**（禁 13+6、禁 pooled 分布）。**并行 prompt 只改变 workload 建立方式，未改 valid 判据**：CONTRACT_V4 §5 未改（`GATE_FIX_V4.md:61`「valid 判据（CONTRACT_V4 §5）不改」）；V6 与 V7 的 §5 谓词审计 mismatch 均 = 0；`_harness/redfirst_tree_v4.json` 的 RED（v3 顺序违反扇出契约）/ GREEN（parallel_v4 通过）为两跑制证明，变更仅作用于 fan-out 构造。V4 另属修复前 oracle，**V4 也不是 V7 的 C1 同器械 counterpart**。

## V7-3. 真实指针合规

| 统计域 | real | trusted_n≥2 | inAnchor | dom_click=false | pointer_not_real |
|---|---:|---:|---:|---:|---:|
| V7 全部 30 attempts | 29 | 17 | 17 | 29 | 1（null，step_timeout） |
| **V7 6 valid（KPI）** | **6** | **6** | **6** | **6** | **0** |
| smoke8 全部 8 attempts | 8 | 7 | 7 | 8 | 0 |
| **smoke8 6 valid（KPI）** | **6** | **6** | **6** | **6** | **0** |

- **KPI 中来自 DOM click 的样本 = 0**（V7 6/6、smoke8 6/6 均 `pointer_mode=real` + `trusted_n=2` + `inAnchor=true` + `dom_click_used=false`）。
- `pointer_mode=real` 但 `trusted_n=0` 的 invalid 行（gate_not_reached / tree_short / injection_not_established）是**未执行 pause 的非 KPI 行**，不进分布（字段默认歧义，同 V6-D6）。

## V7-4. scope 对照（不是等值；不判回归）

| 臂 | target / 动作 / oracle | n valid | p50 | p95 | min | max |
|---|---|---:|---:|---:|---:|---:|
| R17(V7) root-stop | root / composer pause / root DOM flip（v4b） | 6 | 1072.2 | 1228.4 | 709.9 | 1228.4 |
| P5-canon child-stop（仅引用，dev-77 异栈） | busy child / terminate+confirm / child DOM flip | 21 | 207.3 | 258.6 | 156.6 | 488.3 |
| R17(smoke8) root-stop | root / composer pause / root DOM flip（v4b） | 6（smoke） | 1090.1 | 1974.0 | 862.5 | 1974.0 |

**root/child 比值（CONTRACT_V4 §4 scope 量级）**：V7 p50 **5.1722×** / p95 **4.7502×**；smoke8 p50 5.2586× / p95 7.6334×。
**判读**：V7 p50 与 p95 均 **>2×** ⇒ 与「root D_total 预期为该栈 child 的 >2×」的 **scope 差异**一致；**非 <1.2×** ⇒ 无 target/oracle 混淆信号。**跨 target 不判回归**，比值不是改进/退化证据。
**C2（P5-canon vs P5-ss）**：`P5_SS_N21V4 valid_n=0` ⇒ **仍 `cannot_compare`**；V7 root 样本**不并入** P5 分母，也不是 P5-ss 替代。
**C3（公共分解）**：V7 样本无 `A_main/B_render/D_commit/D_DOM` ⇒ **`no_data`**；禁跨 target 分解。

## V7-5. 四值裁定（独立）

**`UNDECIDABLE(insufficient_valid_samples)`**（smoke8 同为该值，但只是 smoke，不是 n21 裁定）

- 依据：`valid_n=6<21` 且预算耗尽（attempts 30/60、segments 6/8、wall 3175.6s/3600s；stop reason=`wall_budget`——段结束后 +600s restart reserve 超 3600s）。
- **不是 FAIL**：`product_anomaly_n=0`；24 个 invalid 全属步骤/模型/观测/preflight 类，无「器械成立的产品红」；FAIL 须「器械自检成立且逐环判据确实不满足且样本量足够判」。
- **不是 BLOCKED**：preflight `ok=true`；`avail_min=7063.0MB ≥ 6144`、`RSS_peak=58.3MB ≤ 1024`；`cdp_health`：`cdp_pre_gate_fail=0/30`、`cdp_post_ok=false` **0/30**；15/30 的 `cdp_post_read` 为 `TimeoutError:timed out`（~5.0s）但**每次 `cdp_post_recovery.ok=true`（recovered, post_ok=true）** ⇒ **CDP 间歇而未持续到 BLOCKED**；唯 1 例 case-level `BLOCKED`（S3-05 preflight）未中止整批。停止原因是**预算**，非前置/资源/实例失败。

## V7-6. 失败矩阵（观测分类，非产品结论）

| class | n | 细分 / raw | 关键证据 | 红锚 | 状态 |
|---|---:|---|---|---|---|
| `invalid(dom_flip_missing)` | 11 | **B_dom_read_timeout 7** + **B_dom_succeeded 4** | 11/11 kernel `terminal=1 interrupted`、gate `dom/root_dom_no_flip`；7 例 `root_dom_at_end={error:TimeoutError:}` + reveal TimeoutError；4 例 `root_dom_at_end.state=succeeded`（S1-01/S1-03/S2-01/S4-02），其中 3 例 reveal 后补 `cancelled`（窗后 ~0.9–1.5s，不计 t_ui） | R9 + ROOT_DOM_PROJECTION_CHAIN C1/C2 | candidate |
| `invalid(gate_not_reached)` | 5 | 4 `while_busy` + 1 `root_idle_before_gate` | 4× `gate_class=root_completed/completed`、`trusted_n=0`、max_node 13/13/13/10；1× S5-03 `gate_class=root_idle/lease_expired`、max_node=13 | R10 | candidate |
| `invalid(other:tree_short_model)` | 4 | 4× `model_no_fanout(max_node=1)` | 4/4 `max_node=1`、`db_nodes=1/1/3/1`、`tree_short_reason=model_no_fanout`、`prompt_variant=parallel_v4 children=4`；整轮未扇出（非宽窄） | R8 | candidate |
| `invalid(other:injection_not_established)` | 2 | focus/type timeout | S1-06/S5-06：焦点/输入 3s 墙（当批常量），`pointer_mode=real` `trusted_n=0`，未 click | R7 类比 | candidate |
| `invalid(other:step_timeout:inject_prompt)` | 1 | — | S2-03：`failure.kind=step_timeout`、`err=timeout_26.0s`、`submitted=true`、无重发（未产生第二 run） | R7 | candidate |
| `invalid(other:preflight_failed:port_owner_consistent)` | 1 | — | S3-05：case-level `BLOCKED`，22:36 端口 owner 瞬态不一致，未注入 | 器械/preflight | candidate |

> A 类（pause 前 root 已 completed/failed）= 0：ATTRIBUTION 记录 `root_truth_before_pause.cls` 30/30 为 null（root 仍在跑），C 类降噪未触发；本叶复算 11/11 `dom_flip_missing` 均 kernel `interrupted`，与此一致。三件套（defect_stack / log_line / state_snapshot）见 `COMPARISON_MATRIX_V4.json` → `v7_parallel_prompt.failure_class_matrix`；**全部 candidate, not confirmed**（只读，未跑新注入/红先证）。

## V7-7. smoke8（并行 prompt yield smoke，非 n21）

- attempts 8 / valid **6/8**；invalid 2：`dom_flip_missing` 1（B 类：kernel `interrupted`、root DOM `succeeded`、reveal 仍 `succeeded`，非延迟补齐）+ `tree_short_model` 1（S2-02 `max_node=9`，**部分扇出**：2 child 完成、2 只登记自身）。
- D_total（ms）：p50 1090.1 / p95 1974.0 / min 862.5 / max 1974.0；均值 1231.366667（SUMMARY 1231.4，1 位小数）；6 值 862.5/929.1/1090.1/1252.7/1279.8/1974.0；identity 6/6 0.0（instrument_consistency）；max_node p50 11 / p95 12。
- **与 V7 的失败形态差异（候选观察，不作结论）**：smoke8 的 `tree_short` 是**部分扇出（9 节点）**，V7 的 4 个 `tree_short` 是**整轮未扇出（max_node=1）**；smoke8 的 `dom_flip_missing` 是 B 类未延迟补齐，V7 的 4 个 B 类中 3 例窗后补齐。
- 四值（SUMMARY）：`UNDECIDABLE(insufficient_valid_samples)`（stop=`attempts_budget`）；仅 smoke 产出，**不进任何 KPI 比较**。

## V7-8. 差异 / 未闭合 / 不宣称

**差异（不静默采信）**：V7-D1 `D_total.mean` 独立 1061.483333 vs SUMMARY 1061.5（1 位小数，无判据影响）；smoke8 同型（1231.366667 vs 1231.4）。其余字段全程一致。ATTRIBUTION §5 措辞「focus/type 连续 timeout_5.0s（3s 墙时代）」的「5.0s/3s」混写为文档表述，本批实测为 3s 墙（`pointer_mode=real trusted_n=0`），不影响计数。

**未闭合**：① V7 valid_n=6<21，分布不作 PASS/FAIL；② C1 缺失（无 root-stop 历史数据集；V6 非同 prompt，V4 非同器械）；③ C2 `cannot_compare`（P5-ss valid_n=0）；④ C3 `no_data`；⑤ V6/V7 方法学隔离、禁 pool；⑥ R7/R8/R9/R10 均 candidate，未做新注入/红先证；⑦ 5s focus/type 墙未活体复跑验证。

**不宣称**：产品性能回归、F701-a、全局闭合、人类活测、R17×P5 等值/回归、root 样本并入 P5、DOM-click 进入 KPI、V6+V7 合并。

**只读声明**：本节只读原始证据并只写 `test_reports/r17_rerun_v4_20261122/**`；未改样本/SUMMARY 原始字段、未启停栈、未触碰产品/public/current-note/dev-77/共享面/Cherry。

---

# V8 追加（oracle **v4b** + F1 preBusy 修复 + completed 桶；prompt **parallel_v4**）——`R17_ROOT_N21V8`

> 角色：独立比较叶 **CMP4**（只读证据 + 只写 V4 测试域报告；不自审、不采样、不启停栈）。
> 输入：`runs/R17_ROOT_N21V8/{samples.jsonl(34),SUMMARY.json,REPORT.md,N21V8_FAILURE_CLASSES.md,RECOMPUTE_V8.json}`；`runs/R17_F1_SMOKE8/**` + `F1_SMOKE8.md`；`runs/P0_SMOKE_V8/**`；F1 改动 `cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts` + `.trae/documents/20261122_模块0_root_stop_preBusy_F1.md` + `_harness/f1_redfirst.json`；completed 桶 `CHANGES_COMPLETED_BUCKET_V8.md` + `_harness/redfirst_completed_v4.json`；早期 V6/V7 仅方法学对照（不合并）；P5-canon `test_reports/f701a/p5_20261121_final/REPORT.md`。
> 复算件：`_harness/cmp4_recompute_v8.{py,json}`（独立逐行复算）；契约：`COMPARISON_CONTRACT_V4.md` §4/§5/§6。
> 上方 V4/V6/V7 段**原文保留**；本节只追加 V8。**不宣称产品性能回归 / F701-a / 全局闭合 / 人类活测；跨 target 不判回归。**
> 元纪律（逐判定节点显式召回）：G0（Zero/lelouch，叶角色）→ popper-sword / popper-sword-coding（先布探针后判定；探测模式只产候选；红归因锚三件套）→ mdlt-machinery（rules-MDLT；hard；四值；run-scoped）。本叶单一只读闭合，无共享写面/装置窗口，未向下委派。
> 观测层与参照通道：**探针** = 逐行独立复算（重算 valid/桶/D_total/identity/max_node，不采信 stored valid 标志）；**参照通道** = `SUMMARY.json` + `RECOMPUTE_V8.json`（数值对账）+ `samples.jsonl` 逐字段（`terminal_reason`/`root_dom_no_flip`/`t_ui_basis`/`pre_stop_root_terminal_reason`）+ `P0_SMOKE_V8/samples` 与 `R17_F1_SMOKE8/samples`（F1 侧第二证据源）+ `EurekaAgentService.ts:1353-1397` 静态只读核验（sha256 对齐）。

## V8-0. 读入状态（显式）

- 四锚：本叶任务无独立 `spec/topology/tasks/checklist` 四件套（比较叶为只读一次性闭合）；冻结契约 `COMPARISON_CONTRACT_V4.md` 已全文读入（§0–§8），作等价判据源。
- 已读原文：`samples.jsonl`（34 行逐行）、`SUMMARY.json`、`RECOMPUTE_V8.json`、`REPORT.md`、`N21V8_FAILURE_CLASSES.md`、`F1_SMOKE8.md`、`f1_redfirst.json`、`CHANGES_COMPLETED_BUCKET_V8.md`、`redfirst_completed_v4.json`、P5-canon `REPORT.md`、`EurekaAgentService.ts:1352-1401`。
- 只读 + 只写 `test_reports/r17_rerun_v4_20261122/**`；未改样本/SUMMARY 原始字段、未启停栈、未触碰产品/public/current-note/dev-77/共享面/Cherry。

## V8-1. 独立复算 vs SUMMARY / RECOMPUTE_V8

方法：`valid = CONTRACT_V4 §5 谓词 ∩ ¬natural_completion`（completed 桶人类裁决：natural 不计 KPI）；nearest-rank（`rank=ceil(q/100*n)`，index=rank-1）；不采信 stored `valid` 标志，另以 §5 谓词逐行独立审计。

| 项 | 独立复算（CMP4） | `SUMMARY.json` | `RECOMPUTE_V8.json` | 差异 |
|---|---:|---:|---:|---|
| attempts | 34 | 34 (`count_attempted`) | 34 | 无 |
| valid_n | 11 | 11 | 11 | 无 |
| natural_completion_n | 5 | 5 | 5 | 无 |
| §5 谓词（含 natural 前）valid | 14 | — | — | 见 V8-3 |
| §5 谓词 vs valid 标志 mismatch | 0 | — | 0 | 无 |
| invalid_by_class（排除 natural） | 7 类共 18 | 8 类共 23（含 natural 5） | 7 类共 18 | 呈现口径（V8-D2） |
| p50 / p95 | 1068.5 / 2199.2 | 1068.5 / 2199.2 | 1068.5 / 2199.2 | 无 |
| min / max | 940.1 / 2199.2 | 940.1 / 2199.2 | 940.1 / 2199.2 | 无 |
| mean | **1280.272727** | 1280.3 | 1280.3 | **1 位小数呈现**（V8-D1） |
| identity n / max | 11 / 0.0 | 11 / 0.0 | 11 / 0.0 | 无（instrument_consistency，见 V8-D3） |
| max_node p50/p95/min/max | 10 / 12 / 10 / 12 | 10 / 12 / 10 / 12 | 10 / 12 / 10 / 12 | 无 |

- **D_total 11 值（ms，升序）**：940.1 / 941.7 / 962.0 / 966.6 / 1043.6 / 1068.5 / 1076.4 / 1452.5 / 1478.4 / 1954.0 / 2199.2（与 RECOMPUTE_V8 `D_total_values` **逐值一致**）。
- invalid 逐类（排除 natural）：`tree_short_model` 6、`injection_not_established` 5、`gate_not_reached` 2、`step_timeout:inject_prompt` 2、`pointer_not_real` 1、`injection_unconfirmed_after_submit` 1、`root_not_resolved` 1 —— 与 RECOMPUTE_V8 **逐类一致**。
- **唯一数值差异 = `mean` 呈现精度**（1280.2727 → 1280.3，1 位小数），与 V7-D1 同型，不影响任何判据。

## V8-2. F1 有效性核验（独立）

**探针**：对 34 样本逐条读 `invalid_class` / `terminal_reason` / `root_dom_no_flip` / `t_ui_basis` / `pre_stop_root_terminal_reason`；**参照通道**：`P0_SMOKE_V8/samples`（3）+ `R17_F1_SMOKE8/samples`（8，活体 smoke）+ `EurekaAgentService.ts` 静态（sha256 对齐）。**证据均为字段级，不采信叙述。**

| 指标 | V8 (N21V8) | V7 (N21V7) | 证据（样本字段） |
|---|---:|---:|---|
| `invalid(dom_flip_missing)` 计数 | **0** | **11** | V8 无任何样本 `invalid_class=="invalid(dom_flip_missing)"`；V7 = 11 |
| V7 细分 | — | **7 CDP 读超时 + 4 DOM succeeded（projection）** | `cmp3_attribution_probe.json.v7_dom_flip_missing_subdivision` = {`B_dom_read_timeout` 7, `B_dom_succeeded` 4} |
| 原始 `root_dom_no_flip=true` | 2 | — | 均为 **natural_completion**：S2-01 / S3-03（`terminal_reason=completed`，root 在 pause 前/时已自然完成）⇒ 非 B 类 flip 缺口 |
| interrupted 样本数（`terminal_reason="interrupted"`） | 11 | — | 全部为 valid 的 11 例 |
| interrupted 的 `t_ui_basis` 分布 | **{state:cancelled: 11}** | {state:cancelled: 6} | 11/11 `t_ui_basis="state:cancelled"`，`root_dom_no_flip=false`（全部 flip） |
| P0 smoke dom_flip_missing | 0 | — | `P0_SMOKE_V8`：3/3 real，0 flip gap |
| F1 smoke dom_flip_missing | 0 | — | `R17_F1_SMOKE8`：8 例，0 flip gap（F1_SMOKE8.md §2 亦记 0） |

**F1 改动独立核验（静态，只读）**：`EurekaAgentService.ts` 当前 sha256 = `4f45ce08492b45903782de622ad4ab634427a3a582c27f6eae52310f6fd62bc7`，与变更档「修后」一致；`preBusy` 采集块在 `1363-1368`（`getKernelBusySessionIdsCoalesced()` 于 `1365`），**先于** `interruptKernelSession`（`1371`），并经 `preBusyKernelIds: preBusy`（`1385`）传入 `finalizeHumanGlobalStop`；降级 `catch→null` 不伪造。红先证 `f1_redfirst.json`：RED `fix_criterion=false` + 反事实 `AssertionError`，GREEN `fix_criterion=true`，`pair_ok=true`。

**判读（候选，不作结论）**：V7 的 11 → V8 的 0 已**归零**；但归零**联合归因**于 (a) F1 preBusy 修复消除了 interrupted 会话的 B 类 root-record-missing flip，与 (b) 2 例原始 no-flip 属 natural_completion（root 已 completed，按人类裁决排除，非缺口）。**不能单独归因于 F1**（V8 人群构成含 5 例 natural，V7 A 类=0）。全部为 candidate，未做新注入/红先证（本叶只读）。

## V8-3. completed 桶核验（natural_completion）

| 项 | 结果 | 证据 |
|---|---|---|
| natural_completion_n | 5 | `natural_completion=true` 的 5 例 |
| cases | S1-01 / S1-03 / S1-05 / S2-01 / S3-03 | 逐例 `terminal_reason="completed"` |
| 是否 terminal=completed | **是（5/5）** | 5/5 `terminal_reason=="completed"` 且 `natural_completion==true` |
| 是否排除在 KPI 外 | **是** | 5/5 `valid=false`、`invalid_class="invalid(natural_completion)"` |
| 误把 interrupted 计入 natural？ | **否** | interrupted（`terminal_reason=="interrupted"`）11 例均 `natural_completion=false` |
| 误把 natural 计入 interrupted？ | **否** | 5 例 natural 均 `terminal_reason=="completed"` |
| 若不排除（仅 §5）valid | 14（=11+3） | S1-01/S1-03/S1-05 有 D_total；S2-01/S3-03 `D_total=null`（§5 本就不满足 `D_total is not None`） |
| 红先证 | green_n=5 / red_n=4 / all_ok=true | `_harness/redfirst_completed_v4.json` |

> 注：S1-01/S1-03/S1-05 虽 `t_ui_basis="state:cancelled"` 且有 D_total，但 `terminal_reason=="completed"` ⇒ 属自然完成，按裁决不计 KPI；S2-01/S3-03 `D_total=null` 且 `root_dom_no_flip=true`，同样是自然完成（非 flip 缺口）。**KPI 不含任何 natural；也不含任何 interrupted 被误记。**

## V8-4. 真实指针合规（全量 + valid）

| 统计域 | real | trusted_n≥2 | inAnchor | dom_click=false | pointer_not_real |
|---|---:|---:|---:|---:|---:|
| V8 全部 34 attempts | 32 | 17 | 17 | 32 | 1（S3-06，label 见 V8-D4） |
| **V8 11 valid（KPI）** | **11** | **11** | **11** | **11** | **0** |
| P0 真实指针 gate（3） | 3 | 2 | 2 | 3 | 0 |

- `pointer_mode=null` 的 2 例（S4-03/S4-04，inject step_timeout）为**未执行 pause 的非 KPI 行**，不进分布。
- S3-06：`pointer_mode=real`、`trusted_n=2`、`hit_inAnchor=true`，但 `t_stop=null` / `t_stop_from_trusted=false` / `D_total=null` ⇒ 不可用（其 `invalid_class=invalid(pointer_not_real)` 与 `hit_inAnchor=true` 字段**标签不一致**，见 V8-D4，仅候选）。
- **KPI 中来自 DOM click 的样本 = 0**（11/11 `dom_click_used=false`）。

## V8-5. budget 事实核对 + 算术投影（estimate，非结论）

**事实（冻结，取自 SUMMARY/RECOMPUTE_V8/REPORT）**：attempts **34**（cap 60）、segments **8**（cap 8；仅 7 段产 case，seg8 = `wall_budget_restart_reserve` 0 例）、wall **3031.7s / 3600s**、per-attempt ≈ **89.17s**。

**算术投影（仅 estimate，非结论、非可达性声称）**：

- KPI 有效率（valid / 非 natural attempts）= 11 / 29 = **0.3793（≈38%）**；整体 valid/attempt = 11/34 = **0.3235**。
- 若按 38%（并叠加 natural 开销 5/34）：21 valid 约需 **≈65 次尝试**（55.4 非 natural + natural 开销）；按整体 32%：亦 **≈65 次**。
- 估算 wall ≈ 65 × 89.17 ≈ **5796s（≈96.6 min）**。
- **撞预算校验**：60 次上限 × 0.3235 ≈ **19.4 valid（< 21）**；3600s / 89.17 ≈ **40.4 次 → ≈13.1 valid**。⇒ **在观测有效率下，21 valid 在 60 次 / 3600s 预算内不可达**（estimate）。

## V8-6. scope 对照（不是等值；不判回归）

| 臂 | target / 动作 / oracle | n valid | p50 | p95 | min | max |
|---|---|---:|---:|---:|---:|---:|
| R17(V8) root-stop | root / composer pause / root DOM flip（v4b） | 11 | 1068.5 | 2199.2 | 940.1 | 2199.2 |
| P5-canon child-stop（仅引用，dev-77 异栈） | busy child / terminate+confirm / child DOM flip | 21 | 207.3 | 258.6 | 156.6 | 488.3 |

**root/child 比值（CONTRACT_V4 §4 scope 量级，非回归）**：p50 **5.1544×** / p95 **8.5043×** / min 6.0032× / max 4.5038× / mean 5.8677×。
**判读**：p50、p95 均 **>2×** ⇒ 与「root D_total 预期为该栈 child 的 >2×」的 **scope 差异**一致；**非 <1.2×** ⇒ 无 target/oracle 混淆信号；**跨 target 不判回归**，比值不是改进/退化证据。
**C2（P5-canon vs P5-ss）**：`P5_SS_N21V4 valid_n=0`（34 attempts，全 invalid）⇒ **`cannot_compare`**；V8 root 样本**不并入** P5 分母。
**C3（公共分解 A_main/B_render/D_commit/D_DOM）**：V8 样本**无**这些字段 ⇒ **`no_data`**；禁跨 target 分解。
**C1（R17(V8) vs R17-hist）**：无同器械 root-stop 历史集（V6 顺序 prompt、V7 并行 prompt 但 F1 前 oracle、V4 修复前）⇒ **C1 缺失**（不成立为同量可比）。

## V8-7. 四值裁定（独立）

**`UNDECIDABLE(insufficient_valid_samples)`**

- 依据：`valid_n=11 < 21` 且**预算耗尽**（wall 3031.7s/3600s、segments 8/8、attempts 34，stop reason=`wall_budget` → seg8 `wall_budget_restart_reserve` 0 例）。
- **非 FAIL**：`product_anomaly_n=0`（`product_anomaly_cases=[]`）；23 个非 KPI 全属 step/model/observation/preflight/gate 类，无「器械成立的产品红」；FAIL 须「器械自检成立且逐环判据确实不满足且样本量足够判」——样本量不足。
- **非 BLOCKED**：preflight `ok=true`；`avail_start=13035.0MB`、`avail_min=8250.9MB ≥ 6144`；`RSS_peak=58.9MB ≤ 1024`；`cdp_pre_gate_fail=0`；真实指针 P0 gate ≥2/3（3/3 real、2/3 trusted+inAnchor）；停止原因是**预算**，非前置/资源/实例失败。
- **不是 PASS**：valid_n<21。
- `STALL`/`TIMEOUT` 仅过程态，已折叠（本批无 adapter timeout 类样本）。

## V8-8. 失败矩阵（观测分类，非产品结论）

| class | n | 细分 / 案例 | 关键证据 | 候选红锚 | 状态 |
|---|---:|---|---|---|---|
| `invalid(other:tree_short_model)` | 6 | 4 整轮未扇出（max_node=1：S2-04/S2-05/S3-04/S6-01）+ 2 部分扇出（S3-02 max6、S7-02 max2） | `max_node<10`、`reason=tree_short_model`；pause 未执行 | **R8** | candidate |
| `invalid(other:injection_not_established)` | 5 | S4-02 / S6-03 / S7-03 / S7-04 / S7-06 | `pointer_mode` null/real trusted0，注入未成立 | R7 类比 | candidate |
| `invalid(gate_not_reached)` | 2 | S3-05（max13）/ S5-01（max12） | `reason=gate_not_reached_while_busy`，树已建 gate 未到 | R10 | candidate |
| `invalid(other:step_timeout:inject_prompt)` | 2 | S4-03 / S4-04 | `pointer_mode=null trusted0`，inject_prompt 步骤超时 | R7 | candidate |
| `invalid(pointer_not_real)` / `hit_not_in_anchor` | 1 | S3-06 | `pointer_mode=real trusted2 inAnchor=true` 但 `t_stop=null/t_stop_from_trusted=false/D=null`；**标签(hit_not_in_anchor) 与字段(hit_inAnchor=true) 不一致** | 标签一致性 candidate | candidate |
| `invalid(other:injection_unconfirmed_after_submit)` | 1 | S4-01 | `submitted` 后注入未确认 | candidate | candidate |
| `invalid(other:root_not_resolved)` | 1 | S4-05 | root 会话未解析 | candidate | candidate |
| `invalid(natural_completion)` | 5 | S1-01/S1-03/S1-05/S2-01/S3-03 | `terminal_reason=completed`；`root_dom_no_flip=true` 2 例 | **n/a（裁决排除）** | excluded |
| **合计** | **23** | + valid 11 = 34 | — | — | — |

> 三件套证据结构见 `COMPARISON_MATRIX_V4.json → v8_root_n21.v8_failure_matrix`；**全部 candidate, not confirmed**（只读，未跑新注入/红先证）。**natural_completion 不是红锚**（人类裁决：不计 KPI、不算 DOM flip 缺口）。

## V8-9. 差异 / 未闭合 / 不宣称

**差异（不静默采信）**：
- **V8-D1** `D_total.mean` 独立 1280.272727 vs stored 1280.3（1 位小数呈现，无判据影响；同 V7-D1）。
- **V8-D2** `invalid_n` 口径：SUMMARY 23（含 natural 5）；RECOMPUTE/本叶 invalid_by_class 排除 natural=18。总数对平：11 valid + 18 其他 + 5 natural = 34。**呈现口径差异，非数值差异**。
- **V8-D3** `identity_ms` 为 `instrument_consistency(t_ui-t_stop)` 且**恒等式**（`D_total==t_ui-t_stop` ⇒ identity≡0），**非 CONTRACT §4 跨进程 identity**（无 `A_main/B_render`）；`≤2ms` 系平凡满足，不构成独立跨进程校验。
- **V8-D4** S3-06 `hit_inAnchor=true` 但 `invalid_reason=hit_not_in_anchor` / `invalid_class=invalid(pointer_not_real)`：标签与字段不一致（底层失效真实：`t_stop=null,D=null`）；候选，非 KPI 误分类。

**未闭合**：① V8 valid_n=11<21，分布不作 PASS/FAIL 裁决；② 跨进程 identity 不可得（无 A_main/B_render）；③ C1 缺失 / C2 `cannot_compare`（P5-ss valid_n=0）/ C3 `no_data`；④ 失败分类均 candidate，未做新注入/红先证；⑤ F1 运行时端到端未重跑（本叶只读；V8 归零为联合归因）；⑥ budget 投影为 estimate——观测有效率下 21 valid 在 60 次/3600s 内不可达。

**不宣称**：产品性能回归、F701-a、全局闭合、人类活测、R17×P5 等值/回归、root 样本并入 P5 分母、DOM-click 进入 KPI、V6/V7/V8 合并分布、F1 单独造成 dom_flip 归零。

**只读声明**：本节只读原始证据并只写 `test_reports/r17_rerun_v4_20261122/**`；未改样本/SUMMARY 原始字段、未启停栈、未触碰产品/public/current-note/dev-77/共享面/Cherry。

# V13 / SMOKE8H 追加（BLOCKED 核验 + flip55 效果 + completed 桶 + 真实指针 + scope）——`R17_ROOT_N21V13` + `R17_FLIP55_SMOKE8`（+ `R17_ROOT_N21V12`）

> 角色：独立比较叶 **CMP5**（只读证据 + 只写 V4 测试域报告；不自审、不采样、不启停栈）。
> 输入：`runs/R17_ROOT_N21V13/{samples.jsonl(15),SUMMARY.json,REPORT.md,RECOMPUTE_V13.json,resource-V13.jsonl}`；`runs/R17_FLIP55_SMOKE8/{samples.jsonl(8),SUMMARY.json,flip55_analysis.json}`；`runs/R17_ROOT_N21V12/{samples.jsonl(6),SUMMARY.json}` + `runs/_FLIP55_CTL/{supervision-n21v12.json,supervision-smoke8H.json,resource-n21v12.jsonl,resource-smoke8H.jsonl,BLOCKED-n21v12.flag}`；早期 V8/V7/V6 仅方法学；P5-canon `test_reports/f701a/p5_20261121_final/REPORT.md`。
> 复算件：`_cmp5/recompute_cmp5_v4.py` → `_cmp5/cmp5_recompute_v4.json`（**独立逐行复算，未复用 runner 的 recompute**）；契约：`COMPARISON_CONTRACT_V4.md` §4/§5/§6。
> 上方 V4/V6/V7/V8 段**原文保留**；本节只追加 V13/SMOKE8H。**不宣称产品性能回归 / F701-a / 全局闭合 / 人类活测；跨 target 不判回归；BLOCKED/UNDECIDABLE 不重写为 PASS/FAIL。**
> 元纪律（逐判定节点显式召回）：G0（Zero/lelouch，叶角色；上级显式指定叶，不升格）→ popper-sword / popper-sword-coding（先布探针后判定；探测只产候选；红归因锚三件套）→ mdlt-machinery（rules-MDLT；hard；四值；run-scoped）。单一只读闭合，无共享写面/装置窗口，未向下委派。

## V13-0. 读入状态（显式）

- 本叶无独立四锚（比较叶为只读一次性闭合）；冻结契约 `COMPARISON_CONTRACT_V4.md` 全文读入（§0–§8）作等价判据源。
- 已读原文：V13 `samples.jsonl`(15 行逐行)+`SUMMARY.json`+`REPORT.md`+`RECOMPUTE_V13.json`+`resource-V13.jsonl`；SMOKE8H `samples.jsonl`(8 行)+`SUMMARY.json`+`flip55_analysis.json`；V12 `samples.jsonl`(6 行)+`SUMMARY.json`；`supervision-{n21v12,smoke8H}.json`、`resource-{n21v12,smoke8H}.jsonl`、`BLOCKED-n21v12.flag`、`n21v12.runner.log`、`smoke8H.runner.log`；V13 `result.json`(S2-01/S2-06/S3-03)、V12 `S1-06/result.json`。
- 只读 + 只写 `test_reports/r17_rerun_v4_20261122/**`；未改样本/SUMMARY 原始字段、未启停栈、未触碰产品/public/current-note/dev-77/共享面/Cherry。

## V13-1. 独立复算 vs SUMMARY / RECOMPUTE

方法：`valid_kpi = CONTRACT_V4 §5 谓词 ∩ ¬natural_completion`；nearest-rank（`rank=ceil(q/100*n)`，index=rank-1）；不采信 stored `valid` 标志，另以 §5 谓词逐行独立审计。

| 项 | V13 独立复算 | V13 SUMMARY | SMOKE8H 独立复算 | SMOKE8H SUMMARY | 差异 |
|---|---:|---:|---:|---:|---|
| attempts | 15 | 15 | 8 | 8 | 无 |
| valid_n（KPI） | 5 | 5 | 4 | 4 | 无 |
| 严格 §5（含 natural 前） | 6 | — | 6 | — | 见 C5-D1 |
| natural_completion_n | 2 | 2 | 2 | 2 | 无 |
| D_total p50 | 869.4 | 869.4 | 874.7 | 874.7 | 无 |
| D_total p95 | 1385.5 | 1385.5 | 1118.0 | 1118.0 | 无 |
| D_total min / max | 739.9 / 1385.5 | 739.9 / 1385.5 | 816.1 / 1118.0 | 816.1 / 1118.0 | 无 |
| D_total mean | 934.9 | 934.9 | 936.3 | 936.3 | 无 |
| identity n / max | 5 / 0.0 | 5 / 0.0 | 4 / 0.0 | 4 / 0.0 | 无（恒等式，见 C5-D6） |
| max_node p50/p95/min/max | 10/12/10/12 | 10/12/10/12 | 10/11/10/11 | 10/11/10/11 | 无 |
| case_seconds n / p50 / p95 / min / max / mean | 8 / 44.4 / 111.8 / 40.0 / 111.8 / 64.0 | 同 | 8 / 41.5 / 80.6 / 2.5 / 80.6 / 50.3 | 同 | 无 |

- **V13 D_total 5 值（ms，升序）**：739.9 / 787.1 / 869.4 / 892.4 / 1385.5。
- **SMOKE8H D_total 4 值（ms，升序）**：816.1 / 874.7 / 936.5 / 1118.0。
- **V13 invalid（排除 natural）逐类**：`dom_flip_missing` 1、`other:stop_pilot_json_missing` 7；natural 2。合计 5+2+1+7=15。
- **SMOKE8H invalid（排除 natural）逐类**：`other:tree_short_model` 1、`other:preflight_failed:bridge_healthy` 1；natural 2。合计 4+2+2=8。
- **V13 与 RECOMPUTE_V13.json 对账**：attempts/valid/natural/D_total/identity/max_node/case_seconds/flip_wait **逐值一致**；RECOMPUTE 另记 `adapter_resource_avail_low_n=7`（与 C5-D5 同源）。
- **唯一口径差 = C5-D1**（§5 未编码 natural 排除 ⇒ 严格 §5 多计 natural 行）；应用契约头部排除后与 SUMMARY 全等。

## V13-2. BLOCKED 核验（resource_pressure；过程态，非产品红/绿）

| 批次 | run-level 值 | 资源证据 | 是否「持续」低于 6144 | 精确停手 | 3600s 是否耗尽 |
|---|---|---|---|---|---|
| **V13** | `BLOCKED(resource_pressure)` | 末段 pre-case gate：`avail=5970.1 < 6144`，**bounded wait 120012.5ms，13 次轮询全 < 6144**（6095.0→5970.1）；`blocked_case_id=S3-04` **从未注入**（无样本行） | **是**（13/13 连续、~120s） | 自身资源门停，非无界等待；另 7 例 adapter `status=BLOCKED reason=resource_avail_low`（注入前拦下） | **否**：wall 1181.0/3600s，attempts 15/60，segments 3/8 |
| **V12** | `BLOCKED(resource_pressure:avail_below_floor)`（**supervisor**） | `supervision-n21v12.json`：breach `avail_below_floor @ t=501.6s avail=6070.6`；`BLOCKED-n21v12.flag` 同值 | **否——单个 5s 轮询**（前序 6644.1→6458.7→6070.6 快速下坠，仅 1 个采样点低于底线） | `kill rc=0`，仅终止 runner 自身两个 PID（38828/54076）；`exit=killed_by_supervisor` | **否**：runner 454.6s / supervisor 502.4s，deadline 3900s |
| **SMOKE8H** | `NOT_TRIGGERED`（无资源停手） | supervisor `min_avail=6396.9`；无 sub-6144 采样 | 否 | — | 否（521.1s / deadline 1500s） |

- **区分**：`BLOCKED` = 前置/资源不满足、**被测路径未进入或未完成**，**不是**产品红/绿。V13 有 5 例 valid（进入了被测路径），但 run-level 停因是**资源前置**而非预算耗尽/观测失败 ⇒ 归 `BLOCKED` 而非 `UNDECIDABLE`。
- **修正**：「avail<6144 持续」**只对 V13 成立**；V12 是**单点越线即停**（C5-D3）。两者都无 blind retry、都未耗尽 3600s。

## V13-3. flip55 效果

| 指标 | V13 | SMOKE8H |
|---|---:|---:|
| `flip_late_rescued_n`（41s<t≤55s 救回） | **0** | **0** |
| `dom_succeeded_vs_interrupted_n`（DOM 成功但内核 interrupted，不算 stop） | **1**（S1-02） | **0** |
| 本批 `flip_wait > 41s` 观测 | **2**（S1-02 55062.9ms；S3-01 55735.7ms） | **0**（max 613.6ms） |
| 55s 窗对 valid 数的影响 | **无**：5 例 valid 的 flip_wait 最大仅 714.7ms（20.3–714.7ms），无一依赖 41–55s 区间 | **无**：全部 flip ≤ 613.6ms |

- 两例 >41s 观测**都不是 stop**：S1-02 是「55s watch 预算耗尽、DOM 已 succeeded 而内核 interrupted」⇒ 无论 41s 还是 55s 都**不是有效 stop**；S3-01 是 `terminal_reason=completed` 的 natural 桶。⇒ **55s 延长在本批未把任何样本救回为 valid**。
- **对照 41s 代次的说明**：本批无同批 41s 对照，判读仅依据 `flip_wait`/`flip_late_rescued` 字段（反事实，非 A/B）。历史 41s 代次（V7）曾 11 例 `no_terminal_dom_flip_observed`；本批同类仅 V13 1 例。
- `dom_succeeded_vs_interrupted` 明确**不等于 stop**，保持 invalid（frozen 谓词未受影响）。

## V13-4. completed 桶（natural_completion）

| 项 | V13 | SMOKE8H |
|---|---|---|
| natural_completion_n | 2（S1-01 / S3-01） | 2（S1-06 / S2-01） |
| 是否均 `terminal_reason=completed` | **是（2/2）** | **是（2/2）** |
| 是否排除 KPI | **是（2/2 `valid=false`、`invalid_class=invalid(natural_completion)`）** | **是（2/2）** |
| `succeeded` 被计为 stop？ | **否**（两批均无 `terminal_reason=="succeeded"` 行；`succeeded_without_stop_among_kpi=[]`） | **否** |

- 注意 V13 S1-01 虽 §5 机械满足且有 D_total=840.1，但 `terminal_reason=completed` ⇒ natural 桶，**不计 KPI**（C5-D1 的实证样本）。

## V13-5. 真实指针合规

| 统计域 | real | trusted_n≥2 | inAnchor | dom_click=false | pointer_not_real | pointer_mode=null |
|---|---:|---:|---:|---:|---:|---:|
| V13 全部 15 attempts | 8 | 8 | 8 | 8 | **0** | 7 |
| **V13 5 valid（KPI）** | **5** | **5** | **5** | **5** | **0** | 0 |
| SMOKE8H 全部 8 attempts | 8 | 6 | 6 | 8 | **0** | 0 |
| **SMOKE8H 4 valid（KPI）** | **4** | **4** | **4** | **4** | **0** | 0 |

- V13 的 7 个 `pointer_mode=null` = 7 例 `stop_pilot_json_missing`（adapter 资源 BLOCKED，未注入，非 KPI）。
- SMOKE8H 的 2 个 `trusted<2` = `tree_short_model` 与 `preflight_failed:bridge_healthy` 非注入行。
- **KPI 中来自 DOM click 的样本 = 0**（两批 valid 均 `dom_click_used=false`）。

## V13-6. scope 对照（不是等值；不判回归）

| 臂 | target / 动作 / oracle | n valid | p50 | p95 |
|---|---|---:|---:|---:|
| V13 root-stop | root / composer pause / root DOM flip | 5 | 869.4 | 1385.5 |
| SMOKE8H root-stop | 同上 | 4 | 874.7 | 1118.0 |
| P5-canon child-stop（仅引用，dev-77 异栈） | busy child / terminate+confirm / child DOM flip | 21 | 207.3 | 258.6 |

**root/child 比值（scope 量级，非回归）**：V13 p50 **4.1939×** / p95 **5.3577×**；SMOKE8H p50 **4.2195×** / p95 **4.3233×**。
**判读**：均 **>2×** ⇒ 与「root D_total 预期为该栈 child 的 >2×」scope 差异一致；**均非 <1.2×** ⇒ 无 target/oracle 混淆信号；**跨 target 不判回归**。
**C1**：缺失（无同器械 root-stop 历史集）。**C2**：`cannot_compare`（`P5_SS_N21V4` valid_n=0/34）。**C3**：`no_data`（无 A_main/B_render/D_commit/D_DOM 字段）。

## V13-7. 四值裁定（独立）

**V13 = `BLOCKED(resource_pressure)`**（非 PASS / 非 FAIL / 非 UNDECIDABLE）。

- **非 PASS**：valid_n=5 < 21。
- **非 FAIL**：`product_anomaly_n=0`；其余 invalid 全属 natural（裁决排除）/ flip 观测缺口（1）/ 资源 BLOCKED（7）；无「器械成立的产品红」。
- **非 UNDECIDABLE**：停因是**显式资源前置**（pre-case `avail=5970.1 < 6144`，bounded wait 后仍不足）+ 7 例 adapter `resource_avail_low`，**不是**预算耗尽/观测未发生。
- **为何不进 KPI 判定**：BLOCKED 表示被测路径未在资源前置下按目标规模完成；5 例 valid 仅作**观测分布**，**不构成 n≥21 的 PASS/FAIL 裁定**；BLOCKED 是过程态，不是产品结论。
- **SMOKE8H = `UNDECIDABLE(insufficient_valid_samples)`**（既有 SUMMARY 值；本叶复算一致；预算耗尽 8/8、2/2、515.5s）——非本次新裁定对象，仅记录。
- `STALL`/`TIMEOUT` 是过程态，已折叠四值之一，无第五值；adapter `rc` 不作产品结论。

## V13-8. 差异 / 未闭合 / 不宣称

**差异（不静默采信）**：
- **C5-D1** 契约 §5 未编码「`natural_completion` 排除」：严格 §5 得 V13=6 / SMOKE8H=6；应用契约头部/V8 裁决排除后 5 / 4 = SUMMARY。建议 §5 显式加 `natural_completion is not True`。
- **C5-D2** V12 `SUMMARY.verdict=null`（runner 未 finalize）；run-level BLOCKED 取自 `supervision-n21v12.json`+`BLOCKED-n21v12.flag`，**不得**把 SUMMARY 的 null 当产品结论。
- **C5-D3** 「avail<6144 持续」只对 V13 成立（13/13 连续、~120s）；V12 为**单点 5s 轮询越线即停**。
- **C5-D4** 双采样器差异：`avail_min` SUMMARY vs supervisor — V12 6141.4 vs 6070.6；SMOKE8H 6706.5 vs 6396.9。资源裁定以 supervisor 为准。
- **C5-D5** V13 7 例 `invalid(other:stop_pilot_json_missing)` 实为 adapter `status=BLOCKED reason=resource_avail_low`（V12 S1-06 同）——类标签掩盖资源因；候选标注问题，非产品。
- **C5-D6** `identity_ms=|D_total-(t_ui-t_stop)|` 恒等零（max abs 1.5e-4ms），是器械一致性，**非跨进程 identity**。
- **C5-D7** V13 `flip_wait_ms` max 55735.7 超出 55000 watch 预算 ~735ms（循环粒度），无判据影响。

**未闭合**：① V13/SMOKE8H valid_n 各 5/4 < 21，不作 PASS/FAIL 分布裁决；② V13 四值 = BLOCKED(resource_pressure) 为过程态；③ C1 缺失 / C2 `cannot_compare` / C3 `no_data`；④ 无跨进程 identity；⑤ dom_succeeded_vs_interrupted(1) 与 natural(2) 均排除 KPI，未做新注入/红先证（只读）；⑥ 无同批 41s 对照，flip55 效果为字段反事实判读。

**不宣称**：产品性能回归/改进、F701-a、全局闭合、人类活测、R17×P5 等值或比值即回归、root 样本并入 P5 分母、DOM-click 进入 KPI、BLOCKED/UNDECIDABLE 重写为 PASS/FAIL。

**只读声明**：本节只读原始证据并只写 `test_reports/r17_rerun_v4_20261122/**`；未改样本/SUMMARY 原始字段、未启停栈、未触碰产品/public/current-note/dev-77/共享面/Cherry。


---

# V14 追加：fresh userData + F1 + flip55 —— `R17_ROOT_N21V14` + `R17_FRESH_SMOKE8` + `P0_SMOKE_V14`（独立比较叶 CMP6）

> 追加时间：2026-11-23（CMP6 独立复核）。§0 至 V13 旧段**原文保留**，本节只追加。
> 角色：独立比较叶 CMP6（只读证据 + 测试域报告；非执行者、非自审）。执行者（leaf N runner）不自审；本复算不复用 runner 的 `RECOMPUTE_V14` 逻辑，由 `_cmp6/recompute_cmp6_v14.py` 直接从 `samples.jsonl` 逐行重算。
> 契约：`COMPARISON_CONTRACT_V4.md`（下称 CONTRACT_V4）。冻结规则：completed→natural 不计 KPI；succeeded 不算 stop。
> 写面：仅 `test_reports/r17_rerun_v4_20261122/**`；未改样本 / SUMMARY 原始字段；未启停栈；未触产品 / public / current-note / dev-77 / 共享面 / Cherry。
> **本节不作产品性能回归、F701-a、全局闭合、人类活测结论。**

## V14-0. 结论状态（一行式）

- **V14 = `UNDECIDABLE(insufficient_valid_samples)`** —— valid_n=9 < 21，预算耗尽（attempts=30/60、segments=8/8、wall=3277s/3600s）。**非 FAIL、非 BLOCKED**（见 §V14-7）。
- **FRESH_SMOKE8 = `UNDECIDABLE(insufficient_valid_samples)`** —— valid_n=3 < 21（smoke 预算 8 attempts / 2 segments），与 SUMMARY 一致。
- **P0_SMOKE_V14 = 真实指针 gate 通过** —— 2/3（CONTRACT_V4 §2 要求 ≥2/3）。

## V14-1. 独立复算 vs SUMMARY / RECOMPUTE_V14（直接从 samples 重算）

方法：`valid = gate5(§5 逐字段) AND not natural_completion`（completed→natural 不计 KPI，§0/§3）；分位数 nearest-rank（`rank=ceil(q/100*n)`，index=rank-1）。复算件：`_cmp6/recompute_cmp6_v14.json`。

| 指标 | CMP6 独立复算 | SUMMARY / RECOMPUTE_V14 | 差异 |
|---|---|---|---|
| attempts | 30 | 30 | 无 |
| valid_n（contract §5 + 排除 natural） | **9** | 9 | 无 |
| valid_n（仅机械 gate5，不排 natural） | 10 | —（口径注） | 见 C6-D1 |
| invalid_n | 21 | 21 | 无 |
| natural_completion_n | 2 | 2 | 无 |
| invalid_by_class | `{cdp_unstable:3, dom_flip_missing:1, gate_not_reached:3, natural_completion:2, other:injection_not_established:3, other:preflight_failed:bridge_healthy:2, other:tree_short_model:7}` | 同 | 无 |
| invalid_raw_by_reason | `{RuntimeError:cdp_unreachable: timed out:3, gate_not_reached_while_busy:3, injection_not_established:3, natural_completion:2, no_terminal_dom_flip_observed:1, preflight_failed:bridge_healthy:2, tree_short_model:7}` | 同 | 无 |
| D_total(ms) n=9 | p50=1164.8 p95=1731.4 min=868.1 max=1731.4 mean=**1228.87** | p50=1164.8 p95=1731.4 min=868.1 max=1731.4 mean=1228.9 | 仅四舍五入 |
| identity(ms) n=9 | p50=0.0 p95=0.0 max=0.0 min=0.0 | 0.0 | 无 |
| max_node(valid) n=9 | p50=10 p95=11 min=10 max=11 mean=10.33 | p50=10 p95=11 min=10 max=11 mean=10.3 | 仅四舍五入 |
| case_seconds（instrument wall, all attempts） | n=30 p50=49.618 p95=98.819 min=2.532 max=104.806 mean=56.76 | p50=49.6 p95=98.8 max=104.8 min=2.5 mean=56.8 | 仅四舍五入 |
| adapter_case_seconds（含 BLOCKED） | n=30 p50=50.657 p95=100.083 min=3.517 max=105.752 mean=57.84 | p50=50.7 p95=100.1 max=105.8 min=3.5 mean=57.8 | 仅四舍五入 |

smoke8（`R17_FRESH_SMOKE8`，8 attempts）：

| 指标 | CMP6 独立复算 | SUMMARY | 差异 |
|---|---|---|---|
| valid_n（排 natural） | **3** | 3 | 无 |
| valid_n（仅 gate5） | 6 | — | C6-D1（natural 3 条均满足机械门） |
| natural_completion_n | 3（terminal 全 completed） | 3 | 无 |
| invalid_by_class | `{natural_completion:3, other:tree_short_model:2}` | 同 | 无 |
| D_total n=3 | p50=947.0 p95=1005.4 min=901.5 max=1005.4 mean=951.3 | 同 | 无 |
| case_seconds | n=8 p50=77.816 p95=96.378 min=43.179 max=96.378 mean=70.12 | mean 70.1 | 仅四舍五入 |

P0_SMOKE_V14（3 attempts）：valid_n=2（tree_short 1）；D_total n=2 p50=696.2 p95=986.1；terminal 均 interrupted；真实指针 2/3 命中（`trusted_n=2`、`inAnchor=true`）。

## V14-2. 真实性 / 禁止拼接（独立核验）

- **新 batch**：`runs/R17_ROOT_N21V14/` 为独立 batch 目录，与 `R17_ROOT_N21V8/V13/V12/V7/V6` 并列，非复用。
- **fresh userData（时间戳晚于 V13）**：`_FRESH_V14/archive.json` = `2026-11-23T10:32:44` 归档旧 `userData-70 → userData-70.archived-20261123T103244`（150084 files / 2068.4MB，verified=true）；`_BOOT_V14/boot.json` ts=`2026-11-23T10:33:55`。V13 boot `_BOOT_N21V13/boot.json` ts=`2026-11-23T04:49:16`。⇒ V14 fresh 时间晚于 V13（10:32/10:33 > 04:49）。
- **samples 不含旧 case_id**：V14 30 条 `case_id` 与 `R17_ROOT_N21V8(34)` / `N21V13(15)` / `N21V12(6)` / `N21V7(30)` / `N21V6(32)` / `YIELD_SMOKE8` / `WINDOW_SMOKE8` / `FLIP55_SMOKE8` 的 **交集为空**（`overlap_with_hist = {}`）。
- **方法学标签（V14）**：`_BOOT_V14/boot.json.env_keys` 含 `R17_FLIP_WATCH_S=55`（flip55 生效；samples `flip_window_s=55.0`）；`model_binding_v14.json` = `deepseek:deepseek-flash`、`agent_model_bound=true`；F1 preBusy 修复的红先证件 `_harness/f1_redfirst.{RED-before-fix,GREEN-after-fix}.json`（2026-11-22 23:39）早于 V14 boot，V14 在其后执行。
- **不同栈事件不并入**：P5_SS（child-stop，valid_n=0）、V6/V7/V8/V13 一律**不并入** V14 分母或分布。

## V14-3. 真实指针合规（全量 + valid，CONTRACT_V4 §2/§5）

| 口径 | pointer_mode=real | trusted_n≥2 | inAnchor=true | dom_click_used=false | pointer_not_real |
|---|---:|---:|---:|---:|---:|
| V14 全量 (30) | 27/30（3 条 `pointer_mode=null`＝cdp_unstable，未到动作） | 12/30 | 12/30 | 27/30（其余 3 条为 null，非 DOM click） | **0** |
| V14 valid (9) | 9/9 | 9/9 | 9/9 | 9/9 | **0** |

- **KPI DOM click = 0**：`dom_click_used is True` 计数 V14=0/30、smoke=0/8、P0=0/3。
- **valid 全 interrupted**：V14 valid(9) `terminal_reason` 全 `interrupted`；smoke valid(3) 全 `interrupted`；P0 valid(2) 全 `interrupted`。
- `t_stop_from_trusted`：V14 12/30（＝trusted≥2 的 12 条），valid 9/9。

## V14-4. completed 桶（natural_completion，不计 KPI）

- V14 natural = **2**：`R17ROOTV4-S1-04-20261123T025851Z`、`R17ROOTV4-S1-05-20261123T030045Z`；两者 `terminal_reason=completed`。
- **均不在 valid 集**（`natural_in_valid_set=[]`），即 KPI 分布不含 completed。
- `S1-05` 机械字段全满足 gate5（`verdict=PASS`、real、trusted_n=2、inAnchor、terminal_count=1、max_node=10、D_total=2137.3、identity=0），若误并入会把 p95 从 1731.4 抬到 2137.3；按冻结规则**排除**。
- **succeeded 未计**：`dom_succeeded_vs_interrupted_n=0`（V14/smoke/P0 全 0）；valid 集无 `succeeded` terminal；natural(completed) 单独成桶，不进入 stop KPI。

## V14-5. 失败分类 + 证据 + 红锚/candidate

计数（V14 21 invalid）来自 samples 独立复算；证据文件路径均存在（`evidence_exists=true`）。"红锚"指已有两跑制红先证件；"**candidate**"指仅观测候选，**不作产品结论**（popper-sword 探测模式纪律）。

| 类 | n | 证据（case / 字段） | 红锚 / candidate |
|---|---:|---|---|
| tree_short_model | 7 | `invalid_reason=tree_short_model`，`tree_short=true`，`max_node∈{1,2,5}`（如 S2-02 max_node=2、S2-05 max_node=1）；树长未达 `max_node≥10` | **candidate**（`_harness/redfirst_tree_v4.json` 仅证分类器语句，不证产品根因） |
| gate_not_reached | 3 | `gate_not_reached_while_busy`，如 S2-03 `max_node=11`（树正常）但 busy-gate 未在窗口内达成 | **candidate**（`redfirst_gate_v4.json` 证分类器 red/green） |
| cdp_unstable | 3 | `RuntimeError:cdp_unreachable: timed out`，如 S4-03 `pointer_mode=null` | **candidate**（`redfirst_timeout_v4.json` 证超时分类；CDP wedge 为器械/环境候选，非产品红） |
| injection_not_established | 3 | `injection_not_established`，如 S6-02 未建立注入 | **candidate**（`redfirst_inject_v4.json` 证注入阶段归因/不重发） |
| preflight_failed:bridge_healthy | 2 | `verdict=BLOCKED`、`reason=preflight_failed:bridge_healthy`，`trusted_n=0`（S1-02、S7-03；未进入动作） | **candidate**（case 级前置失败，运行级折叠见 §V14-7） |
| dom_flip_missing | 1 | S4-01：`terminal_reason=interrupted`、`terminal_count=1`、`trusted_n=2`、`inAnchor=true`、`max_node=10`，但 `D_total=null`、`root_dom_no_flip=true`、`flip_wait=25730.3ms` | **candidate**（DOM 投影未翻转；`redfirst_flip55_v4.json` 证窗口 41→55 与 late-flip 覆盖，非本次翻转缺失根因） |
| natural_completion | 2 | 见 §V14-4（completed 桶，非失败、不入 KPI） | — |

**最大瓶颈（独立判读，candidate）**：
- **单次有效性瓶颈 = `tree_short_model`（7/30 = 23.3%，占 21 invalid 的 33.3%）** —— 最大单一损失，属模型节点增长未达 `max_node≥10` 的产出型失效率（非产品红）。
- **吞吐瓶颈 = `cdp_unstable` / `post_case_cdp_unrecovered`** —— 8 段中 **5 段**（seg 3/4/5/6/8）以 `post_case_cdp_unrecovered` 提前终止；每段 case 数 `[6,6,1,3,1,4,6,3]` 合计 30，若每段达 cap 6 应为 48，**丢失 18 attempts**。`cdp_dead_segments_consecutive=1`（< 上限 3），每次经 bounded 重启后 `cdp_gate 2/2` 恢复（seg-3 用时 11 attempts/60.5s 方达成）。

**算术（21 valid 是否可达）**：
- 尝试上限：`segments≤8 × cap6 = 48`；全局 `max_attempts=60`。
- 观测有效率：`9/30 = 30.0%`；若把 natural 也按机械门计入 = `10/30 = 33.3%`。
- 48 × 30.0% ≈ **14.4（14）** valid；60 × 30.0% = **18.0（18）** valid。
- 达 21 valid 所需有效率：`21/48 = 43.75%`（48 上限）或 `21/60 = 35.0%`（60 上限）。
- **结论**：在观测 30% 有效率下，**即使 8×6=48 或 60 attempts 打满也到不了 21 valid**（14/18 < 21；含 natural 为 16/20 仍 < 21）。**21 valid 不可达，瓶颈是有效率（受 tree_short 产出损失 + CDP 提前止损双重压低），不是单纯 attempts 不够** —— 记为 candidate，不作产品回归结论。

## V14-6. scope（不判回归）

- R17 root-stop 与 P5 child-stop **非等值量**（CONTRACT_V4 §1/§3）；以下只作 scope 对照，**不构成任一方回归**。
- **root V14 vs P5-canon（`test_reports/f701a/p5_20261121_final/REPORT.md`，n=21, p50=207.3, p95=258.6, nearest-rank inclusive）**：
  - p50 比值 = `1164.8 / 207.3 = **5.62×**`
  - p95 比值 = `1731.4 / 258.6 = **6.70×**`
  - 均 **> 2×**，与 CONTRACT_V4 §4「root D_total 预期为该栈 child 的 >2×（scope 差异表现）」方向一致；**不得据此判回归**。
- **C1（R17 V4 vs R17-hist）**：V14 与历史 R17 同 target/同 pause/同 oracle，属同量；但 V14 为 fresh userData + F1 + flip55，分布变化归因于器械/环境差异而非产品（本叶不外推）。
- **C2（P5-canon vs P5-ss）= `cannot_compare`**：P5-ss（`runs/P5_SS_N21V4`）**valid_n=0**（attempts=34），无 same-stack child 分布，无法对照。
- **C3（公共分解 A_main/B_render/D_commit/D_DOM）**：V14 samples 无 A_main/B_render 字段，identity 为 instrument-consistency，**C3 = `no_data`**。

## V14-7. 四值裁定（独立）

**V14 = `UNDECIDABLE(insufficient_valid_samples)`**（valid_n=9 < 21，预算耗尽）。逐项排除：

- **非 PASS**：valid_n=9 < 21（CONTRACT_V4 §6）。
- **非 FAIL**：`product_anomaly_n=0`、`product_anomaly_cases=[]`；`dom_succeeded_vs_interrupted=0`、`flip_late_rescued=0`；无「器械自检成立且逐环判据确实不满足」的产品异常成立。FAIL 不成立。
- **非 BLOCKED（资源）**：`avail_min=7421.5MB` > 6144 floor；startup gate 10309.4MB ≥7500；restart mem gate 全部 ok（`restart_skipped_low_mem_n=0`）；`RSS peak=58.8MB` ≤1024。资源未持续触发阻塞。
- **非 BLOCKED（CDP）——已核对 `cdp_unstable=3` 与重启**：cdp 失败为 **3 条 case 级 invalid**，`cdp_dead_segments_consecutive=1`（< 上限 3）；每次 `post_case_cdp_unrecovered` 后 bounded 重启且 `cdp_gate 2/2` 恢复（seg-3 经 11 attempts/60.5s 恢复）；**非 persistent CDP failure** ⇒ 不升格为运行级 BLOCKED。
- **非 BLOCKED（bridge）**：`preflight_failed:bridge_healthy` 2 条为 **case 级 BLOCKED 样本**（未进入动作，`trusted_n=0`），非运行级前置失败；运行级仍产出 9 valid 观测 ⇒ 折叠入 UNDECIDABLE（valid_n<21）。
- `STALL`/`TIMEOUT` 是过程态，折叠入四值，无第五值；adapter `rc` 仅诊断，不作产品结论。

**FRESH_SMOKE8 = `UNDECIDABLE(insufficient_valid_samples)`**（valid_n=3 < 21；smoke 预算 8/2，属探路而非 n21 PASS/FAIL 判定）。

## V14-8. 差异 / 未闭合 / 不宣称

**差异（口径澄清，not SUMMARY 错）**：
- **C6-D1**：机械 gate5 单算 V14=10/30、smoke=6/8（natural 样本满足机械门）；冻结契约「completed→natural 不计 KPI」要求排除 → 9/3，与 SUMMARY 一致。**非缺陷**。
- **C6-D2**：`identity_ms` 为 `|D_total-(t_ui-t_stop)|` instrument-consistency（max 0），**非跨进程 identity**（samples 无 A_main/B_render）；不得声称跨进程 identity 成立。
- **C6-D3**：仅四舍五入差（mean 1228.9 vs 1228.87；case_seconds p50 49.6 vs 49.618）。

**未闭合**：
- valid_n=9 < 21 ⇒ 不作 PASS/FAIL 分布定论。
- 跨进程 identity 未建立（C6-D2）；C3 公共分解 `no_data`。
- C2 `cannot_compare`（P5-ss valid_n=0）。
- 失败分类（tree_short/gate/cdp/injection/bridge/dom_flip）为 **candidate**，红锚仅在分类器/器械层面成立，产品根因未闭合。
- F1 proBusy / flip55 为红先证 + 方法学对照，未在运行 build 中独立反证（artifact 级证据）。

**不宣称**：产品性能回归/改进、F701-a 声明、全局闭合、人类活测结论；R17×P5 等值/比值作回归；root 样本并入 P5 分母；DOM-click 进 KPI；BLOCKED/UNDECIDABLE 写成 PASS/FAIL。

**只读边界**：本叶只读原始证据、只写 `test_reports/r17_rerun_v4_20261122/**`；未改样本/SUMMARY 原始字段；未启停栈；未触产品/public/current-note/dev-77/共享面/Cherry。

**自审声明**：本复算由独立比较叶 CMP6 直接从 `samples.jsonl` 重算（`_cmp6/recompute_cmp6_v14.py` → `_cmp6/cmp6_recompute_v14.json`），不复用 runner 的 `RECOMPUTE_V14` 逻辑；结论不外推、不越级宣称闭合。


# V15 追加：YIELD3 定点修后 n21 + smoke8 —— `R17_ROOT_N21V15` + `R17_YIELD3_SMOKE8`（独立比较叶 CMP7）

> 追加时间：2026-11-23（CMP7 独立复核）。§0 至 V14 旧段**原文保留**，本节只追加。
> 角色：独立比较叶 CMP7（只读证据 + 测试域报告；非执行者、非自审）。本复算不复用 runner 的聚合逻辑，由 `_cmp7/recompute_cmp7_v15.py` 直接从 `samples.jsonl` 逐行重算；tree 核验由 `_cmp7/recompute_cmp7_tree_probe.py` 只读 `truth_eureka.db`。
> 契约：`COMPARISON_CONTRACT_V4.md`（下称 CONTRACT_V4）。冻结规则：completed→natural 不计 KPI；succeeded 不算 stop；root-stop 不设 `<300ms` 门。
> 写面：仅 `test_reports/r17_rerun_v4_20261122/**`；未改样本 / SUMMARY 原始字段；未启停栈；未采样；未触产品 / public / current-note / dev-77 / 共享面 / Cherry。
> **本节不作产品性能回归、F701-a、全局闭合、人类活测结论。**
> popper-sword 纪律：失败分类与 kernel/tree 归因均为**观测候选（candidate）**，不作产品红绿结论；`rc` 仅诊断。

## V15-0. 结论状态（一行式）

- **V15 = `UNDECIDABLE(insufficient_valid_samples)`** —— valid_n=4 < 21，预算耗尽（attempts=29/60、segments=8/8、wall=1650.4s/3600s）。**非 FAIL（product_anomaly=0）、非运行级 BLOCKED**（见 §V15-7 的独立裁定）。
- **YIELD3_SMOKE8 = `UNDECIDABLE(insufficient_valid_samples)`** —— valid_n=3 < 21（smoke 预算 8 attempts / 2 segments），与 SUMMARY 一致。

## V15-1. 独立复算 vs SUMMARY（直接从 samples 重算）

方法：`valid = gate5(CONTRACT_V4 §5 逐字段) AND not natural_completion`；分位数 nearest-rank（`rank=ceil(q/100*n)`，index=rank-1）。复算件：`_cmp7/cmp7_recompute_v15.json`。**不信任样本内 `valid` 字段**，由原始字段重导。

| 指标 | CMP7 独立复算 | SUMMARY | 差异 |
|---|---|---|---|
| attempts | 29 | 29 | 无 |
| valid_n（§5 + 排除 natural） | **4** | 4 | 无 |
| valid_n（仅机械 gate5） | 4 | —（本批 natural=0，两口径相同） | 无 |
| invalid_n | 25 | 25 | 无 |
| natural_completion_n | 0 | 0 | 无 |
| invalid_by_class | `{cdp_unstable:3, other:preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent:11, other:preflight_failed:kernel_api_200,port_owner_consistent:6, other:stop_pilot_json_missing:2, other:tree_short_model:3}` | 同 | 无 |
| invalid_raw_by_reason | `{RuntimeError:cdp_unreachable: timed out:2, ws_unreachable_pre_case:1, preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent:11, preflight_failed:kernel_api_200,port_owner_consistent:6, stop_pilot_json_missing:2, tree_short_model:3}` | 同 | 无 |
| D_total(ms) n=4 | p50=1086.2 p95=1503.7 min=809.3 max=1503.7 mean=**1145.175** | p50=1086.2 p95=1503.7 min=809.3 max=1503.7 mean=1145.2 | 仅四舍五入（C7-D2） |
| identity(ms) n=4 | p50=0.0 p95=0.0 max=0.0 min=0.0 | 0.0 | 无（instrument_consistency，见 C7-D1） |
| max_node(valid) n=4 | p50=10 p95=13 min=10 max=13 mean=10.75 | p50=10 p95=13 min=10 max=13 mean=10.8 | 仅四舍五入 |
| case_seconds（instrument wall, all attempts） | n=26 p50=3.666 p95=83.74 min=2.578 max=88.928 mean=20.3335 | p50=3.7 p95=83.7 min=2.6 max=88.9 mean=20.3 | 仅四舍五入 |
| tree_short_n | 3（rate 3/29=0.1034） | 3（0.103） | 无 |

smoke8（`R17_YIELD3_SMOKE8`，8 attempts）：

| 指标 | CMP7 独立复算 | SUMMARY | 差异 |
|---|---|---|---|
| valid_n（排 natural） | **3** | 3 | 无 |
| invalid_n | 5 | 5 | 无 |
| natural_completion_n | 1（S1-05，terminal=completed） | 1 | 无 |
| invalid_by_class | `{dom_flip_missing:1, natural_completion:1, other:preflight_failed:bridge_healthy:1, other:tree_short_model:2}` | 同 | 无 |
| D_total n=3 | p50=1250.6 p95=1678.9 min=957.2 max=1678.9 mean=1295.5667 | p50=1250.6 p95=1678.9 min=957.2 max=1678.9 mean=1295.6 | 仅四舍五入 |
| max_node n=3 | p50=10 max=10 | p50=10 max=10 | 无 |
| case_seconds | n=8 p50=46.151 p95=102.037 min=4.66 max=102.037 mean=62.6031 | p50=46.2 p95=102.0 min=4.7 max=102.0 mean=62.6 | 仅四舍五入 |
| tree_short_n | 2（rate 0.25） | 2（0.25） | 无 |

**结论**：V15 与 smoke8 的逐字段复算与 SUMMARY **一致**，差异仅四舍五入级（C7-D2）。

## V15-2. 真实性 / 禁止拼接（独立核验）

- **新 batch**：`runs/R17_ROOT_N21V15/` 为独立 batch 目录，与 `R17_ROOT_N21V14/V13/V12/V8/V7/V6` 并列，非复用。
- **case_id 与历史批零交集**（`_cmp7/recompute_cmp7_v15.py` 逐批取样本 id 求交）：V15 29 条 case_id 与 `R17_ROOT_N21V14(30)` / `N21V13(15)` / `N21V8(34)` / `N21V12(6)` / `N21V7(30)` / `N21V6(32)` 交集均 **0**；与 `R17_YIELD3_SMOKE8` 交集 **0**。⇒ **未拼旧样本**。
- **早期 abort 目录不并入**：`_BLOCKED_N21V15_resourcepressure_*`（startup mem gate）与 `_ABORTED_N21V15_*`（fix 前回归 / kerneldied）为 V15 之前的废弃 launch，按 YIELD3_FINAL §5 **不计入** V15 结果；V15 只以 `runs/R17_ROOT_N21V15/{samples.jsonl,SUMMARY.json,REPORT.md}` 为准。
- **不同栈事件不并入**：P5_SS（child-stop）、V6…V14 一律不并入 V15 分母或分布。

## V15-3. 真实指针合规（全量 + valid，CONTRACT_V4 §2/§5）

| 口径 | pointer_mode=real | trusted_n≥2 | inAnchor=true | dom_click_used=false | dom_click_used=true | pointer_null |
|---|---:|---:|---:|---:|---:|---:|
| V15 全量 (29) | 24/29（余 5 条 `pointer_mode=null`＝cdp_unstable×3 + stop_pilot_json_missing×2，未到动作） | 4/29 | 4/29 | 24/29 | **0** | 5 |
| V15 valid (4) | 4/4 | 4/4 | 4/4 | 4/4 | **0** | 0 |

- **KPI DOM click = 0**：`dom_click_used is True` 计数 V15=0/29、smoke=0/8。`element.click()` 未进入 KPI。
- **valid 全 interrupted**：V15 valid(4) `terminal_reason` 全 `interrupted`（S1-01 / S1-03 / S4-01 / S6-01）；smoke valid(3) 全 `interrupted`。
- `t_stop_from_trusted`：V15 4/29（＝trusted≥2 的 4 条，即 valid 集），valid 4/4。smoke 5/8，valid 3/3。

## V15-4. completed 桶（natural_completion，不计 KPI）

- **V15 natural = 0**：`natural_completion_cases=[]`，即 V15 **无 completed 混入 KPI**（与 smoke 不同）。
- **V15 succeeded 未计**：`dom_succeeded_vs_interrupted_n=0`；4 条 valid 无 `succeeded` terminal。
- **smoke natural = 1**：`R17ROOTV4-S1-05-20261123T043637Z`（`terminal_reason=completed`），**不在 valid 集**，单独成桶、不入 KPI。
- **smoke succeeded 未计**：`R17ROOTV4-S1-03-20261123T043355Z` 为 `dom_succeeded_vs_interrupted=true`（非 stop），按冻结规则**不计入 valid**（其 valid=false，`invalid(dom_flip_missing)`）。

## V15-5. 失败分类 + 证据（kernel 死亡核验 / tree_short 核验，均 candidate）

计数来自 V15 samples 独立复算（25 invalid）。"**candidate**"＝仅观测候选，**不作产品结论**。

### V15-5a. kernel 死亡核验（17 = 11 + 6）

- **计数闭环**：`preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent` = **11**（seg3 S3-01..06 + seg5 S5-02..06）+ …`kernel_api_200,port_owner_consistent` = **6**（seg8 S8-01..06）= **17**（占 29 attempts 的 58.6%）。
- **"readiness 后失联"在每段复现**：受影响段 = **seg3 / seg5 / seg8**。三段 `segments.jsonl.restart.readiness_checks` 均 `kernel_health_200_ready=true` / `kernel_session_200=true`；其**首个 case** 的 `run/stop_pilot.json.checks` 即 `kernel_api_200=false`，如 S3-01：`kernel_api_200=false, bridge_healthy=false, port_owner_consistent=false`，且 `bridge.kernelChannel="down"`、`kernelBaseUrl=http://127.0.0.1:23342`。⇒ **每段都是"readiness 报健康 → 紧接首 case 报 kernel 非 200"**。
- **是进程死还是通道降级**：kernel 进程**未退出**（`kernel_r155f_70.log` 写到 13:29:13；sidecar `pid=47276` 13:28:21 仍在）；日志内 `WinError 10048`（套接字地址/端口已被占用）**18 次**、`EUREKA_SHARD_DOWN` **6 次**，位于 `event_port._get`。⇒ 观测事实是 **kernel 会话/shard 通道降级（端口复用冲突类）导致 API 非 200**，非进程崩溃。归因 candidate。
- **是否"2s 级"（C7-D3）**：**未能钉到 2s**。按段 `start_ts + restart.wall_s` 估 readiness 完成，再取首 case `progress.txt` 的 start 时刻，测得 readiness→首 case 间隔：seg3 ≈ **10s**、seg5 ≈ **8s**、seg8 ≈ **46s**（首 case 前还含 CDP pre-gate 2s×n 与 cache seed）。故"~2s 后死亡"为**粗粒度刻画**；可复现的不变量是"readiness 健康 → 紧接首 case kernel 检查失败"，**精确 2s 未被本地证据复现**。
- **过程态 vs 产品红**：17 例均为 **case 级前置失败（各样本 verdict=BLOCKED，未进入动作，trusted_n=0，target_session=null）**；`product_anomaly_n=0`。kernel shard/port 冲突属**运行时/环境候选**，**不是 R17 停止时延意义下的产品红**（过程态不压成产品绿/红）。

### V15-5b. tree_short 核验（3；YIELD3 "root 4 / child 2" 是否在 V15 成立）

用 `_cmp7/recompute_cmp7_tree_probe.py` 只读 `truth_eureka.db`（event 源：`message.assistant` + `tool.call{name:"task"}`），按 root_kernel session 还原首轮 fanout：

| case | kernel root | root 首轮 task 调用 | 子会话数 | 子首轮 task 调用 | 孙会话数 | root terminal | DOM max_node | gate 归因 |
|---|---|---:|---:|---|---:|---|---|---|
| S1-04 | `null`（root_k_pending） | —（未映射，不可观测） | — | — | — | — | 1 | root_k_pending（dom_error=0） |
| S1-05 | `ses_lodz…` | **4**（total 4） | **4** | 每子 **2** | 每子 **2** | completed | 5 | read_layout TimeoutError @54.9s |
| S1-06 | `ses_otxz…` | **4**（total 4） | **4** | 每子 **2** | 每子 **2** | completed | 6 | read_layout TimeoutError ×2（40.9/61.3s） |

- **结论（candidate）**：**YIELD3 "root 首轮 4 task / child 2" 在 V15 成立**（root_first_turn_task_calls=[4,4]，child_first_turn_task_calls=[2×8]，`claim_root_4_holds=true`、`claim_child_2_holds=true`）。模型**确在 fanout**，非 no-fanout。
- **V15 tree_short 的机制（细化，C7-D4）**：**不是慢 spawn、也不是模型不 fanout**——两只可映射样本（S1-05/S1-06）的 **kernel 树已完整建出（root 4 → 子 4 → 孙 8 = 13 节点）且 root 已 completed**，DOM 却只到 5/6 并因 `read_layout TimeoutError`（dom_error）早退 ⇒ **DOM 读取滞后/早退**族；S1-04 为 **root_k 映射滞后（kernel 未映射）**。
- **慢 spawn 出现在 smoke 而非 V15**：smoke 两只 tree_short——S1-02 root 首轮 4 task 但 60s 内仅 **1** 个子会话落地（其子 0 孙）、S2-01 仅 **2** 个子会话落地（其一 0 孙、其一 3 孙）⇒ **smoke = 慢/部分 spawn**（与 YIELD3_FINAL §4 一致）。故 V15 与 smoke 的 tree_short 机制**不同**：V15=DOM 读滞后/root_k 滞后，smoke=慢 spawn。

### V15-5c. 其余类

| 类 | n | 证据（case / 字段） | 归因 |
|---|---:|---|---|
| cdp_unstable | 3 | `RuntimeError:cdp_unreachable: timed out`；S1-02 / S4-02 / S2-01（pointer_mode=null） | 器械/环境 candidate |
| stop_pilot_json_missing | 2 | S5-01 / S6-02：`run/stop_pilot.json` 缺失（无逐环证据） | 器械 candidate |
| tree_short_model | 3 | 见 V15-5b | 见 V15-5b |

### V15-5d. 瓶颈与产率算术（21 valid 是否可达）

- **单次损失主因 = kernel_api_200 死亡 17/29 = 58.6%**（远大于 cdp/tree_short/stop_pilot）。
- **非 kernel 有效率** = 4 / (29−17) = 4/12 = **33.3%**；**全量有效率** = 4/29 = **13.8%**。
- **尝试上限** = `segments≤8 × cap6 = 48`（全局 60 不可达）。
- 48 × 13.8% ≈ **6.6** valid；48 × 33.3% ≈ **16.0** valid；达 21 所需有效率 = `21/48 = 43.75%`。
- **结论（candidate）**：**在 V15 观测有效率下，21 valid 不可达**——即便把 kernel 死亡率当 100% 移除、仅保留观测到的 33.3% 非 kernel 有效率，48 attempts 也仅 ≈16 < 21；全量率下更只有 ≈6.6。
- **唯一下一步**：**稳定 kernel / subagent 运行时（跨段重启不复用降级 kernel）** —— YIELD3_FINAL §6 的同一判断：单一运行时退化症状同时解释 58.6% kernel 死亡与 smoke 的慢/无 child-spawn。**但据上算术：kernel 稳定本身在观测 33% 产出率下仍到不了 21，必须先稳定再重测基线；"稳定 kernel"是必要的第一步，不是充分条件**（不在此臆断可达 21）。

## V15-6. scope（不判回归）

- R17 root-stop 与 P5 child-stop **非等值量**（CONTRACT_V4 §1/§3）；以下只作 scope 对照，**不构成任一方回归**。
- **root V15 vs P5-canon（`test_reports/f701a/p5_20261121_final/REPORT.md`，n=21, p50=207.3, p95=258.6）**：
  - p50 比值 = `1086.2 / 207.3 = **5.24×**`
  - p95 比值 = `1503.7 / 258.6 = **5.81×**`
  - 均 **> 2×**，与 CONTRACT_V4 §4「root D_total 预期 > child 的 2×（scope 差异表现）」方向一致；**不得据此判回归**。
- **C1（R17 V4 vs R17-hist）**：同 target/同 pause/同 oracle，属同量；V15 分布受 kernel 死亡等环境因素影响，本叶只作 scope 对照、不外推。
- **C2（P5-canon vs P5-ss）= `cannot_compare`**：P5-ss（`runs/P5_SS_N21V4`）valid_n=0，无 same-stack child 分布。
- **C3（公共分解）= `no_data`**：V15 samples 无 A_main/B_render 字段，identity 为 instrument_consistency。

## V15-7. 四值裁定（独立）

**V15 = `UNDECIDABLE(insufficient_valid_samples)`**（valid_n=4 < 21，预算耗尽：attempts 29/60、segments 8/8、wall 1650s/3600s）。逐项：

- **非 PASS**：valid_n=4 < 21（CONTRACT_V4 §6）。
- **非 FAIL**：`product_anomaly_n=0`、`product_anomaly_cases=[]`；`dom_succeeded_vs_interrupted=0`、`flip_late_rescued=0`；无「器械自检成立且逐环判据确实不满足」的产品异常 ⇒ FAIL 不成立。
- **非 BLOCKED（资源）**：`avail_min=7259.9MB` > 6144；startup 12137.0MB ≥7500；restart mem gate 全 ok（`restart_skipped_low_mem_n=0`）；`RSS peak=60.7MB` ≤1024。
- **非 BLOCKED（CDP）**：`cdp_unstable=3` 为 case 级；`cdp_dead_segments_consecutive=2`（< 上限 3）；每段 bounded 重启后 `cdp_gate 2/2` 恢复 ⇒ 非 persistent CDP failure。
- **kernel 死亡是否构成运行级 BLOCKED？——独立裁定（本节关键）**：
  - **case 级**：17 条 kernel_api_200 失败样本**各自 verdict=BLOCKED 正确**（前置未满足、未进入动作，`trusted_n=0`、`target_session=null`）。
  - **运行级：判 `UNDECIDABLE`，非 `BLOCKED`。** 理由：CONTRACT_V4 §6 将 `BLOCKED` 定义为「前置/资源/实例/真实指针 gate 不满足，**未进入被测路径**」。本 run **已进入被测路径**——产出 4 valid + 25 其它 invalid 的**可观测分布**（4 valid 的 D_total 分布真实存在），并因 `valid_n<21 且 8/8 segments 耗尽` 落入 `UNDECIDABLE` 的定义。故运行级 BLOCKED 与契约字面不符。
  - **诚实边界（反向可辩护）**：kernel 死亡（58.6%）是**消耗段预算的主因**——3 段（3/5/8）因 kernel 死亡 0 valid，把 8 段预算耗尽。若读者把"反复的环境前置失败耗尽预算"视为运行级 BLOCKED，其**精神上可辩护**；但本叶按 CONTRACT_V4 §6 字面（BLOCKED=未进入被测路径）与 V14 先例（case 级 preflight 失败不升格运行级）取 **UNDECIDABLE**。两标签同为非 PASS/非 FAIL，故"未取得确认分布定论、需 kernel 稳定后重测"的边界结论**不受影响**。
- `STALL`/`TIMEOUT` 是过程态，折叠入四值，无第五值；adapter `rc` 仅诊断，不作产品结论。

**YIELD3_SMOKE8 = `UNDECIDABLE(insufficient_valid_samples)`**（valid_n=3 < 21；smoke 预算 8/2，属探路）。

## V15-8. 差异 / 未闭合 / 不宣称

**差异（口径澄清，not SUMMARY 错）**：
- **C7-D1**：`identity_ms` 为 `|D_total-(t_ui-t_stop)|` instrument-consistency（max 0），**非跨进程 identity**（无 A_main/B_render）；不得声称跨进程 identity 成立（承 C6-D2）。
- **C7-D2**：仅四舍五入差（D mean 1145.175 vs 1145.2；max_node mean 10.75 vs 10.8；case_seconds mean 20.3335 vs 20.3 / p50 3.666 vs 3.7）。
- **C7-D3**：`YIELD3_FINAL` 所述"kernel 每段 readiness 后 ~2s 死亡"**未能钉到 2s**；本地按段时刻测得间隔 ≈10s/8s/46s。可复现的是"readiness 健康 → 首 case kernel 非 200"，**2s 为粗粒度刻画**。
- **C7-D4**：V15 的 tree_short **不是慢 spawn**（两只可映射样本 kernel 树已完整 13 节点且 root completed，DOM 仅 5/6 因 read_layout 早退；S1-04 为 root_k_pending）；**慢/部分 spawn 仅见于 smoke**（1/4、2/4 子会话）。故 YIELD3 "V15 slow-growth" 措辞对 V15 **不精确**，应为"DOM 读滞后/root_k 滞后"。

**未闭合**：
- valid_n=4 < 21 ⇒ 不作 PASS/FAIL 分布定论。
- 跨进程 identity 未建立（C7-D1）；C3 `no_data`；C2 `cannot_compare`。
- **kernel shard/port 冲突（WinError 10048 / EUREKA_SHARD_DOWN）为运行时候选根因，未修、未反证**；它是本 run 的头号损失（58.6%）。
- tree_short 的 DOM 读滞后（read_layout TimeoutError）与 root_k 映射滞后为 candidate，产品根因未闭合。
- 产率算术显示：**即便 kernel 全稳，观测 33% 非 kernel 产出率仍不足 21**；需稳定后重测基线，未证明可达。

**不宣称**：产品性能回归/改进、F701-a 声明、全局闭合、人类活测结论；R17×P5 等值/比值作回归；root 样本并入 P5 分母；DOM-click 进 KPI；BLOCKED/UNDECIDABLE 写成 PASS/FAIL；kernel 死亡写成产品红。

**只读边界**：本叶只读原始证据（含只读 `truth_eureka.db` / kernel log），只写 `test_reports/r17_rerun_v4_20261122/**`；未改样本/SUMMARY 原始字段；未启停栈；未采样；未触产品/public/current-note/dev-77/共享面/Cherry。

**自审声明**：本复算由独立比较叶 CMP7 直接从 `samples.jsonl` 重算（`_cmp7/recompute_cmp7_v15.py` → `_cmp7/cmp7_recompute_v15.json`），tree 核验独立读 `truth_eureka.db`（`_cmp7/recompute_cmp7_tree_probe.py` → `_cmp7/cmp7_tree_probe_v15.json`），不复用 runner 聚合逻辑；结论不外推、不越级宣称闭合。


---

## V16 — R17_ROOT_N21V16 独立复算与核验（CMP8）

> 角色：独立比较叶 CMP8（只读证据 + 测试域报告；非执行者、非自审）。run = `runs/R17_ROOT_N21V16`。
> 复算件：`_cmp8/cmp8_recompute_v16.json`（脚本 `_cmp8/recompute_cmp8_v16.py`，直接读 `samples.jsonl` 逐行重算）。
> 输入 sha256：samples `0a128d20…c99fa`；segments `7e277e52…5c8f0b`；SUMMARY `5ae47aeb…b1ac2`。

### V16-1. 独立复算（vs SUMMARY）

| 项 | 独立复算 | SUMMARY | 一致 |
|---|---:|---:|---|
| attempts | 23 | 23 | ✅ |
| valid_n | 21 | 21 | ✅ |
| invalid_n | 2 (`invalid(dom_flip_missing)`×2 / `no_terminal_dom_flip_observed`×2) | 同 | ✅ |
| natural_completion_n | 0 `[]` | 0 `[]` | ✅ |
| dom_succeeded_vs_interrupted_n | 2（S1-06, S3-04） | 2 | ✅ |
| D_total n / p50 / p95 / min / max | 21 / 1179.6 / 1357.7 / 841.6 / 1358.4 | 同 | ✅ |
| D_total mean | 1175.1762 | 1175.2 | 四舍五入 |
| identity n / max | 21 / 0.0ms | 21 / 0.0ms | ✅ |
| max_node | 全 10（min=max=10） | 全 10 | ✅ |
| case_seconds(全 attempts) | n23 p50 43.113 / p95 98.385 / min 40.048 / max 99.118 / mean 47.6573 | 43.1 / 98.4 / 40.0 / 99.1 / 47.7 | 四舍五入 |

**实质差异 = 0**；仅 `D_total.mean` 与 `case_seconds` 为 1 位小数四舍五入。段：seg1 5/6、seg2 6/6、seg3 5/6、seg4 5/5(target_met)，合计 valid 21。

### V16-2. §5 逐样本核验

- 谓词 = `PASS + real + 非DOMclick + trusted≥2 + inAnchor + t_stop_from_trusted + terminal_count==1 + D_total非空 + max_node≥10 + identity≤2`。
- **valid 21 / 21 全通过；fail_count = 0（fails={}）**。
- valid 全 `terminal_reason=interrupted`；`t_ui_basis` 全 `state:cancelled`（root DOM flip），**不含 kernel/reveal**；`root_dom_state_at_flip=cancelled`；`target_terminal_basis=n/a(root arm)`；`pre_stop_root_terminal_reason=None`；`tree_short=false`。
- **口径注**：`identity_ms=0` 的 scope = `instrument_consistency(|D_total-(t_ui-t_stop)|)`，**非跨进程 identity**（无 A_main/B_render）。§5 数值 ≤2 成立，但不宣称跨进程 identity（承 C6-D2/C7-D1）。

### V16-3. 禁拼样本（case_id 交集）

| 对照 | case 数 | 与 V16 交集 |
|---|---:|---:|
| `_ARCHIVED_N21V16_blocked_resourcepressure_20261123T143549` | 11 | **0** |
| R17_ROOT_N21V15 | 29 | **0** |
| R17_ROOT_N21V14 | 30 | **0** |
| R17_ROOT_N21V13 | 15 | **0** |
| R17_ROOT_N21V12 / V8 / V7 / V6 / V4 | 6 / 34 / 30 / 32 / 39 | **0** |

归档首跑 = `BLOCKED(resource_pressure)`，valid_n=10，**未计入 V16 的 21**（V16 为全新干净 batch，23 个 case_id 全部独立）。`no_old_sample_merged=true`。

### V16-4. completed / succeeded

- `natural_completion_n=0`（root truth terminal reason==completed 的 pre-stop/观测终态为 0）→ 无 completed 混入 KPI。
- `dom_succeeded_vs_interrupted_n=2`（S1-06 / S3-04）= DOM 自然收束、非 stop；二者 invalid(dom_flip_missing)，**不计入 valid_n，不作 stop**。

### V16-5. 运行时修复有效性

| 项 | 结果 |
|---|---|
| `kernel_dropout_n` | **0** |
| 孤儿 shard reap | 批量起点 reaped 0（已清）；手工 pre-smoke reap **246**，`alive_after=[]`、`kept_n=0`（`_runtime/orphan_reap_manual.json`） |
| 核日志 10048 / SHARD_DOWN | **18 / 6（与诊断一致，未增）**；本 run 窗口 **0 新增**（最后一次 10048 在 L1437，尾部为 COLD 重试） |
| WinError 总数 | 28 → 40（+12），新增均为 **10053/10054（客户端断连）**，非 10048 |
| `event_port.py` 读面 | `_get`（L371）改走 `_get_pool().request(...)`（L383-385）；`_get_pool`（L355）实例化 `HttpKeepAlivePool`（L359）；`import threading`（L24）、`from http_keepalive import HttpKeepAlivePool`（L33）；`_get` 内 **无 urlopen** |
| sha256 | event_port = `7cf240e6…d38b3ec`（与变更档/红先证一致）；driver = `43d1bc3a…a47a9886`（一致） |
| public/ 契约 | **未改**：run 窗口内 public/ 改动文件=0；变更档 related_files 仅 modules/_harness/doc，不含 public/ |
| 红先证 | `_runtime/redfirst_runtime_v4.json` overall=PASS（RED 反事实断言 + GREEN 正向 + ast.parse） |

**结论**：读面复用机制生效，10048/SHARD_DOWN 在本 run 0 新增；产品 `event_port.py` 改动为模块内代码（非 public/ 契约）。

### V16-6. 真实指针

- V16：attempts **23**（valid 21）；`pointer_mode=real` **23/23**、`trusted_n≥2` **23/23**、`hit_inAnchor=true` **23/23**、`dom_click_used=false` **23/23**；**KPI DOM click = 0**。
- Smoke8：8 attempts，全 real（7/8 valid）。
- 注：**不是 27**；V16 实际 23、smoke 8，合计 31 全 real。

### V16-7. Scope 比值（不判回归）

| 量纲 | root(V16) | P5-canon | 比值 |
|---|---:|---:|---:|
| p50 | 1179.6 | 207.3 | **5.69×** |
| p95 | 1357.7 | 258.6 | **5.25×** |

>2× 预期成立；不触发 <1.2× 的 target/oracle 混淆排查。C2 = **cannot_compare**（P5 same-stack `P5_SS_N21V4` valid_n=0）。C3 = no_data（root 样本无 A_main/B_render）。比值仅 scope 对照，**不作回归**。

### V16-8. 四值裁定

**V16 = `PASS`**（valid_n=21≥21；21/21 满足 §5；拼接交集=0；natural=0 且 succeeded 未计）。非 UNDECIDABLE（无 valid 违反 §5、无拼接）、非 FAIL、非 BLOCKED（preflight ok，avail_min 8131.5MB>6144，CDP `cdp_dead_segments_consecutive=0`）。Smoke8 = UNDECIDABLE(7/8 探路)。

**差异**：C8-D1 identity scope（instrument-consistency 非跨进程）；C8-D2 仅四舍五入；C8-D3 真实指针=23 非 27；C8-D4 10048/6 为历史、WinError +12 全为 10053/10054。
**未闭合**：跨进程 identity 未建立；C2 cannot_compare / C3 no_data；kernel `COLD_TERMINAL_DUPLICATE` 另立支线；本叶只验机制、不宣称产品闭合。
**不宣称**：产品回归/改进、F701-a、全局闭合、人类活测；R17==P5 / 比值作回归；root 样本入 P5 分母；DOM-click 入 KPI。
