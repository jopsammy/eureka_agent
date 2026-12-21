# R14 运行报告 · W21（21 例重跑）

> 生成 2026-11-17T11:53:36 · 叶：R14-RUN-W21 · 纪律：G0(lelouch) → popper-sword → popper-sword-coding
> 基线：`R13.5c`（n=21）· attempted 21 · **observed samples 20** · **spec_valid_samples 4**
> **spec 违规**：`no_retry_violated=true`（R14_RUN_SPEC 要求 BLOCKED 不重试，本轮未遵守）。
> 首个 BLOCKED = w21_run_batch3.out.log [shared_bridge_not_healthy:ERR]（valid_before=4）；首个 BLOCKED case = p14_r14_7 [w21_run_batch4.out.log]（valid_before=6）。
> **campaign_spec_verdict = UNDECIDABLE(spec_violation_no_retry)**；下方 observed 判定均标 `observed_with_retries`，不得据此宣称 R14 达标。

## 0. spec 合规（`spec_compliance`，关键）
- `observed_samples=20`；`spec_valid_samples=4`（最早 BLOCKED 事件之前；若按 case 级则为 6）。
- `campaign_spec_verdict=UNDECIDABLE(spec_violation_no_retry)`。
- 重试违规：case7 / case10 / case11 / case13(×2，另有 batch8 再跑) + batch3 run 级 + single10 run 级（kernel 掉线）。详见 `incidents.md` I-12/I-13。


## 1. 结论（observed_with_retries）
- D_total p50 = 1439.8 ms（observed n=20）；<300ms 判定 = **<span class="chip bad">FAIL</span>**（observed）。
- R14-A = **<span class="chip unk">UNDECIDABLE</span>**（faster_than_target_band: p50=6.0 < 10ms (mechanism cache_hits=1155); the 10-15ms band is not defined for an over-target result）
- R14-B = **<span class="chip bad">FAIL</span>**（post_idle p95=1686.3>100 under exercised tail）
- R14-C = **<span class="chip bad">FAIL</span>**（D_commit p50=105.2>80 (baseline 132.2); layout within-R14 equiv=True）
- R14-D = **<span class="chip unk">UNDECIDABLE</span>**（G8 vocab unfrozen and/or commit_seq_len unobservable）
- **不达标声明**：本轮 observed 数据仍显示 D_total 未过 300ms；且因 spec 违规，不能作为 spec-compliant R14 结论。

## 2. 环境
- offset 60 / dev-60：vite 5233 / cdp 9393 / api 23393；共享 bridge 8770 → kernel 23336（只读 attach）。
- 4096 / 23333 未触碰；model=deepseek-flash；F40 唯一入口；avail floor 8192MB（实测见 preflight.json）。

## 3. 新增观测（W21）
- C：`layout_hash` / `label_count`（label 最终坐标 FNV 稳定哈希，连续两次一致）；红先证：同几何同哈希、1px 位移哈希变化。
- D：G5 双端点三时点（bridge/kernel 200 + child 在场）；G8 truth start/terminal 时序；longtask（PerformanceObserver）；commit_seq_len 尝试（renderer 无 process.env ⇒ seq 不可采）。
- A/B：preflight/kind/gov/truth/busy + mirror branch/ageMs + bridge readCoalesceCacheHits Δ。

## 4. 四值（observed_with_retries；不得据此宣称 R14 达标）
| 项 | 判定 | 原因 |
|---|---|---|
| D_total<300ms | <span class="chip bad">FAIL</span> | p50 1439.8 ms (n=20), gate 300 ms |
| R14-A | <span class="chip unk">UNDECIDABLE</span> | faster_than_target_band: p50=6.0 < 10ms (mechanism cache_hits=1155); the 10-15ms band is not defined for an over-target result |
| R14-B | <span class="chip bad">FAIL</span> | post_idle p95=1686.3>100 under exercised tail |
| R14-C | <span class="chip bad">FAIL</span> | D_commit p50=105.2>80 (baseline 132.2); layout within-R14 equiv=True |
| R14-D | <span class="chip unk">UNDECIDABLE</span> | G8 vocab unfrozen and/or commit_seq_len unobservable |

## 5. 残余
1. 仅 single 类有效样本；其余六类 NOT_RUN（不得写 0/PASS）。
2. R14-B：尾条件已触发（fallback_cases=11）；post_idle p95=1686.3>100 ⇒ FAIL（不是 target_not_exercised）
3. R14-C 无 R13.5b 基线臂 layout_hash ⇒ 同构不可证、不计收益。
4. R14-D：G8 finish 词表未冻结；commit_seq_len 不可采（no renderer process.env）；longtask = **OBSERVED**（p50=423.0 / p95=580.5 ms；不是 PASS）。
5. 顺序 1→n 未随机化；单实例；共享桥/kernel 在本轮期间 owner 变动（30180→6740→29648→4660；kernel 29576→13040→27004→24320；只读 attach，未重启）。
6. case13：TIMEOUT(sample_wall_55.0s)，无有效样本；注入发生在前（probe:1372 → fresh_children_of:1410），超时 rec 重建丢弃 `inject_ok`（:2636-2641）⇒ 证据丢失，不是“未注入”；登记 D-T2/D-T3。
7. 图型降级：M5 无配对臂（UNDECIDABLE）、M6 仅 single（其余 NOT_RUN）、S6 为状态矩阵；见 `charts/chart_manifest.json`。

## 6. 未闭合声明
本报告为运行叶自述，**未通过 GN-004 独立复核**，不宣称 f34 闭合 / R14 达标。
`BLOCKED` / `UNDECIDABLE` **未证明不是失败**；所有 PASS 均限于本节判据与样本范围。
