# -*- coding: utf-8 -*-
"""CMP7 append: write V15 section to COMPARISON_REPORT_V4.md + COMPARISON_MATRIX_V4.md
and v15_* keys into COMPARISON_MATRIX_V4.json. Old sections preserved verbatim.
Writes only test_reports/r17_rerun_v4_20261122/**.
"""
import json, os

ROOT = r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122"
REPORT = os.path.join(ROOT, "COMPARISON_REPORT_V4.md")
MATRIX = os.path.join(ROOT, "COMPARISON_MATRIX_V4.md")
MATRIX_JSON = os.path.join(ROOT, "COMPARISON_MATRIX_V4.json")

# idempotency guard: do not double-append
GUARD = "# V15 追加："

SECTION = r'''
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
'''


def append_md(path):
    txt = open(path, encoding="utf-8").read()
    if GUARD in txt:
        print("SKIP (already appended):", path)
        return False
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n" + SECTION)
    print("APPENDED:", path)
    return True


def update_json():
    d = json.load(open(MATRIX_JSON, encoding="utf-8"))
    if "v15_role" in d:
        print("SKIP json (already present)")
        return
    d["v15_role"] = "independent comparison leaf CMP7 (read-only recompute + test-domain report; not executor, not self-review)"
    d["v15_appended_at"] = "2026-11-23"
    d["v15_run_dir"] = r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R17_ROOT_N21V15"
    d["v15_smoke_dir"] = r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R17_YIELD3_SMOKE8"
    d["v15_recompute_artifact"] = r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122\_cmp7\cmp7_recompute_v15.json"
    d["v15_tree_probe_artifact"] = r"D:\eureka_agent\test_reports\r17_rerun_v4_20261122\_cmp7\cmp7_tree_probe_v15.json"
    d["v15_method"] = "valid = gate5(CONTRACT_V4 5 fields) AND not natural_completion; percentile=nearest-rank; recomputed directly from samples.jsonl (does not reuse runner aggregate); tree probe reads truth_eureka.db events"
    d["v15_authenticity"] = {
        "new_batch": "runs/R17_ROOT_N21V15 (distinct; no reuse of V6/V7/V8/V12/V13/V14)",
        "case_id_overlap_with_hist": {"V14": 0, "V13": 0, "V8": 0, "V12": 0, "V7": 0, "V6": 0},
        "smoke_vs_v15_intersect": 0,
        "no_old_sample_merged": True,
        "excluded_aborted_dirs": ["_BLOCKED_N21V15_resourcepressure_*", "_ABORTED_N21V15_*"],
    }
    d["v15_recompute_vs_summary"] = {
        "v15": {"attempts": 29, "valid_n": 4, "invalid_n": 25, "natural_completion_n": 0,
                "valid_n_gate5_only": 4,
                "invalid_by_class": {"invalid(cdp_unstable)": 3,
                                     "invalid(other:preflight_failed:kernel_api_200,bridge_healthy,port_owner_consistent)": 11,
                                     "invalid(other:preflight_failed:kernel_api_200,port_owner_consistent)": 6,
                                     "invalid(other:stop_pilot_json_missing)": 2,
                                     "invalid(other:tree_short_model)": 3},
                "D_total_ms": {"n": 4, "p50": 1086.2, "p95": 1503.7, "min": 809.3, "max": 1503.7, "mean": 1145.175},
                "identity_ms": {"n": 4, "p50": 0.0, "p95": 0.0, "min": 0.0, "max": 0.0},
                "max_node_ms": {"n": 4, "p50": 10.0, "p95": 13.0, "min": 10.0, "max": 13.0, "mean": 10.75},
                "tree_short_n": 3},
        "smoke": {"attempts": 8, "valid_n": 3, "invalid_n": 5, "natural_completion_n": 1,
                  "natural_completion_cases": ["R17ROOTV4-S1-05-20261123T043637Z"],
                  "D_total_ms": {"n": 3, "p50": 1250.6, "p95": 1678.9, "min": 957.2, "max": 1678.9, "mean": 1295.5667},
                  "tree_short_n": 2},
        "discrepancies": "none beyond rounding (C7-D2)",
    }
    d["v15_real_pointer"] = {
        "kpi_dom_click_count": 0,
        "all_attempts": {"n": 29, "pointer_real": 24, "trusted_ge2": 4, "in_anchor": 4,
                         "dom_click_false": 24, "dom_click_true": 0, "pointer_null": 5,
                         "note": "5 null = cdp_unstable 3 + stop_pilot_json_missing 2"},
        "valid": {"n": 4, "pointer_real": 4, "trusted_ge2": 4, "in_anchor": 4,
                  "dom_click_false": 4, "dom_click_true": 0, "pointer_not_real": 0},
        "valid_all_interrupted": True,
        "valid_case_ids": ["R17ROOTV4-S1-01-20261123T050425Z", "R17ROOTV4-S1-03-20261123T050558Z",
                           "R17ROOTV4-S1-04-20261123T051630Z", "R17ROOTV4-S1-06-20261123T052230Z"],
    }
    d["v15_completed_bucket"] = {
        "v15_natural_n": 0, "v15_natural_in_valid_set": [], "v15_completed_in_kpi": False,
        "v15_dom_succeeded_vs_interrupted_n": 0, "v15_succeeded_counted_as_stop": False,
        "smoke_natural_n": 1, "smoke_natural_cases": ["R17ROOTV4-S1-05-20261123T043637Z"],
        "smoke_dom_succeeded_vs_interrupted_n": 1,
    }
    d["v15_kernel_death"] = {
        "count_kernel_api_200": 17,
        "split": {"with_bridge_healthy": 11, "without_bridge_healthy": 6},
        "rate": 0.586,
        "affected_segments": [3, 5, 8],
        "readiness_was_healthy_before_failure": True,
        "kernel_process_exited": False,
        "evidence": "segments.jsonl readiness_checks.kernel_health_200_ready=true for all 8 segments; first case stop_pilot.checks.kernel_api_200=false; bridge.kernelChannel=down; kernel_r155f_70.log WinError 10048 x18 + EUREKA_SHARD_DOWN x6 in event_port._get",
        "timing_2s_claim": "NOT pinned to 2s; measured readiness->first-case-start gap ~10s/8s/46s (seg3/5/8); invariant = readiness-healthy -> first-case kernel non-200",
        "process_vs_product": "case-level precondition failure (each verdict=BLOCKED, trusted_n=0, target_session=null); product_anomaly_n=0; NOT a product red",
        "root_cause": "candidate: kernel shard/port contention (address-in-use); runtime/env, not harness tree/cdp/injection",
    }
    d["v15_tree_short"] = {
        "n": 3,
        "root_first_turn_task_calls_observed": [4, 4],
        "child_first_turn_task_calls_observed": [2, 2, 2, 2, 2, 2, 2, 2],
        "claim_root_4_holds_v15": True,
        "claim_child_2_holds_v15": True,
        "s1_04": "root_k_pending (kernel unmapped; DOM max_node=1, dom_error=0)",
        "s1_05": "kernel tree fully built (13 nodes), root completed; DOM max_node=5; read_layout TimeoutError @54.9s",
        "s1_06": "kernel tree fully built (13 nodes), root completed; DOM max_node=6; read_layout TimeoutError x2",
        "v15_mechanism": "DOM read lag / read_layout early-exit + root_k mapping lag (NOT slow-spawn)",
        "smoke_mechanism": "slow/partial spawn (S1-02: 1/4 children; S2-01: 2/4 children)",
        "note": "refines YIELD3_FINAL 'slow-growth' wording for V15 (C7-D4); candidate only",
    }
    d["v15_bottleneck"] = {
        "per_attempt_top_loss": "kernel_api_200 death 17/29 = 58.6%",
        "non_kernel_valid_rate": "4/12 = 33.3%",
        "overall_valid_rate": "4/29 = 13.8%",
        "arithmetic": {
            "attempt_ceilings": "segments<=8 x cap6 = 48; global max_attempts=60 (unreachable)",
            "valid_at_48_all_rate": 6.62,
            "valid_at_48_non_kernel_rate": 16.0,
            "required_rate_for_21_at_48": 0.4375,
            "reachable_21_at_observed_rate": False,
            "reachable_21_if_kernel_stable_at_observed_nonkernel_rate": False,
            "conclusion": "21 valid NOT reachable at V15 observed rates; kernel stabilization is the necessary first step but NOT proven sufficient (even kernel-stable -> ~16<21 at observed 33% non-kernel yield)",
        },
        "single_next_step": "stabilize kernel/subagent runtime across segment restart (do not reuse degraded kernel; identity/lease, not just /healthz), then re-baseline",
        "status": "candidate (not product conclusion)",
    }
    d["v15_comparisons"] = {
        "C1_r17_v15_vs_r17_hist": "same target/click/oracle; V15 distribution affected by kernel deaths/env (not extrapolated)",
        "C2_p5_canon_vs_p5_ss": "cannot_compare (P5-ss runs/P5_SS_N21V4 valid_n=0)",
        "C3_public_decomposition": "no_data (no A_main/B_render; identity=instrument_consistency)",
        "root_vs_p5_canon_scope": {"root_v15": {"p50": 1086.2, "p95": 1503.7},
                                   "p5_canon": {"p50": 207.3, "p95": 258.6, "n": 21,
                                                "source": "test_reports/f701a/p5_20261121_final/REPORT.md"},
                                   "p50_ratio": 5.2397, "p95_ratio": 5.8148, "both_gt_2x": True,
                                   "note": "scope-only; NOT regression; CONTRACT_V4 §1/§3"},
    }
    d["v15_four_value"] = {
        "v15": "UNDECIDABLE(insufficient_valid_samples)",
        "reason": "valid_n=4 < 21; budget exhausted (attempts 29/60, segments 8/8, wall 1650s/3600s)",
        "not_pass": "valid_n=4 < 21",
        "not_fail": "product_anomaly_n=0, dom_succeeded_vs_interrupted=0, flip_late_rescued=0",
        "not_blocked_resource": "avail_min=7259.9MB>6144; startup 12137.0MB>=7500; restart gates ok; restart_skipped_low_mem=0; RSS 60.7MB<=1024",
        "not_blocked_cdp": "cdp_unstable=3 case-level; cdp_dead_segments_consecutive=2<3; bounded restart recovers gate 2/2",
        "kernel_death_adjudication": {
            "case_level": "17 kernel_api_200 samples are BLOCKED (precondition not met, not entered; trusted_n=0)",
            "run_level": "UNDECIDABLE, NOT BLOCKED: run entered tested path (4 valid + 25 invalid distribution observed); CONTRACT_V4 §6 BLOCKED='not entered' is false; terminal condition valid<21 + segments exhausted -> UNDECIDABLE",
            "honest_counterargument": "a stricter reading treating repeated env precondition failure depleting budget as run-level BLOCKED is defensible in spirit; adopted UNDECIDABLE per literal §6 + V14 precedent; both are non-PASS/non-FAIL so the 'no confirmed verdict, needs kernel-stable rerun' boundary is unaffected",
        },
        "smoke8": "UNDECIDABLE(insufficient_valid_samples) (valid_n=3<21, smoke budget 8/2)",
    }
    d["v15_discrepancies"] = [
        {"id": "C7-D1", "note": "identity_ms is instrument-consistency |D_total-(t_ui-t_stop)| (max 0), NOT cross-process identity (no A_main/B_render)."},
        {"id": "C7-D2", "note": "rounding only (D mean 1145.175 vs 1145.2; max_node mean 10.75 vs 10.8; case_seconds mean 20.3335 vs 20.3 / p50 3.666 vs 3.7)."},
        {"id": "C7-D3", "note": "YIELD3 'kernel died ~2s after each segment readiness' not pinned to 2s; measured readiness->first-case gap ~10s/8s/46s; invariant = readiness-healthy -> first-case kernel non-200."},
        {"id": "C7-D4", "note": "V15 tree_short is NOT slow-spawn: 2 mapped cases had full 13-node kernel tree + root completed, DOM 5/6 from read_layout TimeoutError; S1-04 root_k_pending; slow/partial spawn only in smoke (1/4, 2/4 children)."},
    ]
    d["v15_unclosed_items"] = [
        "valid_n=4<21 -> no PASS/FAIL distribution verdict",
        "cross-process identity not established (instrument-consistency only)",
        "C3 public decomposition no_data",
        "C2 cannot_compare (P5-ss valid_n=0)",
        "kernel shard/port contention (WinError 10048 / EUREKA_SHARD_DOWN) candidate root cause, unfixed/unproven; top loss 58.6%",
        "tree_short DOM read lag / root_k mapping lag are candidates; product root cause unclosed",
        "yield arithmetic shows kernel-stable at observed 33% non-kernel yield still <21; re-baseline required, 21 not proven reachable",
    ]
    d["v15_non_claims"] = [
        "no product performance regression/improvement conclusion",
        "no F701-a claim",
        "no global closure",
        "no human live-test conclusion",
        "no R17 x P5 equality/ratio as regression",
        "no root samples into P5 denominator",
        "no DOM-click into KPI",
        "BLOCKED/UNDECIDABLE not written as PASS/FAIL",
        "kernel death not written as a product red",
    ]
    json.dump(d, open(MATRIX_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("UPDATED JSON:", MATRIX_JSON, "keys=", len(d))


if __name__ == "__main__":
    append_md(REPORT)
    append_md(MATRIX)
    update_json()
