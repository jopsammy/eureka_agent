# R15.5d · M1 红测（A_clean）· 汇总（补样至 n≥6）

> 角色：叶（测量）。只跑既有 harness，未改任何产品代码 / harness 逻辑。
> 纪律：G0（Zero/lelouch）→ `popper-sword` → `popper-sword-coding`；先布探针后判定；探测候选不写成结论；不挑样/不加样凑红。
> 日期：2026-11-18；arm=`clean`；offset 65 / `dev-65`；模型 `deepseek:deepseek-flash`。

## 1. 结论（红判据）

**`RED_CONFIRMED`** —— `n_valid=7`（≥6）且 **`D_DOM p50=339.2 > 300`**。

- harness 自聚合判据：`PRODUCT_PATH(reason=p50_ge_300)`。
- 分布双峰：快簇 `29.3 / 36.1`，慢簇 `285.4 / 339.2 / 341.1 / 466.0 / 518.7`（2 快 + 5 慢）。中位落在慢簇，故 p50>300。
- 历史同码红证据（**非本轮样本**，仅对照）：R15.5c A_clean p50=415.5(n=6)；X0 p50=441.1(n=7)。

## 2. 分实例 / 累计

| 实例 | 尝试 | valid | cases | 该实例 D_DOM(valid) | 该实例 p50 |
|---|---|---|---|---|---|
| batch1 | 3 | 3 | c01,c02,c03 | 285.4 / 36.1 / 466.0 | 285.4 |
| batch2 | 3 | 1 | c04,c05*,c06* | 29.3 | 29.3 |
| batch3 | 3 | 3 | c07,c08,c09 | 339.2 / 518.7 / 341.1 | 341.1 |
| **累计** | **9** | **7** | — | 见下 | **339.2** |

- 每实例尝试 3 ≤ 上限 6；未重新 provision（仅 start/stop，避免数据漂移）。
- 达 6 valid 即停：batch3 后累计 7 valid，故不再补样。

## 3. 逐样本（全部 valid + invalid）

| case | 实例 | valid | D_total | A_main | B_render | D_commit | **D_DOM** | sessions@decide | 器械4项 | invalid 原因 |
|---|---|---|---|---|---|---|---|---|---|---|
| c01 | batch1 | ✅ | 527.9 | 124.0 | 403.9 | 115.9 | **285.4** | 2 | 4/4 | — |
| c02 | batch1 | ✅ | 301.2 | 116.3 | 184.9 | 132.8 | **36.1** | 4 | 4/4 | — |
| c03 | batch1 | ✅ | 688.5 | 102.4 | 586.1 | 118.8 | **466.0** | 6 | 4/4 | — |
| c04 | batch2 | ✅ | 323.7 | 99.4 | 224.3 | 147.6 | **29.3** | 8 | 4/4 | — |
| c05 | batch2 | ❌ | null | null | null | null | **null** | 10 | 3/4(obs✗) | `route_mismatch:None!=chunk` |
| c06 | batch2 | ❌ | null | null | null | null | **null** | null | 3/4(dom✗,obs✗) | `ui_anchor_zero_no_render_defect_claim` |
| c07 | batch3 | ✅ | 570.2 | 91.6 | 478.6 | 134.2 | **339.2** | 14 | 4/4 | — |
| c08 | batch3 | ✅ | 937.6 | 226.4 | 711.2 | 188.0 | **518.7** | 16 | 4/4 | — |
| c09 | batch3 | ✅ | 554.2 | 100.3 | 453.9 | 111.1 | **341.1** | 18 | 4/4 | — |

- 器械自检 4 项（7/7 valid 全真）：DOM 锚点 hits>0 / 注入 needle 核侧可检索(needle_found=2) / 端口 owner ∈ 自起树 / raw>0 且五分量齐。
- invalid 两例 D_DOM=`null` 且带 `D_DOM_null_reason`（**不当 0**）：c05=route_mismatch、c06=dom_hits=0（**不判渲染缺陷**）。c05 obs 失败、c06 dom+obs 失败，故不计 valid、未重试同号。
- `post_idle` 全为 `null`，`null_reason=f02r9b_instrument_off`（clean 臂天然，未伪造 0）。

## 4. 聚合（7 valid）

| 指标 | p50 | p95 | min | max | n |
|---|---|---|---|---|---|
| **D_DOM** | **339.2** | 502.89 | 29.3 | 518.7 | 7 |
| D_commit | 132.8 | 175.88 | 111.1 | 188.0 | 7 |

- `n_attempted=9 / n_valid=7 / n_invalid=2`。
- 百分位：线性插值（与 `aggregate.json` 一致）。

## 5. 会话增长

- agents.db sessions：provision 前 199 → provision 后 0 → batch1 后 13 → 本轮结束 37（非空 `agent_session_id`=18）。
- truth DB：`event` 总 120，`session.created` 总 18（9 attempted × 2：root+subagent）。
- `sessions@decide` = truth DB `session.created` 中 `appended_at_ms <= t_decide` 的累计数：c01=2,c02=4,c03=6,c04=8,c05=10,c06=null(无 decide),c07=14,c08=16,c09=18（含 invalid 用例产生的会话）。

## 6. 墙（均在限内）

| 实例 | start→readiness | cases 批 | 单案墙 |
|---|---|---|---|
| batch1 | 149.1s | 201.8s | 65.2 / 66.2 / 67.8 |
| batch2 | 67.1s | 207.3s | 66.7 / 68.3 / 68.9 |
| batch3 | 69.1s | 207.2s | 66.3 / 68.9 / 68.8 |

单案 <120s、批 <285s。

## 7. Cleanup（PASS）

- 五口全 free：`5239 / 9398 / 23398 / 8775 / 23335`（独立 netstat 复核一致）。
- 共享面 owner 前后不变：`8770=[28480] / 23336=[9712] / 23333=[19856] / 4096=[]`（只读 attach，未重启）。
- `residue=[]`；avail 10495MB。

## 8. 证据路径

- 机器证据：`test_reports/r15_5d/arms/clean/**`
  - 聚合：`arms/clean/aggregate.json`；逐案：`arms/clean/cases/c0{1..9}/case.json`
  - 清场：`arms/clean/cleanup.json`；隔离核 truth：`arms/clean/kernel-data/truth_eureka.db`
- 本汇总：`test_reports/r15_5d/red/summary.json` / `summary.md`

## 9. 未闭合 / 提示（不越权结论）

1. 快簇（29.3/36.1，占 2/7）是真实形态，非仪器噪声；红判据依赖慢簇为多数（5/7）。
2. 本结论仅红测基线（pre-fix），不宣称产品已修复；绿测属下游 G1。
3. 两例 UNDECIDABLE（c05/c06）已逐条登记，未静默丢弃；未为凑 n 重试同号。
