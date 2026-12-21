# R17+ · 终止时延：语义对齐后的旧/新根终止对比与技术归因

> 2026-11-23 · R17+ 语义对齐中层 · child-stop 沿用；root-stop 重做旧核基线，口径与 V16 冻结谓词一致。

## 首屏结论

1. **root-stop（V16 同谓词 / 10 节点 / n=21）**：旧核 **993.5 / 1144.8**，新核 V16 **1179.6 / 1357.7**（p50 / p95，ms）。旧核快 **186.1 ms**（新核慢 18.7%），p95 快 **212.9 ms**（新核慢 18.6%）。
   - 可靠性：旧核 6/21 在暂停后根又回到 running（未停住整树），新核 0/21；剔除这 6 例后旧核 p50 = 1058.7 ms（n=15），仍快于新核。
2. **差距定位（均值）**：新核 kernel abort 更快（A_kernel 404.7 vs 495.0，-90.3 ms），渲染到 DOM 也略快（C_render 141.3 vs 165.6，-24.3 ms）；但新桥从 kernel terminal 到 renderer 事件慢 **+328.8 ms**（B_bridge 629.1 vs 300.3）。净差 +214.3 ms 由桥段主导。
3. **child-stop（沿用）**：旧核 417.6 → 当前 207.3（-50.4%），p95 692.8 → 258.6（-62.7%）。

## 语义对齐（一句话）

两端都按 V16 冻结谓词取首个根终止 DOM flip（state cancelled/failed 优先），同为 10 节点、真实可信指针、n=21；旧核不再用 13n 口径。waiting_children 只是子树投影未结算的同一 root-cancel 事件（V16 自身 6/21 亦然），不另立整树终态口径。

对齐项：`state in {cancelled,failed} | terminated=true | activity=terminal | node_terminal in {cancelled,failed} (first wins, V16 frozen order)`；树型 `root 1 + 3 root children + 6 grandchildren = 10`；`t_stop` = CDP trusted pointer pause click；`t_ui` = first root DOM flip under the predicate；`D_total` = `t_ui - t_stop`；n=21。

## root 旧/新对比（n=21）

| 口径 | p50 | p95 | min | max | mean | n | invalid | 来源 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| old kernel, V16 frozen flip predicate, 10-node | 993.5 | 1144.8 | 626.5 | 1172.2 | 960.9 | 21 | 0 | `test_reports/r17plus/arms/old_root/runs/OR_N21_10N_POLICY/SUMMARY.json` |
| V16, V16 frozen flip predicate, 10-node | 1179.6 | 1357.7 | 841.6 | 1358.4 | 1175.2 | 21 | 2 | `test_reports/r17_rerun_v4_20261122/runs/R17_ROOT_N21V16/REPORT.md` |

## 差距拆解（均值，逐段可加）

| 段 | 含义 | 旧核 | 新核 | Δ(新−旧) |
|---|---|---:|---:|---:|
| A_kernel | t_stop -> kernel terminal anchor | 495.0 | 404.7 | -90.3 |
| B_bridge | kernel terminal -> renderer eureka:cluster-terminal event (bridge + main process) | 300.3 | 629.1 | +328.8 |
| C_render | renderer event -> root DOM flip (commit + render) | 165.6 | 141.3 | -24.3 |
| **D_total** | 端到端 | **960.9** | **1175.2** | **+214.3** |

- **B_bridge** = kernel terminal（旧核 aborted message `time.completed`；新核 `session.terminal.appended_at_ms`）→ renderer `eureka:cluster-terminal` 事件到达时刻。它覆盖 U0 桥 / 主进程终态帧送达。
- **C_render** = renderer 事件 → root DOM flip，覆盖 store 提交与 DOM 渲染。
- 结论：新核终止更快、渲染也略快，但**新桥把终态送到 renderer 的那一段多出 328.8 ms**；这解释了端到端 +214.3 ms（mean）/ +186.1 ms（p50）的净差。

## 图

- **Fig1** child-stop 曲线（沿用，原样保留）：R1–R17，R13.5 old/new，R17-P5。
- **Fig2** root-stop 对齐后旧/新延迟（p50/p95，n=21）。
- **Fig3** root 延迟分段（A_kernel / B_bridge / C_render，均值）。
- **Fig4** 均值瀑布：净差由 B_bridge 主导。

## 证据与复算

- 旧核 n=21：`test_reports/r17plus/arms/old_root/runs/OR_N21_10N_POLICY/SUMMARY.json`；拆解：`test_reports/r17plus/arms/old_root/runs/OR_N21_10N_POLICY/DECOMP.json`。
- 新核 V16 n=21：`test_reports/r17_rerun_v4_20261122/runs/R17_ROOT_N21V16/REPORT.md`；拆解：`test_reports/r17_rerun_v4_20261122/runs/R17_ROOT_N21V16/DECOMP.json`。
- 复算：`python test_reports/r17plus/_decomp_posthoc.py old-policy test_reports/r17plus/arms/old_root/runs/OR_N21_10N_POLICY test_reports/r17plus/arms/old_root/kernel_data/opencode-old.db old`；新核同脚本 `new-v16 ... new`。
- 唯一入口 F40；真实可信指针；四值；旧核 21/21 valid，新核 V16 21 valid + 2 invalid(dom_flip_missing)。

## 附录：谓词组成、口径历史与诊断

- **同一谓词下的 activity 组成**：旧核 flip 时 `terminal` 3 / `waiting_children` 18；新核 15 / 6。`waiting_children` 是子树投影尚未结算的同一 root-cancel 事件，不是第二套终态定义。
- **根是否恢复运行**：旧核 6/21 在 flip 后根又回到 running（暂停未停住整树），新核 0/21。剔除这 6 例后，旧核 p50 = 1058.7 ms（n=15），仍快于新核；结论方向不变。
- **已作废**：`O-R-13n-808.2` = 808.2 ms；原因：13 nodes and root activity=waiting_children (early flip); not the V16 10-node event。不进入图表与结论。
- **严格 activity=terminal（非对照）**：旧核 p50 = 3875.9 ms（n=21），新核单例 4204.7 ms；两端都被 ~3–4s 的子树活动投影滞后主导，故不作为 V16 对照口径。

---

*本报告由 `make_r17plus_report.py` 与 `R17PLUS_DATA.json` 生成。*
