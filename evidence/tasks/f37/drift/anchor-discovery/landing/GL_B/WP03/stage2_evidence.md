# WP-03 · Stage 2 evidence（G-8 后；2026-11-15）

> **⚠️ R4.2 覆盖注记（2026-11-15，Gate R4.2 定稿 + GN-004 round 7 通过）**：本文件 §1–§7 的 **「borderline / Stage 3 / BLOCKED(load_window) / 不判定 / 不闭合」是 R4.2 之前的旧门（`build<35s`）记录，保留为历史**。
> **R4.2 终态：Stage 2（Δ≤8.0ms）= PASS**（quiet 8 跑 soft-on median **5.831**、run-max **7.312**；D1 207.211 / D2 289.98 / per-shard 25.992 / raw 207.54 / cold 49.72 / G-9 PASS）；Stage 1 Δ5ms = **历史 FAIL**。**WP-03 已闭合（Stage 2: Δ≤8.0ms 让步）**；残差见 `GL_B_WP03_CLOSEOUT.md §3`。**旧 artifact `BLOCKED` 不得读成 PASS**（R4.2 修订 quiet 门后重新判定）。

- 性质：**stage2_evidence**（供 Gate/人类裁决；R4.2 后 Stage 2 PASS，闭合记录见 CLOSEOUT §2.5）。
- Gate 定义：`.trae/specs/f37-anchor-discovery/checklist.md §9`（Stage 1：D1≤215 / D2≤300 / per-shard≤27 / raw≤235 / cold≤200 / Δ5ms；Stage 2：Δ≤8.0ms；G-9 router 直测）；quiet 门按 R4.2（CPU pre/post<20% ∧ build≤70s ∧ disk≥500MB/s ∧ 无其他重活；旧 `build<35s` 历史）。
- 协议：`delta` = 一次 `wal_checkpoint(TRUNCATE)` → warm → ≥5 跑 → median（尾刺单列）；`delta_steady` 仅诊断；artifact 字段 1:1。

## 1. soft on/off + 消融（G-8）

| 项 | soft-on（3 跑） | soft-off（1 跑） | 说明 |
|---|---|---|---|
| `delta.mixed` median | **8.300 / 7.334 / 8.864**（median-of-medians **8.300**；min 5.688） | **11.948** | soft −31%；**2/3 >8.0** |
| `delta.delete_only` | 4.874 / 7.108 / 7.104 | 15.479 | soft −59%（G-8 承重） |
| `delta.body` | 5.17–6.10 | 8.00 | — |
| `delta_steady.mixed`（诊断） | 19.56–21.26 | — | 不入门 |

## 2. Gate 指标（两方独立）

| ID | 门 | Leaf-2（主批 4 跑） | Leaf-3（独立 1 跑） | 判定 |
|---|---|---:|---:|---|
| G-1 D1 shard store | ≤215MB | **207.211** | **208.02** | **PASS** |
| G-1b D2 total data_dir | ≤300MB | **289.98** | **294.30** | **PASS** |
| G-2 per-shard | ≤27MB | **25.992** | **26.09** | **PASS** |
| G-3 raw hot RSS | ≤235MB | **207.07–207.29** | **214.46** | **PASS** |
| G-4 cold（shrink） | ≤200MB | **48.82–49.53** | **56.25** | **PASS** |
| **G-5 Δ100 mixed** | **≤5ms** | **7.334 / 8.300 / 8.864** | **6.580** | **FAIL（Stage 1）** |
| G-6 query / segment | ≤100µs / ≤5ms | 29.9–41.5µs / 0.61–0.82ms | 35.4µs / 0.690ms | **PASS** |
| G-9 Σfiles==D2±1% | ±1% | **diff 0.0%**，absent=[] | **diff 0.0000%**，27/27，absent=[] | **PASS** |

- G-9 明细（独立）：`Σfiles = 308,600,832 B == walk_sum`，27 文件，`absent=[]`、`extra=[]`；**未用 D2−D1 残差**。
- RSS 分段（独立）：base 41.36 → build 213.43 → 产品相 214.46 → 整体 215.14 → shrink 后 56.25（page cache ≈158MB）。

## 3. 独立性 / 负载

- Leaf-3 独立 1e6（soft-on，持锁）：build **41.35s**、CPU **41.6%→37.7%**、avail 11.2→11.6GB ⇒ **D-T4 偏载**。
- Leaf-2 主批 4 跑：build **69–83s**（安静基线 ~24–27s）⇒ **重加载窗**。
- 两方均 PASS G-1/G-1b/G-2/G-3/G-4/G-6/G-9；**G-5 两方均 >5**；Stage 2 独立 **6.580 ≤8.0**，主批 median-of-medians **8.300 >8.0**。

## 4. 判定（Stage 1/2/3）

- **Stage 1：FAIL**（G-5 Δ 6.58–8.86 >5；其余全 PASS）。
- **Stage 2（Δ≤8.0）：borderline，未无条件建立**：
  - 主批 3 soft-on：`7.334 / 8.300 / 8.864` → **median-of-medians 8.300 >8.0**；**2/3 >8.0**；max 8.864。
  - 独立 soft-on：**6.580 ≤8.0**。
  - **合并 4 soft-on 的 median = 7.817 ≤8.0**（6.580/7.334/8.300/8.864）。
  - 全部跑均在偏载窗（build 41–83s，CPU 37–42%）。
  - ⇒ 若 Gate 以「合并 median」判 → 7.817 ≤8.0 可过（余量 2.3%）；若以「主批 median-of-medians / max」判 → 8.300/8.864 **不过**。**GL-B 不自行选聚合口径**，按保守读法记 **Stage 3**。
- ⇒ **Stage 3 闸门包（停手，不新增配置；不宣称闭合）**。
- 佐证：所有跑均在偏载窗；最小单样本 5.688 >5（Stage 1 不因负载翻绿）。

## 4.1 Stage 2 聚合口径（呈裁点）

| 口径 | 值 | 对 8.0 |
|---|---:|---|
| 主批 median-of-medians（3 soft-on） | 8.300 | **不过** |
| 主批 max（3 soft-on） | 8.864 | **不过** |
| 独立单跑 | 6.580 | 过 |
| 合并 4 soft-on median | 7.817 | 过（余量 2.3%） |

> `stage2_evidence` 提供全部原始值；**聚合口径由 Gate/人类裁定**（GL-B 不自行选）。若选「合并 median」，则 Stage 2 ≤8.0 成立、可 `WP-03 已闭合（Stage 2: Δ8.0 让步）`；若选「主批 max/median-of-medians」，则 Stage 3。

## 5. before/after（相对 Gate R3.1 前）

| 项 | Gate R3.1 前（soft off, 1e6） | 本轮（soft on） |
|---|---|---|
| G-5 mixed | 5.719–6.955（全有效 7.668） | 6.580–8.864（soft）；11.948（hard） |
| delete-only 100 | ~12.5ms | **~5.1–7.1ms**（−59%） |
| D1/D2 | 206.85 / 292.92 | 207.21 / 289.98（独立 208.02 / 294.30） |
| raw / cold | 229.48 / 56.48 | 207–214 / 49–56 |

## 6. 残差 / 建议

- **R-WP03-COMPACT**：软删墓碑只标记（本轮 physical 1,002,280 vs live 999,770，墓碑 2,510）；D1/D2 余量仅 **7.0 / 5.7MB**，持续写入会收窄 → compaction 必需（后续批）。
- **主导项转移**：delete 已从 ~12.5→~5–7ms；当前 mixed 最大块是 **light update ~6.018ms/100**（8 片提交 + WAL 首提交）。
- **Stage 3 选项**（呈裁，GL-B 不自行裁决）：
  1. **安静窗复跑 Stage 2**（主批/独立均在偏载窗；quiet 的 soft-on 可能 ≤8.0，甚至接近 5）；
  2. **Stage 3 让步**（如 Δ≤9/10ms），需人类明确批准；
  3. **继续降 light update**（合并提交/减 WAL 首提交；与 D1/D2 余量权衡）；
  4. **接受红**（WP-03 不闭合，WP-07 仅只读准备）。
- **GL-B 建议**：优先「安静窗复跑 Stage 2」；若 Gate 要求立即判定，则按同批数据判 **Stage 3**。**不得把接受红写成闭合。**

## 7. 安静窗 3 跑尝试（2026-11-15，两轮）→ `BLOCKED(load_window)`

### 7.1 第一轮（owner GL-B-WP03-quiet）
- 6 次尝试：3 spawn + 3 cpu_gate skip；spawned build **55.59 / 77.82 / 76.61s**（>35s）⇒ quiet_valid **0/3**。
- load-invalid mixed（6.228/6.903/6.721）**不判门、不并入**。

### 7.2 第二轮（owner GL-B-WP03-quiet2；资源已释放）
- **8 次全 spawn，quiet_valid 0/8**：build **52.69–68.67s**（均 >35s）；CPU pre **12.5–19.0%**、post 9.2–24.7%（CPU 确实 quiet）。
- 8 跑 mixed（**CPU-quiet 信息，不作门判定**）：`5.748/7.312/5.368/5.426/6.701/5.253/5.914/7.062` → **median-of-medians 5.831**（早期舍入 5.832；权威 5.831）；全样本 min 4.10 / max 8.33；body ≈3.5ms。
- 确定性 Gate（8 跑一致）：D1 **207.211** / D2 **289.98** / per-shard **25.992** / raw **206.6–207.5** / cold **48.8–49.7** / **G-9 diff 0.0% absent=[]** / query 25.6–33.0µs / segment 0.37–0.64ms。

### 7.3 独立复核（Leaf-3）——**纠正 Leaf-2 的「磁盘受限」归因**

| 项 | 独立实测 | 结论 |
|---|---:|---|
| 原始 NVMe 顺序写 ×3 | **405 / 540 / 590 MB/s**（median 540） | ≫ 3.6GB/35s 的 **102.86 MB/s** |
| 构建真实写量（独立 1e6） | **1.14GB**（非 3.6GB；3.8GB 是 system-wide 整案计数） | 523MB/s 下仅需 ~2.2s |
| 构建 process CPU | **≈33.9s** | **35s 门贴着构建底噪（+3%）** |
| 历史 build（S=8·1e6） | **17/18 <35s**（25.5–34.75s） | `build<35s` **可达** |

- ⇒ **真实约束 = CPU/争用窗口（build 期被其他进程占用），不是磁盘**；Leaf-2 的「磁盘 49MB/s」**不可归因**（磁盘实测 523–540MB/s；3.8GB 为 system-wide）。
- ⇒ `BLOCKED(load_window)` **仍成立**（0/8 quiet_valid，build 全 >35s），但归因改为 **CPU 争用 + 35s 门贴底噪（gate-calibration 风险）**。

### 7.4 判定与呈裁

- **`BLOCKED(load_window)`** —— Stage 2 **不判定**；**WP-03 不闭合**；不改门、不用负载跑判 PASS/FAIL、不并入历史/负载样本。
- **信息**：8 跑接受集（严格 7 跑 CPU-quiet；r1 post 24.7%）mixed median **5.831 ≤8.0**（甚至接近 5）——若 Gate 认「CPU-quiet + 争用 build」为有效窗，则 Stage 2 余量足。
- **gate-calibration 呈裁（GL-B 不自行改门）**：
  1. 认 CPU-quiet（pre/post <20%）为有效 quiet，接受 mixed median 5.831 → Stage 2 PASS；
  2. 提供**真正空载窗口**（build <35s；需排除其他 agent/Defender 争用）复跑 3 quiet_valid；
  3. 修订 quiet 门（如「CPU-quiet + build 相对当日基线」而非绝对 35s）；
  4. 接受红 / Stage 3。
- partial：`impl/wp03/artifacts/gate_stage2_quiet2_runs.json` + `evidence/*_quiet2_r{1..8}/**` + `impl/wp03/verify/{disk_probe_result.json,DISK_QUIET2_VERIFY.md}`。
