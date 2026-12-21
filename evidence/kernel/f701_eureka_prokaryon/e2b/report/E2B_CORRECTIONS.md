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

## Round 4 · P1 容量/就绪 + D-T2 器械修复与 like-for-like 复测（2026-11-12）

- **本轮判定输入**：`e2b/scale_lfl3/**`（8 个 canonical 单元：`{w1,w2}_n{50,100}_{base,fixed*}`），参数与 Round 2 全同（`steady 45000 / warmup 1000 / drain 8000 / poll 200 / max-api 3000`），W1=fake / W2=real `deepseek-flash`，completion=closed-loop turns。判定见 `metrics.P1_DT2_FIX_LFL`。
- **修复前对照（同 N 同 workload，只读）**：`full/regress/capacity/runs/{b3_r1,b4_r1}`（stdout 全量计数）——N=50 **409=315 / 503=151 / 10048=135（errors 列表封顶 200 时 45）/ tf=204**；N=100 **409=18 / 503=321 / 10048=220（列表 73）/ tf=189**。brief 的 N=100 `10048=73` 即 errors 列表口径，stdout 全量为 220；两口径均登记，未改写证据。
- **修复后**：fixed 臂 N=50 / N=100 的 **capacity 409 / 503 / client-10048 = 0 / 0 / 0**（`w1_n50_fixed_d` 2517 turns 55.93 cps；`w1_n100_fixed_d` 2222 turns 49.38 cps；`w2_n50_fixed` 2122 / 47.16；`w2_n100_fixed` 2032 / 45.16）。`w1_n100_fixed_d` 的 **4 个 tf 是业务层 `EUREKA_SESSION_TERMINAL`**，计入 `turns_failed`，不计入 capacity 409。
- **修复链（4 步，每步只解决一层，残差逐步迁移）**：S1 容量由声明 N 派生 → 残差 409=45（`w1_n50_fixed`）；S2 per-shard `/healthz` 就绪（`wait_ready`）→ 409=36（`w1_n50_fixed_b`）；S3 **+1 headroom** → N=50 0/0/0（`w1_n50_fixed_c`），但 N=100 仍 **503=196**（`w1_n100_fixed_c`，event 通道未修）；S4 event 通道线程本地 keep-alive + 有界重连 → 0/0/0（`w1_n100_fixed_d`）。
- **「+1 headroom」口径（重要）**：`n_shards = max(min_shards, ceil(N/target) + 1)`，N=50→5/cap 80、N=100→8/cap 128，`derived_from_n=true`；**`target_sessions_per_shard` 仍为 16**，额外分片是**覆盖在途会话槽释放滞后的容量预留**，**不是放宽判据、不是阈值变更**。
- **D-T2 器械修复红先证**（`full/fix_dt2/redfirst_keepalive.json`）：`red_ok=true` / `green_ok=true`；no-reuse 100 请求 → 100 连接（RED）；reuse 100 请求 → 8 连接 / 92 命中 / `winerror_10048=0`（GREEN）；主动断连 40/40 成功（39 重连）；注入 10048 3/3 成功（2 次瞬态重试）；永不恢复 → 抛错并带 `transient_exhausted=true`；SSE 事件+心跳可读且不卡池。`EUREKA_PROBE_NO_REUSE=1` 仅供红先证。
- **测试**：模块全量 **239 passed**（含新增 `aep/test_capacity.py` **8**、`metrics/test_keepalive.py` **5**）；AEP 不变量 **18/18**（fixed 9 + adaptive 9）。
- **N=20 冒烟（5 s 窗，不入判定）**：W1 **64.2 cps**、W2 **30.2 cps**、0 错误。
- **SUPERSEDED（限本轮口径）**：
  - `e2b/scale_lfl/*` → **SUPERSEDED**（无 headroom / 无 `wait_ready`；其 §3.4/§3.5 历史读数保留、不重写）。
  - `e2b/scale_lfl2/*` → **SUPERSEDED**（warmup 15 s 的 STALL 试验；本轮不作容量证据）。
- **PROCESS_STEP（不入判定，按时序列出）**：`w1_n50_fixed`（无 headroom，409=45）→ `w1_n50_fixed_b`（wait_ready，409=36）→ `w1_n50_fixed_c`（headroom，N=50 409=0）→ `w1_n100_fixed_c`（headroom，N=100 503=196，event 通道未修）→ `w1_n100_fixed_d`（event keep-alive，0/0/0）。
- **G9 定档**：`CAPACITY_FIXED` → **`CAPACITY_FIXED_VERIFIED`**（0/0/0 + `derived_from_n` +1 headroom + AEP 18/18 + D-T2 red-first + 239 passed）。**N≥50 仍标容量点**：baseline 仍 `baseline_collapsed`（0.02–0.36 cps，N=100 仅 1–2 turns）→ 比值只作下界，不宣称扩展性 / world-class / FULL 完成。
- **图**：新增 `fig11_p1_dt2_fix.png`（修复链阶梯：409/503/tf/cps 四线）与 `fig12_lfl3_capacity.png`（4 格 cps，双轴 shards）；`fig8_scale_capacity.png` 保留历史并标注 **PRE-FIX**。
- **证据回源 + 红先证**：`e2b_selfcheck.py` 新增 `P1_DT2_FIX_LFL` 回源复算（before stdout/errors 双口径、after 8 格 0/0/0、fix_chain 残差、derived 容量与 headroom、D-T2 red_ok/green_ok、n20 冒烟、239/18）；`e2b_p1_dt2_redproof.py` 红先证 **2/2 均红**：① 把 after N=50 的 `409` 改回 **315** → 退出码 1；② 把 `shard_capacity.N50.headroom` 改成 **0** → 退出码 1；恢复后 sha256 逐字节一致。

```json
{"p1_dt2":{"round":"P1 capacity/readiness + D-T2 probe reuse","judged_input":"e2b/scale_lfl3/**","before":{"N50":{"409":315,"503":151,"10048_errors_list":45,"10048_stdout":135,"turns_failed":204},"N100":{"409":18,"503":321,"10048_errors_list":73,"10048_stdout":220,"turns_failed":189}},"after_capacity_errors":{"N50":"0/0/0","N100":"0/0/0"},"fix_chain":["S1 derived capacity -> 409=45","S2 wait_ready -> 409=36","S3 +1 headroom -> N50 0/0/0, N100 503=196","S4 event keep-alive -> 0/0/0"],"shard_capacity":{"N50":{"n_shards":5,"capacity":80,"derived_from_n":true,"headroom":1},"N100":{"n_shards":8,"capacity":128,"derived_from_n":true,"headroom":1}},"probe_reuse":{"red_ok":true,"green_ok":true},"tests":{"suite_passed":239,"test_capacity":8,"test_keepalive":5},"aep_invariants":"18/18","g9":"CAPACITY_FIXED_VERIFIED"},"superseded_for_p1_dt2":["e2b/scale_lfl/*（no headroom / no wait_ready）","e2b/scale_lfl2/*（STALL warmup trials）"],"process_steps":["e2b/scale_lfl3/w1_n50_fixed","e2b/scale_lfl3/w1_n50_fixed_b","e2b/scale_lfl3/w1_n50_fixed_c","e2b/scale_lfl3/w1_n100_fixed_c","e2b/scale_lfl3/w1_n100_fixed_d"]}
```

## SOFT-R5-1 / SOFT-R5-2 处置（2026-11-12）

| 项 | 状态 | 证据 |
|---|---|---|
| **SOFT-R5-1** listen backlog 5→128 不生效（构造后才赋值） | **已修**：改为**实例化前以类属性注入** `request_queue_size`（`session/http_api.py::make_server`），并新增 `session/test_http_backlog.py` 2 例（spy `socket.listen`，断言 128/64 在构造期出现） | `session/http_api.py`、`session/test_http_backlog.py` |
| **SOFT-R5-2** baseline abort 用旧轮数值 | **已修**：更正为 like-for-like 复测值 **86 / 200 / 88 / 199**（W1 N50 / W1 N100 / W2 N50 / W2 N100）；旧 88/192/94/97 标注为历史口径 | `E2B_REPORT.md/html` |
| 测试夹具隔离（D-T4） | `session/test_settings.py::_pool()` 固定 `mem_watermark_mb=1, avail_floor_mb=1`，避免宿主机内存水位导致 `EUREKA_BAD_CONFIG` 假红 | 88 passed（session） |

> 说明：R5 时点的 backlog 修复声明**不成立**（仅赋值不生效）；本表为**修复后**状态，报告正文如需引用该子项，须引用本表时间点。
