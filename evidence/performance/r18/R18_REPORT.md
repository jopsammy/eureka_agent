# R18 · 终止时延修复验证报告（实测定稿）

> 2026-11-24 · R18 报告叶（续接）· **实测定稿**：root 修复后 n=21 PASS；child 正式 n=21 同 target child-stop = `FAIL`（p95 回归，p50 中枢与 R17 P5 207.3 一致），如实报。

## 首屏结论

1. **root-stop（R18_FIX_ROOT · 默认 async join · F40 hard · 真实指针 · 10n · V16 frozen predicate · n=21）**：修复后 **811.4 / 976.0**（p50 / p95，ms），mean 823.2，min 684.4，max 1020.8，verdict **PASS**，product_anomaly_n=0。
   - **显著优于旧核**：p50 差=-182.1，95% CI [-286.6, -98.2]（上界<0）；mean 差=-137.7，95% CI [-219.5, -50.5]。
   - 旧核 993.5 / 1144.8 → 修复后 811.4 / 976.0：p50 低 182.1 ms；p95 低 168.8 ms。
2. **差距定位（均值）**：B_bridge 未修 629.1 → 修复 **481.0**（-148.1 ms）；A_kernel 未修 404.7 → 修复 268.7；C_render 未修 141.3 → 修复 73.5。修复后 D_total mean 823.2。
3. **child-stop（R18_FIX_CHILD2 · 同 target child-stop · F40 hard · n=21）**：p50 **209.8** / p95 **2049.1**（mean 430.2，min 180.2，max 2814.1，ms）；verdict **FAIL(p95>300)**（p50<300 ✅ / p95≥300 ❌ 尾部回归）。与 R17 P5 207.3 对照，p50 Δ+2.5 ms（中枢一致）。

## 修复前后对比（B_bridge 面）

| 项 | B_bridge mean (ms) | 状态 | 来源 |
|---|---:|---|---|
| 旧核 | 300.3 | MEASURED | `test_reports/r17plus/arms/old_root/runs/OR_N21_10N_POLICY/DECOMP.json` |
| 新核未修 | 629.1 | MEASURED | `test_reports/r17_rerun_v4_20261122/runs/R17_ROOT_N21V16/DECOMP.json` |
| **新核 R18 修复后** | **481.0** | MEASURED | `test_reports/r17_rerun_v4_20261122/runs/R18_FIX_ROOT/DECOMP.json` |

- B_bridge 修复 vs 未修 = **-148.1 ms**；修复 vs 旧核 = 180.7 ms。
- **B_bridge** = kernel terminal → renderer `eureka:cluster-terminal` 事件到达；**C_render** = renderer 事件 → root DOM flip。

## root 旧 / 新未修 / 修复后 对比（n=21）

| 口径 | p50 | p95 | min | max | mean | n | invalid | verdict | 来源 |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| old kernel, V16 frozen flip predicate, 10-node | 993.5 | 1144.8 | 626.5 | 1172.2 | 960.9 | 21 | 0 | PASS | `test_reports/r17plus/arms/old_root/runs/OR_N21_10N_POLICY/SUMMARY.json` |
| V16, V16 frozen flip predicate, 10-node (pre-R18-fix) | 1179.6 | 1357.7 | 841.6 | 1358.4 | 1175.2 | 21 | 2 | PASS | `test_reports/r17_rerun_v4_20261122/runs/R17_ROOT_N21V16/REPORT.md` |
| new kernel AFTER R18 fix (async join), V16 frozen flip predicate, 10-node | 811.4 | 976.0 | 684.4 | 1020.8 | 823.2 | 21 | 0 | PASS | `test_reports/r17_rerun_v4_20261122/runs/R18_FIX_ROOT/SUMMARY.json` |

## 显著性（bootstrap，5000 resample，seed 20261124）

- p50 差 = **-182.1**，95% CI **[-286.6, -98.2]**（上界<0 → 显著）。
- mean 差 = **-137.7**，95% CI **[-219.5, -50.5]**。
- 判读：root p50 811.4 < 993.5 且 p50 CI 上界 < 0 → 显著优于旧核；p95 976.0 < 1144.8
- 方法：nonparametric bootstrap, nearest-rank p50 (matches runner + baseline DECOMP), 5000 resamples, seed 20261124 — new (R18 fix) vs old kernel

## child（正式 n=21 · FAIL(p95) 如实 + 器械修复 + 红先证）

- **正式 n=21**（attempts=23，valid=21，invalid=2：tree_short_model×1 / pointer_not_real×1）：p50 **209.8** / p95 **2049.1** / mean 430.2 / min 180.2 / max 2814.1（ms）。
- **verdict = `FAIL(p95>300)`**：p50<300 ✅，p95≥300 ❌；全部 valid 样本 `terminal_kernel_scope=child`。
- **尾样本 3/21（D_total≥300ms）**：392.3 / 2049.1 / 2814.1 —— 均为窗口内真实 `state:cancelled` 目标 DOM flip、`trusted_n=2`、`flip_late_rescued=false`（非器械救回，如实报）。
- **对照 R17 P5**：p50 207.3 → **209.8**（Δ+2.5 ms，中枢一致）；p95 258.6 → **2049.1**（尾部回归，FAIL p95）。
- **器械修复（非产品）**：child-stop now derives kernel terminal evidence from the TARGET child session (L.kernel_ids_for([target])) instead of root; root path unchanged; DOM watch_ids=[target] unchanged；`product_semantics_changed=false`；py_compile OK。
- **红先证**：旧 pilot 正确样本 → `selfcheck_failed`（`terminal_kernel_scope=root`、`terminal_count=0`；旧 5/5 见 `runs/R18_FIX_CHILD/samples.jsonl`，AB red 见 `test_reports/r18/_ab/red/`）；新 pilot green ×3 均 PASS、`terminal_kernel_scope=child`、`terminal_count=1`（D_total 140.5 / 154.2 / 159.5）。
- 来源：`test_reports/r17_rerun_v4_20261122/runs/R18_FIX_CHILD2/SUMMARY.json`；汇总 `test_reports/r18/R18_FIX_CHILD_RESULT.json`。

## child 尾因归因（popper）

- **18/21 快**：A_ker≈34.0 / B_render≈176.0 ms（leader 复算）；**3 尾跨进程分裂**（1 例 A 内核/main、2 例 B renderer），全在**每段第 3–4 例（热身之后）**；tail avail 中位 7457.7 vs fast 7677.0（≈−219MB）。

| 尾样本 | seg | seg_pos | D_total | A_ker | B_render | avail@case(MB) | 分裂侧 |
|---|---:|---:|---:|---:|---:|---:|---|
| `P5SSV4-S3-03-20261123T203838Z` | 3 | 3 | 392.3 | 44.6 | 347.7 | 7332.8 | renderer(B) |
| `P5SSV4-S3-04-20261123T203939Z` | 3 | 4 | 2049.1 | 1869.3 | 179.8 | 7457.7 | kernel/main(A) |
| `P5SSV4-S4-04-20261123T204638Z` | 4 | 3 | 2814.1 | 27.7 | 2786.4 | 7714.3 | renderer(B) |

- **CHILD3 佐证（非正式分布）**：attempt4 ~12.2GB：n=17 / p95 266.9 / 0 tail；attempt2：n=18 / p95 241.2；跨 4 attempts / 52 valid 仅 1 例 ≥300（334.8ms @ high avail 7721.6MB，无跨进程分裂）。
- **CHILD3 直阻**：未能一次达 n≥21 的直接原因 = 另一独立 UI 指针/anchor 回归 pointer_step_select:hit_not_in_anchor（HUD/治理面板覆盖命中点），~7GB 与 ~13GB 均发生（与 RAM 无关）。
- **结论（尾因）**：尾因 = 宿主可用内存/事件循环抖动 + 段内累积（低 avail 带 ~7.3–7.7GB、段位 3–4 易发；跨进程分裂方向真实但不与 avail 成比例；高 avail 下尾消失、p95 回落到 266.9/241.2）。不是确定性产品逻辑缺陷；不是 child-terminal 器械（该器械已修且红先证绿）。
- **产品侧**：child-stop 中心 p50 稳定（209.8 ≈ R17 P5 207.3；CHILD3 181–209）；B_render≈176ms 为真实渲染成本（候选优化，未修，design 面），非尾因。
- **器械侧**：已修（红先证 old selfcheck_failed → new PASS×3）；未修：pointer_step_select:hit_not_in_anchor（rp_v3.py:538-543 / stop_pilot_r17.py:2193,227,235；UI overlay 覆盖命中点）。
- **残余风险**：宿主 avail <~7.5GB 时，child-stop p95 可能偶发 2–3s 抖动尖峰（环境，非产品逻辑）；建议时延 KPI 在宿主 avail ≥~9–10GB 下测（与资源门一致）。

## 差距拆解（均值，逐段可加）

| 段 | 含义 | 旧核 | 新核未修 | 新核R18修复后 |
|---|---|---:|---:|---:|
| A_kernel | t_stop -> kernel terminal anchor | 495.0 | 404.7 | 268.7 |
| B_bridge | kernel terminal -> renderer eureka:cluster-terminal event (bridge + main process) | 300.3 | 629.1 | 481.0 |
| C_render | renderer event -> root DOM flip (commit + render) | 165.6 | 141.3 | 73.5 |
| **D_total** | 端到端 | **960.9** | **1175.2** | **823.2** |

## 图（每图标注 n / 来源 / 一句读图结论）

### Fig1 · child-stop 曲线
- **n**：各点 `n=`；R18 child 正式 n=21。
- **来源**：`test_reports/r17plus/R17PLUS_DATA.json`（R1–R17）；R18 `test_reports/r17_rerun_v4_20261122/runs/R18_FIX_CHILD2/samples.jsonl`。
- **读图**：R10 断崖 363.4 → P5 207.3 → **R18 p50 209.8（Δ+2.5，中枢一致）**；R18 尾部 392/2049/2814 → **p95 2049.1 FAIL**（尾因=宿主抖动+段内累积；高 avail p95≤266.9、分裂未复现）。

### Fig2 · root-stop p50/p95（旧 / 新未修 / 修复后）
- **n**：21 / 21 / 21（修复后 valid 21，invalid 0，PASS）。
- **来源**：旧 `.../OR_N21_10N_POLICY/SUMMARY.json`；未修 `.../R17_ROOT_N21V16/REPORT.md`；修复 `.../R18_FIX_ROOT/SUMMARY.json`。
- **读图**：993.5/1144.8 → 1179.6/1357.7 → **811.4/976.0**（修复后最低）。

### Fig3 · B_bridge 修复前后 + 分段 A/B/C
- **n**：21 / 21 / 21。
- **来源**：三段 `DECOMP.json`（旧/未修/修复）。
- **读图**：B_bridge 300.3 → 629.1 → **481.0**；A 495.0→404.7→268.7；C 165.6→141.3→73.5。

### Fig4 · 全局同构投递链（tool.call/调度/subagent/UI terminal）与 R18 修复点
- **n**：n/a（链路示意，非实测统计）。
- **来源**：R18 修复（`execution.py:1180/1262`）+ 桥/主进程链路（`sessionStreamDelivery.ts`）。
- **读图**：R18 修复 = 内核 interrupt 后台 join（解除 202 同步阻塞）；其余 bridge→SSE→delta→IPC→renderer 链由 tool.call/调度/subagent/UI terminal 同构共用。

## 修复代码 / 变更档 / 回滚

- **修复代码**：modules/模块i_EurekaProkaryon/session/execution.py — interrupt() 落 terminal 后改为后台 join（不阻塞 202 返回）+ EUREKA_INTERRUPT_JOIN_SYNC 回滚开关 + test_cancel 更新。
- **变更档**：`.trae/documents/20261124_模块0_R18停止时延内核join异步化.md`
- **回滚**：设 EUREKA_INTERRUPT_JOIN_SYNC=1（或单行改回同步 _join_worker，默认 500ms）。

## 证据与复算

- 修复后 root n=21：`test_reports/r17_rerun_v4_20261122/runs/R18_FIX_ROOT/SUMMARY.json`；拆解：`.../R18_FIX_ROOT/DECOMP.json`；样本：`.../R18_FIX_ROOT/samples.jsonl`；汇总：`test_reports/r18/R18_FIX_ARM_RESULT.json`。
- 旧核 root n=21：`test_reports/r17plus/arms/old_root/runs/OR_N21_10N_POLICY/SUMMARY.json`；未修新核 root n=21：`test_reports/r17_rerun_v4_20261122/runs/R17_ROOT_N21V16/REPORT.md`。
- 本报告由 `make_r18_report.py` 真实读取上述冻结文件生成。

---

*R18 实测定稿，由 `make_r18_report.py` 与 `R18_DATA.json` 生成。*
