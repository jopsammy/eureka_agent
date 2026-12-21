# E2 验证门摘要（E2-GATES）

> 生成：E2-REPORT · 2026-11-11 · 机械来源 `e2/stats/e2_stats.json`（本文件不新增判据）。
> **修订**：**E2-FIX-1** · 2026-11-11 · 按 GN-004 HARD-1/HARD-2 更正 W1:M2 判据量与 M2 计数单位（见 §3 修订登记）。
> **结论：整体 `NOT_MET`；`G-ROUND-GO = false`。不得宣称超越。**

## 1. 逐门状态

| # | 门 | 状态 | 判据 | 观测（源） |
|---|---|---|---|---|
| 1 | **M1（W1 fake）** | **PASS** | `p50_treat/p50_base <= 0.882049` ∧ `additional_ok` | 26.5/551.5 = **0.0481**；`terminal_ok=true`；`post_terminal_events=0`（`treatment/fake_M1/M1.fixed.json`） |
| 2 | **M1（W2 real）** | **FAIL** | 同上 | 2032.5/485.0 = **4.1907** ≫ 0.882049（`treatment/real_M1/M1.fixed.json`） |
| 3 | **M2（W1 fake）** | **PASS** | `effective_events_per_s_treat / effective_events_per_s_base >= 1.1` ∧ `queue_max <= 40` | **140.4 / 24.2667 = 5.7857×（≈5.78×）**；95% CI **[5.041, 6.372]**；Cliff's δ = **+1.0**；qmax **17 ≤ 40**（`stats/e2_w1m2_recompute.json`） |
| 4 | **M2（W2 real）** | **PASS** | `completed_turns_per_s_treat / completed_turns_per_s_base >= 1.1` ∧ `queue_max <= 40` | 25.4667 / 1.2 = **21.22**（**完成轮次/秒**，非「完成会话/秒」）；95% CI **[20.33, 22.00]**；qmax **20**（附 completion/workload 口径披露，见 §3） |
| 5 | **M3（W1 fake）** | **PASS** | `∀N∈N_sweep: mem_treat[N] <= mem_threshold[N]` | 2.914≤8.0864 / 0.568≤1.3109 / 0.280≤1.2298 / 0.113≤1.1404 / 0.058≤1.0 |
| 6 | **M4（W1 fake）** | **BLOCKED(seed_mismatch)** | `affected_t ≤ affected_b` ∧ fc ∧ rb ∧ **`total_sessions_b == total_sessions_t`** | 合取项 **2 ≠ 4** ⇒ 等分母失效（`m4_seed_sessions.json` 两臂） |
| 7 | **SEM** | **PASS** | 3 rep `owner_conclusion.sem=pass` | 3/3 pass；`registered_deviations_counted_as_failure=false`（5/6 维为登记偏离，见报告 §4.3） |
| 8 | **AEP** | **UNDECIDABLE** | AEP-1..5 + migration/oom/split_brain/scale_events 全 pass | **8/9 PASS**；`aep_scale_events=UNDECIDABLE`（两臂，`thrash_threshold_absent_manifest`） |
| 9 | **时序 G1–G3** | **PASS** | prereg.mtime < baseline.start；baseline.end < manifest.mtime；manifest.mtime < fixed.start | 04:12:33 < 04:41:01；04:53:09 < 04:53:23；04:53:23 < 04:53:44 |
| 10 | **时序 G4–G5** | **UNDECIDABLE** | fixed.end < manifest_secondary_aep.mtime < adaptive.start | `manifest_secondary_aep` 文件缺失，无法机判 |
| 11 | **N=50 / N=100（吞吐/负载）** | **NOT_RUN** | 超墙需该轮 `--human-approved --approval-ref` | 未跑；**不推算比值**（M3 内存另有实测但解锁门未满足，不进入闭合） |

## 2. 总体

```
verdict.result          = NOT_MET          (owner = E2-VERDICT, e2/verdict.json)
semantic_gate           = PASS
aep_gate                = UNDECIDABLE   (not PASS)
G-ROUND-GO              = false
```

- **决定性原因**：W2（real `deepseek-flash`）M1 真实中断时延 **485.0 → 2032.5 ms（4.19× 劣化）**，
  直接证伪 H1 在该 workload 的方向。
- 附加未闭合：M4 `BLOCKED(seed_mismatch)`、AEP `UNDECIDABLE`、G4/G5 不可判定、N=50/100 吞吐未跑。

## 3. 修订登记（E2-FIX-1 · GN-004 处置）

| # | 项 | 原状（v1） | 现状（本文件） | 依据 |
|---|---|---|---|---|
| **R-1** | **W1:M2 判据量** | 用 `completed_sessions_per_s`：46.8/0.2667 = **175.5×**（**已撤回**，见 R-2） | 改用 **`effective_events_per_s`**：140.4/24.2667 = **5.7857×（≈5.78×）**，CI [5.041, 6.372]，δ=+1.0，qmax 17 ≤ 40 ⇒ **PASS 不变** | GN-004 **HARD-1**；design §3.1/§3.3/H2 |
| **R-2** | **W1 `175.5×` 撤回** | headline 与「允许结论」引用 175.5× | **撤回**（原数字保留于本行与被撤回记录，不静默删除）；撤回词见 `report/E2_CORRECTIONS.md` | GN-004 **HARD-1** |
| **R-3** | **M2(W1) 辅助量** | — | `completed_turns_per_s`（0.2/0.2/0.4 → 48.0/51.4/41.0）列为**核处理轮次/秒**辅助量，**不参与判定** | design §3.3；GN-004 §7 |
| **R-4** | **M2(W2) 单位** | 写作「完成会话/s」 | 重述为 **「完成轮次/秒」**（closed-loop 每 turn 新建会话；数值/比值不变 21.22×） | GN-004 **HARD-2** §7 |
| **R-5** | **completion 统一表述** | 「统一 completion（O3 已修复）」 | 更正为**「turns 口径重述 + 预注册缺陷 D-T1 披露」**；被 void 断言 = `per_session_cap=1` / `assert_completed_sessions_le_N` / `N==四分类` | GN-004 **HARD-2**；`prereg/E2_prereg_amendment_1.json` |
| **R-6** | **独立 verdict** | 结果由 `E2-REPORT` 自产自判（无 `verdict.json`） | 新增 **`e2/verdict.json` + `e2/verdict.md`**，owner = **E2-VERDICT**（机械计算），含 `gates.G1.pass=true` | GN-004 §3.2 / **SOFT-4** |

## 4. 口径偏差与必须披露项

| # | 项 | 说明 | 影响 |
|---|---|---|---|
| D1 | **简报称 M4 pass，证据不支持** | 预注册 M4 公式含 `total_sessions` 相等合取项；实测 base=2 / treat=4。预注册 `m4.total_sessions_rule`：不等 → `BLOCKED(seed_mismatch)`。 | M4 **不能**以 pass 计入；`0.5 vs 1.0` 不可解释 |
| D2 | **M2 的 completion 口径两臂不同** | baseline = `state!=busy ∧ message_count>=2`；fixed = `state==terminal`。baseline real 20 会话 14 aborted / 6 completed；fixed 132/132 completed。 | M2(W2) 按预注册公式 PASS，但吞吐差含口径与工作负载差异，不得作容量结论 |
| D3 | **R6：W2 工作负载不等价** | per-turn `prompt_tokens` baseline 2886/206/214/201 vs fixed 35/43/741/38（r1）。 | 比值只作时延/吞吐观测 |
| D4 | **W1 fake provider 标识不同** | baseline `f701-fake/fake-1` vs treatment `legacy-loop`（`case_meta.json`）。 | W1 比值含装置差异 |
| D5 | **N=50/100 吞吐未跑** | 超墙需该轮 `human-approved`；预算不足。 | 记 `NOT_RUN`，不推算比值 |
| D6 | **M3 N=50/100 有实测但未闭合** | `M3_b`/`fake_M3b` 有值；但 N=20 解锁门要求 AEP pass，本轮 AEP 未 pass。 | 不以该两 N 作闭合主张 |
| D7 | **treatment build_fingerprint 未实测** | prereg 为 `null`（`TO_BE_MEASURED_AT_PREFLIGHT`）。 | 处理臂指纹不可复核 |
| D8 | **AEP fixed 子臂启动早于多数 fixed 主臂** | `aep_fixed` 04:53:31 起，`fake_M1` 04:55:46 起。 | 与 G4/G5 声明的串行链存在张力 |
| **D9** | **预注册缺陷（HARD-2 · D-T1）** | closed-loop 下 `completed_sessions` 实为 **completed turns**；`per_session_cap=1` / `assert_completed_sessions_le_N` / `N==四分类` 与 `closed_loop=true` 互斥 → **对这实验形态 voided**（非数据违规）。替代判据 = `completed_turns_per_s` + turns 分区（12/12 rep 闭合，见 `stats/e2_w1m2_recompute.json#HARD2_partition`）。**修订发生在数据之后 ⇒ 未放松任何阈值**。 | M2 计数单位须读作 turns；「O3 统一 completion」不得宣称已达成 |
| **D10** | **W1:M2 量错配（HARD-1）** | 原 `e2_stats.json` 的 `W1:M2.unit = completed_sessions_per_s` 与 design 冲突；本文件已按 `effective_events_per_s` 重判。 | 原 175.5× **撤回**；正确 headline = **5.78×** |

## 5. 允许 / 禁止的结论表述

**允许（按本报告口径）**
- W1：M1 20.81× 更快、**M2 5.78×（`effective_events_per_s`，去 churn）**、M3 全 N 在门限内（不劣化）；M4 等分母失效，不可判定。
- W1 辅助量：核**处理轮次/s** 0.2/0.2/0.4 → 48.0/51.4/41.0（不参与判定，不作为吞吐倍数结论）。
- W2：M2 **21.22× 完成轮次/秒**、SEM 3/3 pass；M1 4.19× 劣化，H1 在 W2 被证伪。
- 整体：NOT_MET；G-ROUND-GO=false。

**禁止**
- 单一合成倍数；跨 workload 乘除。
- 「超越基线 / 世界级 / 可替代旧核 / FULL 就绪」。
- **引用 W1 的 175.5×（已撤回）**；把 `completed_sessions` 写作「完成会话数」。
- 称「O3 统一 completion 已达成」。
- 把 M4 写成 pass 或「受影响会话减少」。
- 把 `UNDECIDABLE` / `BLOCKED` / `NOT_RUN` 写成绿或空。
- 引用 v4-pro 结果。
