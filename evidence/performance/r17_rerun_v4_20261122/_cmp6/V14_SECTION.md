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
