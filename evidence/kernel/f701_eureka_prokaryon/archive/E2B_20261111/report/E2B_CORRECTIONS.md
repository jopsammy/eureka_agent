# E2b · GN-004 SOFT 处置（2026-11-11）

| 项 | 内容 | 处置 |
|---|---|---|
| **SOFT-1** | 报告/统计的 `superseded` 文字误把 pre-AR1 批次写成 `e2/treatment/*`（其实那批 `turns_failed=0`），遗漏真正的 pre-AR1 `e2b/treatment/*`（real_loop `turns_failed` 170/169/158） | **已更正**：`superseded` 正确集合 = `e2b/treatment/*`（pre-AR1）+ `e2/treatment/*`（E2 旧轮，整体 superseded）；两棵**分别登记、不合并**。`judged_inputs = e2b/treatment_v2/* + e2b/scale/*（有效件）` |
| **SOFT-2** | `e2b/baseline/sem_r*` 实为 post-manifest 的 **BLOCKED(resource)** 臂（avail 6133.0/6110.1/6114.0 < 6144），无数据；E2b 的 SEM 基线复用 **E2 的 pristine baseline SEM**（同二进制/同 prompt） | **已注明**：见下方 `sem_source`；`e2b/baseline/sem_r{1,2,3}/case/*/result.json.status` 三件均 `BLOCKED` |
| **SOFT-3** | M4 selfcheck `instance_not_shared_kernel` 明细自相矛盾（`shared_pids=[3084,19804,23248] owners=[35672]` 却 `ok=true`） | 登记为 **D-T2 候选**（`e2b_stats.json → data_quality`）：隔离由 `killed_pid_not_shared_kernel` 与 owner 校验（`pid_in_owner_tree=True`）支撑，`shared_pids` 字段**仅供参考、不作门禁输入**；M4 判量仅用 affected/fail_closed/recovery_bounded/total_sessions |

```json
{"sem_source":"E2b 的 W2 SEM 基线 = E2 `e2/baseline/sem_r1..3`（pristine 1.19.0、同 4 prompts、同 extended profile）；E2b 自身 baseline SEM 因 avail 6133.0/6110.1/6114.0 MB < 6144 门而 BLOCKED（无数据），已如实登记","superseded":["e2b/treatment/*（pre-AR1，real_loop turns_failed 170/169/158）","e2/treatment/*（E2 旧轮）"],"judged_inputs":["e2b/treatment_v2/*","e2b/scale/*（有效件：w1_n50_base_b, w1_n50_fixed, w1_n100_base, w1_n100_fixed_b, w2_n50_base, w2_n50_fixed, w2_n100_base, w2_n100_fixed）"],"superseded_scale":["e2b/scale/w1_n50_base（STALL → 同参重跑 w1_n50_base_b 替换）","e2b/scale/w1_n100_fixed（STALL → 同参重跑 w1_n100_fixed_b 替换）"],"m4_selfcheck_note":"shared_pids 明细为 D-T2 候选，不参与判据"}
```

## N 缩放补跑（post-verdict exploratory）

- **状态**：`MEASURED_EXPLORATORY`（`e2b/scale/*`）。N=50/100 在冻结 verdict **之后**执行；`e2b/verdict.json.n_scale` 仍记录更早的 `BLOCKED(resource)` 声明（`evidence_status=unverified_declaration`），**未修改 verdict**。
- **不作超越结论**：四个 N=50/100 单元均满足 `baseline_collapsed`（baseline cps < 1.0 turn/s：W1 0.533/0.0167，W2 0.80/0.133）。比值 W1 **63.1×/1892×**、W2 **9.5×/78×** 是分母崩塌的算术产物，不是扩展性结论。
- **跨 N 不可当曲线**：N=20 steady 窗口 5 s；N=50/100 为 20/30/60 s（逐案 `evidence.detail.window_s`），且 `warmup_ready_all=false`。跨 N 的 cps 只能作「各 N 容量点」。
- **成套披露**：W2 N=50/N=100 treatment `turns_failed` 312 / 2224（WinError 10048 套接字耗尽，200 errors/案）；W1 N=100 baseline 23 个 connection-refused、W2 N=100 baseline 100 errors。W2 fixed 的 cps 是**降级器械下的下界**，不是容量上限。
- **证据回源**：`e2b/report/e2b_selfcheck.py` 逐单元从 `scale/*/M2LOOP.*.json` 复算 cps / turns / window / qmax / ratio / `baseline_collapsed` / `same_window`，并与 `e2b_stats.json` 对齐；红先证 4/4 均红（改动 stats 后 selfcheck 退出码 1），恢复后 sha256 逐字节一致。

## Round 2 · like-for-like N scale + shard capacity fix（2026-11-11）

- **容量修复**：`run_case.py --n-shards auto` → `n_shards = max(2, ceil(N/16)+1)`（上限 16），`target_sessions_per_shard=16`；每案写 `run_dir/shard_capacity.json` 与 `case_meta.shard_capacity`。N=50 → 5 shards / capacity 80；N=100 → 8 shards / capacity 128；`covers_n=true`。
- **旧树整体 superseded**：上轮 `e2b/scale/**`（8 个 N=50/100 单元）全部标 **`SUPERSEDED_WINDOW_MISMATCH`**——首轮各臂/各案 steady 窗不同（如 30 s vs 60 s），同 N 对不可比。旧树保留在盘、**不再作为判定输入**；本轮判定输入 = `e2b/scale_lfl/**`（同参数 like-for-like）。
- **新证据（只读）**：`e2b/scale_lfl/**`；参数全同 `--steady-ms 45000 --warmup-ms 1000 --drain-ms 8000 --poll-ms 200 --max-api-calls 3000`，completion=closed-loop turns。8 格 `status=PASS`，`same_params=true`。
- **简报数字回源校正（重要）**：
  - 任务简报表格 `turns_failed=0` **仅对 baseline 成立**；回源 `M2LOOP.*.json → evidence.detail.turns_failed`：fixed 臂为 **78 / 209（W1 N=50/100）、73 / 260（W2 N=50/100）**。本报告按实测值列出；该字段不影响 `completed_turns` / `cps`（全部案 PASS，`in_flight_at_end=0`）。
  - 简报 `shard_down_observed=0` 解释为 **blocking shard-down cases = 0**（无案件因 `EUREKA_SHARD_DOWN` 中止）；fixed 臂错误日志仍有 **38 条 transient 409 `EUREKA_SHARD_DOWN`**（`evidence.detail.errors`，未导致案件失败），已在 `metrics.N_SCALE_LFL.shard_fix.shard_down_transient_errors_detail` 如实登记。
  - 简报 `prev_shard_down=200` 解释为**上轮每降级 W2 案的 200 条 HTTP 错误**（其中 `EUREKA_SHARD_DOWN` 166/200 @N=50、175/200 @N=100）；上轮 `detail.errors` 的 shard-down 合计 **341**，已登记。
- **比值口径**：W1 67.4× / 157.8×；W2 56.6× / 408×。四格 baseline 全部 `baseline_collapsed`（cps < 1.0）；N=100 两格另满足 `baseline_floor`（turns ≤ 5）→ 全部标 **`denominator_floor_or_collapsed=true`**，**不作扩展性结论**。
- **容量平台**：W1 17.978 → 17.533 cps（−2.5%）、W2 8.800 → 9.067 cps（+3.0%），shards 5 → 8、capacity 80 → 128 → **吞吐平台 8.8–18 cps 由共享写路径/负载决定，不是 shard 数**。
- **扩容后不变量**：`aep_fixed_n50` 在 5 shards 下 **9/9 PASS**（AEP-1..5、migration、oom、scale_events、split_brain）；`aep_base_n50` = BLOCKED（pristine 无 AEP 控制，预期）。
- **证据回源 + 红先证**：`e2b_selfcheck.py` 逐格从 `scale_lfl/*/M2LOOP.*.json` + `shard_capacity.json` 复算 8 格 cps/turns/turns_failed/shards/capacity/covers_n/flags/ratio，并复算 AEP 9/9；红先证 2/2 均红（改 cps → 退出码 1；把 baseline `turns_failed` 0→312 → 退出码 1），恢复后 sha256 逐字节一致。

## Round 3 · shard 容量修复定档 + Tier B 稳态（2026-11-11）

- **修复对象澄清**：本轮修复的是 **blocking `EUREKA_SHARD_DOWN`**（上轮每降级 W2 案 200 条 HTTP 错误，其中 `EUREKA_SHARD_DOWN` 166/200 @N=50、175/200 @N=100）→ 本轮 **blocking shard-down = 0**；`--n-shards auto` 的公式为 `n_shards = max(2, min(16, ceil(N/16)+1))`，`target_sessions_per_shard=16`，N=50 → 5 shards/cap 80，N=100 → 8 shards/cap 128，`covers_n=true`。
- **Tier A（同参 like-for-like）**：`e2b/scale_lfl/**` 8 格，参数全同（`warmup 1000 / steady 45000 / drain 8000 / poll 200 / max-api 3000`），全部 `PASS`；比值 67.4×/157.8×/56.6×/408× 全部 `denominator_floor_or_collapsed=true`，**只作下界，不作扩展性结论**。
- **Tier B（A0 稳态，warmup 15000 ms）**：`e2b/scale_lfl2/**`；`w1_n50_fixed` 1671 turns / **37.133 cps** / tf 96 / wait 3.07 s；`w1_n100_fixed` 1603 / **35.622 cps** / tf 155 / wait 7.34 s；`w2_n100_fixed` 696 / **15.467 cps** / tf 133。W1 **37.13→35.62（−4.1%）**、shards 5→8 → **容量平台**。
- **UNDECIDABLE 保留（重要）**：`e2b/scale_lfl2/{w2_n50_fixed,w2_n50_fixed_b}` 与两个 baseline `{w1_n50_base,w1_n100_base}` = **`wall_stall:no-progress` (30 s) → UNDECIDABLE**（器械/预热试验），**不是产品红/绿**，不补任何 cps、不推定 baseline 稳态比值。Tier B 无 A0-vs-baseline 比值。
- **`_probe_warm15` 用途标注**：`e2b/scale_lfl/_probe_warm15` = **warmup 15000 ms 预热试验**（N=100, fixed），仅用于确定 Tier B 预热口径，**不是判定格**（其 cps 39.867 不入 Tier A/B 任何结论）。
- **失败构成（回源 `evidence.detail.errors`，逐条分类）**：blocking_shard_down **0**；transient 409 **67**（Tier A 38 / Tier B 29）；`EUREKA_NOT_READY` 503 **624**（354/270）；客户端 `WinError 10048` **546**（322/224，probe urllib 端口耗尽 = **D-T2 器械**）；other **17**（5/12）。**残余失败为器械/启动窗，非容量**。
- **不变量**：`aep_fixed_n50` 在 5 shards 下 **9/9 PASS**；`aep_base_n50` = BLOCKED（pristine 无 AEP 控制，预期）。
- **G9 定档**：`CAPACITY_EVIDENCE` → **`CAPACITY_FIXED`**（blocking_shard_down=0、covers_n、AEP 9/9、Tier A 同参；Tier B 稳态平台 + 4 UNDECIDABLE 如实登记）。
- **图**：`fig8_scale_capacity.png` 重绘（双轴 cps + n_shards；Tier A/B 分色；标 `covers_n`；STALL 标 UNDECIDABLE 不画 0）；新增 `fig10_shard_fix.png`（blocking SHARD_DOWN 200→0 + 失败构成堆叠）。
- **证据回源 + 红先证**：`metrics.CAPACITY_FIX_LFL` 由 `e2b_selfcheck.py` 逐格回源复算（Tier A/B cps/turns/shards/capacity/covers、failure_composition、plateau）；红先证 **2/2 均红**：① 把 `shard_fix.blocking_shard_down` 改成 200 → 退出码 1；② 把 Tier A W2 N=100 A0 cps 9.067→40 → 退出码 1；恢复后 sha256 逐字节一致。

