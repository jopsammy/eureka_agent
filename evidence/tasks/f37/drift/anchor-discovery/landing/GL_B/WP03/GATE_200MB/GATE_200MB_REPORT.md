# GL-GATE · 200MB 质量门定稿（R4.2 = quiet 门修订 + Stage 2 PASS + GN-004 两轮修正）

- 日期：2026-11-15（**R4.2**：R4 收口 + GN-004 R4「阻断 HARD-1」修正（R4.1）+ GN-004 R4.1 残余 N1–N9 机械修正（R4.2））
- 角色：**GL-GATE（独立质量门分析叶）**；**不是 GL-B 实现方**
- 性质：**质量门定稿提案**。不产生产品宣告（闭合权在主线程/人类）、不改产品代码、不改 `.trae/**`。
- 正式锚：`tasks.md:124`（**本轮裁决行**：「修订 quiet 门（CPU pre/post <20% + build ≤70s + disk 非瓶颈；**产品门 Stage 2 8.0 不变**）；接受 8 跑 median 5.832；Stage 2 8.0 PASS；Stage 1 5ms 历史 fail；WP-03 待 Gate 形式化/GL-B 收口」）；前序：`:118`（O-9a 预注册 Δ8.0）、`:120`（1e6 数据行，「quiet re-run pending」= 本轮关闭）。
- 数字口径：全部取自原始 artifact（`impl/wp03/artifacts/gate_stage2_quiet2_runs.json` 8 跑逐条、`stage2_evidence.md`、`disk_probe_result.json`、`disk_probe_build_result.json`、`DISK_QUIET2_VERIFY.md`），median/百分比由本叶复算。

---

## 0. 一页结论（R4.2 定稿）

| 项 | 结论 |
|---|---|
| **Stage 1（Δ≤5ms）** | **FAIL（历史）**。8 跑 median **5.831**、run-median 5.253–7.312 ⇒ **协议定义的 median 与 run-max 均 >5**（样本 min 4.10 低于 5，但样本不是门聚合），**不因 quiet 门修订翻绿**。 |
| **quiet 测量门** | 旧 `build<35s` → 新 **`CPU pre/post <20%` ∧ `build ≤70s` ∧ 磁盘非瓶颈（≥500MB/s 或无饱和）∧ 无其他重活**；**D-T5 已记录**；**产品门一字未动**（Stage 2 8.0 是 `tasks.md:118` 的 O-9a **预注册值**，非本轮新抬）。 |
| **Stage 2（Δ≤8.0ms）** | **PASS**。8 跑 median **5.831（+37.2%）**、run-median max **7.312（+9.4%）** ⇒ **协议定义的两种聚合（median / run-max）皆过**；样本级单点 max **8.33** 超门但**不入门**（尾刺单列）。 |
| **门输入（M17）** | **全部 G-1..G-6 门输入取自 8 跑人类接受集**（其中 **7 跑严格满足 M15**：r1 `cpu_post=24.7%` 见 OPEN-15；两种集判定不变）：D1 **207.211**（+3.76%）· D2 **289.98**（+3.46%）· per-shard **25.992**（+3.88%）· raw **207.54**（+13.23%）· cold **49.72**（+302%）· query **33.0µs** / segment **0.64ms**。 |
| **独立跑（cross-check）** | Leaf-3 1e6：Δ **6.580**、D1 208.02 / D2 **294.30** / per-shard 26.09 / raw 214.46 / cold 56.25 / G-9 **0.0%（27 文件）**——**CPU 41.6→37.7% 违反 M15 ⇒ 不作门输入，仅交叉验证**；若强行纳入，D2 余量 1.94%（OPEN-13）。 |
| **G-9** | **PASS**：`Σfiles == walk_sum`（8 跑 289.98 ↔ 289.98；独立 308,600,832 B ↔ 同跑 D2），**27 文件**、`absent=[]`、`diff 0.0%`；**未用 D2−D1 残差**。 |
| **G-8** | **成立**：soft-on/off 同批 1e6：mixed **8.300 vs 11.948（−31%）**；delete-only **4.874/7.108/7.104（均值 6.362）vs 15.479（−59%）**；消融=soft0 关断；独立核验=Leaf-3 6.580 + `DISK_QUIET2_VERIFY.md`。 |
| **闭合建议** | **建议 `WP-03 已闭合（Stage 2: Δ≤8.0ms 让步）`**，**附四条前置**（§4.6）：残差入记录 / **OPEN-13 处置** / 通道 B 边界 / 不得写 Stage 1 达标。**闭合权在主线程/人类**；`ledger.json` 仍 `not_closed`。 |
| **HARD-1 修正** | R4 曾以「G-1b 1.94% <2%」同时宣告 `margin_ok=false` 与 Stage 2 `pass` ⇒ 与「margin<2% ⇒ FAIL」自相矛盾。**R4.1 统一适用 quiet 门（M17）**：门输入 = 8 跑 max（D2 289.98，+3.46%，`margin_ok=true`），载入跑降为 cross-check/敏感性 ⇒ 矛盾消除。 |

---

## 1. 原意审计（结论不变）

| # | 出处 | 事实 |
|---|---|---|
| E1 | `gap/wp1_scale/findings.md:41-45` | 1e6 同行 **storage 200.9MB** / **RSS(hot) 56.5MB** |
| E2 | `findings.md:97-107` | 8 片×125k；每片 25.1–25.2MB；1e7=80 片 |
| E3 | `gap-plan.md:84-90` / `:115-123` | storage 200.9MB；§4 同句并写 `RSS <200MB` 与 `storage ≈200MB` |
| E4 | `gap-plan.md:98-107` | §3 WP-03 只写 RSS |
| E5 | `gap-plan.md:141-150`、`heavy_case_lock.py:50-51` | 真硬件门 = `RSS<1GB` / `avail≥6144MB` |
| E6 | `spec.md:470-474` / `:482` | C-AD-2/3/6 无 RSS/storage 阈值；C-AD-14 的 `RSS<1GB` 无关 |
| E7 | `tasks.md:58`、`topology.md:71` vs `:426` | RSS<200 只在任务级验收列，两处不一致（OPEN-5） |
| E8 | `GROUP_CONTRACT.md:22,60,190` | 「产品侧峰值」未定义 raw/cold；同格冻结 Δ 协议 |

**结论**：`storage ≈200MB` 有实测依据（D1 正身）；`RSS <200MB` **无独立实测依据**（原型 56.5MB）；200MB **无硬件/OS/前置契约语义**。本结论不因 R4 改变。

---

## 2. 定义分离（七项；R4.1 复测值）

| # | 术语 | 定义 | R3.1 | **R4.1（quiet 8 跑）** | 交叉验证（载入跑） | 门 |
|---|---|---|---|---|---|---|
| D1 | storage：shard row store | 8 个 `shard_*.db` 有效字节（含 `path`），checkpoint 后 | 206.85 | **207.211** | 208.02 | G-1 ≤215 |
| D2 | storage：total footprint | `data_dir` 全部文件（含 router + `-wal`/`-shm`） | 292.92 | **289.98** | **294.30** | G-1b ≤300 |
| D3 | per-shard working set | 单片 DB 有效字节（cache 定容代理） | 25.94 | **25.992** | 26.09 | G-2 ≤27 |
| D4 | raw hot RSS | 产品相 psutil 峰值（不 shrink/不 freeze） | 229.48 | **206.60–207.54** | 214.46 | G-3 ≤235 |
| D5 | cold working set | 9 连接 `shrink_memory` 后立即采样（floor） | 56.48 | **48.77–49.72** | 56.25 | G-4 ≤200 |
| D6 | read cache | LRU（1e5 条 且 8MB） | 8MB | 8MB | 8MB | 报告项 |
| D7 | MMR | peaks-only payload 2304B（72 peaks） | 2304B | 2304B | 2304B | 报告项 |

**「回收」= SQLite pager cache（B-tree 页副本，进程堆）**——不是 OS file cache（无 mmap）、不是 MMR（peaks-only 为结构修复）、不是 read cache。`shrink_memory` = **用延迟换内存**（独立核验实测释放 ≈158MB）。

> **D2 下降（292.92→289.98）未逐因归因**（OPEN-16）；自本轮起以 G-9 逐文件明细为准。

---

## 3. Stage 1（Δ≤5ms）——**FAIL（历史）**

| ID | 阈值 | 门输入（8 quiet 跑 max） | 余量 | 判定 |
|---|---|---|---|---|
| G-1 D1 | ≤215MB | 207.211 | +3.76% | PASS |
| G-1b D2 | ≤300MB | 289.98 | +3.46% | PASS（载入跑 294.30 → 1.94%，仅敏感性 OPEN-13） |
| G-2 per-shard | ≤27MB | 25.992 | +3.88% | PASS |
| G-3 raw hot | ≤235MB | 207.54 | +13.23% | PASS |
| G-4 cold | ≤200MB | 49.72 | +302% | PASS（sanity） |
| **G-5 Δ mixed** | **≤5ms** | **median 5.831**；run-max 7.312；样本 min 4.10 | **−16.6%** | **FAIL** |
| G-6 query / segment | ≤100µs / ≤5ms | 33.0µs / 0.64ms | +203% / +681% | PASS |
| G-8 | 技术降 + 消融 + 独立核验 | soft vs hard 同批 | — | 成立 |
| G-9 | `Σfiles == D2 ±1%` | 27 文件，diff **0.0%** | — | PASS |

**Stage 1 结论**：**FAIL，且只由 G-5 决定**。不得把 Stage 2 PASS 回写成「Δ5ms 达标」。

---

## 4. quiet 门修订 + Stage 2 PASS

### 4.1 quiet 门 old / new（**测量门，不是产品门**）

| | 旧 | **新（R4.1）** |
|---|---|---|
| 判据 | `build < 35s`（墙钟） | **`CPU pre <20%` ∧ `CPU post <20%` ∧ `build ≤70s` ∧ 磁盘顺序写 ≥500MB/s（或无饱和）∧ 无其他重活** |
| 性质 | 环境准入 | 同——**产品门（Δ Stage 2 8.0 / D1 215 / D2 300 / per-shard 27 / raw 235 / cold 200）未动** |
| 留痕 | — | **D-T5**：判据由「墙钟代理」改为「因果判据（CPU 可用性 + 磁盘非瓶颈 + 无竞争）」 |

**依据（逐项可核）**

| 论据 | 数值 | 出处 |
|---|---|---|
| 8 跑 CPU pre / post | **12.5–19.0%** / 9.2–24.7% | artifact `attempts[]` |
| 8 跑 build 墙钟 | **52.81–68.78s ≤70** | 同上 |
| 磁盘顺序写（空载探针） | **405.28 / 540.07 / 590.05 MB/s**（median 540.07） | `disk_probe_result.json` |
| 磁盘顺序写（构建期探针） | **513.55 / 566.65 / 523.48**（median 523.48；fsync 1.368ms） | `disk_probe_build_result.json` |
| 构建 **process CPU** | **33.86 ≈33.9s**（探针墙钟 **39.41s**） | 同上 |
| 历史 1e6 构建 process CPU | **25.5–34.75s**，17/18 跑 <35s | `DISK_QUIET2_VERIFY.md §4` |
| 构建真实写量 | **1.14GB**（3,807MB 是 system-wide 计数，**不可归因**） | 同上 |

- **校准论点（精确表述，S6）**：旧门 `build<35s` **贴着构建 CPU 预算**——构建 **process CPU 33.9s** 已占 35s 预算的 97%（**不是**「墙钟余量 +3%」；探针墙钟 39.41s 已超 35s 12.6%）⇒ 该门对**时钟/争用抖动零容忍**，会把有效测量判成 invalid。
- **未单独归因项（如实）**：本轮墙钟 52.8–68.8s 约为历史 25.5–34.75s 的 **1.5–2.5×**，差值**未单独归因**（疑频率/I-O 延迟，独立核验亦提示可能存在他进程内核态开销）。**不得**断言「而非争用」。
- **方向性**：争用只会让 Δ 更像长 ⇒ 接受 CPU-quiet 样本**不会系统性美化**产品。

### 4.2 Stage 2 证据（8 跑，soft-on，CPU-quiet）

> **artifact 自身 verdict = `BLOCKED(load_window)`、`quiet_valid_count=0`**（旧门下判定）。**本 R4 的 PASS 来自人类修订 quiet 门后的重新判定**——**不得**把 artifact 读成 PASS。

| run | CPU pre/post | build | **Δ mixed median** | min | 样本 max | D1 | D2 | per-shard | raw | cold | G-9 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| r1 | 17.3 / **24.7** | 52.81 | 5.748 | 5.02 | 6.80 | 207.211 | 289.98 | 25.992 | 206.60 | 48.80 | PASS |
| r2 | 16.8 / 16.4 | 59.91 | 7.312 | 4.46 | 8.33 | 207.211 | 289.98 | 25.992 | 206.87 | 48.77 | PASS |
| r3 | 19.0 / 12.0 | 53.56 | 5.368 | 4.39 | 7.27 | 207.211 | 289.98 | 25.992 | 206.88 | 49.43 | PASS |
| r4 | 15.8 / 9.2 | 55.60 | 5.426 | 4.10 | 8.00 | 207.211 | 289.98 | 25.992 | 206.91 | 49.72 | PASS |
| r5 | 13.9 / 15.7 | 63.76 | 6.701 | 5.69 | 7.34 | 207.211 | 289.98 | 25.992 | 206.98 | 48.91 | PASS |
| r6 | 12.5 / 11.1 | 54.71 | 5.253 | 4.10 | 6.42 | 207.211 | 289.98 | 25.992 | 207.54 | 49.38 | PASS |
| r7 | 16.0 / 12.5 | 60.18 | 5.914 | 4.72 | 7.45 | 207.211 | 289.98 | 25.992 | 206.92 | 49.49 | PASS |
| r8 | 15.8 / 18.5 | 68.78 | 7.062 | 4.98 | 7.82 | 207.211 | 289.98 | 25.992 | 207.04 | 49.40 | PASS |

- **median-of-run-medians = 5.831**（人类给 5.832，差 0.001 为取整）；run-median **min 5.253 / max 7.312**；样本 **min 4.10 / max 8.33**。
- **D-T1 更正（S4）**：`8.33` 是 r2 存档 **单样本 max**，**不是可复算 p90**（`DISK_QUIET2_VERIFY.md §3.2`：p90 字段不可由存档样本复算）。全文统一称 **sample_max**。
- **独立核验（cross-check，不入门）**：Δ 6.580、D1 208.02 / D2 294.30 / per-shard 26.09 / raw 214.46 / cold 56.25 / G-9 0.0%（27 文件）/ query 35.4µs / segment 0.690ms；**CPU 41.6→37.7% ⇒ 违反 M15**。
- **与 GL-B 旧结论的和解（S5/N7）**：`stage2_evidence.md §4.1/§7.4` 在**旧 quiet 门**下判「Stage 2 borderline / Stage 3」，并明确拒绝自选聚合口径。**R4.1 不推翻该结论**——是人类的 quiet 门修订使这 8 跑准入，之后 median 与 run-max 双口径才过 8.0。

### 4.3 聚合稳健性（**限定在协议定义的两个聚合**）

| 口径 | 值 | 对 8.0 | 余量 |
|---|---:|---|---:|
| **median-of-run-medians（8 跑）** | **5.831** | 过 | **+37.2%** |
| median-of-run-medians（7 跑，剔 r1） | 5.914 | 过 | +35.3% |
| **run-median max（8/7 跑同值）** | **7.312** | 过 | **+9.4%** |
| 单样本 max（r2，非 p90） | 8.33 | **超门** | −4.0%（尾刺，协议单列不入门） |

> **S9 限定**：正确表述是「**在 `delta` 协议定义的 median 与 run-max 两种聚合下皆过**」，**不是**「不依赖任何口径」。样本单点 8.33 会超门，必须同报。

### 4.4 运行包线（envelope）：Stage 2 PASS **仅限 CPU-quiet 窗**

- 争用窗（CPU 37–42%、build 69–83s）同批 soft-on 3 跑：Δ **7.334 / 8.300 / 8.864**（median 8.300 >8.0，max 8.864）；soft-off **11.948**。
- ⇒ **争用条件下 Stage 2 会红**。这些跑按新 quiet 门（CPU<20%）**准入不成立**，故不作门输入；但**必须作为包线写入闭合记录**（R-WP03-LOAD）。

### 4.5 G-8（技术降）成立性

| 项 | soft-on | soft-off | 结论 |
|---|---:|---:|---|
| 1e6 `delta.mixed` median | **8.300**（3 跑 7.334/8.300/8.864） | **11.948** | **−31%** |
| `delete_only` 100 | 4.874 / 7.108 / 7.104（**均值 6.362**） | 15.479 | **−59%（对均值）**；对 median 为 −54% |
| `body` | 5.17–6.10 | 8.00 | — |
| 1e5 A/B（前轮） | mixed 7.964 / delete 3.581 | 9.169 / 9.159 | −13% / **−61%** |

- **消融**：soft0（关断）为同批对照 ⇒ 承重成立（关断后 mixed +31%、delete-only ×3.2）。
- **独立核验**：Leaf-3 1e6 soft-on 6.580；`DISK_QUIET2_VERIFY.md` 独立纠正「磁盘受限」误归因。
- **主导项转移**（GL-B 报）：delete 12.5→5–7ms；当前最大块 **light update ≈6.018ms/100**。

### 4.6 闭合建议（建议，非宣告）

**建议 `WP-03 已闭合（Stage 2: Δ≤8.0ms 让步）`**。**四条前置**（缺一不得记闭合）：
1. **§4.7 残差入闭合记录**（COMPACT / LOAD / OPEN-13 / OPEN-15 / 历史门 / OPEN-16，详见 §4.7 全表 6 行）；
2. **OPEN-13 处置**（要么按 ≥3 quiet 跑判 D2=289.98，要么人类裁定 2% 规则对 D2 的适用）；
3. 通道 B 仍 `BLOCKED(no_dev_live_boundary)`；
4. **不得**写「Stage 1 5ms 达标」。
- **交接（S7）**：`ledger.json`（21:13）仍 `status=not_closed`；**实际闭合记录由 GL-B/主线程更新**，本提案只建议。

### 4.7 必须随闭合记录携带的残差

| ID | 残差 | 影响 |
|---|---|---|
| **R-WP03-COMPACT** | 软删墓碑累积（物理 1,002,280 vs live 999,770 → 墓碑 **2,510**），**无 compaction** | D1/D2 余量随写入收窄（当前 215−207.211 = **7.79MB** / 300−289.98 = **10.02MB**） |
| **R-WP03-LOAD** | 争用窗 Δ **8.300 / 8.864 >8.0** | Stage 2 PASS **仅限 CPU-quiet 包线** |
| **OPEN-13** | 载入跑 D2 294.30 ⇒ 余量 **1.94% <2%** | 仅敏感性；门输入已按 M17 取 quiet 集 |
| **OPEN-15** | r1 `cpu_post=24.7%` 不满足字面 `<20%` | 7 跑 median **5.914** / run-max 7.312 仍过 |
| **历史值** | Stage 1 Δ5ms **FAIL**；`RSS<200MB` FAIL；`storage 200MB`（D2）FAIL | 原文保留，不得静默改写 |
| OPEN-16 | D2 292.92→289.98（−2.94MB）未逐因归因 | 以 G-9 明细为准 |

---

## 5. Stage 3

未触发。若回归使 G-5 >8.0（争用常态 / 墓碑膨胀 / light update 恶化），回 **Stage 3 二次呈裁**，不得自行再放宽。

---

## 6. 计量协议（R4.1）

| # | 项 | 要求 |
|---|---|---|
| M1–M11 | 入口/锁/流式/RSS/PRAGMA/回收分离/存储分离/规模/九件套/时间墙/红先证 | 同前（F40；持锁串行；`gc.freeze` 仅对照；pager=raw−cold 为定义式） |
| M12 | Δ 协议 | **`delta`**：一次 TRUNCATE → ≥5 跑 median → 尾刺单列；字段 `median_excl_checkpoint_tail_ms`；`delta_steady` **仅诊断** |
| M13 | 余量规则 | G-1/G-1b/G-2/G-3/G-4：≥3 跑 max 且阈值 ≥ max×1.02 |
| M14 | router 直测 | 逐文件 `getsize`；`Σ == D2 ±1%`；缺失文件计 0 且记 absent |
| **M15** | **quiet 门** | **CPU pre/post <20% ∧ build ≤70s ∧ 顺序写 ≥500MB/s（或无饱和）∧ 无其他重活**；D-T5 留痕；旧 `build<35s` 保留历史 |
| **M16** | **G-9 明细** | 27 文件清单（8×(db/-wal/-shm) + router×3）逐项字节 + `absent`/`extra` + `diff%`；**禁** D2−D1 残差 |
| **M17** | **门输入规则（HARD-1 修正）** | **所有 G-1..G-6 门输入必须来自 M15-admissible 跑**；非 quiet 跑只能记 `cross_check`，**不得**设阈值或改余量 |

**红先证（阈值层，零重活预登记）**

| 判据 | RED（必 `AssertionError`） | GREEN |
|---|---|---|
| G-1 | `assert 207.211 <= 200` | `assert 207.211 <= 215` |
| G-1b | `assert 289.98 <= 285` | `assert 289.98 <= 300` |
| G-2 | `assert 25.992 <= 25` | `assert 25.992 <= 27` |
| G-3 | `assert 207.54 <= 200` | `assert 207.54 <= 235` |
| G-4 | `assert 49.72 <= 45` | `assert 49.72 <= 200` |
| **G-5 Stage 1** | `assert 5.831 <= 5` | （1e6 无绿路径，明写未证） |
| **G-5 Stage 2** | `assert 8.33 <= 8.0`（错把单样本当门） | `assert 5.831 <= 8.0` ∧ `assert 7.312 <= 8.0` |
| **G-9（同跑配对，S8）** | 同跑内把 `sum` 压低 2% → `assert abs(sum-d2)/d2 <= 0.01` **必红** | `assert abs(sum-d2)/d2 <= 0.01`（实测 0.0%；8 跑 289.98↔289.98，独立 308,600,832↔同跑 D2） |
| quiet 门 | `assert 24.7 < 20`（r1 post 必红） | `assert 12.5 < 20 and 19.0 < 20`（pre 区间） |

---

## 7. 反放宽（R4.1）

1. Stage 1 **5ms 不翻绿**；不得把 Stage 2 PASS 写成「Δ 达标 5ms」。
2. **quiet 门是测量门**：只改环境准入；产品门未动；旧 `build<35s` 原文保留。
3. **门输入统一取自 quiet 跑（M17）**；非 quiet 跑只作 cross-check，**不得**用于改阈值/余量。
4. **不得以 median 掩盖尾刺**：单样本 max 8.33 必须与 median/run-max 同报。
5. 旧 `RSS<200MB` / `storage 200MB` / `Δ5ms` 原文保留为历史（`supersedes` 逐条）。
6. 不得用 `delta_steady`（17–21ms）判门。
7. 不得用 D2−D1 残差替代 G-9。
8. 闭合记录**必带** §4.7 残差且 **OPEN-13 须有处置**；`ledger` 未改前不得对外称「已闭合」。

---

## 8. OPEN 台账（R4.1）

| ID | 状态 |
|---|---|
| OPEN-1 / OPEN-7 / OPEN-2 / OPEN-3 / OPEN-9 / OPEN-12 | **已关闭**（D1 门、`delta` 协议、Stage 2=8.0（O-9a）、per-shard 27、1e6 soft-on 复测） |
| OPEN-10 | **已在 quiet 窗复测消解**（query 25.6–41.5µs；历史 99.4µs 未复现；仍建议同报 p95+load） |
| OPEN-4 | 登记：1e7 router ≈+860MB（外推）→ WP-06 |
| OPEN-5 / OPEN-6 | 待主线程并入（topology 对齐；tasks 悬空 C-AD 引用） |
| OPEN-8 | 登记（D-T5）：080159 与自检 2KB→4KB 改名 |
| OPEN-11 | 登记：8×27=216 > D1 215（D1 为主约束） |
| **OPEN-13** | **观察（闭合前置）**：载入跑 D2 294.30 ⇒ 1.94%；门输入已按 M17 取 quiet 集（3.46%） |
| **OPEN-15** | **观察**：r1 `cpu_post=24.7%` 不满足字面 `<20%`（7 跑 5.914 仍过） |
| **OPEN-16** | **观察**：D2 −2.94MB 未逐因归因 → 以 G-9 为准 |

---

## 9. 交主线程并入（**`checklist.md §9` 仍是 R4 前状态**）

> **S10 复核**：`checklist.md:207` 已写「GN-004 R4 `WARN_PASS`」——**属预判/编号错位**（R4 实际为 `BLOCK(HARD-1)`，R4.1 修正后待 R6 复判）。请按下列增量修正：

1. `§9` 表 **G-9 行**：「待 1e6」→ **PASS（27 文件、`absent=[]`、`diff 0.0%`）**。
2. `§9` 表实测列 → **quiet 8 跑值**：D1 207.211 / D2 289.98 / per-shard 25.992 / raw 207.54 / cold 49.72（载入跑 208.02/294.30/26.09/214.46/56.25 标 cross-check）。
3. `§9` 追加 **quiet 测量门（M15）+ M17 门输入规则 + M16 G-9 明细 + D-T5**。
4. `§9` Stage 2 行：**PASS**（median 5.831、run-max 7.312；样本 max 8.33 单列；`delta_steady` 仅诊断）。
5. `§9` 追加 **闭合建议 + §4.7 残差 + OPEN-13 处置前置**。
6. `§9:207` 的 GN-004 轮次/结论按实际填写（R4=BLOCK、R4.1 修正、R6 复判）。
7. `tasks.md:120` 末句「quiet re-run pending」→ 关闭（附 8 跑 artifact 指针）。

---

## 10. 实际写过路径

- `.../WP03/GATE_200MB/GATE_200MB_REPORT.md`（本文件）
- `.../WP03/GATE_200MB/gate_proposal.json`（R4.1）
- `.../WP03/GATE_200MB/checklist_addendum.md`（R4.1）

未写 `public/**`、`modules/**`、`cui/**`、`.trae/**`、`current-note.md`、GL-B 组包。未跑重活/dev/live、未重启核/桥、未 pip、未弹窗。

---

## 11. GN-004 轮次回填

| 轮 | 结论 | 处置 |
|---|---|---|
| R1 | **阻断** HARD×2（G-5 协议错配、缺机读反放宽结构） | R2 修正 |
| R2 | 警示放行（N1–N6） | R2.1 修正 |
| R3 | 警示放行（必改 S1–S3；建议 S4–S9） | R3.1 修正 |
| R4 | **阻断 HARD-1**（G-1b `margin_ok=false` 与「margin<2%⇒FAIL」+ Stage 2 `pass` 自相矛盾）+ S1–S10 | **R4.1 修正**：M17 统一 quiet 门（门输入=8 跑 max 289.98/+3.46%），载入跑降 cross-check；S1–S10 逐条落地 |
| **GN-004 round 6**（复判提案 R4.1） | 警示放行（HARD-1 闭合；仅 S4 残余） | R4.2 修正（见 §12） |

`task_id = ses_e21935169ffeJlR8DsFNEv4RRC`（R1→R4.1 同一子会话续接，未新建）。

## 12. GN-004 round 6 复判（对提案 R4.1）

- `task_id = ses_e21935169ffeJlR8DsFNEv4RRC`（同一子会话续接）。
- **结论：警示放行**。**HARD-1 闭合**（G-1b 门输入 = 289.98/+3.46%，载入跑 294.30 降为 `sensitivity_independent_single_run`，`admissible=false`；M17 真实存在并被 G-1..G-6 遵从）。Stage 2 算术与 artifact 完全一致（5.831 / 5.914 / 7.312；+37.20% / +9.41%）。
- **剩余：S4 未完全闭合**（JSON stage-2 `G-5` 条款仍写 `sample_p90_max`/`vs_sample_p90_max`）+ N1–N9 记录项。
- **R4.2 处置**（机械修正，不改判定）：
  | ID | 处置 |
  |---|---|
  | S4/N1 | JSON stage-2 `G-5` 改 `sample_max` + `vs_sample_max`，并保留 D-T1 注（p90 不可由存档样本复算） |
  | N2 | §4.6 括注补 OPEN-16（改为「详见 §4.7 全表 6 行」） |
  | N3 | 提案修订号（R4.1/R4.2）与 GN-004 轮次（round 6/7）分开标注 |
  | N4 | JSON `G-6` 补 `admissibility` |
  | N5 | 统一表述「8 跑为人类接受集；7 跑严格满足 M15（r1 → OPEN-15）」 |
  | N6 | 闭合建议改「**建议**…（条件见 preconditions）」+ `conditional: true` |
  | N7 | §4.2 补引 `stage2_evidence §4.1/§7.4` 的旧门结论（见上） |
  | N8 | 余量取整改 3.76% / 13.23%（对齐复算 3.759/13.231） |
  | N9 | §0 改「协议定义的 median / run-max 均 >5」（删除「任何聚合」） |
- GN-004 **round 7**：见 §13。

## 13. GN-004 round 7（R4.2 机械修正确认）

待回填（仅核验 S4/N1–N9，不再全审）。
