# GL-B · WP-03（分片索引 + 注入）结果数据

- 日期：2026-11-15
- 组级基线：`GL_B_WP03_GROUP_CONTRACT.md`（同目录）
- 结论：**未闭合（2 项硬指标红）**；证据 + 选项见 `GL_B_WP03_CLOSEOUT.md`。
- 口径：全部正式执行经 F40 唯一入口；1e6 串行；`wal_checkpoint(TRUNCATE)` 建稳态 → warm → ≥5 次取 median；batch 在计时区外；无 per-run gc；无窗；`orphans=[]`。

---

## 1. 实现叶 vs 独立核验（同机不同轮）

| 指标（1e6） | Leaf-1 perf | Leaf-2 F40 | **Leaf-3 独立** | 门 |
|---|---:|---:|---:|---|
| build | 27.28s | 43.26s | 27.19 / 27.19 / 32.22s | — |
| `query_anchor` median | — | 23.5µs | **22.3–22.7µs** | ≤100µs ✅ |
| `build_segment(k=100, validate=False)` | — | 0.328ms | **0.317–0.331ms** | ≤5ms ✅ |
| `build_segment(validate=True)` | — | 4.165ms | 4.033–5.107ms | 单列（不作门） |
| **Δ100 mixed（50mod+30add+20del）** | — | 9.567ms（supplementary） | **4.811 / 4.795 / 5.273**（3 跑）；8 跑 **6/8 >5**（最高 7.146） | ≤5ms ❌ |
| **Δ100 body（100 modify）** | 4.09ms | 4.357ms | **2.096 / 2.502 / 2.118ms** | ≤5ms ✅ |
| **RSS build 峰值** | 192.9MB | 199.06MB | **203.74 / 206.92 / 205.51MB** | <200MB ❌ |
| **RSS 产品相峰值** | — | 200.59MB | **203.97 / 207.00 / 205.60MB** | <200MB ❌ |
| RSS 整体（含 harness 全扫） | — | 200.59MB | 212.16 / 215.31 / 213.64MB | — |
| storage（checkpoint 后） | — | 342.63MB | 346.8MB | 记录 |
| MMR 内部足迹 | — | — | 64,001,664 B（2n×32B） | — |
| cold reopen | — | — | **3.99–4.08s**（root/rows 稳定） | 记录（R5b） |

**1e5**：mixed **4.781ms**（median；p90 6.810）；body **2.169ms**；query 13.7µs；segment 0.324ms；RSS 99.92/100.25MB。

**主机差异（D-T4）**：Leaf-2 同机 build 43.26s、body 4.357ms；Leaf-3 build 27.2–32.2s、body 2.10–2.50ms；**mixed/body 比例两边一致（2.20× / 2.1–2.3×）** ⇒ 无 mixed 专属复杂度缺陷，红来自「绝对值贴门 + 主机敏感」。

---

## 2. 逐项判据（独立核验 F）

| 项 | 判定 | 依据 |
|---|---|---|
| `query_anchor` ≤100µs @1e6 | **PASS** | 22.3–22.7µs；RED 全扫 331357µs |
| `segment k100` ≤5ms（热路径） | **PASS** | 0.317–0.331ms；RED O(N) 全扫 1199ms（扫 1e6） |
| `apply_changes` Δ100 ≤5ms @1e6（**mixed**） | **FAIL** | 6/8 >5；median 4.795–7.146；p90 5.17–27.27 |
| `apply_changes` Δ100 ≤5ms @1e5（**mixed**） | **FAIL** | median 4.781；p90 6.810 |
| `apply_changes` Δ100 ≤5ms（**body**） | **PASS** | 2.10–2.70ms |
| RSS <200MB @1e6（build / 产品相 / 整体） | **FAIL** | 203.7–206.9 / 204.0–207.0 / 212–215 |
| `processed == Δ` | **PASS** | 100/100（4 形状 × 11 跑） |
| `EXPLAIN ... USING INDEX` | **PASS** | `idx_scope` / PK / `idx_router_anchor`；无 `idx_path`；无 SCAN |
| fullscan/indexed 比 >5（两跑） | **PASS** | 独立复测 864× / 909×（候选 50 行非空） |
| `k>500` 显式截断计数 | **PASS** | 501→500 + `k_truncated/k_total/k_included`；RED 501 无标记被真实 schema 拒 |
| `items==0 ∧ not_ready/timeout` ≠ 无锚点 | **PASS** | `is_confirmed_empty=False`；RED 断言 True 必失败 |
| `InjectionSegment` 唯一 formatter + 真实 schema | **PASS** | 合法通过 / 7 例篡改全拒（`IDX-E-SCHEMA`） |
| `ShardManifest` / `AnchorRecord` 真实 schema | **PASS** | 同上 |
| memory ≤1e5 + 超限落盘切换 | **PASS** | 100001 → `IDX-E-CACHE-LIMIT`；`open_index(100001)`→Sharded |
| single-shard 回退 | **PASS** | 结果集/根与 memory 一致；重开稳定 |
| MMR 追加 O(log A) | **PASS** | 5000 叶 63–79ms；naive O(n²) 7.2–8.2s（≈100×）；root 三路一致 |
| F701 5/5 可见 | **PASS** | 复用 WP-04 fixture manifest |
| `.anchors` 写 = 0 | **PASS** | 静态仅 docstring；运行时 0 目录 |
| C-AD-2（稳态 O(1)/范围 O(log A+k)/无 O(N) 热路径） | **PASS（除 Δ 门）** | query/segment/range 均索引；Δ mixed 贴门 |
| C-AD-3（`processed==Δ`） | **PASS** | 100==100 |
| C-AD-6（MMR O(log A)） | **PASS** | 5000 叶 ms 级 vs naive s 级 |
| C-AD-10（not_ready 五值） | **PASS** | 半片≠完整、超时≠空 |
| C-AD-17（1e6 实测 / 1e7 best-effort / 1e8 不可达） | **PASS（诚实标注）** | 1e7 未跑、1e8 不可达，均未写实测 |
| 通道 B（MDLT） | **BLOCKED** | `BLOCKED(no_dev_live_boundary)` |

---

## 3. 红先证（独立复核，节选；全部 `non_tautological=true`）

| 判据 | RED 原文 | GREEN |
|---|---|---|
| query | `full-scan lookup should exceed 100.0us (measured 331357.2us)` | 22.5µs |
| segment | `O(N) fullscan segment should exceed 5.0ms (measured 1199.13ms, scanned 1e6)` | 0.323ms |
| **Δ router 消融（产品路径）** | drop `idx_router_anchor` → `SCAN path_router`，100 delete = **142–145ms**（1e6）/17–22ms（1e5） | restore → `USING INDEX`，**4.06–4.36ms** |
| 截断 | 501 items 无计数 → 真实 schema 拒（`IDX-E-SCHEMA`） | 补计数后接受 |
| not_ready | 断言 `items==0+partial` 为 confirmed-empty → 必失败 | `False` |
| 契约篡改 7 例 | 全 `IDX-E-SCHEMA` | 合法三契约全过 |
| memory 上限 | 100001 静默接受 → 必失败 | `IDX-E-CACHE-LIMIT` |

> 器械自检：rows==1e6×8、query_hits=1200、segment_items==100、processed==100、EXPLAIN 三条全命中、RSS 采样 1006–1191 点、fixture 抽样 3498/3484 行 schema 全过、F701 5/5、temp 清理、`orphans=[]`。

---

## 4. 证据索引

| 轮次 | run_id | 结果 | 证据根 |
|---|---|---|---|
| Leaf-2 F40 最终 | `20261115T032533Z_8492` | `{PASS:5}`（门=body/build） | `impl/wp03/evidence/20261115T032533Z/` |
| Leaf-2 前轮（修复前） | `20261113T204804Z_14268` | `{PASS:3, FAIL:2}` | `impl/wp03/evidence/20261113T204804Z/` |
| Leaf-3 独立 1e6 主证据 | `20261115T035601Z_13964` | mixed 4.811 / RSS 203.74 | `impl/wp03/verify/evidence_canonical/` + `runs/perf1e6_20261115T035651Z_21076.json` |
| Leaf-3 独立 1e6 重复 | `20261115T035747Z_21440` 等 | mixed 4.795 / 5.273；RSS 206.92 / 205.51 | `impl/wp03/verify/runs/perf1e6_*.json` |
| Leaf-3 独立 1e5 | `20261115T035615Z_13640` | mixed 4.781 / body 2.169 | `impl/wp03/verify/evidence/verify_perf1e5/` |
| Leaf-3 gc.freeze 对照 | `20261115T040814Z_19188` | RSS 206.56 / 206.71 | `impl/wp03/verify/evidence_freeze/` |
| 独立报告 | — | 四值 + file:line + 归因 | `impl/wp03/verify/VERIFY_WP03.md` |

---

## 5. D3+R1（MMR append-only peaks-only）复验（2026-11-15）

> 人类裁决 D3+R1，**保持原门 5ms/200MB**。全部重活持全局锁（`heavy_case_lock.py acquire` + `finally release`；`run` 包装器有自锁缺陷，未用）。

### 5.1 机制

- `IncrementalMMR` → **peaks-only**：内部只存 `[(size, 32B hash)]`（O(log n)）；append=二进制计数器合并（摊还 O(1)）；root=右折叠 == RFC 6962 `_mth`；`update/update_many` 抛 `NotImplementedError`。
- 持久化：每片 `mmr_state(leaf_count, peaks BLOB)` **单行**；open 只加载 peaks（无 O(n) 重放）；`mmr_index`/`mmr_leaf` 移除；`anchors` 无 `leaf_idx`。
- Δ：add/modify/rename 各 append 版本叶；delete append 墓碑叶。

### 5.2 实测（1e6）

| 指标 | 值 | 门 | 判定 |
|---|---:|---|---|
| build | 24.1–30.4s（安静）/ 50–52s（重载） | — | 记录 |
| **peaks 常驻** | **2304 B**（全层等价 64.17MB） | — | **RSS 红已解** |
| **RSS build / 产品相 / 整体** | 123–132 / 127–132 / 141MB | <200 | **PASS** |
| query median | 47–99.4µs（安静 22.5–54.5） | ≤100 | **PASS**（余量薄） |
| segment k100 hot | 0.32–0.64ms | ≤5 | **PASS** |
| cold reopen | 118–150ms（root 稳定） | — | PASS（原 4–6s） |
| **Δ100 mixed（scattered，探针口径）** | **7.46 / 8.25 / 9.26 / 9.98ms** | ≤5 | **FAIL** |
| Δ100 mixed（contiguous，核验口径） | 3.30–4.73ms | ≤5 | 乐观（D-T1） |
| Δ100 body | 2.30–3.00ms | ≤5 | PASS（非主口径） |
| root 对拍（1/2/3/5/13/127/1000/5000） | `root == naive _mth` 全 True | — | PASS |
| 1e5 mixed（scattered） | 4.23ms | ≤5 | PASS |

### 5.3 关键诊断（D-T1 夹具局部性）

同一 1e6 索引、同一锁、同一 checkpoint/warm/median：

| 口径 | median |
|---|---:|
| 探针 sampled 池（`AD-0000000, AD-0000500, …`，散布） | **8.252ms** |
| 核验 contiguous 池（`AD-0003000..`，连续） | **3.299ms** |

⇒ 独立核验的 PASS 来自**连续 id 的页局部性**（乐观），不是产品差异；探针的**散布**池是真实变更的代表 → **Δ 门仍红**。1e5 两者一致（~4.2ms），红只在 1e6 显现。详见 `impl/wp03/verify/LOCALITY_DIAG.md`。

### 5.4 证据

| 轮次 | run_id | 结果 | 证据根 |
|---|---|---|---|
| 探针 F40（D3+R1，mixed scattered） | `20261115T061516Z_29392` | `{PASS:4, FAIL:1}`（perf_1e6 mixed 9.261） | `impl/wp03/evidence/20261115T061515Z/` |
| 探针 F40 复跑 | `20261115T062047Z_…` / `20261115T062355Z_…` | FAIL（7.464 / 9.98） | `impl/wp03/evidence/20261115T0620*/`、`…T062355Z/` |
| 核验 F40（contiguous，乐观） | `20261115T062616Z_6912` | PASS（3.3–4.4） | `impl/wp03/verify/evidence_f40_d3_20261115T062616Z/` |
| 独立直跑 1e6（contiguous） | 4 轮 | PASS（3.557–4.731） | `impl/wp03/verify/runs/perf1e6_*.json` |
| 独立 1e5 / truth | — | PASS | `impl/wp03/verify/runs/perf1e5_*.json`、`truth_*.json` |
| 局部性诊断 | — | sampled 8.252 vs contiguous 3.299 | `impl/wp03/verify/LOCALITY_DIAG.md` |

---

## 6. L1/L2/L3 优化轮（2026-11-15；保持 5ms/200MB）

> 人类方向：继续优化。L1 = `apply_changes(adds=, light_updates=)` 跳 `_existing` + deletes 不再 SELECT；L2 = `cache_size=-16384`；L3 = `SHARD_COUNT_DEFAULT=4`。全部 1e6 持锁（`heavy_case_lock.py run`，self-test 8/8）。

### 6.1 1e5（散布池）

| 指标 | L1 分型 | 旧通用路径 | 判定 |
|---|---:|---:|---|
| mixed（50m+30a+20d） | **3.46–3.85ms** | 3.80–4.75ms | **PASS**（L1 承重） |
| body | 3.16–3.60ms | 4.00–6.32ms | PASS |
| query / segment | 14.3µs / 0.34ms | — | PASS |
| RSS | 70.6–71.1MB | — | 记录 |

### 6.2 1e6（散布池；持锁单跑/复跑）

| 指标 | 探针 F40（L1/L2/L3） | 独立核验（L1/L2/L3，3 跑） | 门 | 判定 |
|---|---:|---:|---|---|
| **mixed Δ100** | 6.988（min 5.921） | **8.149 / 9.409 / 10.003**（min 5.317） | ≤5 | **FAIL** |
| body（热/剔尾刺） | 2.391 | 4.26–4.90 | ≤5 | PASS（raw 有 WAL checkpoint 尾刺 41–45） |
| query median | 51.5µs | 78–80µs | ≤100 | PASS（薄） |
| segment k100 | 0.374ms | 0.60–0.71ms | ≤5 | PASS |
| **RSS 产品相** | **130.45MB** | **135–140MB**（整体 156） | <200 | **PASS** |
| peaks | — | **1248B / 39 peaks**（全层等价 61.04MiB） | — | PASS |
| cold reopen | — | 57–180ms（root/rows/peaks 稳定） | — | PASS |
| build | 52.26s | 32.7–41.3s | — | 记录（负载敏感） |

### 6.3 分解（独立核验）

- **delete 是主项**：100 deletes ≈ **17.97–20.50ms**（→ 20 deletes ≈ 3.6–4.1ms）；light update 4.26–4.90（×0.5 ≈ 2.1–2.5）；add 3.06–4.54（×0.3 ≈ 0.9–1.4）⇒ mixed ≈ 6.6–8.0ms（实测 8.1–10.0）。
- 根因：S=4 后每片 250k 行（~62MB），16MB cache 覆盖 ≈26%（S=8 时 125k/~25MB，覆盖 ≈64%）⇒ **L3（S=8→4）对随机页 Δ 可能净负**；L1 已把 `_existing` 随机点查去掉（1e5 −19%）。
- 负载是次要因子：build 32.7–41.3s（安静 24–27s）、CPU 15–44%；但**最小单样本 5.317ms 仍 >5** ⇒ 负载不能翻绿。
- 尾刺 = WAL auto-checkpoint I/O（`write≈3.3MB`），按契约单列不作门。

### 6.4 证据

| 轮次 | run_id | 结果 |
|---|---|---|
| 探针 F40（L1/L2/L3） | `20261115T065548Z_5664` | `{PASS:4, FAIL:1}`；mixed 6.988 |
| 独立核验 1e6 R1/R2/R3 | `072752` / `073010` / `073416` | mixed 9.409 / 8.149 / 10.003；RSS 135–140 |
| 独立 1e5 / truth | — | PASS（truth 15 checks 全绿） |

> 独立核验 R2 的 223.89MB 是其自身 harness 缺陷（一次性物化 1e6 digest；已修，登记 D-T2），非产品红。

---

## 7. O1/O2/O3 轮（2026-11-15；S=8 + 批内排序）

> O1 = S=8（回滚 L3）；O2 = 每片批内按 `anchor_id` 排序（SQL 参数表；版本叶/root 不变）；O3（cache 32MB）1e5 无收益，未启用。

### 7.1 1e5（散布池）

| 指标 | O2 开（S=8/16MB） | O2 关 | L1 关 |
|---|---:|---:|---:|
| mixed | **3.95–3.97ms** | 4.34–5.16ms | 5.81–7.00ms |
| body | 4.85–5.60ms | — | 7.07ms |
| query / segment | 16.0µs / 0.65ms | — | — |
| RSS | 76.2–77.2MB | — | — |

O2 承重且 **root/processed/行数不变**（smoke `o2_root_invariant`）。

### 7.2 1e6（散布池；持锁）

| 配置 | RSS 产品相 | mixed median（4 跑/1 跑） | 判定 |
|---|---:|---:|---|
| **S=8, cache 16MB（现产品）** | **227–229MB ❌** | **5.719 / 6.955 / 6.122 / 6.925 ❌** | 双红 |
| S=8, cache 8MB（控制） | 139MB ✅ | 7.697 ❌ | Δ 红 |
| S=4, cache 16MB（上轮） | 138–140MB ✅ | 8.15–10.00 ❌ | Δ 红 |

- 探针 F40（`20261115T075314Z_26692`）：mixed 7.446 / RSS 205.99（cache 未填满的早采样）。
- query **22.6–29.6µs**（S=8 显著改善）、segment 0.37–0.68ms、body 3.13–3.85（cache16）。
- **RSS 分解**：base 40 + SQLite page cache **171–173MB**（S=8×16MB 上界 144MB）+ 读缓存 8MB + peaks 2.3KB ⇒ 228；`PRAGMA shrink_memory` → **56MB**；cache 16→8MB → **139MB**。**不是泄漏/MMR**。
- 契约冲突：§2.1 S=8 + §2.2 cache 16MB + §1 RSS<200 **不能同时成立**（40+144+8≈192 上界，实测 228）。

### 7.3 证据

| 轮次 | run_id | 结果 |
|---|---|---|
| 探针 F40（O1+O2） | `20261115T075314Z_26692` | `{PASS:3, FAIL:2}`；mixed 7.446 / RSS 205.99 |
| 独立核验（S=8/16MB，4 跑） | `080316` / `080414` / `080506` / `080851` | mixed 5.719–6.955；RSS 227–229 |
| 独立控制（S=8/8MB） | `080851` ctrl | mixed 7.697；RSS 139 |
| 独立 1e5 / truth | — | 1e5 loaded 7.673（低载历史 3.98–4.65）；truth 15 checks 全绿 |

---

## 8. Soft delete + 全局 delete 预排序（2026-11-15；**只 1e5，未跑 1e6**）

> 人类方向：先用技术手段真降 Δ；Gate 独立升级 200MB 口径。feature flag `ANCHOR_INDEX_SOFT_DELETE` **默认关**。

### 8.1 机制

- 开关：`ANCHOR_INDEX_SOFT_DELETE`（1/true/on/yes）；默认关 = 物理删除原语义。
- `anchors` 新增 `deleted INTEGER NOT NULL DEFAULT 0`（旧库幂等 `ALTER TABLE`）。
- 软删：`UPDATE anchors SET deleted=1` + append 墓碑叶；**不物理 DELETE** `anchors`/`path_router`；`get_anchor`/`get_path`/`range_query`/`rows`/`len`/`manifest` 过滤 `deleted=0`；已墓碑 id 可复活（full UPDATE + `deleted=0`）。
- 全局 delete 预排序：分片前按 `(shard_id, anchor_id)`、片内按 `anchor_id` 排序；`processed`/结果集/`root` 不变。
- compaction 未做 → 残差 `R-WP03-COMPACT`。

### 8.2 1e5（散布池；持 F40；soft on/off 对照）

| 指标 | soft=1 | soft=0 | 结论 |
|---|---:|---:|---|
| **delete-only 100** | **3.581ms**（min 3.268） | **9.159ms**（min 7.173） | **−61% ✅**（Leaf-1：6.14–7.48→2.52–3.67，−40%~−65%） |
| mixed（50m+30a+20d） | 7.964（min 5.66） | 9.169（min 7.809） | 均 >5（host load；Leaf-1 4.79–6.70，min 3.93） |
| body | 4.719 | 4.334 | load（安静 ~2.5） |
| `len` live / raw / 墓碑 | 99321 / 100361 / **1040** | 99321 / 99321 / 0 | tombstone-aware 生效 |
| fullscan/indexed | 719×/861× | 692×/903× | live 同集 |
| RSS after-build / peak（1e5） | 74.5/78.5MB | 74.6/78.7MB | raw；`shrink_memory` 后 41–42MB（Leaf-1） |

- 红先证：软删 vs 物理删消融（delete-only −61%）；墓碑过滤（`get_anchor` None / `len`/`range_query`/`rows`/`manifest` 不含 / `get_path` None）；复活；router 消融。
- 诊断：mixed 的 80% 是 update+add，软删只影响 delete（20%）⇒ mixed 提升有限；delete-only 真降。

### 8.3 判定（按指令停手）

- **1e5 mixed 未稳定 ≤5ms → 停手返回**（技术不够，等 Gate/Stage 2）。
- **未跑 1e6**（新门并入前禁止；本轮未跑）。
- 证据：F40 soft1 `20261115T091302Z_4280` / soft0 `20261115T091317Z_30524`（+ 前序 `090858/090922/091228/091240`）。

---

## 9. Δ 协议对齐 + 1e5 重测（2026-11-15；**未跑 1e6**）

> Gate 协议（主线程裁决）：`delta` = **一次** TRUNCATE → warm → **≥5 跑** → median；尾刺单列不入门。`delta_steady` = **每跑前** TRUNCATE（仅诊断）。`delta_order_probe` = fresh / body-then-mixed / second。artifact 字段 1:1，不混样本集。

### 9.1 协议表（artifact 字段 1:1）

| 字段 | 定义 | 用途 |
|---|---|---|
| `delta` | 一次 `wal_checkpoint(TRUNCATE)` → warm → ≥5 跑 → median（min/p90/samples/processed；尾刺单列） | **门（mixed 50/30/20 ≤5ms）**；body/delete/update/add 记录 |
| `delta_steady` | **每跑前** TRUNCATE → 跑 | **仅诊断**（~19–22ms），不入门；解释见 §9.3 |
| `delta_order_probe` | fresh-checkpoint / body-then-mixed / second-checkpoint | 顺序/WAL 敏感性 |

### 9.2 1e5 数据（散布池；S=8；soft on/off；各 ≤3 跑）

| 指标 median（ms） | soft=1（3 跑） | soft=0（3 跑） |
|---|---|---|
| **`delta.mixed`（GATE）** | **6.766 / 7.253 / 7.958**（中位 ~7.25） | **8.292 / 9.532 / 9.893**（中位 ~9.53） |
| `delta.body` | 6.269 / 5.595 / 6.042 | 4.981 / 5.108 / 11.210* |
| `delta.delete_only` | **4.952 / 5.108 / 5.199** | **12.511 / 12.514 / 14.364** |
| `delta.add_only` | 6.941 / 6.572 / 6.120 | 4.666 / 4.986 / 4.364 |
| `delta.move50_del50` | 12.843 / 13.974 / 14.259 | 13.924 / 16.875（含 53*） |
| `delta_steady.mixed` | 18.786 / 21.577 / 22.092 | 18.945 / 19.674 / 22.238 |
| `delta_order_probe`（fresh / after-body / 2nd） | 6.766/10.042/7.642 等 | 9.893/9.571/8.118 等 |
| query / segment | 21.1–33.5µs / 0.47–0.86ms | 21.6–29.5µs / 0.42–0.74ms |
| RSS raw（build/产品相/整体） | 85.8–85.9 / 88.3–88.7 / 88.6–88.7 | 85.8–86.1 / 88.3–88.6 / 91.4–91.8 |
| RSS `shrink_memory` 后 / page cache | 54.3–55.9 / ≈33–34 | 54.7–56.2 / ≈33–34 |
| `len` live / raw / 墓碑 | 99770 / 102280 / **2510** | 99770 / 99770 / 0 |

\* 单次尖峰（宿主 CPU 35–64%），非系统差。**delete-only soft −59%**（5.108 vs 12.514）；**mixed soft 仅 −24%**（9.53→7.25），因 80% 是 update+add。

### 9.3 `delta_steady` 17–20ms 机制（**已证明，非仅“代价随 TRUNCATE 发生”**）

- `TRUNCATE` 后 WAL=0；`journal_mode=wal`；`wal_checkpoint` 返回 `[0,0,0]`。
- **1 片首提交 1.28–3.19ms；8 片首提交 11.38–21.91ms（≈8×）**；**先做一次微写后再测 = 0.84–2.08ms（吸收）**；**改 PASSIVE（不截断）仍 11.11–22.59ms**。
- ⇒ 机制 = **一次完整 WAL checkpoint（TRUNCATE 或 full PASSIVE）重置 WAL 后，每条连接的首提交付 ~1.3–2ms；Δ 触及 N 片付 ~N×；任何先前微写可吸收**。`delta_steady` = 8 片+router 首提交（~13–18ms）+ delta 本体 ≈ 19–22ms。
- **已否证**「TRUNCATE 文件截断特有」（PASSIVE 复现）；底层 WAL header / wal-index 重建为**推断，未逐字节观测**。

### 9.4 判定

- **1e5 mixed 仍 >5ms（soft 6.77–7.96）→ 如实报告，停手**；**未跑 1e6**（等 Gate 并门 + Stage 2）。
- delete-only 真降 −59%；update/add 不受软删影响 → mixed 仍受 update/add 主导。
- 跨模式 root 逐字相同（`sha256:3db9fc8b…`）；软删只留物理行（live + 墓碑），不改 MMR 历史。
- 独立核验 D-T1 披露：soft=1 的 3 份 artifact 由补丁前脚本产生（router 消融被误当 red-first，`green_ok=False` 连带 FAIL）；已改为 `not_applicable_soft_delete`；mixed/delete/RSS 数据不受影响，按 ≤3 跑未重跑。
- 证据：Leaf-2 F40 soft1 `20261115T095617Z_13704` / soft0 `20261115T095936Z_9516`；Leaf-3 独立 `runs/perf1e5_*.json`（soft1/soft0 各 3）、`evidence_soft1/**`、`evidence_soft0/**`。

---

## 10. Gate 1e6（Stage 1 已并入；3 soft-on + 1 soft-off + 独立核验；2026-11-15）

> Gate：D1≤215 / D2≤300 / per-shard≤27 / raw≤235 / cold≤200 / Δ5ms；Stage 2 Δ≤8.0；G-9 router 直测。协议 `delta` = 一次 TRUNCATE + ≥5 median，尾刺单列。

### 10.1 结果（Leaf-2 主批 4 跑 + Leaf-3 独立 1 跑；均持锁串行）

| ID | 门 | Leaf-2（3 soft-on + 1 soft-off） | Leaf-3 独立（soft-on） | 判定 |
|---|---|---:|---:|---|
| G-1 D1 | ≤215MB | 207.211 | 208.02 | **PASS** |
| G-1b D2 | ≤300MB | 289.98 | 294.30 | **PASS** |
| G-2 per-shard | ≤27MB | 25.992 | 26.09 | **PASS** |
| G-3 raw hot | ≤235MB | 207.07–207.29 | 214.46 | **PASS** |
| G-4 cold | ≤200MB | 48.82–49.53 | 56.25 | **PASS** |
| **G-5 Δ mixed** | **≤5ms** | **7.334 / 8.300 / 8.864**（median-of-medians 8.300；soft-off 11.948） | **6.580**（min 5.729） | **FAIL** |
| G-6 query/segment | ≤100µs/≤5ms | 29.9–41.5µs / 0.61–0.82ms | 35.4µs / 0.690ms | **PASS** |
| G-9 Σ==D2±1% | ±1% | diff 0.0%，absent=[] | diff 0.0000%，27/27，absent=[] | **PASS** |

- G-9 独立明细：`Σfiles = 308,600,832 B == walk_sum`，27 文件，`absent=[]`、`extra=[]`；**禁 D2−D1 残差**。
- RSS 分段（独立）：base 41.36 → build 213.43 → 产品相 214.46 → 整体 215.14 → shrink 56.25。
- 负载：Leaf-2 build 69–83s、Leaf-3 build 41.35s（安静 24–27s）⇒ 偏载窗（D-T4）；min 单样本 5.688 >5。

### 10.2 判定（Stage 1/2/3）

- **Stage 1：FAIL（仅 G-5；G-1..G-4/G-6/G-9 全 PASS）**。
- **Stage 2（≤8.0）：borderline（聚合口径呈裁）** —— 主批 `7.334/8.300/8.864`（median-of-medians **8.300 >8.0**；max 8.864）；独立 **6.580 ≤8.0**；**合并 4 soft-on median 7.817 ≤8.0（余量 2.3%）**。全部跑在偏载窗（build 41–83s）。
- ⇒ **Stage 3 闸门包（停手，不新增配置；不宣称闭合）**。`stage2_evidence` = `landing/GL_B/WP03/stage2_evidence.md`（含聚合口径表：主批 median/max 不过、独立与合并 median 过）。
- 证据：Leaf-2 run `103459/103629/103801/103925`；Leaf-3 `runs/perf1e6_20261115T104550Z_29060.json` + `evidence_gate1e6/**`。
- 残差：`R-WP03-COMPACT`（墓碑 2510；D1/D2 余量 7.0/5.7MB）；主导项转为 **light update ~6.018ms/100**。

---

## 11. 安静窗 3 跑尝试（2026-11-15）→ **BLOCKED(load_window)**

> 目标：安静窗 3 跑 soft-on 1e6，用预注册 **3 跑 median** 判 Stage 2（≤8.0）；不改配置；不合并历史 6.580。

### 11.1 尝试（6 次；soft-on；`heavy_case_lock run --owner GL-B-WP03-quiet` 串行）

| 尝试 | CPU pre% | CPU post% | spawn | build_s | quiet_valid | run_id |
|---|---:|---:|---|---:|---|---|
| 1 | 14.6 | 16.9 | ✅ | **55.59** | ❌ load_window | `20261115T111253Z_31536` |
| 2 | 19.5 | 27.0 | ✅ | **77.82** | ❌ load_window | `20261115T111400Z_24712` |
| 3 | 27.1 | — | ✗ cpu_gate | — | — | — |
| 4 | 30.1 | — | ✗ cpu_gate | — | — | — |
| 5 | 28.7 | — | ✗ cpu_gate | — | — | — |
| 6 | 18.7 | 23.7 | ✅ | **76.61** | ❌ load_window | `20261115T111623Z_18116` |

- **quiet_valid = 0/3**：3 个 spawned 跑 build 55.6/77.8/76.6s 均 **>35s**（安静基线 <35s）⇒ 构建期被其他 agent 会话抬升，安静窗未持续穿过 build。
- **load-invalid 的 mixed（6.228/6.903/6.721）不得判门、不得并入 3 跑集（含历史 6.580）**。
- 确定性 Gate（与负载无关，仅信息）：D1 207.211 / D2 289.98 / per-shard 25.992 / raw 206.82–207.15 / cold 48.60–48.93 / G-9 pass diff 0.0% absent=[] / query 27.6–40.0µs / segment 0.42–0.71ms。

### 11.2 判定

- **BLOCKED(load_window)**：本轮拿不到 3 个 quiet_valid；**Stage 2 不判定**；**WP-03 不闭合**；不改门、不用负载跑判 PASS/FAIL。
- 建议：另择**真正空载时段或安静快机**复跑 3 个 quiet_valid，届时按预注册 3 跑 median 判 ≤8.0。
- partial 证据：`impl/wp03/artifacts/gate_stage2_runs.json` + `impl/wp03/evidence/*_quiet_a{1,2,6}/**`。

### 11.3 第二轮（资源已释放；8 次全 spawn）→ `BLOCKED(load_window)` + **纠正归因**

| 尝试 | CPU pre% | CPU post% | build_s | quiet_valid | run_id |
|---|---:|---:|---:|---|---|
| 1–8 | **12.5–19.0** | 9.2–24.7 | **52.69–68.67** | ❌ 0/8 | `…quiet2_r1..r8` |

- **CPU 确实 quiet（pre 12.5–19.0%），但 build 52.7–68.7s >35s** → 0 quiet_valid → `BLOCKED(load_window)`。
- 8 跑 mixed（**CPU-quiet 信息，不作门**）：`5.748/7.312/5.368/5.426/6.701/5.253/5.914/7.062` → **median-of-medians 5.831**（早期复算舍入 5.832；权威 5.831；min 4.10 / max 8.33）；body ≈3.5ms。
- 确定性 Gate（8 跑一致）：D1 **207.211** / D2 **289.98** / per-shard **25.992** / raw **206.6–207.5** / cold **48.8–49.7** / **G-9 diff 0.0% absent=[]** / query 25.6–33.0µs / segment 0.37–0.64ms。
- **独立复核（Leaf-3）纠正 Leaf-2「磁盘受限」**：原始 NVMe 写 **523–540MB/s**（≫102.86MB/s 阈值）；构建真实写 **1.14GB**（3.8GB 为 system-wide 整案）；构建 process CPU **≈33.9s**（35s 门贴底噪 +3%）；历史 17/18 build <35s ⇒ **`build<35s` 可达**。⇒ **真实约束 = CPU/争用窗口 + 35s 门贴底噪（gate-calibration），非磁盘**。
- **判定**：`BLOCKED(load_window)` 仍成立（0/8 quiet_valid）；Stage 2 **不判定**；**WP-03 不闭合**；不改门。**呈裁选项**：①认 CPU-quiet → Stage 2（5.831 ≤8.0）；②供真正空载窗复跑；③修订 quiet 门（相对基线）；④接受红。
- partial：`impl/wp03/artifacts/gate_stage2_quiet2_runs.json` + `evidence/*_quiet2_r{1..8}/**` + `impl/wp03/verify/{disk_probe_result.json,DISK_QUIET2_VERIFY.md}`。

---

## 12. Stage 2 收口（2026-11-15；Gate R4.2 定稿 + GN-004 round 7 通过）

> 依据：`GATE_200MB/checklist_addendum.md`（R4.2）+ `GATE_200MB_REPORT.md`（R4.2）+ GN-004 round 7 **通过**。quiet 门按 R4.2 修订（不再用旧 `build<35s`）；**门输入 = quiet 8 跑**。

### 12.1 门输入（quiet 8 跑；严格 7/8，r1 post 24.7% → OPEN-15；非 quiet 仅 cross-check）

| ID | 门 | 实测（quiet） | cross-check |
|---|---|---:|---|
| G-1 D1 | ≤215 | **207.211**（+3.76%） | 208.02 |
| G-1b D2 | ≤300 | **289.98**（+3.46%） | 294.30（敏感性 1.94%，OPEN-13） |
| G-2 per-shard | ≤27 | **25.992**（+3.88%） | 26.09 |
| G-3 raw hot | ≤235 | **207.54**（+13.23%） | 214.46 |
| G-4 cold | ≤200 | **49.72** | 56.25 |
| G-5 Δ mixed（Stage 1） | ≤5 | **5.831**（run 5.253–7.312；样本 4.10–8.33） | — ⇒ **FAIL（历史）** |
| G-6 query/segment | ≤100µs/≤5ms | **33.0µs / 0.64ms** | 35.4µs / 0.690ms |
| G-9 router | Σ==D2±1% | **PASS**：27 文件、Σ==walk_sum、diff 0.0%、absent=[]/extra=[] | 独立 308,600,832 B↔同跑 D2 |

### 12.2 Stage 2 判定（R4.2）

- **Stage 2（Δ≤8.0ms）= PASS**：8 跑 CPU-quiet soft-on **median 5.831**（+37.2%）、**run-median max 7.312**（+9.4%）⇒ 协议两种聚合（median / run-max）皆过；单样本 max 8.33 按 `delta` 协议单列、不作门（D-T1）。
- **Stage 1（Δ≤5ms）= FAIL（历史）**：5.831 >5；**不得写「5ms 达标」**。
- **运行包线**：Stage 2 PASS **仅限 CPU-quiet（pre/post <20%）**；争用窗同批 soft-on **8.300/8.864** >8.0 ⇒ 不得宣称任意负载 ≤8.0（`R-WP03-LOAD`）。
- 独立核验 **6.580**（CPU 41.6→37.7%）仅 cross-check，不入 M15 门输入。

### 12.3 残余（随闭合，必带）

| ID | 残差 |
|---|---|
| **COMPACT** | 墓碑 **2,510** 无 compaction；D1/D2 余量 **7.79 / 10.02MB** |
| **LOAD** | 争用窗 8.300/8.864 >8.0（Stage 2 PASS 仅限 CPU-quiet 包线） |
| **OPEN-13** | D2 按 8 个 CPU-quiet 跑判 **289.98（+3.46%）**；载入 294.30（1.94%）仅敏感性；2% 规则适用于 quiet 门输入 |
| **OPEN-15** | r1 post 24.7%；严格集 7 跑 median **5.914** 仍过 |
| **OPEN-16** | D2 −2.94MB（vs 292.92）**未归因** |
| **通道 B** | `BLOCKED(no_dev_live_boundary)` |
| **历史门** | 旧 `RSS<200MB` / storage 200MB / Δ5ms 原文保留（不改写） |

> `impl/wp03/artifacts/gate_stage2_quiet2_runs.json` 自身 `verdict=BLOCKED(load_window)` 是**旧门**判定；PASS 来自 R4.2 修订 quiet 门后的重新判定——**不得读成 artifact PASS**。

### 12.4 协议 / quiet 门（R4.2）

- `delta` = 一次 TRUNCATE + warm + ≥5 median（尾刺单列）；`delta_steady` 仅诊断；`delta_order_probe` 同轮。
- **quiet 门（环境准入）**：`CPU pre/post <20% ∧ build ≤70s ∧ 磁盘顺序写 ≥500MB/s（或无饱和）∧ 无其他重活`；旧 `build<35s` 保留为历史（D-T5）。**M17**：G-1..G-6 取 quiet 跑 max；非 quiet 仅 cross-check。
