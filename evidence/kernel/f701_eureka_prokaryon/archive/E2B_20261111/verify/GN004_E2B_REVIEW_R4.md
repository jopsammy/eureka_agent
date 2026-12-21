# GN-004 复审 R4 — F701 / E2b shard 容量修复 + like-for-like

> 审查对象：**仅本轮新增证据与修复**（N=20 未重跑）。**未修改任何证据**。
> 本审查**不批准 V5、不宣称 FULL**；结论供人类 V5 裁定「E2b 能否作为限定范围证据包（含 N=50/100 容量点与 blocking-shard-down 修复）」。

---

## 1. 审查对象

- 阶段：T2/T3 型关键检查点 + 交付前独立核验（F701 · E2b Round 4）。
- 审查对象：
  - 代码修复 `arms/run_case.py`（`--n-shards auto`）与容量传递 `arms/arm_env.py`；
  - Tier A 同参 like-for-like 8 格：`e2b/scale_lfl/lfl_*`；
  - Tier B A0 稳态：`e2b/scale_lfl2/*`；
  - 扩容后 AEP：`e2b/scale_lfl/aep_fixed_n50`、`aep_base_n50`；
  - 汇总/报告：`e2b/stats/e2b_stats.json`（`metrics.CAPACITY_FIX_LFL` / `N_SCALE_LFL`）、`E2B_REPORT.{md,html}` §3.4/§3.5、`E2B_GATES.md` G9、`E2B_CORRECTIONS.md`、`CHARTS_NOTES.md`、`fig8/fig10`。
- 声明范围：N=50/100 为容量点；比值只作下界；Tier B 4 单元 UNDECIDABLE；blocking shard-down=0。

## 2. 读取实体（独立读取，非摘要）

代码与证据（只读）：
- `test_reports/f701_eureka_prokaryon/arms/run_case.py`（L670-789, L820-899, L465-534）
- `arms/arm_env.py`（L417-461）、`arms/baseline_adapter.py`（L330-363）、`arms/aep_fixtures.py`（L180-246）
- `e2b/scale_lfl/{lfl_w1_n50_base,lfl_w1_n50_fixed,lfl_w1_n100_base,lfl_w1_n100_fixed,lfl_w2_n50_base,lfl_w2_n50_fixed,lfl_w2_n100_base,lfl_w2_n100_fixed}/`：`shard_capacity.json`、`case_meta.json`、`arm_state.json`、`M2LOOP.*.json`(evidence.detail)、`case/*/cmd.json`、`case/*/time_wall.json`、`case/*/preflight.json`
- `e2b/scale_lfl2/{w1_n50_fixed,w1_n100_fixed,w2_n100_fixed,w2_n50_fixed,w2_n50_fixed_b,w1_n50_base,w1_n100_base}/` 同上
- `e2b/scale_lfl/aep_fixed_n50/{AEP.fixed.json, aep_manifest_used.json, aep_oom.json, aep_scale_events.json, aep_split_brain.json, aep_sessions.json, arm_state.json, shard_capacity.json, case/*/cmd.json, case/*/time_wall.json}`
- `e2b/scale_lfl/aep_base_n50/AEP.baseline.json`
- `e2b/scale/**`（上轮，用于核对 prev shard-down=200/案、166/175、detail total 341）
- `e2b/stats/e2b_stats.json`（`CAPACITY_FIX_LFL`、`N_SCALE_LFL`、`gates`、`holm`、`headline`）、`e2b/stats/e2b_stats.py`
- `e2b/report/E2B_REPORT.md`（§0/§1.1/§3/§7/§8/§10 全文）、`E2B_REPORT.html`、`E2B_GATES.md`、`E2B_CORRECTIONS.md`、`CHARTS_NOTES.md`、`e2b_selfcheck.py`、`e2b_lfl_redproof.py`、`make_e2b_charts.py`（fig8 L563-655, fig10 L664-716）
- `e2b/verify/GN004_E2B_REVIEW_R3.md` / `GN004_E2B_VERDICT_R3.json`（前轮基线）
- 运行信号：独立只读脚本（`C:\Users\jopsa\AppData\Local\Temp\opencode\gn004_r4_audit.py`）逐案复算 shard 数/cps/turns/errors；文件 mtime；`verdict.json` 与 N=20 `treatment_v2` mtime（16:27–16:40）确认 N=20 未重跑。

> 说明：本审查未运行 `e2b_selfcheck.py` / `e2b_lfl_redproof.py`（按 §4.10「正式执行须经唯一入口适配器」纪律，审查侧以独立只读复算代替），记为未独立验证项。

## 3. 核心证据（逐项对照 13 条件）

### Q1 容量修复真实性 —— 通过（fixed 臂三处一致；baseline 行为观察项）

- **公式落地**：`run_case.py` L692-735：`--n-shards` 默认 `auto`；`_need = ceil(max(1,N)/16)+1`；`_resolved = max(2, min(16,_need))`；`target_sessions_per_shard=16`；写 `run_dir/shard_capacity.json` + `case_meta.shard_capacity`。与声明一致（HC-1/SC-2）。
- **真实子进程，不是假 shard**：
  - `arm_env.py` L455-461 对 fixed 臂设 `min_shards=max_shards=n_shards`，`target_sessions_per_shard=16`；
  - `arm_state.json` 记录**真实 PID 列表**与**各自端口**：N=50 fixed 5 PID/5 端口；N=100 fixed 8 PID/8 端口（逐案核对，见 Q1 表）；
  - AEP-2 逐会话记录 `executor_pid` / `executor_shard_id`（shard-1/2/4），AEP-4 实测 `min_shards=max_shards=5`、越界请求 400，AEP-5 drain→202 + `fencing_token` 6→seq_gapless，`aep_split_brain` 记录 `EUREKA_LEASE_HELD` 与 `EUREKA_FENCING_STALE`（真 gateway lease/fencing）。⇒ 真实子进程 + 真 lease/fencing（EC-3）。
- **三处一致（fixed/AEP 臂）**：`shard_capacity.json.n_shards` == `case_meta.shard_capacity.n_shards` == `len(arm_state.pids.shards)` == `len(arm_state.ports.shards)`：
  | 单元 | sc | case_meta | pids | ports | cap | N |
  |---|---|---|---|---|---|---|
  | lfl_w1_n50_fixed | 5 | 5 | 5 | 5 | 80 | 50 |
  | lfl_w1_n100_fixed | 8 | 8 | 8 | 8 | 128 | 100 |
  | lfl_w2_n50_fixed | 5 | 5 | 5 | 5 | 80 | 50 |
  | lfl_w2_n100_fixed | 8 | 8 | 8 | 8 | 128 | 100 |
  | lfl2 w1_n50_fixed | 5 | 5 | 5 | 5 | 80 | 50 |
  | lfl2 w1_n100_fixed | 8 | 8 | 8 | 8 | 128 | 100 |
  | lfl2 w2_n100_fixed | 8 | 8 | 8 | 8 | 128 | 100 |
  | aep_fixed_n50 | 5 | 5 | 5 | 5 | 80 | 50 |
  `covers_n=true` 全部成立；`capacity = n_shards*16 ≥ N`（HC-1/EC-3）。
- **blocking SHARD_DOWN=0（有原始 M2LOOP 支撑，但「blocking」是派生分类）**：
  - 全部 Tier A/B 已测单元 `status=PASS`、`in_flight_at_end=0`，无案件因 `EUREKA_SHARD_DOWN` 中止；
  - 原始 `evidence.detail.errors` 仍有 **transient 409 `EUREKA_SHARD_DOWN` 67 条**（Tier A 38 / Tier B 29），报告与 stats 明确「transient 409 仍在、未致案败」；
  - 上轮对照：`e2b/scale/w2_n50_fixed` 200 errors 中 SHARD_DOWN **166**；`w2_n100_fixed` 200 中 **175**；两案 detail 合计 **341**。与报告「200/案、166/175、341」一致。
  - 备注：「blocking=0」不是原始字段，而是「案件是否被中止」的派生口径；报告已给出语义定义（`shard_down_observed_semantics`），**不构成假闭合**（SC-3/EC-3）。
- 观察项：**baseline 臂的 4 格** `shard_capacity.json`/`case_meta` 记录 5/8 shards，但 `arm_state.pids.shards` 为空——这是**设计使然**（pristine baseline 单执行器，`baseline_adapter.py` L346-362 `min_shards=max_shards=1`）。故「三处一致」只对 A0 fixed 臂成立；baseline 行的 shards 列为公式投影值、非真实 shard 进程（观察项，建议报告脚注说明）。

### Q2 AEP 不变量（5 shards 下 9/9 真跑）—— 通过

- `AEP.fixed.json`：`samples_n=9`、`value` 9 项全 PASS、`status=PASS`；`harness_timing.started_ms=1794392114141`（2026-11-11 18:15:14 +08，晚于 Tier A 18:07 起跑），`arm_state` PID 组与 Tier A 不同 ⇒ **新跑，非复用旧结果**（EC-3）。
- 不变量齐备：AEP-1 lease 唯一（4 leases/4 sessions, max_active_per_session=1）、AEP-2 drain 存活 3/3 + 迁移后 `fencing_token` 升、AEP-3 `EUREKA_LEASE_HELD`×2 冲突、AEP-4 `min=max=5` 越界 400、AEP-5 二次 drain `seq_gapless`、`aep_migration` 5 次迁移、`aep_oom` 5 shards/missing_pid=0、`aep_scale_events` thrash=0≤1、`aep_split_brain` acquire 409/stale write `EUREKA_FENCING_STALE`。
- `aep_base_n50`：`AEP.baseline.json` = `BLOCKED` + `aep_not_available_on_baseline`，符合 pristine 预期（非回归）。
- 观察项：独立夹具快照 `aep_scale_events.json` 的 `scale_events_total=1`（该夹具时点），而 check 证据为 `4`（后续 sweep/尝试后的计数）；check 自带 `counter_matches_stream` 门，属不同观测时点，不构成矛盾（见 §5）。

### Q3 like-for-like 诚实性 —— 通过（附观察项）

- **8 格 cmd.json 逐格核对**：`--steady-ms 45000 --warmup-ms 1000 --drain-ms 8000 --poll-ms 200 --max-api-calls 3000`，`--metric M2LOOP`，N 与 provider 在同 N 对内一致（W1=fake、W2=real）。`--n-shards` 缺省（auto），由公式解析——非异参（HC-3/SC-2）。
- `baseline_collapsed`（cps<1.0）与 `baseline_floor`（turns≤5）在 stats 逐格标注；W1 N=50 / W2 N=50 `collapsed=true, floor=false`；W1 N=100 / W2 N=100 `collapsed=true, floor=true`。与原始 turns（12/5/7/1）复算一致。
- 比值（67.4×/157.8×/56.6×/408×）逐条带 `denominator_floor_or_collapsed=true`，reading 明确「lower-bound artefact; NOT an extensibility conclusion」；G9a/G9b = `NO EXCEED CONCLUSION`。**未作扩展性/超越结论**（SC-1/EC-3）。
- 观察项：baseline `turns_failed=0` 按实测成立，但 baseline `outcomes.aborted` 很大（88/192/94/97），报告未披露（见 Q5 soft）。

### Q4 UNDECIDABLE 保留 —— 通过

- `e2b_stats.json → CAPACITY_FIX_LFL.tier_b`：`cell_count=4`、`measured_count=3`、`stall_count=2`、`baseline_stall_count=2`、`undecidable_count=4`；4 单元 `state=UNDECIDABLE`、`cps=null`、`turns=null`、`note/reason=wall_stall:no-progress limit_s=30`。
- 报告 §3.5 表以「—」与「STALL → UNDECIDABLE」呈现，`fig8` 以「STALL UNDECIDABLE」文本标注、不画 0；§7-11 明示 Tier B 部分 UNDECIDABLE、无 A0-vs-baseline 比值。
- 未被写成 0 或 PASS（SC-3/EC-3）。

### Q5 失败构成 —— 通过（复算一致；D-T2 标注到位）

独立逐案复算 `evidence.detail.errors`（单列表计数）：

| 类别 | Tier A（逐案合计） | Tier B | 合计 |
|---|---|---|---|
| blocking_shard_down | 0 | 0 | 0 |
| transient_409 (SHARD_DOWN) | 6+0+2+0+15+0+15 = **38** | 5+18+6 = **29** | **67** |
| not_ready_503 | 58+0+136+0+38+0+122 = **354** | 84+96+90 = **270** | **624** |
| client_10048 | 50+0+62+0+50+98+62 = **322** | 50+86+88 = **224** | **546** |
| other | 0+2+0+0+0+2+1 = **5** | 0+0+12 = **12** | **17** |
| errors 合计 | 719 | 535 | — |

- 与 `failure_composition`（Tier A 38/354/322/5；Tier B 29/270/224/12；总 67/624/546/17）**逐项一致**，且分项和 == 原始 errors 数（EC-3）。
- `client_10048` 明确标注为 **probe urllib 端口耗尽 → D-T2 器械**（报告 §3.5 表与 §7-12；stats note），**非产品缺陷**；`EUREKA_NOT_READY` 归启动窗。未把器械失败写成产品红/绿（EC-3/EC-5）。

### Q6 平台结论（W1 37.13→35.62）—— 通过

- 表述为「A0 cps near-flat / capacity plateau」，「throughput is therefore plateaued by the shared write path / load, not by shard count」；并显式「not evidence of scaling / does not claim extensibility」。
- W2 N=50 = UNDECIDABLE，无 W2 平台结论；跨层 band 8.8–37 cps 归因于 warmup/workload。属**观测**，未升级为扩展性主张（SC-1/SC-2）。

### Q7 宣称边界 —— 通过

- 目标文件扫描 `report/`、`stats/`、`verify/`：`world-class / SOTA / FULL / replace the old core / unbounded / extensibility` **仅出现在显式 Not-claimed / caveat 句**（§8、§7-1/7-12、G9 "no extensibility claim"）。
- 模型纪律：真实 provider 用例 `provider_model` 均为 `deepseek-flash` 或 `deepseek/deepseek-flash`；报告/stats/verify **无 `v4-pro` 命中**（GATES 明记 `v4pro_hits_allowed=0`）。（仓库其它缓存目录中的 `v4-pro` 属参考仓/缓存，不在本报告判定面。）
- **未**出现 world-class/SOTA/replace/FULL/extensibility 主张（EC-6）。

### Q8 时间墙 —— 通过（AEP 为 overrun 审批，非 human_approved）

- 全部 M2LOOP 案：`time_wall.case_timeout_s` ∈ {480, 900}，`human_approved=true`，`approval_ref=E2b-human-preauthorized-20261111`，`wall_violation=false`；实测最大 `wall_actual=83.321s`（旧树 `scale/w1_n100_base`），本轮新增最大 **70.526s**（`lfl_w2_n50_base`），AEP 11.913s。均 ≤83.4s，无超墙（EC-3）。
- 观察项：`aep_fixed_n50` 的 `time_wall` 为 `approved_overrun=true / human_approved=false / case_timeout 240s / approval_ref 同上`（≤300s 走 `--approved-overrun --approval-ref`）。与「各 run case `--human-approved`」的概括不完全字面一致，但属合规审批路径且远未触墙。

---

## 4. 结论等级

**警示放行 / CAUTION-PASS**（无 HARD；2 项 SOFT + 若干观察项）。

### SOFT_BLOCK / SOFT
1. **SOFT-R4-1（未解决 R3 SOFT-R3-3）**：`CHARTS_NOTES.md` L3 称「fig2 / fig8 取消跨 N 连线」，但 `make_e2b_charts.py` `fig8()` L587-588 仍用 `"o--"`/`"s-"`、L610 用 `"^-"`、L626/629 用 `"--"` 连接 N=50→N=100。文本「NOT a scaling curve」与图形几何不一致，截图仍可被读作 N 缩放曲线；且 CHARTS_NOTES 的「已取消连线」陈述对 fig8 不成立。`fig2` 已改为纯 marker（L235-236/267-268），仅 fig8 残留。
2. **SOFT-R4-2（R3 SOFT-R3-2 部分未解决）**：Tier A baseline `turns_failed=0` 虽实测成立，但 `evidence.detail.outcomes.aborted` 分别 **88/192/94/97**，报告/stats 未披露。baseline 崩塌部分源于大量 abort，仅列 `turns_failed=0` 会弱化这一事实（EC-3/EC-6/SC-3）。建议补列 aborted 计数或失败率。

### 观察项（无对应阻断）
- **OBS-R4-a**：baseline 4 格 `shard_capacity.json`/`case_meta` 记 5/8 shards，但 `arm_state.pids.shards` 空（baseline 单执行器，设计使然）——「三处一致」仅对 A0 fixed 成立，建议脚注说明 baseline shard 列为投影值。
- **OBS-R4-b**：`aep_fixed_n50` 时间墙为 `approved_overrun=true / human_approved=false`（240s），非 `human_approved`；合规但摘要措辞需区分。
- **OBS-R4-c**：生成顺序仍为 report(19:08) < selfcheck(19:12:54) < stats(19:13:43) < charts(19:13:48)；报告 §9 声称数字读自最终 `e2b_stats.json`，mtime 不能证明（继承 R3 OBS-R3-4，D-T5 风险）。
- **OBS-R4-d**：Tier B 表把 `w2_n50_fixed_b` 列在「warmup 15000」层，但其 `cmd.json` 实为 `--warmup-ms 10000`（该单元 UNDECIDABLE、不入结论）。
- **OBS-R4-e**：`aep_scale_events.json`（夹具快照 `scale_events_total=1`）与 AEP check 证据（`4`）为不同观测时点；check 自带 `counter_matches_stream` 一致性门，无矛盾但可补注。

### 前轮项处置（resolved）
- **R3 SOFT-R3-1（重跑参数不一致）**：**已解决**——整棵 `e2b/scale/**` 标 `SUPERSEDED_WINDOW_MISMATCH`；本轮 8 格 `cmd.json` 逐格同参（45/1000/8000/200/3000）。
- **R3 SOFT-R3-2（shard-down 归因）**：**部分解决**——Tier A 已把 transient 409 与 blocking 分离并披露，`client_10048` 归 D-T2；**但 baseline aborted 计数仍未披露**（见 SOFT-R4-2）。
- **R3 SOFT-R3-3（图几何）**：**未解决**（见 SOFT-R4-1）。

## 5. 未独立验证项

- `e2b_selfcheck.py` / `e2b_lfl_redproof.py` 的红先证（2/2 均红）**未由本审查重跑**（按唯一入口适配器纪律）；仅核对脚本存在与自检覆盖点（CAPACITY_FIX_LFL/Tier A/B/failure_composition/plateau/图存在性），红证结论按执行者自述。
- **PNG 像素未目视检查**；fig8 连线结论由 `make_e2b_charts.py` 源码几何（`plot("o--")` 等）判定，未逐像素复核。
- **blocking vs transient 的最终归因**只能由 `evidence.detail.errors` 与案件 PASS/in_flight 推定；provider 侧限流与本地 socket/shard-down 的完全分离无 provider 日志，未独立验证。
- **报告/图表是否消费最终 stats** 不能由 mtime 证明（report 19:08 < stats 19:13）；复算数值一致。
- AEP `aep_scale_events` 的 `1`（夹具快照）与 `4`（check 时点）之间的事件增量路径未逐事件回溯。
- N=20 未重跑（`treatment_v2` M2LOOP 16:27–16:28、`verdict.json` 16:40:06，均早于本轮 18:08+ 新跑）；N=20 旧结论未复核。
- 继承自 R2/R3：M1 全 n 逐样本不可复现（仅 5 条落盘）；SEM baseline 复用 E2；Cliff's δ n=3 仅方向。

## 6. 后续动作

- **需修正（不阻断交付）**：
  1. 把 fig8 的跨 N 连线改为纯 marker/引导线，或改写 `CHARTS_NOTES.md` 使其与图形一致（SOFT-R4-1）。
  2. 在 §3.4/§3.5 与 stats 补列 baseline `outcomes.aborted`（88/192/94/97）或失败率（SOFT-R4-2）。
  3. 建议补注：baseline shard 列为投影值（OBS-R4-a）；AEP 为 overrun 审批（OBS-R4-b）；`w2_n50_fixed_b` warmup=10000（OBS-R4-d）。
- **可继续**：证据主体真实、可复算；AEP 9/9 新跑；4 UNDECIDABLE 如实保留；比值仅作下界；blocking shard-down=0 有原始支撑。
- **需人类裁定**：V5 是否接受该证据包为**限定范围**证据（含 N=50/100 容量点与 blocking-shard-down 修复）；**本审查不批准 V5、不宣称 FULL**。SOFT-R4-1/2 须在人类引用前知悉。
