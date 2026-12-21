# GATE-200MB · 增补文本 R4.2（quiet 门修订 + Stage 2 PASS；对已并入的 `checklist.md §9` 做增量修正）

- 日期：2026-11-15（**R4.2**：R4 + GN-004 R4「阻断 HARD-1」与 S1–S10 修正 + GN-004 R4.1 残余 N1–N9 机械修正）
- 角色：GL-GATE（只出文本；**不写** `tasks.md`/`checklist.md`/`spec.md`/`topology.md`/组契约）
- 配套：`GATE_200MB_REPORT.md`（R4.2）、`gate_proposal.json`（R4.2）
- 前置：`checklist.md §9` 已并入；本文件是**对 §9 的增量修正**（并修正 §9:207 的 GN-004 轮次预判，S10）。

---

## 1. `checklist.md §9` 增量修正

### 1.1 表格行（实测列 = **quiet 8 跑**；载入跑降 cross-check）

| ID | 指标 | 门 | 原表实测 | **R4.1 修正** |
|---|---|---|---:|---|
| G-1 | D1 shard row store | ≤215MB | 206.85 | **207.211**（+3.76%）；cross-check 208.02 |
| G-1b | D2 total data_dir | ≤300MB | 292.92 | **289.98**（+3.46%）；cross-check **294.30**（敏感性 1.94% ⇒ **OPEN-13**） |
| G-2 | per-shard | ≤27MB | 25.94 | **25.992**（+3.88%）；cross-check 26.09 |
| G-3 | raw hot RSS | ≤235MB | 229.48 | **207.54**（+13.23%）；cross-check 214.46 |
| G-4 | cold（shrink） | ≤200MB | 56.48 | **49.72**；cross-check 56.25 |
| G-5 | Δ100 mixed（`delta`） | ≤5ms | 5.719–6.955 | **median 5.831**（run 5.253–7.312；样本 4.10–8.33）→ **FAIL（历史）** |
| G-6 | query / segment | ≤100µs / ≤5ms | 22.6–29.6µs | **33.0µs / 0.64ms**（cross-check 35.4µs / 0.690ms） |
| **G-9** | router 直测 | Σfiles == D2 ±1% | **待 1e6** | **PASS**：**27 文件**、`Σ == walk_sum`（8 跑 289.98↔289.98；独立 308,600,832 B↔同跑 D2）、`diff 0.0%`、`absent=[]`、`extra=[]` |

### 1.2 追加「quiet 测量门」小节（M15 + M17）

```markdown
#### 9.1 quiet 测量门（R4 修订；D-T5）与门输入规则（M17）

| | 旧 | 新 |
|---|---|---|
| 判据 | `build < 35s`（墙钟） | **`CPU pre <20%` ∧ `CPU post <20%` ∧ `build ≤70s` ∧ 磁盘顺序写 ≥500MB/s（或无饱和）∧ 无其他重活** |
| 性质 | 环境准入 | 环境准入（**产品门一字未动**） |

- 依据：1e6 构建 **process CPU ≈33.9s**（探针墙钟 39.41s）已占 35s 预算 97% ⇒ 旧门对时钟/争用零容忍；磁盘实测 **405/540/590 MB/s**（构建期 523，fsync 1.368ms）；构建真实写量 **1.14GB**（3.8GB 为 system-wide，不可归因）；8 跑 CPU pre **12.5–19.0%**、post 9.2–24.7%。
- **未归因项**：本轮墙钟 52.8–68.8s ≈ 历史 25.5–34.75s 的 1.5–2.5×，差值**未单独归因**（疑频率/I-O 延迟）——不得断言「而非争用」。
- **D-T5**：判据由「墙钟代理」改为「因果判据」，留痕；旧 `build<35s` 保留为历史。
- **M17 门输入规则（HARD-1 修正）**：**所有 G-1..G-6 门输入必须来自 M15-admissible 跑**；非 quiet 跑只能记 `cross_check`，不得设阈值/改余量。
- **接受集口径（N5）**：判定用的是「8 跑人类接受集」；其中 **7 跑严格满足 M15**（r1 `cpu_post=24.7%` → OPEN-15）。两种集的 median（5.831 / 5.914）与 run-max（7.312）均过 8.0，**判定不随边界集变化**。⇒ G-1b 门输入 = **289.98**（+3.46%），载入跑 294.30 仅敏感性（OPEN-13）。
- 边界：r1 `cpu_post=24.7%` 不满足字面 `<20%` ⇒ 严格集 7 跑（median **5.914**、run-max 7.312）仍过（OPEN-15）。
```

### 1.3 Stage 2 行更新

```diff
- - **Stage 2（仅 G-8 后）**：**Δ ≤8.0ms**（O-9a，2% 余量；7.5 对全有效集 −2.19% 不过）；内存/存储不放宽；须 `stage2_evidence` + 独立核验。
+ - **Stage 2（G-8 后）**：**Δ ≤8.0ms** → **PASS**。8 跑 CPU-quiet（soft-on）：median **5.831**（+37.2%）、run-median max **7.312**（**+9.4%**）⇒
+   **协议定义的两种聚合（median / run-max）皆过**；单样本 max **8.33** 超门（尾刺按 `delta` 协议单列、不作门；该 8.33 为存档单样本，**不是可复算 p90**，D-T1）。
+   独立核验 **6.580**（cross-check，CPU 41.6→37.7% ⇒ 不入 M15 门输入）。
+   `stage2_evidence` = `landing/GL_B/WP03/stage2_evidence.md` + `impl/wp03/artifacts/gate_stage2_quiet2_runs.json`
+   （该 artifact 自身 `verdict=BLOCKED(load_window)`/`quiet_valid=0` 是**旧门**判定；PASS 来自人类修订 quiet 门后的重新判定——不得读成 artifact PASS）。
+   **运行包线**：Stage 2 PASS **仅限 CPU-quiet（pre/post<20%）**；争用窗同批 soft-on **8.300/8.864** ⇒ 不得宣称任意负载 ≤8.0（R-WP03-LOAD）。
```

### 1.4 追加「闭合建议 + 必带残差 + 前置」

```markdown
#### 9.2 闭合建议（闭合权在主线程/人类）

- **建议 `WP-03 已闭合（Stage 2: Δ≤8.0ms 让步）`**。不得写「Δ5ms 已达成」「RSS<200MB 已达成」「storage 200MB 已达成」。
- **四条前置（缺一不得记闭合）**：
  1. **§4.7 残差入记录**：COMPACT（墓碑 2,510，无 compaction；D1/D2 余量 7.79/10.02MB）· LOAD（争用窗 8.300/8.864 >8.0）· OPEN-13 · OPEN-15 · OPEN-16 · 历史门（全 6 行）；
  2. **OPEN-13 处置**：按 ≥3 quiet 跑判 D2（289.98）或人类裁定 2% 规则对 D2 的适用；
  3. 通道 B 仍 `BLOCKED(no_dev_live_boundary)`；
  4. **不得**写 Stage 1 5ms 达标。
- **交接**：`ledger.json` 仍 `status=not_closed`；实际闭合记录由 GL-B/主线程更新。
```

### 1.5 `checklist.md §6` 停手条件追加

```markdown
- **GATE-200MB**：G-9 缺项 ⇒ 存储归因 `UNDECIDABLE`；G-1/G-1b/G-2/G-3/G-4 超阈或余量<2%（**以 M17 quiet 门输入为准**）⇒ `FAIL`；
  G-5（Stage 1）失败**不**因 Stage 2 PASS 翻绿；Stage 2 失败 ⇒ Stage 3 二次呈裁；
  **Δ 只认 `delta` 协议字段**（`median_excl_checkpoint_tail_ms`）；`delta_steady` 判门 = 违规；
  **非 quiet 跑不得作门输入**（只能 cross-check）；判定时必须记录 CPU pre/post、build、磁盘三项实测。
```

---

## 2. `tasks.md` WP-03 状态/验收列（R4.1 建议文本）

```
**已闭合（Stage 2: Δ≤8.0ms 让步）**（建议，待主线程/人类确认）：
Stage 1 **Δ5ms FAIL（历史，5.831>5）**；Stage 2 **PASS**（8 跑 CPU-quiet soft-on：median **5.831**、run-max **7.312**；+37.2%/+9.4%；单样本 max 8.33 单列不入）。
门输入（M17 quiet 集）：D1 **207.211**（≤215）· D2 **289.98**（≤300；cross-check 294.30 ⇒ 1.94%，OPEN-13）· per-shard **25.992**（≤27）· raw **207.54**（≤235）· cold **49.72**（≤200）· query 33.0µs / segment 0.64ms。
**G-9 PASS**（27 文件、diff 0.0%、absent=[]）；G-8 成立（soft −31% mixed / delete-only −59%（均值）、A/B + 独立核验）。
残差随闭合：COMPACT（墓碑 2,510）· LOAD（争用窗 8.300/8.864）· OPEN-13 · OPEN-15 · 旧门历史值。
```

**验收列**：

```
query≤100µs、segment k100≤5ms（不变）；Δ Stage 1 ≤5ms（历史 FAIL）/ Stage 2 ≤8.0ms（PASS，限 CPU-quiet 包线）；
D1≤215 / D2≤300 / per-shard≤27 / raw≤235 / cold≤200（门输入取 quiet 跑）；G-9 Σfiles==D2±1%；C-AD-2/3/6/10/17 不变
```

---

## 3. `topology.md` 对齐（**OPEN-5，仍未并入**）

| 位置 | 建议 |
|---|---|
| `topology.md:71`（§1.1 WP-03 验收列） | 「…、Δ Stage 2 ≤8.0ms（限 CPU-quiet 包线）、G-1..G-4、G-9；旧 `RSS<200MB` 标历史」 |
| `topology.md:426`（§10.1 C-AD 验收行） | 追加：`另加任务级 GATE-200MB 判据 G-1..G-9（见 checklist §9/§9.1）；C-AD 列表不变` |
| `topology.md` §6 共享装置窗口 | 追加：`1e6 每轮同跑 raw+cold+storage 三分 + G-9 逐文件；≥3 quiet 跑取 max；Δ 用 delta 协议；quiet 门按 §9.1 判定并记录三项实测` |

---

## 4. `GL_B_WP03_GROUP_CONTRACT.md` 增补（GL-B 执行）

§1 硬指标行：

```
Stage 1：Δ100 mixed ≤5ms（历史 FAIL）；Stage 2：Δ100 mixed ≤8.0ms（PASS；限 CPU-quiet 包线，须同时报 median / run-max / 单样本 max）
```

§4 计时口径补：

```
quiet 门（环境准入）= CPU pre/post <20% ∧ build ≤70s ∧ 磁盘顺序写 ≥500MB/s（或无饱和）∧ 无其他重活；旧 build<35s 保留为历史（D-T5）。
门输入规则（M17）：G-1..G-6 一律取 quiet 跑的 max；非 quiet 跑仅 cross-check。
```

---

## 5. 红先证（R4.1 值）

| 判据 | RED（必 `AssertionError`） | GREEN |
|---|---|---|
| G-1 | `assert 207.211 <= 200` | `assert 207.211 <= 215` |
| G-1b | `assert 289.98 <= 285` | `assert 289.98 <= 300` |
| G-2 | `assert 25.992 <= 25` | `assert 25.992 <= 27` |
| G-3 | `assert 207.54 <= 200` | `assert 207.54 <= 235` |
| G-4 | `assert 49.72 <= 45` | `assert 49.72 <= 200` |
| **G-5 Stage 1** | `assert 5.831 <= 5` | （1e6 无绿路径，明写未证） |
| **G-5 Stage 2** | `assert 8.33 <= 8.0`（错把单样本当门） | `assert 5.831 <= 8.0` ∧ `assert 7.312 <= 8.0` |
| **G-9（同跑配对）** | 同跑内把 sum 压低 2% → `assert abs(sum-d2)/d2 <= 0.01` **必红** | `assert abs(sum-d2)/d2 <= 0.01`（实测 0.0%；**必须同跑**配对，禁跨跑混用） |
| quiet 门 | `assert 24.7 < 20`（r1 post 必红） | `assert 12.5 < 20 and 19.0 < 20` |

---

## 6. 并入顺序

1. `checklist.md §9`：按 §1.1–§1.4 增量修正；**`§9:207` 的 GN-004 轮次改为实际**（R4=BLOCK、R4.1 修正、R6 复判）。
2. `tasks.md`：WP-03 状态/验收列按 §2；`tasks.md:120`「quiet re-run pending」→ 关闭并附 artifact 指针。
3. `topology.md`：按 §3 对齐（OPEN-5）。
4. 组契约：按 §4 两处增补。
5. 闭合记录：**必带残差 + OPEN-13 处置**；闭合权在主线程/人类。

**不要做**：不要把 Stage 2 PASS 写成 Stage 1 达标；不要删旧门原文；不要用 `delta_steady` 判门；**不要把非 quiet 跑混进门输入（M17）**；不要用 D2−D1 残差替代 G-9；不要把 artifact 的 `BLOCKED(load_window)` 读成 PASS。
