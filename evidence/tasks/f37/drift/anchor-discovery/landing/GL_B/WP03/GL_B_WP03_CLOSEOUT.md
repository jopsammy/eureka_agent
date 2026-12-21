# GL-B · WP-03（分片索引 + 注入）组级收口 / 闸门包

- 日期：2026-11-15
- 角色：GL-B 组级 lead（D2 与索引注入）
- 组级基线：`GL_B_WP03_GROUP_CONTRACT.md`；数据：`RESULTS.md`；台账：`ledger.json`
- 变更档：`.trae/documents/20261113_模块0_WP03_分片索引与注入.md`
- 四锚：`.trae/specs/f37-anchor-discovery/{spec.md §13.2.3/§13.3/§13.5, tasks.md §2 WP-03, topology.md §10.1, checklist.md C-AD-2/3/6/10/17}`

---

## 0. 组级判定（三值）

**WP-03 = 已闭合（Stage 2: Δ≤8.0ms 让步）**；Stage 1 Δ5ms 为**历史 FAIL**；G-1..G-4 / G-6 / G-9 全 PASS。依据 Gate R4.2 定稿 + GN-004 round 7 **通过**。

> **Stage 2 收口（2026-11-15，R4.2）**：quiet 门按 R4.2 修订（CPU pre/post<20% ∧ build≤70s ∧ 磁盘≥500MB/s ∧ 无其他重活；旧 `build<35s` 为历史 D-T5）；**门输入 = quiet 8 跑**。**Stage 2 PASS**：soft-on **median 5.831**（+37.2%）、**run-median max 7.312**（+9.4%）⇒ 两聚合皆 ≤8.0；单样本 max 8.33 按 `delta` 协议单列（D-T1）。**Stage 1 5.831 >5 = 历史 FAIL**（不得写 5ms 达标）。门输入：D1 **207.211** / D2 **289.98**（+3.46%；cross 294.30 敏感性 1.94%）/ per-shard **25.992** / raw **207.54** / cold **49.72** / query 33.0µs / segment 0.64ms / **G-9 PASS**（27 文件、diff 0.0%、absent=[]）。
>
> **Gate 1e6 轮（2026-11-15）**：Stage 1（D1≤215 / D2≤300 / per-shard≤27 / raw≤235 / cold≤200 / Δ5ms）已并入；3 soft-on + 1 soft-off + 独立核验。**G-1 D1 207.21/208.02 ✅、G-1b D2 289.98/294.30 ✅、G-2 25.99/26.09 ✅、G-3 raw 207–214 ✅、G-4 cold 48.8–56.3 ✅、G-6 ✅、G-9 diff 0.0% ✅**；**G-5 Δ mixed = 7.334/8.300/8.864（soft）/ 6.580（独立）>5 ❌**（Stage 1 历史 FAIL；Stage 2 见上）。
>
> 人类方向：继续优化（保持原门）。已落 **D3+R1**（peaks-only）+ **L1**（op 分型）+ **L2**（cache 16MB）+ **O1**（S=8）+ **O2**（批内排序）+ **Soft delete/全局预排序**。RSS 旧 200MB 门已由 Gate 改为 D1/D2/per-shard/raw/cold（全 PASS）；**唯一红 = Δ mixed**。
>
> **Soft delete 轮（1e5）**：delete-only **−59~−61%**；mixed 1e5 6.77–7.96（soft）>5（host load）。
>
> **安静窗 3 跑尝试（2026-11-15，两轮；旧 `build<35s` 门下的历史记录）**：
> - 第一轮（owner quiet）：6 次（3 spawn + 3 cpu_gate skip），**quiet_valid 0/3**（build 55.6/77.8/76.6s）。
> - 第二轮（owner quiet2，资源已释放）：8 次全 spawn，**quiet_valid 0/8**（build 52.7–68.7s；CPU pre 12.5–19.0%）。
> - 旧门下达 `BLOCKED(load_window)`；**R4.2 修订 quiet 门后重新判定 = Stage 2 PASS**（见 §0 Stage 2 收口）。**旧 artifact `BLOCKED` 是旧门判定，不得读成 PASS**。
> - **独立复核纠正归因**：磁盘实测 **523–540MB/s**（≫102.86 阈值）、构建真实写 **1.14GB**（3.8GB 为 system-wide）、`build<35s` 可达（历史 17/18）；真实约束 = **CPU/争用窗口 + 35s 门贴底噪（gate-calibration）**。
>
> **历史（旧 200MB 口径）**：S=8×16MB raw 227–229、S=8/8MB 139、S=4/16MB 138–140 —— 在旧 200MB 门下的权衡记录，现由 Gate 新口径（raw≤235）覆盖，保留不删。

| 硬指标 | 实测（O1+O2，S=8/16MB） | 判定 |
|---|---|---|
| 1e6 `query_anchor` ≤100µs | 22.6–29.6µs（S=8 显著改善） | **PASS** |
| `build_segment(k=100)` ≤5ms（热路径） | 0.37–0.68ms | **PASS** |
| `apply_changes` **Δ100 mixed（scattered）** ≤5ms @1e6 | **5.719 / 6.955 / 6.122 / 6.925ms**（探针 7.446）；min 4.92–5.79 | **FAIL** |
| 1e6 **RSS <200MB** | **227.1–229.5MB**（base 40 + page cache 171–173 + read 8 + peaks 2.3KB） | **FAIL（config 所致）** |
| 降 cache 8MB（控制） | RSS 139 ✅ / mixed 7.697 ❌ | 配置权衡 |
| S=4 + 16MB（上轮） | RSS 138–140 ✅ / mixed 8.15–10.0 ❌ | 配置权衡 |
| peaks/root/append-only/cold reopen/截断/not_ready/契约/memory/single-shard/F701 | 全 PASS | **PASS** |

> **历史门替换（已登记）**：Leaf-2 早期 F40 的 Δ100 门只测 body、RSS 门只取 build 阶段；已由独立核验推翻。

---

## 1. 红项证据（可复算）

### 红 R-Δ：Δ100 mixed @1e6（scattered）
- 独立核验（O1+O2，S=8/16MB，4 跑）：mixed median **5.719 / 6.955 / 6.122 / 6.925ms**（min 4.922–5.786）；探针 F40 **7.446ms**（load，build 58s）；body 3.13–3.85ms（PASS）。
- 分解（S=8）：adds 3.0–4.8 / light 4.26–4.90 / deletes 10.4–11.1（剔除尾刺）⇒ mixed ≈ 5.7–7.0。
- O2 承重：1e5 mixed O2 on **3.95–3.97** vs off 4.34–5.16 vs L1 off 5.81–7.00；root/processed/行数不变。
- router 消融：drop `idx_router_anchor` → `SCAN`，100 delete = 307–427ms；restore → `USING INDEX` 13.3–18.4ms（`non_tautological=true`）。
- 负载：1e6 build 28.5–34.8s（探针 58.4s，CPU 15–44%）；1e5 低载历史 3.98–4.65。

### 红 R-RSS：1e6 RSS（S=8 × 16MB page cache）
- **RSS 分解**：base 40 + SQLite page cache **171–173MB**（8 片×16MB + router；上界 144MB）+ 读缓存 8MB + peaks 2.3KB ⇒ 227–229。
- `PRAGMA shrink_memory` → **56MB**；cache 16→8MB → **139MB**；⇒ **不是泄漏/MMR**，是页缓存配置。
- 每片 DB ≈25.9MB（page_count≈6600×4KB），16MB/片基本装满。
- **契约冲突**：§2.1 S=8 + §2.2 cache 16MB + §1 RSS<200 不能同时成立。

---

## 2. 闸门包（O4；GL-B **不自行放宽、不再自行迭代**）

> 已测配置矩阵（散布池、持锁）：

| 配置 | RSS 产品相 | mixed median | 结论 |
|---|---:|---:|---|
| **S=8, cache 16MB（现产品）** | 227–229 ❌ | 5.72–6.96 ❌ | 双红 |
| S=8, cache 8MB | 139 ✅ | 7.70 ❌ | Δ 红 |
| S=4, cache 16MB | 138–140 ✅ | 8.15–10.0 ❌ | Δ 红 |

**没有任何已测配置同时满足 5ms 与 200MB。** 需契约级裁决：

| 选项 | 内容 | 说明 |
|---|---|---|
| **O4-a（继续·结构）** | **RSS 口径**：以 `PRAGMA shrink_memory` 后 RSS（56MB）或「排除可回收 page cache」计 | 技术上最诚实（page cache 可回收）；但改变 RSS 门语义，需人类批准 |
| **O4-b（继续·结构）** | **降低提交数**：单事务跨片（ATTACH）或 single-shard（2 提交），配合 cache 预算 | 需重新实测；ATTACH 历史上更慢 |
| **O4-c（继续·结构）** | **降低 delete 成本**：caller 侧全局 `(shard, id)` 预排序 + 批量合并；或写入策略（延迟 fsync） | 需改调用契约/耐久性取舍 |
| **O4-d（接受红）** | WP-03 不闭合；WP-07 仅只读准备 | 阻塞 WP-07 正式验收 |
| **O4-e（重标定）** | Δ mixed 5→8ms 或 RSS 200→230（S=8+16MB 下 5.7–7.0 / 228） | 需人类明确批准；不得自裁 |

**GL-B 建议**：若允许改 RSS 口径 → **O4-a**（真实索引足迹 56MB，页缓存可回收；Δ 仍需 O4-b/c 再降 ~1–1.5ms）；若必须守 raw RSS 200MB → **O4-b（single-shard/ATTACH 降提交）+ cache 8MB**，但 Δ 需结构性下降；**不建议** O4-d 直接进 WP-07。

### 2.1 Soft delete 轮（2026-11-15；只 1e5，按指令停手）

| 项 | 结果 | 判定 |
|---|---|---|
| `ANCHOR_INDEX_SOFT_DELETE`（默认关） | `deleted` 列；delete=UPDATE+墓碑叶；不删 anchors/router；读过滤；可复活 | 已落 |
| 全局 delete 预排序 `(shard_id, anchor_id)` | 1e5 无显著差异（O2 已提供片内单调）；语义/root 不变 | 已落 |
| **delete-only 100 @1e5** | **3.581ms（soft）vs 9.159ms（hard）−61%**（Leaf-1 6.14–7.48→2.52–3.67） | **✅ 真降** |
| **mixed @1e5** | soft **7.964**（min 5.66）/ hard 9.169（min 7.809）；Leaf-1 4.79–6.70（min 3.93） | **未稳定 ≤5（host load）→ 停手** |
| RSS @1e5 | raw 74.5–78.5；`shrink_memory` 后 41–42 | 记录 |
| tombstone-aware | `len` live==fullscan live（99321）；raw 100361、墓碑 1040 | ✅ |

**结论**：软删把 delete 单价降了 ~61%（结构性、非负载假象）；但 mixed 的 80% 是 update+add，软删只覆盖 20% 的 delete ⇒ mixed 提升有限。**按指令停手，未跑 1e6**，等 Gate 新门并入 + Stage 2。**残差 `R-WP03-COMPACT`（墓碑物理清除 + MMR 历史处理）。**

### 2.2 Δ 协议对齐 + 1e5 重测（2026-11-15；未跑 1e6）

| 字段 | 定义 | 用途 |
|---|---|---|
| `delta` | 一次 `wal_checkpoint(TRUNCATE)` → warm → ≥5 跑 → median（尾刺单列） | **门（mixed ≤5ms）** |
| `delta_steady` | 每跑前 TRUNCATE | **仅诊断**（~19–22ms） |
| `delta_order_probe` | fresh / body-then-mixed / second | 顺序/WAL 敏感性 |

- 1e5 **`delta.mixed`**：soft **6.766 / 7.253 / 7.958**；hard **8.292 / 9.532 / 9.893** → **仍 >5 ❌**。
- `delta.delete_only`：soft **5.108** vs hard **12.514**（**−59% ✅**）；`delta.body`/`add_only` 无系统差（负载噪声）。
- `delta_steady.mixed`：soft 18.8–22.1 / hard 18.9–22.2（诊断）。
- **机制已证明**：一次完整 WAL checkpoint（TRUNCATE 或 full PASSIVE）重置 WAL 后，**每条连接首提交 ~1.3–2ms；Δ 触及 N 片付 ~N×；先前微写可吸收**（1 片 1.28–3.19ms；8 片 11.38–21.91ms；微写后 0.84–2.08ms；PASSIVE 复现）。**否证**「TRUNCATE 特有」；**未证明** header/wal-index 重建（推断）。
- 跨模式 root 逐字相同（`sha256:3db9fc8b…`）；soft live 99770 / raw 102280 / 墓碑 2510；hard 99770/99770/0。
- 判定：**1e5 mixed 仍 >5 → 如实报告、停手；未跑 1e6**（等 Gate 并门 + Stage 2）。

### 2.3 Gate 1e6 轮（2026-11-15；3 soft-on + 1 soft-off + 独立核验）

| ID | 门 | Leaf-2（主批） | Leaf-3 独立 | 判定 |
|---|---|---:|---:|---|
| G-1 D1 | ≤215MB | 207.211 | 208.02 | **PASS** |
| G-1b D2 | ≤300MB | 289.98 | 294.30 | **PASS** |
| G-2 per-shard | ≤27MB | 25.992 | 26.09 | **PASS** |
| G-3 raw hot | ≤235MB | 207.07–207.29 | 214.46 | **PASS** |
| G-4 cold | ≤200MB | 48.82–49.53 | 56.25 | **PASS** |
| **G-5 Δ mixed** | **≤5ms** | **7.334/8.300/8.864**（median-of-medians 8.300） | **6.580** | **FAIL** |
| G-6 query/segment | ≤100µs/≤5ms | 29.9–41.5µs / 0.61–0.82ms | 35.4µs / 0.690ms | **PASS** |
| G-9 Σ==D2±1% | ±1% | diff 0.0%，absent=[] | diff 0.0000%，27/27，absent=[] | **PASS** |

- G-9 独立：`Σfiles=308,600,832 B == walk_sum`，27 文件，absent=[]/extra=[]；**禁 D2−D1 残差**。
- 负载：build 41–83s（安静 24–27s）⇒ 偏载窗（D-T4）；min 5.688 >5。
- **判定**：Stage 1 FAIL（仅 G-5）；Stage 2（8.0）**borderline（聚合口径呈裁）** —— 主批 median-of-medians 8.300 / max 8.864 **不过**；独立 6.580 与合并 4 soft-on median **7.817 过**；全部跑偏载 ⇒ **Stage 3 闸门包（停手，不新增配置，不宣称闭合）**。`stage2_evidence` = `stage2_evidence.md`（含聚合口径表）。

### 2.4 安静窗 3 跑尝试（2026-11-15，两轮）→ `BLOCKED(load_window)`

- 第一轮（`--owner GL-B-WP03-quiet`）：6 次（3 spawn + 3 `cpu_gate` skip）；**quiet_valid 0/3**（build 55.59/77.82/76.61s）；load-invalid mixed 6.228/6.903/6.721 不判门。
- 第二轮（`--owner GL-B-WP03-quiet2`，资源已释放）：**8 次全 spawn；quiet_valid 0/8**（build **52.69–68.67s**；CPU pre **12.5–19.0%**、post 9.2–24.7%）。
- 8 跑 mixed（**CPU-quiet 信息，不作门**）：`5.748/7.312/5.368/5.426/6.701/5.253/5.914/7.062` → **median-of-medians 5.831**（早期复算舍入 5.832；权威 5.831；min 4.10/max 8.33）；body ≈3.5ms。
- 确定性 Gate（8 跑一致）：D1 **207.211** / D2 **289.98** / per-shard **25.992** / raw **206.6–207.5** / cold **48.8–49.7** / **G-9 diff 0.0% absent=[]** / query 25.6–33.0µs / segment 0.37–0.64ms。
- **独立复核（Leaf-3）纠正 Leaf-2「磁盘受限」**：NVMe 原始写 **523–540MB/s**（≫102.86 阈值）；构建真实写 **1.14GB**（3.8GB 为 system-wide 整案）；构建 process CPU **≈33.9s**（35s 门贴底噪 +3%）；历史 17/18 build <35s ⇒ **`build<35s` 可达**。真实约束 = **CPU/争用窗口 + gate-calibration**，非磁盘。
- **判定：`BLOCKED(load_window)`** —— Stage 2 不判定；**WP-03 不闭合**；不改门、不用负载跑判 PASS/FAIL。**呈裁**：①认 CPU-quiet（mixed 5.831 ≤8.0 → Stage 2）；②供真正空载窗复跑 3 quiet_valid；③修订 quiet 门（相对基线）；④接受红。
- partial：`impl/wp03/artifacts/gate_stage2_quiet2_runs.json` + `evidence/*_quiet2_r{1..8}/**` + `impl/wp03/verify/{disk_probe_result.json,DISK_QUIET2_VERIFY.md}`。

### 2.5 Stage 2 收口（2026-11-15；Gate R4.2 定稿 + GN-004 round 7 通过）

| ID | 门 | 实测（quiet 8 跑；严格 7/8，r1 post 24.7% → OPEN-15） | 判定 |
|---|---|---:|---|
| G-1 D1 | ≤215 | 207.211（+3.76%） | PASS |
| G-1b D2 | ≤300 | 289.98（+3.46%）；cross 294.30（1.94%，OPEN-13） | PASS |
| G-2 per-shard | ≤27 | 25.992（+3.88%） | PASS |
| G-3 raw hot | ≤235 | 207.54（+13.23%） | PASS |
| G-4 cold | ≤200 | 49.72 | PASS |
| **G-5 Δ Stage 1** | ≤5 | 5.831 | **FAIL（历史）** |
| **G-5 Δ Stage 2** | **≤8.0** | **median 5.831 / run-max 7.312**（单样本 max 8.33 单列 D-T1） | **PASS** |
| G-6 query/segment | ≤100µs/≤5ms | 33.0µs / 0.64ms | PASS |
| G-9 router | Σ==D2±1% | 27 文件、diff 0.0%、absent=[] | PASS |

- **`WP-03 已闭合（Stage 2: Δ≤8.0ms 让步）`**；**Stage 1 5ms = 历史 FAIL**；**不得写「5ms 达标」**。
- **运行包线**：Stage 2 PASS 仅限 CPU-quiet（pre/post<20%）；争用窗 8.300/8.864 >8.0（`R-WP03-LOAD`）。
- 复核：GN-004 round 7 **通过**；`gate_stage2_quiet2_runs.json` 旧 `BLOCKED` 不得读成 PASS（R4.2 重新判定）。
- 独立复核见 §7/`VERIFY_WP03.md`；`ledger.json` 由 GL-B 更新为 `closed_stage2`。

---

## 3. 残差（随 Stage 2 闭合保留；不写成「5ms 达标」）

| ID | 残差 | 状态 | 去向 |
|---|---|---|---|
| **R-WP03-Δ** | Stage 1 Δ5ms = 5.831 >5（**历史 FAIL**）；Stage 2 Δ8.0 = 5.831/run-max 7.312 **PASS** | **Stage 2 已闭合**；Stage 1 历史 FAIL 保留 | 主线程/人类记「已闭合（Stage 2）」 |
| **R-WP03-RSS** | 旧「RSS<200」→ Gate 新口径 D1/D2/per-shard/raw/cold | **全 PASS**（D1 207.211、D2 289.98、per-shard 25.992、raw 207.54、cold 49.72、G-9 diff 0） | 已解（Gate 新口径） |
| **R-WP03-COMPACT** | 墓碑 **2,510** 只标记无 compaction；D1/D2 余量 **7.79 / 10.02MB** | 已登记；compaction 留后续 | WP-06/后续 |
| **R-WP03-LOAD** | 争用窗同批 soft-on **8.300/8.864 >8.0** | Stage 2 PASS **仅限 CPU-quiet 包线**；不得宣称任意负载 ≤8.0 | 运行包线 |
| **OPEN-13** | D2 按 quiet 8 跑判 **289.98（+3.46%）**；载入 294.30（1.94%）仅敏感性 | 已按 M17 取 quiet 门输入；2% 规则适用于 quiet 输入 | Gate R4.2 |
| **OPEN-15** | r1 post **24.7%**；严格集 7 跑 median **5.914** 仍过 | 判定不随边界集变化 | Gate R4.2 |
| **OPEN-16** | D2 **−2.94MB**（vs 292.92）未归因 | 已登记 | 后续 |
| **通道 B** | 无 dev live boundary | `BLOCKED(no_dev_live_boundary)` | 落地后 |
| **历史门** | 旧 `RSS<200MB` / storage 200MB / Δ5ms 原文 | **保留不改写** | 历史 |
| **D-T1** | 独立核验 mixed 池曾为连续 id，页局部性使 Δ 偏乐观（3.3 vs 8.25） | 已改为散布池；旧 PASS 作废 | 后续核验 |
| **D-T2** | 独立核验 R2 的 223.89MB 是其自身 harness 一次性物化 1e6 digest（非产品） | 已修为逐片有界；登记 | 后续核验 |
| **D-T4** | 1e6 build 28.5–58.4s（安静 24–27s，CPU 15–44%） | 负载敏感；最小单样本 4.92–5.79；不能翻绿 | 测量环境 |
| **重活纪律** | 1e6/>30s 必须持全局锁；`run` self-lock 已修（self-test 8/8） | 本轮 1e6 全部 `run`；无并发 | 已遵循 |
| GAP-A3/A5 | 1e7 存储/冷开 | 1e7 未跑（超 110s/案墙，best-effort 外推，不写实测） | WP-06/后续 |
| GAP-D1 | CUI 侧词表映射 | 未触碰（消费端不猜已由 WP-04 证） | WP-02/桥 |
| GAP-D2 | 内容层 reverse / `(path,content_oid)` 连接键 | 未触碰 | WP-02/08 |
| GAP-S1 | RDCW 溢出静默丢 | 未触碰 | WP-05 |
| R2 | manifest `failed/timeout/corrupt` 投影码 `CUI-E-920/921/922` | 本地约定，显式登记 | WP-01/06 |
| R3 | `AnchorRecord.supersedes` 未持久化 | 可选字段 | 回 WP-01 s0601（如需） |
| R4 | `router.db` ↔ `shard_n.db` 非原子 | 跨库无 2PC | WP-07/08 |
| R6/R7 | delete=墓碑 update；叶序=插入顺序 | GL-B 已确认 | 本波次 |
| R8 | 无 scope 过滤的 range 退化为片内扫描 | 契约内可接受 | 后续 |
| F8-G1 | >4KB 无逐条 visibility 字段 | 不影响索引/注入 | 回 WP-01 s0601 |
| 通道 B | 无 dev live boundary | `BLOCKED(no_dev_live_boundary)` | 落地后 |

---

## 4. 是否可进入 WP-07

**可以（Stage 2 已闭合）**：`WP-03 已闭合（Stage 2: Δ≤8.0ms 让步）`；G-1..G-4/G-6/G-9 PASS。

- WP-07 依赖的 **sqlite schema + `apply_changes` 事务形状** 已冻结且契约案 PASS；Stage 2 闭合后可进入 WP-07 正式验收。
- **运行包线**：Stage 2 PASS 仅限 CPU-quiet；争用窗 8.300/8.864（`R-WP03-LOAD`）；COMPACT/OPEN-13/15/16 残差随闭合保留。
- 佐证：`stage2_evidence.md`、`GATE_200MB/checklist_addendum.md`（R4.2）、`impl/wp03/artifacts/gate_stage2_quiet2_runs.json`、`impl/wp03/verify/**`。

---

## 5. 叶 task_id 台账（逐字；source = GL-B 从 `task` 工具返回结果捕获）

| 节点 | subagent_type | actual_agent_id（逐字） | 状态 | 第二落点 |
|---|---|---|---|---|
| WP-03 Leaf-1（索引 + formatter） | general | `ses_e29850d11ffehV230HI3hybC9p` | 已完成（叶级）；性能优化同 task 续接 | `impl/wp03/LEAF1_REPORT.md` |
| WP-03 Leaf-2（通道 A 探针） | general | `ses_e296c2e8bffe95S2tisxj17Ugv` | 已完成（探针层）；复跑同 task 续接 | `impl/wp03/LEAF2_REPORT.md` |
| WP-03 Leaf-3（独立核验） | general | `ses_e22bc7706ffeDGaXRJc7gL6wts` | **已完成（发现 2 红，推翻 Leaf-2 PASS）** | `impl/wp03/verify/VERIFY_WP03.md` |

- 续接记录：Leaf-1 第二轮（Δ/RSS 优化）与 Leaf-2 第二轮（流式/median 复跑）均用同一 `task_id`。
- **D3+R1 轮（2026-11-15）**：Leaf-1 同 `task_id` 续接（peaks-only 落地）；Leaf-2 同 `task_id` 续接（mixed 门恢复 + 持锁 F40）；Leaf-3 同 `task_id` 续接（D3+R1 复验）。三 ID 不变。
- **L1/L2/L3 轮（2026-11-15）**：Leaf-1 同 `task_id`（op 分型 / cache 16MB / S=4）；Leaf-2 同 `task_id`（探针 SHARDS=4 + L1 hints + 持锁 F40）；Leaf-3 同 `task_id`（散布池独立复验 3 跑）。三 ID 不变。
- **O1/O2 轮（2026-11-15，一轮定胜负）**：Leaf-1 同 `task_id`（S=8 + 批内排序；O3 未启用）；Leaf-2 同 `task_id`（SHARDS=8 + 持锁 F40 单跑）；Leaf-3 同 `task_id`（散列池 4 跑 + cache8 控制）。三 ID 不变。
- **Soft delete 轮（2026-11-15，只 1e5）**：Leaf-1 同 `task_id`（soft delete + 全局预排序）；Leaf-2 同 `task_id`（tombstone-aware 探针 + F40 1e5 soft1/soft0）。三 ID 不变；**未跑 1e6**。
- **Gate 1e6 轮（2026-11-15）**：Leaf-2 同 `task_id`（Gate 指标 + 3 soft-on + 1 soft-off，持锁串行）；Leaf-3 同 `task_id`（独立 Gate 指标 + 1e6 soft-on）。三 ID 不变。
- **安静窗 3 跑轮（2026-11-15，两轮）**：第一轮 Leaf-2（3 spawn + 3 cpu_gate skip；0/3）；第二轮 Leaf-2（8 spawn；0/8，build 52.7–68.7s）+ Leaf-3 独立复核（磁盘 523–540MB/s、构建写 1.14GB、纠正 Leaf-2 磁盘归因、复算 8 跑 median 5.831 与 D1/D2/G-9）。→ 旧门 `BLOCKED(load_window)`；**R4.2 修订 quiet 门后 Stage 2 PASS**。三 ID 不变。
- **Stage 2 收口轮（2026-11-15）**：Gate R4.2 定稿 + GN-004 round 7 通过；GL-B 更新 RESULTS/CLOSEOUT/ledger + 组契约；Leaf-3 独立复核 Stage 2/ledger（不跑新重活）。三 ID 不变。
- **重活锁 run 记录**：`run` self-lock 已修（self-test 8/8）；1e6 全部 `run`（Gate 轮 owner=GL-B-WP03；安静窗轮 owner=GL-B-WP03-quiet/quiet2）；串行、无并发；`orphans=[]`。
- 嵌套：三叶均未再拉起子代理。
- **tasks.md §3.2 回填建议**（GL-B 未写 `.trae/specs/**`）：WP-03 行填上述三 ID；状态建议 `已闭合（Stage 2: Δ≤8.0ms 让步；Stage 1 5ms 历史 FAIL；G-1..G-4/G-6/G-9 PASS）`。

---

## 6. 实际写过路径（GL-B 自证）

**GL-B 本波次写**：
1. `test_reports/f37/drift/anchor-discovery/landing/GL_B/WP03/GL_B_WP03_GROUP_CONTRACT.md`
2. `test_reports/f37/drift/anchor-discovery/landing/GL_B/WP03/RESULTS.md`
3. `test_reports/f37/drift/anchor-discovery/landing/GL_B/WP03/GL_B_WP03_CLOSEOUT.md`（本文件）
4. `test_reports/f37/drift/anchor-discovery/landing/GL_B/WP03/ledger.json`
5. `.trae/documents/20261113_模块0_WP03_分片索引与注入.md`（四章 + §五 结果回填；**本轮 D3+R1 增补未写**，因本轮写面未含 `.trae/documents`，待主线程）

**Stage 2 收口轮（2026-11-15）写**：
- GL-B：`landing/GL_B/WP03/{GL_B_WP03_GROUP_CONTRACT.md §1/§4, RESULTS.md §12, GL_B_WP03_CLOSEOUT.md §0/§2.5/§3/§4/§5/§6, ledger.json status=closed_stage2}`
- Leaf-3：`impl/wp03/verify/{VERIFY_WP03.md（Stage 2/ledger 独立复核）, independent_result.json（如更新）}`
- **未跑新 1e6/重活**；仅文档与复核。

**安静窗 3 跑轮（2026-11-15，两轮）写**：
- Leaf-2：`impl/wp03/{artifacts/{gate_stage2_runs.json,gate_stage2_quiet2_runs.json,perf_1e6.json},evidence/*_quiet_a{1,2,6}/**,evidence/*_quiet2_r{1..8}/**,LEAF2_REPORT.md}`
- Leaf-3：`impl/wp03/verify/{disk_probe.py,disk_probe_result.json,disk_probe_build_result.json,DISK_QUIET2_VERIFY.md,VERIFY_WP03.md §13}`

**Gate 1e6 轮（2026-11-15）写**：
- GL-B：`landing/GL_B/WP03/stage2_evidence.md`（Stage 2 证据）
- Leaf-2：`impl/wp03/{probe_wp03_index.py[Gate 指标],artifacts/{perf_1e6_soft1_r1/r2/r3,perf_1e6_soft0_r1,perf_1e6,summary}.json,evidence/{soft1_r1/r2/r3,soft0_r1}/**,LEAF2_REPORT.md}`
- Leaf-3：`impl/wp03/verify/{independent_wp03.py[gate_metrics],independent_result.json,runs/perf1e6_20261115T104550Z_29060.json,evidence_gate1e6/**,VERIFY_WP03.md §12}`

**Soft delete 轮（2026-11-15，只 1e5）写**：
- Leaf-1：`u0_anchor_index.py`（`ANCHOR_INDEX_SOFT_DELETE` + `deleted` 列 + 全局预排序）、`impl/wp03/{LEAF1_SMOKE.py,LEAF1_PERF.py,LEAF1_PERF_RESULT.json,LEAF1_REPORT.md}`
- Leaf-2：`impl/wp03/{probe_wp03_index.py[tombstone-aware],artifacts/**,evidence/091302_soft1b/**,evidence/091317_soft0b/**,LEAF2_REPORT.md}`

**O1/O2 轮（2026-11-15，一轮定胜负）写**：
- Leaf-1：`u0_anchor_index.py`（O1 S=8 + O2 排序；O3 未启用）、`impl/wp03/{LEAF1_SMOKE.py,LEAF1_PERF.py,LEAF1_PERF_RESULT.json,LEAF1_REPORT.md}`
- Leaf-2：`impl/wp03/{probe_wp03_index.py[SHARDS=8],artifacts/**,evidence/20261115T075313Z/**,LEAF2_REPORT.md}`
- Leaf-3：`impl/wp03/verify/{independent_wp03.py,independent_result.json,VERIFY_WP03.md,runs/**,evidence_o1o2*/**}`

**L1/L2/L3 轮（2026-11-15）写**：
- Leaf-1：`u0_anchor_index.py`（L1/L2/L3）、`impl/wp03/{LEAF1_SMOKE.py,LEAF1_PERF.py,LEAF1_PERF_RESULT.json,LEAF1_REPORT.md}`
- Leaf-2：`impl/wp03/{probe_wp03_index.py,artifacts/**,evidence/20261115T065213Z/**,evidence/20261115T065547Z/**,LEAF2_REPORT.md}`
- Leaf-3：`impl/wp03/verify/{independent_wp03.py,independent_result.json,VERIFY_WP03.md,runs/**,evidence_l123{,_r2,_r3,_light}/**}`

**D3+R1 轮（2026-11-15）写**：
- `impl/wp03/verify/locality_diag.py`、`impl/wp03/verify/LOCALITY_DIAG.md`（sampled vs contiguous 诊断）
- `impl/wp03/verify/runs/perf1e6_*.json`、`perf1e5_*.json`、`truth_*.json`、`evidence_f40_d3_*/**`

**叶写面（自证 + 独立核对）**：Leaf-1 = `u0_anchor_index.py` / `u0_injection_formatter.py` / `impl/wp03/{LEAF1_SMOKE.py,LEAF1_PERF.py,LEAF1_PERF_RESULT.json,LEAF1_REPORT.md}`；Leaf-2 = `impl/wp03/{build_wp03_fixtures.py,probe_wp03_index.py,artifacts/**,evidence/**,LEAF2_REPORT.md}`；Leaf-3 = `impl/wp03/verify/**`。

**GL-B 未写**：`public/**`、`.anchors/**`、`.eureka/**`、CUI、桥、`u0_hsg_signal.py`、`u0_anchor_d2.py`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/specs/**`。

**未执行**：未跑 dev/live；未重启共享核/桥；未 pip；未弹窗；1e7 未跑、1e8 标不可达（未写实测）。
