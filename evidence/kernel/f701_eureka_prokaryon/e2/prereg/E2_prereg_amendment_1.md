# E2 预注册修订 1（E2-PREREG-AMENDMENT-1）

> **性质**：**append-only 修订**。**不改 `e2/prereg/E2_prereg.json` 原文任何字节**（`original_untouched=true`，原文件 sha256 见下）；本文件与 `E2_prereg_amendment_1.json` 同内容（机读版为准）。
> **作者**：E2-FIX-1（E2 口径修正 owner，独立于 E2-DESIGN / E2-REPORT / E2-ANALYSIS）。
> **触发**：GN-004 独立复审 **HARD-2**（`e2/verify/GN004_E2_REVIEW.md` §4 HARD-2；`GN004_E2_VERDICT.json#hard[1]`）。
> **不改实测证据、不重跑 DUT**：本修订只做口径重述与断言范围界定；所有阈值、门限、判据**一律不放宽**。

| 项 | 值 |
|---|---|
| amendment_id | `E2-prereg-amendment-1` |
| applies_to | `e2/prereg/E2_prereg.json` |
| original_sha256 | `5096945042eb41efd0c732a574c41477a6cd136d4f129e35d1287075ccfab43f`（32,517 B） |
| original_untouched | `true`（原文保留，本修订为并列新增件） |
| defect_class | 预注册判据缺陷（**D-T1**：判据与现实语义不符；且**修订发生在数据之后**） |
| status | `VOIDED_FOR_E2`（被 void 的是**断言适用范围**，不是数据） |

---

## 1. 缺陷记录（事实与冲突）

**预注册原文（三处）**：

1. `load.completion.per_session_cap = 1`
2. `load.completion.assert_completed_sessions_le_N = true`
3. `load.completion.partition_rule = "N == completed + aborted + failed + incomplete"`

同时 `load.closed_loop = true`（**closed-loop 持续压载**：每完成一个 turn 立即新建一个会话继续压载，`metrics/LOOP_README.md:72` 已注明「closed-loop 下每轮一个新会话，故 = turn 数」）。

**实测后果（既有证据，非新增测量）**：

| 臂 | `n` | `value.completed_sessions` | `value.completed_turns` | `completed_sessions <= N`? |
|---|---|---|---|---|
| `treatment/fake_loop_r1` | 20 | **240** | 240 | **否**（240 > 20） |
| `treatment/fake_loop_r2` | 20 | **257** | 257 | 否 |
| `treatment/fake_loop_r3` | 20 | **205** | 205 | 否 |
| `treatment/real_loop_r1` | 20 | **132** | 132 | 否 |
| `treatment/real_loop_r2` | 20 | **122** | 122 | 否 |
| `treatment/real_loop_r3` | 20 | **128** | 128 | 否 |

**结论（缺陷定性）**：

- 证据文件中 `completed_sessions` 与 `completed_turns` **恒等**（逐 rep 相等），说明该字段在 closed-loop 下测到的**实际是「完成的 turn 数（= 新建会话数）」**，不是「完成的会话数」。字段命名与量不一致 = **量名错配**。
- `per_session_cap = 1` 与 `assert_completed_sessions_le_N` 在 `closed_loop = true` 下**逻辑互斥**：closed-loop 的每一轮完成都会新建会话，`completed` 必然随运行时长增长并超过并发度 `n`；要求 `completed <= N` 等于要求「不许持续压载完成」，与 closed-loop 定义直接矛盾。
- 因此这不是「数据违规」（数据并未违反被正确表述的判据），而是**预注册判据本身对该实验形态不适用**。**该断言对 E2 被 void（`VOIDED_FOR_E2`）**，并**不得**被读作「E2 的 M2 计数非法」。

---

## 2. 替代判据（可机判，替代被 void 的断言）

替代判据**不引入任何新阈值**，只把「计数单位」与「分区恒等式」重新钉到 closed-loop 的真实语义上。

### 2.1 主判据：`completed_turns_per_s`

```text
completed_turns_per_s := completed_turns / window_s
  - 字段来源：M2LOOP value.completed_turns_per_s（与 value.completed_turns / value.window_s 一致）
  - 语义：核**处理轮次**/秒（closed-loop 下 1 turn = 1 个新建会话）
  - 适用：W1 仅作辅助量（design §3.3「W1 下无产品意义」），W2 为 M2 判据量
```

### 2.2 `completed_sessions_le_N` 的适用范围收窄（不是删除）

```text
completed_sessions_le_N 断言**仅对「同会话多轮」场景适用**：
  同会话多轮（closed_loop = false 或 loop_mode = same_session）：
    一个会话承载多个 turn → completed_sessions <= N 成立且有意义
  E2（closed_loop = true，每 turn 新建会话）：
    completed_sessions 实为 turns → 该断言**不适用（VOIDED_FOR_E2）**，不得据其判违规
```

### 2.3 分区判据（替代 `N == completed + aborted + failed + incomplete`）

```text
turns_closed := completed_turns + aborted_turns + failed_turns + incomplete_turns
  - incomplete_turns := in_flight_at_end（窗口结束时仍未完成的轮）
  - 交叉核对（独立字段）：turns_closed == billable_calls
      （每完成/中止一轮 = 1 次计费模型调用；billable_calls 为 M2LOOP evidence.detail 独立计数）
  - 闭合附加条件：errors == []（无轮级错误）
error_rate_v2 := (aborted_turns + failed_turns + incomplete_turns) / turns_closed
  - incomplete 计入错误率（与预注册 incomplete_reported_in_error_rate = true 一致）
```

**机判结果（12 个 rep 全量，见 `e2/stats/e2_w1m2_recompute.json#HARD2_partition`）**：

| 组 | rep | completed | aborted | failed | incomplete | turns_closed | billable_calls | closed |
|---|---|---|---|---|---|---|---|---|
| W1 baseline | r1/r2/r3 | 1/1/2 | 19/19/18 | 0 | 0 | 20/20/20 | 20/20/20 | ✅ |
| W1 fixed | r1/r2/r3 | 240/257/205 | 0 | 0 | 0 | 240/257/205 | 240/257/205 | ✅ |
| W2 baseline | r1/r2/r3 | 6/6/6 | 14/14/14 | 0 | 0 | 20/20/20 | 20/20/20 | ✅ |
| W2 fixed | r1/r2/r3 | 132/122/128 | 0 | 0 | 0 | 132/122/128 | 132/122/128 | ✅ |

`all_closed = true`（12/12）。分区恒等式在替代口径下**完全闭合**，且 `billable_calls` 提供了**独立于 completed 字段的交叉核对**。

---

## 3. 明确不放松任何阈值（D-T1 纪律）

- **修订发生在数据之后** ⇒ 本修订只允许**重述单位与断言适用范围**，**不允许**调整任何判定阈值、门限、显著性口径或验收标准。
- 具体地，下列**全部保持不变**：`m2_ratio = 1.1`、`queue_bound = 40`、`m1_ratio = 0.882049`、`mem_threshold[N]`（8.0864/1.3109/1.2298/1.1404/1.0）、`N_sweep = [1,10,20,50,100]`、`N_declared = 100`、`bootstrap 10,000 / seed 20261111`、`min_n_for_p_value = 6`、`Holm family = 4 指标 × workload`、`N=20 解锁门`、`M4 total_sessions_equal = true`。
- 本修订**不改变任何既有结论**：`overall = NOT_MET` 不变；`W2:M1` 仍 `FAIL`；`M4` 仍 `BLOCKED(seed_mismatch)`；`AEP` 仍 `UNDECIDABLE`；`N=50/100` 仍 `NOT_RUN`。
- 本修订**不改写** `e2/E2_BENCHMARK_DESIGN.md` §2.3（设计原文保留）；设计澄清（如有）只落 `e2/verify/DESIGN_CLARIFICATION.md`。
- **D-T1 登记**：该缺陷属**判据/器械缺陷**（`AGENTS §4.13` 测试缺陷分类 `D-T1`：判据恒真/恒假或有区分力缺陷），必须随机测缺陷一起登记，**不得被转写为「产品红/绿」**，也**不得因修订而放行任何阈值**。

---

## 4. 报告与门摘要的义务

自本修订起，凡引用 M2 数字的文件必须：

1. 把 `completed_sessions` 的数量**标注为 turns**（「完成轮次」/「新建会话数」），不得写作「完成会话数」。
2. **披露本预注册缺陷**（HARD-2）与 voided 断言，不得以「统一 completion 已完成」表述掩盖。
3. W1 的 M2 判据量固定为 `effective_events_per_s`（GN-004 HARD-1）；`completed_turns_per_s` 只能作辅助量出现。

---

## 5. 引用与可复核入口

| 用途 | 路径 |
|---|---|
| 原预注册（**未改动**） | `e2/prereg/E2_prereg.json`（sha256 `5096945…fab43f`） |
| 本修订机读版 | `e2/prereg/E2_prereg_amendment_1.json` |
| 重算与分区机判 | `e2/stats/e2_w1m2_recompute.py` → `e2/stats/e2_w1m2_recompute.json` |
| 证据（只读） | `e2/{baseline,treatment}/{fake,real}_loop*/M2LOOP.*.json` |
| GN-004 原始发现 | `e2/verify/GN004_E2_REVIEW.md` §4 HARD-2、`e2/verify/GN004_E2_VERDICT.json#hard[1]` |
| 处置记录 | `e2/report/E2_CORRECTIONS.md` |
