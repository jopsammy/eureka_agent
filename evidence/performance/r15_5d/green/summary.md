# R15.5d · G1 绿测（A_clean, post-F2）· 汇总

> 角色：叶（测量）。只跑既有 harness，未改产品代码 / harness。
> 证据批：**G1 绿测批次**（case id 前缀 `g1_`），与 M1 红测（`c01..c09`）物理隔离；红证据原件保留，快照见 `green/_red_machine_snapshot/`。
> 日期：2026-11-18T21:17:38；arm=`clean`；offset 65 / `dev-65`；模型 `deepseek:deepseek-flash`。

## 1. 结论（绿判定）

**`NOT_GREEN(D_DOM_p50=199.7>100;D_commit_p50=189.9>175.88)`** — n_valid=6 / n_attempted=12。

- 绿判据① `D_DOM p50 <= 100`：**不满足**（实测 p50=**199.7**）。
- 绿判据② `D_commit p50 不劣化 (<= 175.88)`：**不满足**（实测 p50=**189.9**，Δ=57.1）。

> F2 确实降低了 D_DOM（红 p50=339.2 → 绿 p50=199.7，Δ=-139.5 ms / -41.1%），但**未达到 ≤100**，且 D_commit p50 相对红测上界劣化。故按冻结判据为 **NOT_GREEN**。

## 2. 与红测并排对照

| 指标 | RED (pre-F2) | GREEN (post-F2) | Δ |
|---|---|---|---|
| n_valid | 7 | 6 | — |
| D_DOM p50 | 339.2 | **199.7** | -139.5 |
| D_DOM p95 | 502.89 | 261.08 | — |
| D_DOM min/max | 29.3 / 518.7 | 168.5 / 270.1 | — |
| D_commit p50 | 132.8 | **189.9** | 57.1 |
| D_commit p95 | 175.88 | 263.38 | — |

- 对照阈值：绿 D_commit p50 须 ≤ `max(red p50=132.8, red p95=175.88)=175.88`；实测 189.9。

## 3. 逐样本（全部 valid + invalid，全分量）

| case | 实例 | valid | D_total | A_main | B_render | D_commit | **D_DOM** | sessions@decide | 器械4项 | ui_flips | invalid/blocked 原因 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| g1_c01 | batch1 | ✅ | 698.3 | 137.2 | 561.1 | 286.0 | **270.1** | 2 | 4/4 | 1 | — |
| g1_c02 | batch1 | ✅ | 578.5 | 251.4 | 327.1 | 151.0 | **168.5** | 4 | 4/4 | 1 | — |
| g1_c03 | batch1 | ❌ | null | null | null | null | **null** | null | 1/4 | 0 | BLOCKED:resource_avail_low |
| g1_c04 | batch2 | ✅ | 576.3 | 170.9 | 405.4 | 191.7 | **210.5** | 6 | 4/4 | 1 | — |
| g1_c05 | batch2 | ❌ | null | null | null | null | **null** | null | 1/4 | 0 | BLOCKED:resource_avail_low |
| g1_c06 | batch2 | ❌ | null | null | null | null | **null** | null | 1/4 | 0 | BLOCKED:resource_avail_low |
| g1_c07 | batch3 | ✅ | 496.9 | 109.4 | 387.5 | 195.5 | **188.9** | 10 | 4/4 | 1 | — |
| g1_c08 | batch3 | ✅ | 578.9 | 114.3 | 464.6 | 188.1 | **234.0** | 12 | 4/4 | 1 | — |
| g1_c09 | batch3 | ❌ | null | null | null | null | **null** | null | 1/4 | 0 | BLOCKED:resource_avail_low |
| g1_c10 | batch4 | ✅ | 502.9 | 146.8 | 356.1 | 176.5 | **176.0** | 14 | 4/4 | 1 | — |
| g1_c11 | batch4 | ❌ | null | null | null | null | **null** | null | 1/4 | 0 | BLOCKED:resource_avail_low |
| g1_c12 | batch4 | ❌ | null | null | null | null | **null** | null | 1/4 | 0 | BLOCKED:resource_avail_low |

- 器械自检 4 项：valid 样本 **6/6** 全真（DOM 命中 / 注入可检索 / 端口 owner∈自起树 / raw+五分量）。
- D_DOM 缺失样本一律 `null` + `null_reason`（不读 0）；invalid 各带 F40 `BLOCKED(resource_avail_low)`，`D_DOM_null_reason=no_observation:f40_BLOCKED:resource_avail_low`。
- `post_idle` 全为 `null`，`null_reason=f02r9b_instrument_off`（clean 臂天然，未伪造 0）。
- 逐样本 mtime（G1 绿批，区分 M1 红批 c01..c09 的 20:21–20:36）：
  g1_c01=2026-11-18T21:01:43；g1_c02=2026-11-18T21:02:52；g1_c03=2026-11-18T21:03:22；g1_c04=2026-11-18T21:06:24；g1_c05=2026-11-18T21:07:19；g1_c06=2026-11-18T21:07:25；g1_c07=2026-11-18T21:10:36；g1_c08=2026-11-18T21:11:46；g1_c09=2026-11-18T21:11:50；g1_c10=2026-11-18T21:14:55；g1_c11=2026-11-18T21:15:25；g1_c12=2026-11-18T21:15:27

## 4. 聚合（6 valid）

| 指标 | p50 | p95 | min | max | n |
|---|---|---|---|---|---|
| D_DOM | 199.7 | 261.1 | 168.5 | 270.1 | 6 |
| D_commit | 189.9 | 263.4 | 151.0 | 286.0 | 6 |
| A_main | 142.0 | 231.3 | 109.4 | 251.4 | 6 |
| B_render | 396.4 | 537.0 | 327.1 | 561.1 | 6 |
| D_total | 577.4 | 668.5 | 496.9 | 698.3 | 6 |

- 百分位：线性插值（`redfirst_r155c.percentile`，与红测/aggregate 同口径）。

## 5. 语义红线核对（attr_term / attr_state / completed-unknown / endedAt）

- **动态**：valid 样本中 `ui_flips` 非空且 `path_at_flip.consistency=true` 的计数 = **6/6**（`ui_flips` 仅在 `data-cluster-state∈{cancelled,failed}` 或 `data-cluster-terminated=true` 时置位 ⇒ attr_term/attr_state 仍为终态）。
- **静态**：F2 改前/改后 diff——`terminalFacts.ts` **+25 / -0**（仅新增批通知原语，`rememberTerminalFact` 的 endedAt 单调判据与 `cancelled/failed` 终态取值 **逐字未动**）；`subagentTerminal.ts` 状态机注释保留；`useClusterTerminalFacts.ts` 仅移出 localStorage 写。
- 结论：**completed/unknown 未合并；endedAt 未被调小**（单调 guard 未删改）。

## 6. 墙与 cleanup

| 实例 | start→readiness | cases 批 | 单案墙 |
|---|---|---|---|
| batch1 | 160.7s | 168.1s | 67.8 / 68.5 / 28.6 |
| batch2 | 76.3s | 128.7s | 67.3 / 53.8 / 4.4 |
| batch3 | 74.9s | 141.8s | 67.4 / 68.3 / 3.2 |
| batch4 | 77.2s | 99.5s | 66.9 / 28.4 / 1.3 |

- 单案 <120s、批 <285s；F40 各自 120s 硬墙。
- cleanup **PASS**；五口全 free；共享面 `8770=[28480]/23336=[9712]/23333=[19856]/4096=[]` 前后不变（独立 netstat 复核一致）；`residue=[]`；avail 8218MB。

## 7. 证据路径

- 绿样本：`arms/clean/cases/g1_c*/case.json`（harness 写）；`out/g1_c*/timeline.json`
- 红快照：`green/_red_machine_snapshot/`（cases c01..c09 + aggregate/state/preflight/cleanup）
- 本汇总：`green/summary.json` / `green/summary.md`
- 红汇总（对照源）：`red/summary.json` / `red/summary.md`

## 8. 残余 / 说明（不越权结论）

- 6 invalid attempts are BLOCKED(resource_avail_low) from the F40 adapter (host free memory dipped under the 6144MB floor), NOT product failures and NOT counted as red/green.
- Green ids use prefix g1_ to keep the frozen red evidence (c01..c09) intact; harness aggregate() only reads c* => green aggregated here with identical percentile.
- sessions@decide = truth-DB count(session.created WHERE appended_at_ms<=t_decide), same definition as red summary.
- No retry of the same case id; per-instance attempted <= 6 (3 per instance x 4).
- post_idle null on clean arm (F02R9B=0), recorded with null_reason, not 0.
