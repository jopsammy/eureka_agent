# R15.5c · B_storm 逐样本汇总 + A_clean 对照（先定位，不改产品）

> 冻结：offset 65 / vite 5239 / cdp 9398 / api 23398 / 核 23335 / 桥 8775 / tag dev-65；`EUREKA_F02R9B_INSTRUMENT=1`。负载 = dev-64 agents.db **199 sessions** + E14 truth DB （575 events / 90 session.created）。

## 1. 判读

- **D_DOM p50 = 430.4 ms**（p95=507.1，min=312.8，max=525.9，n=5 valid / 7 attempted）⇒ **STORM_REPRODUCED**。
- 两跑制：RED = `judge_storm(50)==STORM_REPRODUCED` 必须抛 `AssertionError`（`redfirst.json` 已留证）；GREEN = `p50 ≥ 300`。本轮实测 **430.4 ms** 落 GREEN 区间。

## 2. 逐样本（valid）

| case | D_total | A_main | B_render | D_commit | **D_DOM** | post_idle | branch | path | longtask n/max/sum | sessions@decide |
|---|---:|---:|---:|---:|---:|---:|---|---|---|---:|
| c01 | 875.2 | 114.1 | 761.1 | 228.8 | **525.9** | 44.0 | fresh-confirm | iso | 28/855/6849 | 92 |
| c02 | 686.5 | 119.3 | 567.2 | 133.4 | **432.1** | 63.0 | bounded-fresh | iso | 26/698/5607 | 94 |
| c03 | 805.6 | 199.2 | 606.4 | 172.5 | **417.6** | 61.0 | bounded-fresh | iso | 24/814/5494 | 96 |
| c05 | 692.8 | 111.0 | 581.8 | 149.6 | **430.4** | 64.0 | bounded-fresh | iso | 25/693/5085 | 99 |
| c07 | 826.8 | 366.6 | 460.2 | 127.7 | **312.8** | 61.0 | bounded-fresh | iso | 16/440/2934 | 103 |

## 3. 无效样本（不重试同一 case）

| case | status | reason | f40 |
|---|---|---|---|
| c04 | None | None | STALL |
| c06 | UNDECIDABLE | route_mismatch:None!=chunk | PASS |

## 4. 器械自检矩阵

| case | DOM hits>0 | 注入可检索 | 端口 owner∈自起树 | raw/stages | valid |
|---|---|---|---|---|---|
| c01 | True | True (2) | True | True (raw=293495, stages=56) | True |
| c02 | True | True (2) | True | True (raw=415197, stages=146) | True |
| c03 | True | True (2) | True | True (raw=634526, stages=327) | True |
| c04 | False | False (None) | True | True (raw=684099, stages=396) | False |
| c05 | True | True (2) | True | True (raw=840931, stages=484) | True |
| c06 | True | True (2) | True | True (raw=1084897, stages=669) | False |
| c07 | True | True (2) | True | True (raw=1273515, stages=795) | True |

## 5. A_clean vs B_storm（同栈 / 同 harness / 同判据）

| 指标 | A_clean (F02R9B=0) | B_storm (F02R9B=1) | Δ(storm−clean) |
|---|---:|---:|---:|
| D_DOM p50 | 415.5 | 430.4 | **14.9** |
| D_DOM p95 | 483.9 | 507.1 | 23.2 |
| D_DOM min / max | 50.8 / 491.9 | 312.8 / 525.9 | — |
| n valid / attempted | 6 / 11 | 5 / 7 | — |

**解释边界**：+14.9 ms 只是“同栈同 harness 的会话/事件负载（199 sessions + F02R9B=1）相对 clean 的放大估计”，不是无污染真值；E14 359.5 仅方向参考（不同轮、不同判据样品）。两者都在 ≥300 区间 ⇒ 风暴形态**复现**，且 clean 本身已高（415.5）⇒ **主因不在风暴**。

## 6. 负载与 SSE 速率（只读观测）

- agents.db sessions：199 → **227**；truth events：575 → **657**；truth session.created：90 → **103**。
- bridge 计数：accepted 82 → 470；sseWriteFrames 8 → 21757；10s 空闲窗 SSE ≈ **56.9 frames/s**（E14 记录约 ~52 evt/s，同量级）。
- 会话数/SSE 取自 bridge `/healthz` 与 truth DB；取不到的字段写 UNKNOWN（无）。

## 7. 墙 / 清理

- 启动：kernel 4.6s / bridge 15.7s / dev **30.4s** READY；`--readiness` 与 `--preflight-only` 均 PASS。
- cases 墙：batch1 **214.6s**（c01–c03）/ batch2 **150.5s**（c04–c05）/ batch3 **71.9s**（c06）/ batch4 **71.1s**（c07）；单案 ≤120s。
- cleanup **PASS**：`5239/9398/23398/8775/23335` 全 free；共享面 owner 不变；`residue=[]`。

## 8. 残余

- same harness/stack as A_clean; F02R9B=1 makes post_idle/branch available
- storm load = dev-64 agents.db 199 sessions + E14 truth DB (90 sessions at copy)
- sessions_at_decide counts truth DB session.created <= t_decide (includes preloaded 90)
- SSE rate is a 10s idle-window delta, not per-case
- `seq` 全 null（`__f02seq` 未捕获）⇒ “二次 commit”仍 `UNDECIDABLE`。
- longtask 与 t_ui 的窗内对齐不可做（timeOrigin 未持久化）。
- clean 臂的双峰（50.8 vs 411–492）在 storm 臂未出现（5/5 均 312–526）；样本量小，不能据此断言“风暴消除低模”。
