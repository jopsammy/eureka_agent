# GN-004 独立复审 — F701 · E2b（AR1 修复后的新轮）

> 角色：GN-004 独立审查（无知之幕）。审查对象 = E2b 证据包本身；执行者族群 = {A1.2, E2B-ANALYSIS, E2B-REPORT, E2B-METER, E2B-VERDICT}。本审查**不修改任何证据**，只新增 `e2b/verify/**`。
> 结论用途：人类 **V5** 裁决「E2b 能否作为**限定范围**的架构性能证据包」。本审查**不批准 V5、不宣称 FULL**。
> 工具判定（§6.1 O1）：审查对象为 `test_reports/` 下的实验证据包，**非** eureka spec 规划产物（`.eureka/specs` 四件套），故不加载 `G3-gn004-eurekaspec-review`；规划文档仅作基线读取。
> 独立核对方式（G0 主线程参考 §一/§二「脚本脚手架做只读审计/复算」例外）：全程用只读 Python 脚本从原始 JSON/事件流**盲复算**，不采信执行者声明值。

---

## 1. 审查对象

- 轮次：**E2b**（treatment = `e2b/treatment_v2/*`，AR1 streaming-cancel 后；M4 equal seeds(4)；AEP `scale_events` counter，build A1.2）。
- 待审材料：预注册、W1/W2 分列门限 manifest、secondary AEP manifest、baseline/treatment 证据、verdict、stats/report、gate 记录。
- 判据源：`e2b/threshold_manifest.json`（`f701_e2b_primary@1`）+ `e2b/baseline_reference.json` + `e2b/obs/threshold_manifest.secondary_aep.json`。
- 规则基线：根 `AGENTS.md` v47（deepseek-flash）、§4.13（时间墙 / F40）、§4.16（资源门 6144MB）。

## 2. 读取实体（独立读取，非摘要）

**预注册 / 门限 / 时序**
- `e2b/prereg/E2b_prereg.json`（`thresholds=UNMEASURED`、`N_sweep=[20,50,100]`、`N_declared=100`、15 字段、`approval_ref`）
- `e2b/threshold_manifest.json`（W1/W2 分列；`mem_threshold` keys=20/50/100）
- `e2b/baseline_reference.json`
- `e2b/obs/threshold_manifest.secondary_aep.json`、`e2b/obs/secondary_aep_timing.json`
- 全量 `e2b/{baseline,treatment_v2}/<case>/case/<case>/time_wall.json` + `os.stat` mtime（复算时序）
- `e2b/baseline/sem_r1/case/sem_r1/{preflight,result,cmd}.json`（stray 臂性质）

**判定 / 报告 / 统计**
- `e2b/verdict.json`、`e2b/verdict.md`、`e2b/G_ROUND_GO_E2B.md`
- `e2b/report/E2B_REPORT.md`、`e2b/report/E2B_GATES.md`
- `e2b/stats/e2b_stats.json`、`e2b/stats/e2b_ablation.json`
- `e2b/verdict_selfcheck.py`、`e2b/report/make_e2b_charts.py`（源码检查）

**原始证据（逐字段复算）**
- 全 6 臂 `M2LOOP.*.json`：`baseline/{fake,real}_loop_r1..3`、`treatment_v2/{fake,real}_loop_r1..3`、**superseded** `e2b/treatment/real_loop_r1..3`、`e2b/treatment/fake_loop_r1..3`、对照 `e2/treatment/real_loop_r1..3`
- `M1`：`baseline/M1_w{1,2}/M1.baseline.json`、`treatment_v2/M1_w{1,2}/M1.fixed.json`
- 事件流：`treatment_v2/{real_loop_r1..3, fake_loop_r1, M1_w1, M1_w2}/events_dump.json`、`baseline/{real,fake}_loop_r1`、`baseline/M1_w2`
- `treatment_v2/M3/M3.fixed.json`、`baseline/M4/M4.baseline.json`、`treatment_v2/M4/M4.fixed.json`
- `treatment_v2/aep_{fixed,adaptive}/{AEP.*.json,aep_scale_events.json,case_meta.json}`
- `e2b/sem_compare_r{1,2,3}.json`、`treatment_v2/real_loop_r1/{case_meta,secret_check}.json`、`baseline/real_loop_r1/{case_meta,secret_check}.json`
- `e2b/report/charts/*.png`（7 图存在性；生成脚本结构检查）

## 3. 核心证据（逐项，附条件编号）

### 3.1 AR1 是否真修复且无回归 — 成立 [HC-1][EC-3]
盲复算全 6 臂 `M2LOOP` 明细：
- `treatment_v2` real_loop `turns_failed=0`（completed 117 / 118 / 113）；fake_loop `turns_failed=0`（220 / 201 / 240）。
- **superseded** `e2b/treatment` real_loop `turns_failed=170 / 169 / 158`（completed 7 / 3 / 12）——与 `verdict.superseded_inputs` 登记逐值一致。
- W2 M1：`baseline/M1_w2` `value=390.5` → `treatment_v2/M1_w2` `value=223.0`（`terminal_ok=true`，`additional_ok=true`，p95≈279.85，`p95/p50≈1.26` 尾已披露）。
- 事件流盲核（逐 case）：`real_loop_r1/r2/r3` = 117/118/113 会话，**每会话恰 1 个 `session.terminal`、且 terminal 为最后事件（`bad_terminal_count=0`,`terminal_not_last=0`）**；`part.text` 数 = 会话数（117/118/113），`message.assistant` 与 `part.text` 一一对应（`mismatch=0`）→ 正常路径有完整 `part.text`+assistant。
- 中断路径（M1_w1/M1_w2）：`counts_by_type` 仅 `{message.user, session.created, session.terminal}`，**无 `part.text`、无 `message.assistant`**；`post_terminal_events` 全 0；`terminal_count` 全 1 → 中断路径无 part.text、terminal 恰一次、无 post-terminal。
- 结论：AR1 修复在本轮证据上成立，未见回归。

### 3.2 superseded 证据排除 — 判定侧成立，报告侧有路径错标 [SC-3][EC-3][EC-6]
- `verdict.json#superseded_inputs.roots` = `e2b/treatment/{fake_loop_r1..3, real_loop_r1..3, aep_fixed}`，`used_in_judgement=false`，且判据只读 `treatment_v2/*` → **判定未使用 superseded 证据**（数值无污染）。
- **但** `E2B_REPORT.md §0` 与 `stats/e2b_stats.json#superseded` 把 pre-AR1 批次标成 **`e2/treatment/*`**（turns_failed 158–170）。盲核：`e2/treatment` real_loop `turns_failed=0`（132/122/128）——**与 158–170 不符**；真正 158–170 的是 `e2b/treatment/*`。即报告/统计的 superseded 列表**指向错误目录、且漏列真实 pre-AR1 批次**（见 SOFT-1）。

### 3.3 时序门 — 阈值来源臂成立，全局扫描存在 stray 偏差 [SC-2][EC-3]
- 盲复算：`prereg.mtime=1794383976152` < baseline 起点 `1794383985000`（07:59:45Z）✓；阈值来源 baseline 臂最晚结束 `08:05:39Z` < `manifest.mtime=1794384354893`（08:05:54.893Z）✓；`manifest < fixed.start=1794385607000`（08:26:47Z）✓。manifest 声明 1ms 取整差（L8）已如实登记。
- **但**：若把 `e2b/baseline/*` 全量纳入扫，最快测试基线 `e2b/baseline/sem_r1..3` 完成于 `08:31:32Z`（晚于 manifest），会使「baseline.end<manifest」判假。核查：这 3 个是 **BLOCKED 臂**（`result.status=BLOCKED`, `reason=resource_avail_low`, `avail_mb=6132.9<6144`, 无 `sem_dump`），非阈值来源、未被 SEM 采用（SEM 用 `e2/baseline/sem_r*`）。verdict 的 timing_gate **仅取阈值来源臂**（fake/real_loop、M1、M3、M4），范围正确；但报告未提这批 post-manifest BLOCKED 臂（见 SOFT-2）。

### 3.4 口径 — 成立 [HC-1][SC-2]
- **W1/W2 分表不拼接**：`E2B_REPORT.md` headline 表与 `stats#headline` 均 W1/W2 分列，`note="W1 and W2 are never merged"`；`prereg.workloads.merge_across_workloads_allowed=false`。
- **completion 用 turns 并披露**：`M2LOOP.evidence.detail.completion_rule` 明列「baseline: state!=busy AND message_count>=2 | fixed/adaptive: state==terminal」；报告 §4 统一完成规则 v2 披露；主量 `completed_turns/s`，辅量 `effective_events/s` 双列并标。
- **M3 门限 keys==N_sweep**：manifest `mem_threshold` keys={20,50,100} == `N_sweep`；`treatment_v2/M3` `value` 亦为 {20,50,100}。
- **M4 total_sessions 两臂=4**：`baseline/M4` 与 `treatment_v2/M4` 均 `total_sessions=4`；treatment `affected=2≤base 4`、`fail_closed=true`、`recovery_bounded=true`（47ms≤30s）。

### 3.5 统计诚实 — 成立 [EC-3][EC-6]
- `stats/e2b_stats.json`：`bootstrap`=percentile 95% CI、10,000 resamples、seed `20261111`、rep-block；每格 `p_values="NOT_REPORTED (n<6)"`；`holm.reported=false` 且理由齐全。
- **175.5× 类错量不复现**：全文无「175.5」；W1:M2 同时给 `M2_cps_x=38.88` 与 `M2_effective_events_x=5.22`（W2: 12.89 / 4.42），并明示 design-primary = effective、cps 为完成率口径，二者不互换。
- 盲复算比值：W1 cps 44.067/1.133=38.88✓、effective 132.2/25.33=5.22✓；W2 cps 23.2/1.8=12.89✓、effective 116.0/26.27=4.42✓。

### 3.6 N=50/100 — 如实 BLOCKED，未外推；approval_ref 在案 [SC-3][EC-5]
- `verdict.n_scale`：`N_50/N_100 = BLOCKED(resource)`，`evidence_status=unverified_declaration`，`evidence_refs=[]`，明示「e2b 内无该次尝试证据；20 例实测 avail_min 7609.9–8602.2MB」，**不推算 50/100**。
- `G_ROUND_GO_E2B.md` / `E2B_REPORT.md §6.1` / `E2B_GATES.md G9` 一致 `BLOCKED`（非 FAIL），明令不外推。
- `prereg.load.approval_ref="E2b-human-preauthorized-20261111（N=50 8min/N=100 15min 永久特批）"` 在案。
- 盲核：无任何 `*n50*/*n100*/*N_50*/*N_100*` 负载产物（0 命中）→ 确未执行；且旁证 `e2b/baseline/sem_r*` 于 08:31Z 因 `avail 6132.9<6144` 真实 BLOCKED → 资源门确曾触发（部分佐证 L6，但未证实「5280」具体值）。

### 3.7 宣称边界 — 成立 [EC-6][SC-1]
- `E2B_REPORT.md §7` 逐条显式「Not world-class/SOTA、Not replace old core、Not FULL-spec、Not cross-workload composite、Not N=50/100 target-met、Not adaptive perf gain、Not W1 semantic claim」。
- 全文关键词命中仅出现在该「Not claimed」否定段；`E2B_GATES.md` / stats / ablation 无过度宣称。

### 3.8 红先证与图表轴 — 源码/结构级成立，未重跑 [EC-3][P5]
- `verdict_selfcheck.py` 源码含 11 个变异测试：`result_not_met, m1_w1_gate, m2_w1_gate, m3_n20_gate, m4_equal_denominator, timing_prereg_before_baseline, old_verdict_sha, input_sha, superseded_excluded, aep_not_in_result, manifest_derivation`；脚本仅写 stderr（wall/assert 诊断）与 stdout，**无 open('w')/json.dump 写入证据**（写入仅见 `e2b_stats.py`/`make_secondary_aep.py`，非本 checker）；含 120s 代码级墙。→ 11/11 红先证声明与源码一致（**未重跑**，见 §5）。
- 图表：`report/charts/{fig1,fig2,fig4}.png` 存在；`make_e2b_charts.py` 含 `twinx`（fig1 双轴）、`NOT_RUN`（fig2）、`effective_per_s`/`completed_turns` 分列、`forest`（fig4）→ 轴修正声称与生成代码一致（像素级未目视，见 §5）。

## 4. 结论等级

**警示放行（CAUTION-PASS）** — 硬红线未违反；存在 SOFT/观察项，须送人类知悉并在引用前修正报告侧瑕疵。

- **HARD：无。** 未发现假闭合（改动未发生却报完成）、未发现用 superseded 数值污染判定、未发现 N=50/100 外推、未发现过度宣称。
- **SOFT / 观察项（须人类知悉，不改写数值结论）：**

| # | 级别 | 发现 | 条件 | 影响 |
|---|------|------|------|------|
| SOFT-1 | SOFT | 报告 §0 与 `stats.superseded` 把 pre-AR1 批次标为 **`e2/treatment/*`**（实为 turns_failed=0），漏列真正 158–170 的 **`e2b/treatment/*`**；`verdict.superseded_inputs` 正确。 | SC-3/EC-3/EC-6 | 追溯/文档错误；判定数值未污染；**引用报告前须更正**，否则误导「排除了哪批」。 |
| SOFT-2 | 观察 | `e2b/baseline/sem_r1..3` 为 post-manifest（08:31:32Z）**BLOCKED** 臂（`resource_avail_low 6132.9<6144`，无数据），报告未提；全量扫描会破坏「baseline.end<manifest」表象。 | SC-2/EC-3 | verdict timing 仅取阈值来源臂，范围正确；建议报告注明 stray BLOCKED 臂以消歧。 |
| SOFT-3 | 观察 | `treatment_v2/M4` selfcheck `instance_not_shared_kernel`/`killed_pid_not_shared_kernel` 明细 `shared_pids=[3084,19804,23248]` 却 `ok=true`（已登记 L3/D-T2）。 | EC-2/EC-3 | M4「隔离」措辞未被独立证实；但判量（affected 2≤4、fc、rb、total 4==4）自洽。 |

## 5. 未独立验证项（仅基于声明/源码，未亲自重跑——不得伪装已证伪）

1. `verdict_selfcheck.py --negative-test 11/11` 的**实际通过**：未重跑（避免 §4.13 F40 直跑探针；改为源码核 11 个变异测试存在、脚本对证据只读、含 120s 墙）。
2. **N=50/100** 的 BLOCKED 具体原因（声明 `avail 5280MB`）：**无该次尝试证据件**；仅有旁证（sem baseline 在 6132.9MB 被 BLOCKED）。按 `unverified_declaration` 采信，不据此外推。
3. 7 张 PNG 的**像素级坐标轴**：仅验证生成代码结构与文件存在，未目视像素（fig1/2/4 轴校声称由 `make_e2b_charts.py` 源结构支撑）。
4. M1 的**全 n（W1 n=20 / W2 n=10）逐样本**：JSON 仅持久化 5 条样本；`p50` 按全 n 计算但无法从 JSON 全量复现（已由 L4 如实披露）。
5. **SEM baseline 复用 `e2/baseline/sem_r*`**（E2 轮次），非 E2b 内重测（`e2b/baseline/sem_r*` 全 BLOCKED）；SEM 仅 `seq_gapless_equal=true`，其余字段差异为 registered deviation（advisory pass），未逐 prompt 全量复证「非 tool prompt 文本相等」（已抽查 sem_r1 4 prompt：3 真 1 假=工具 prompt，与报告一致）。

## 6. 后续动作

1. **可继续**：E2b 的**核心数值结论（M1/M2/M3/M4 六格 met；W1/W2 分列；N=20）经独立盲复算成立**，可作为**限定范围**（N=20、W1=fake 核架构、W2=real deepseek-flash）的架构性能证据呈人类 V5。
2. **须修正（软项，建议 V5 引用前完成，非阻断）**：
   - 更正 `E2B_REPORT.md §0` 与 `stats.superseded` 的路径：`e2/treatment/*` → 应据实区分 `e2b/treatment/*`（pre-AR1, turns_failed 158–170）；或明确「`e2/treatment/*` 非本批失败件」。
   - 报告增注 `e2b/baseline/sem_r*` 为 post-manifest BLOCKED 臂、SEM baseline 复用 E2。
   - M4 selfcheck `instance_not_shared_kernel` 字段修正或明确标注其不参与判据、隔离未独立证实。
3. **须人类裁定（V5）**：本审查**不批准 V5、不宣告 FULL**；是否以「限定范围」采信、是否要求先修 SOFT-1 再引用，由人类 V5 决定。

---

*本审查仅新增 `e2b/verify/**`；未改动任何 baseline/treatment/verdict/stats/report 证据文件。*
