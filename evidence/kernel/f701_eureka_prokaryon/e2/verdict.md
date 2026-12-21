# E2 独立 verdict（E2-VERDICT）

> **owner**：`E2-VERDICT`（独立于实现者 `A1.x` / 分析 `E2-ANALYSIS` / 度量 `E2-METER`；修正执行 `E2-FIX-1` 只做口径修正，不作裁定）。
> **机械计算**：本文件内容 100% 由 `e2/verdict.json` 与本表所列证据机械复算得出；**不重跑 DUT、不改实测证据**。
> **自检**：`python e2/verdict_selfcheck.py`（Decimal 重算 + 4 旧 verdict sha + gates 断言 + 报告检索）+ `--negative-test`（红先证）。
> **机器可读正本**：`e2/verdict.json`。

---

## 1. 结论

```
result   = not_met
原因     = W2:M1 FAIL（real deepseek-flash 主 turn 中断时延 485.0 → 2032.5 ms = 4.19× 劣化 ⇒ H1 在 W2 被证伪）
G-ROUND-GO = false   (rule: result=='met' ∧ SEM pass ∧ AEP pass)
semantic_gate = pass
aep_gate      = undecidable
```

**修正影响**：GN-004 HARD-1/HARD-2 的修正**不改变** `result`；它改变的是 W1:M2 的**倍数与单位**（175.5× → **5.7857×（≈5.78×，`effective_events_per_s`）**）与 M2 的**计数语义**（completion → **turns**）。

---

## 2. 门（G1–G5）

| 门 | 判定 | 证据 |
|---|---|---|
| **G1** prereg.mtime < baseline.start | **PASS** | 04:12:33.712 < 04:41:01.388（W1）／< 04:45:32.335（W2） |
| **G2** baseline.end < manifest.mtime | **PASS** | 04:53:09.305 < 04:53:23.339（W1）／04:47:38.389 < 04:53:23.339（W2） |
| **G3** manifest.mtime < fixed.start | **PASS** | 04:53:23.339 < 04:53:44.654（W1）／< 04:54:40.740（W2） |
| **G4** fixed.end < manifest_secondary_aep.mtime | **UNDECIDABLE** | `secondary_aep` 未派生（`aep_scale_events` undecidable）；`manifest_secondary_aep` 文件不存在 |
| **G5** manifest_secondary_aep.mtime < adaptive.start | **UNDECIDABLE** | 同上（`manifest_secondary_aep` 缺失） |

> `gates.G1.pass = true` 已在 `verdict.json` 中显式记录（预注册 `g1_required_in_verdict=true`）。

---

## 3. 逐指标（W1 / W2 分列，不拼接）

### W1 · fake（只证核架构）

| 指标 | 状态 | 值 |
|---|---|---|
| **M1** `A_main_kernel` | **PASS** | p50 551.5 → 26.5 ms；ratio **0.0481** ≤ 0.882049；CI [0.0325, 0.1078]；δ=+1.0；`terminal_ok=true`、`post_terminal_events=0` |
| **M2** `throughput_queue`（**判据量 = `effective_events_per_s`**） | **PASS** | 24.27 → 140.4 events/s；ratio **5.7857**（≈**5.78×**）≥ 1.1；CI **[5.041, 6.372]**；δ=+1.0（9/9 对）；qmax **17 ≤ 40** |
| M2 辅助（不判） | — | `completed_turns_per_s`：0.2/0.2/0.4 → 48.0/51.4/41.0（核处理轮次/秒） |
| **M3** `memory_per_session` | **PASS（不劣化）** | 2.914≤8.0864 / 0.568≤1.3109 / 0.280≤1.2298 / 0.113≤1.1404 / 0.058≤1.0；N=50/100 不进入闭合主张（解锁门未满足） |
| **M4** `crash_recovery` | **BLOCKED(seed_mismatch)** | `total_sessions` 2 vs 4 ⇒ 等分母失效；`affected_ratio` 0.5 vs 1.0 不可解释 |
| **AEP** | **UNDECIDABLE** | 8/9 PASS；`aep_scale_events` 两臂 UNDECIDABLE（`thrash_threshold_absent_manifest`） |

### W2 · real `deepseek-flash`（产品路径）

| 指标 | 状态 | 值 |
|---|---|---|
| **M1** `A_main_kernel`（主 turn） | **FAIL**（决定性） | 485.0 → **2032.5 ms**；ratio **4.1907** > 0.882049；CI [3.9855, 4.3496]；δ=−1.0 |
| **M2** `throughput_queue`（`completed_turns_per_s`） | **PASS** | 1.2 → 25.4667 **完成轮次/秒**；ratio **21.22** ≥ 1.1；CI [20.33, 22.00]；qmax **20 ≤ 40**（工作负载不等价 R6，不作容量解读） |
| **SEM** | **PASS** | 3/3 rep；读作「**无未登记偏离**」（6 维中仅 `seq_gapless` 真实相等） |
| M3 / M4 | **UNMEASURED** | W2 不测 |

---

## 4. HARD-2 分区机判（替代被 void 的预注册断言）

```
rule: turns_closed = completed_turns + aborted + failed + incomplete == billable_calls
      incomplete := in_flight_at_end（入 error_rate）
```
**12/12 rep 全部闭合**（`e2/stats/e2_w1m2_recompute.json#HARD2_partition`）：W1 baseline 20/20/20、W1 fixed 240/257/205、W2 baseline 20/20/20、W2 fixed 132/122/128（turns_closed == billable_calls）。
被 void 的断言：`per_session_cap=1` / `assert_completed_sessions_le_N` / `N==四分类`（与 `closed_loop=true` 互斥，**D-T1**，非数据违规；修订在数据之后，**未放松任何阈值**）。

---

## 5. N scale

```
N_measured = 20 ; N_declared = 100 ; N_sweep = [1,10,20,50,100]
N_50 = NOT_RUN ; N_100 = NOT_RUN ; n20_unlock_gate_satisfied = false
```
不推算比值；M3 的 N=50/100 有实测但不进入闭合主张。

---

## 6. 限制（limitations 摘要，全文见 `verdict.json#limitations`）

| # | 类型 | 内容 |
|---|---|---|
| L1 | 修正记录 | **HARD-1**：W1:M2 由 `completed_sessions_per_s`（175.5×，**已撤回**）改为 `effective_events_per_s`（**5.7857×**）；未重跑、未改证据 |
| L2 | 修正记录 | **HARD-2**：`per_session_cap`/`completed<=N`/`N==四分类` 与 closed-loop 互斥 ⇒ **voided（D-T1）**；替代判据 12/12 闭合；未放松阈值 |
| L3 | 样本量 | M2 n=3 reps、M1 1 rep（披露 5 样本）；`samples_n=20 < n_min=40`（real M1 n=10）；不报 p、不称显著性、不以小样本判绿 |
| L4 | 代理边界 | W1 全部 fake（两臂 fake 标识不同已披露）；**非语义/容量代理** |
| L5 | 阻断 | **W1:M4 BLOCKED(seed_mismatch)**（2 ≠ 4） |
| L6 | 不可判定门 | AEP UNDECIDABLE；G4/G5 UNDECIDABLE |
| L7 | open item | SOFT-1/6/7/9/11/13 未处置（如实保留，未改写证据） |
| L8 | 报告 | 图 1/2/4 未按 v2 重绘；读数以 `E2_REPORT_v2.md §5` 为准 |

---

## 7. 旧 verdict 与证据完整性

| 对象 | sha256（前 16） |
|---|---|
| `run_0/verdict.json` | `d75b7917cb1a93a8…` |
| `run_e0b/verdict.json` | `192935638dc5bf58…` |
| `run_e0c/verdict.json` | `dbab1130a8d8b0d5…` |
| `run_e1/verdict.json` | `4c263920cd5a44bd…` |

`evidence_unchanged`：`threshold_manifest.json` / `E2_BENCHMARK_DESIGN.md` / `E2_prereg.json` / `e2_stats.json` / 抽样 baseline+treatment 证据 / GN-004 审查件，sha256 全部记录于 `verdict.json#evidence_unchanged`，自检逐一复核。

---

## 8. 复算

```powershell
python e2\stats\e2_w1m2_recompute.py            # RESULT: PASS, exit 0
python e2\verdict_selfcheck.py                  # exit 0
python e2\verdict_selfcheck.py --negative-test  # 红先证：每个变异必须 AssertionError
```
