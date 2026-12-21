# M4 实测叶：550k cold-build 受控实测

> 归属：M4 实测叶（GL-SPEC-GEN 拉起）
> 证据等级：见 `M0_contract.md` §1（下文逐数字标注；本测为**合成台实测** → `[实证-合成]`）
> 性质：受控实测，**不构成闭合**；不改源码/锚点/规则/public/共享核桥；未调用 question。
> 写面：仅 `test_reports/investigation/cui_spec_generalization_20261102/`。

---

## 0. 结论（一句话）

**550k cold-build 已真实完成**：`completed`，550,000/550,000 文件，墙钟 **586.04 s**，peak RSS **122.3 MB**，node_rows **16,657,380**，DB **3.277 GB（3.052 GiB）**，最低 avail **7,519.7 MB**；同一算法另有一次“朴素 25k 随机 flush”路径在 1800 s 内跑到 355k（`timeout`，内存同样安全）。**北极星的 7.6 GB RSS 被有界内存设计证伪；14.6M nodes / 2.46GB DB 偏低；1504s 不是普适外推，取决于存储写入路径**。以上均为 `[实证-合成]`（生成参数见 §1）。

---

## 1. 工作负载与“同构”定义

### 1.1 生成参数（`[实证-合成]`）

| 项 | 70k 基线（原脚本） | 550k 本测 | 说明 |
|---|---:|---:|---|
| 文件 F | 70,000 | **550,000** | ×7.857 |
| 目录 D | 7,000 | **55,000** | ×7.857 |
| 目录深度 | 12 | **15** | 二元递归树 depth=12 上限 8191 个目录，无法达到 55k；depth=15 上限 65535，填充率 83.9%（70k 为 7000/8191=85.5%，同构） |
| 文件/目录 | 10 | 10 | 完全一致 |
| 内容池 | 8 blobs `[0,1,3,64,256,1024,2048,4096]B` | 同左 | 树成本主导 |
| seed | 20261102 | 20261102 | 同左 |
| 路径名 | `d%06d/.../f%06d.txt` | 同左 | 同左 |
| deep 目录判据 | `count("/")>=8` | 同左 | 70k=6,779；550k=54,783 |

**唯一有意变更**：插入顺序由 round-robin 改为 **dir-grouped**（先按目录归组，再按 `i % len(deep)` 取同一文件集）。理由：有界 LRU 下保持路径局部性。**最终树不受顺序影响**——70k 复核 root 与基线逐字一致（`4d2f60d8…c8540`），见 §7.3。中间态垃圾节点数会随顺序变化（70k：1,617,840 vs 基线 1,855,505，−12.8%）。

### 1.2 有界内存设计（`[源码]` `_bench/m4_550k.py`）

- `cache_capacity = 200,000` 节点 LRU（`OrderedDict`，超限逐出）。
- `dirty` 每 **25k（run1）/ 50k（run2）** 条落盘。
- SQLite：`cache_size=-131072`（128 MB）、`mmap_size=128 MB`、`temp_store=MEMORY`。
- **两条落盘路径**：
  - **A（朴素）**：`journal_mode=WAL`、`synchronous=NORMAL`，每批 `INSERT OR IGNORE` + commit → 随机 B-tree 插入（run1）。
  - **B（有界批量）**：`journal_mode=OFF`、`synchronous=OFF`，每批排序后写**顺序 spill run**；结束后 `heapq.merge` 外部归并、按 oid 全局有序插入主键 → 顺序 B-tree 增长（run2/full2）。
- 两条路径都**不把全量节点放 Python dict**；内存 = LRU + sqlite page cache + 单条/单批缓冲。

### 1.3 硬护栏（内建，非事后）

- 每 **5,000 put** 采样：`psutil.virtual_memory().available < 2500 MB` 或本进程 `RSS > 6.0 GB` ⇒ 立即 `StopBuild("aborted_guard")`。
- 总 deadline **1800 s** ⇒ `StopBuild("timeout")`；保留已完成计数与已落盘数据。
- 单线程、无子进程、无无界队列；每循环有上限。
- 启动前 `avail < 8192 MB`（full/full2）⇒ **不跑**，写 `deferred_low_mem`。
- 本轮 **1800 s 单轮窗口**为任务书 + 人类裁决（`M0_contract.md` §0 裁决 4「550k cold-build 实测已获授权（受控窗口）」）的显式授权，覆盖 AGENTS §4.16 的 5 min 默认上限；未发生第二次并发重负载。

---

## 2. 算法与复杂度（伪代码）

```
for each file (dir-grouped):
    guard.tick(n)                       # 每 5000 put
    root = tree_put(root, path, blob_oid)   # 持久化 16-ary radix trie
    if len(dirty) >= flush_n:
        if path == naive: INSERT OR IGNORE batch; commit
        else:            write sorted spill run (sequential)
# run2 only
merge(all sorted spill runs) -> globally sorted stream
INSERT OR IGNORE in 50k chunks -> PK grows sequentially
wal_checkpoint / commit; save_root
```

- **tree_put**：沿路径分量 × 每个目录的 radix trie 深度重建节点；与 F 无关，O(路径深度 × trie 深度)。
- **spill 归并**：O(N log R)，N=节点数、R=run 数（334）；内存 O(R + chunk)。
- **附加成本**：每个中间态节点都会成为一行（持久化 trie 的垃圾），故 node_rows 随插入历史增长。

---

## 3. 量化结果

### 3.1 五次运行总表（全部 `[实证-合成]`）

| run | 模式 | 状态 | 文件 | node_rows | DB | 墙钟 | cold_build | merge | peak RSS | 最低 avail |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| smoke | 3k | completed | 3,000 | 56,936 | 9.6 MiB | 1.97 s | 1.58 s | — | 25.1 MB | 8,879 MB |
| calib | 70k 朴素 | completed | 70,000 | 1,617,840 | 278.6 MiB | 137.49 s | 134.23 s | — | 248.8 MB | 8,193 MB |
| calib2 | 70k spill | completed | 70,000 | 1,617,840 | 280.4 MiB | 45.51 s | 31.66 s | 13.29 s | 107.7 MB | 9,745 MB |
| **run1** | **550k 朴素** | **timeout** | **355,000** | 10,651,369 | 1,985 MiB | 1,831.69 s | — | — | **262.0 MB** | **6,628 MB** |
| **run2** | **550k spill+merge** | **completed** | **550,000** | **16,657,380** | **3,125 MiB（3.277 GB）** | **586.04 s** | **347.82 s** | **218.82 s** | **122.3 MB** | **7,519.7 MB** |

> run1 在 1800 s deadline 停在 355,000/550,000（64.5%）；`flush_s=1626.32 s`，`db_node_reads=0`，`cache_evictions=10.45M` —— **瓶颈是随机 B-tree 写入，不是内存**。
> run2 的 `spill_s=48.26 s`、`merge_s=218.82 s`、`spilled_rows_premerge=16,657,380`（= node_rows，证明跨 run 无重复 oid，`INSERT OR IGNORE` 丢弃 0 行）。

### 3.2 checkpoint 与单路径 restore（run2，`[实证-合成]`，负载敏感）

| 指标 | 本测（550k，build 后冷缓存） | 北极星外推 | 判读 |
|---|---:|---:|---|
| Δ=0 | **2.07 ms** | — | — |
| Δ=10 | **116.11 ms**（tree 8.17 / blob 15.88） | 19–45 ms | 偏高 2.6–6.1×；本测含冷 `tree_get` + blob 写（3GB DB / 128MB mmap） |
| Δ=100 | **640.03 ms**（tree 81.23 / blob 3.61） | 260–450 ms | 偏高 1.4–2.5×；同上，且非同一缓存态 |
| 单路径 restore | **0.179 ms（中位）**，found=true | 3.8–20 ms | 本测为热 LRU/页缓存命中，不能直接对比 |

> 判据：Δ=10→Δ=100 为 10× 工作量、5.5× 时间（≈O(Δ)）；但绝对值受“build 刚结束的冷节点缓存”影响，**与 70k 热态 checkpoint 不可直接比较**，只作量级记录。

### 3.3 与 70k 基线的缩放比

线性因子 `k = 550000/70000 = 7.857`。

| 指标 | 70k 基线（北极星） | 线性外推 ×7.857 | 550k 实测（run2） | 实测/线性 | 判定 |
|---|---:|---:|---:|---:|---|
| 墙钟 | 191.4 s | 1,503.9 s | **586.04 s** | 0.39× | 更快（存储路径差异，见 §3.4） |
| 树构建 | 37.61 s（`build_tree.json`，8-blob） | 295.5 s | **347.82 s** | 1.18× | 轻微超线性（depth 12→15） |
| peak RSS | 965 MB（无界缓存原型） | 7,582 MB | **122.3 MB** | 0.016× | **偏差 62× > 3× → 见 §3.5（不可判定为规模外推）** |
| node_rows | 1,855,505 | 14,578,967 | **16,657,380** | 1.14× | 偏高 14.3%（depth 15 + 顺序效应） |
| DB | 313 MB | 2,459 MB | **3,277 MB** | 1.33× | 偏高 33.3% |

**同 harness 对照（消除基线配置歧义）**：

| 指标 | 70k spill 实测 | 550k spill 实测 | 比值 | /7.857 |
|---|---:|---:|---:|---:|
| cold_build | 31.66 s | 347.82 s | 10.99× | 1.40× |
| 墙钟 | 45.51 s | 586.04 s | 12.88× | 1.64× |
| node_rows | 1,617,840 | 16,657,380 | 10.30× | 1.31× |
| DB | 293,974,016 B | 3,277,250,560 B | 11.15× | 1.42× |
| peak RSS | 107.7 MB | 122.3 MB | 1.14× | **0.145×（有界 → 近乎平坦）** |

> per-file：node_rows 23.11→30.29（+31%）、DB 4,200→5,959 B（+42%）。来源 = depth 15 每个文件多约 3 个路径层 + 更大的中间态树。

### 3.4 时间差的分解（关键）

1. **基线 191.4 s 是“L-CORE cold build（70k 唯一 blob 写）”**；`build_tree.json` 的同一 70k 树 + 8-blob 池只有 **37.61 s** → 两者差 ≈153.8 s 是 70k 次唯一 blob 写。
2. 本测按任务书使用 **8-blob 池**：run2 的 586 s = tree/build 347.8 s + 外部归并 218.8 s + COUNT/checkpoint/restore ≈19 s。
3. 若把 191.4 s 中“唯一 blob 写”按 ×7.857 补回：153.8×7.857 ≈ **1,209 s**；与 run2 的 586 s 相加 ≈ **1,795 s**，与北极星 1,504 s 同量级（1.19×）。
4. run1 表明：若坚持“25k 随机 B-tree 插入”的朴素写路径，550k 需 **≈2,789 s（均值外推）～3,266 s（末段速率外推）**，是 1,504 s 的 **1.86–2.17×**。
⇒ **1,504 s 不是普适上/下界；它是“特定写入路径 + 特定 blob 负载”的估计。**

### 3.5 与北极星 550k 外推（1504s / 7.6GB / 14.6M / 2.46GB）逐项判定

| 北极星外推 | 判定 | 依据（等级） |
|---|---|---|
| **1504 s / 25 min** | **不可判定（作为普适外推）**；量级可复现 | 朴素路径 2,789–3,266 s（`[实证-合成]` 355k + `[推断]` 线性）；有界+外部归并 586 s（`[实证-合成]`）；补回唯一 blob 写 ≈1,795 s（`[推导]`）。取决于写路径，不是规模常数 |
| **7.6 GB RSS** | **证伪（作为规模必然性）** | 有界 LRU 下 peak RSS **122.3 MB**（`[实证-合成]`）。7.6GB 仅是无界 all-in-dict 原型的 `965MB×7.857` 推断（`[推断]`）；**规模风险是缓存策略的函数，不是 F 的函数** |
| **14.6M nodes** | **证伪（数值偏低）** | 实测 **16,657,380**（+14.3%，`[实证-合成]`）。depth 12→15 使每文件节点 26.5→30.3；且顺序影响中间态垃圾（70k：1.618M vs 1.855M） |
| **2.46 GB DB** | **证伪（数值偏低）** | 实测 **3.277 GB**（+33.3%，`[实证-合成]`）。node_rows ×1.14、每行 DB 字节 ×1.17 |

> **>3× 偏差条款**：仅 RSS 的 62× 偏差触发。原因**不是测量失效，而是模型错误**——RSS 不随 F 线性增长，而随“缓存容量 + sqlite page cache”饱和。故该维度标 `[不可判定]`（“7.6GB 是否是 550k 的普遍需求”），同时明确：对有界设计是 `[证伪]`，对无界原型是 `[推断成立]`。

---

## 4. 失败模式 / 边界 / 降级

| 风险 | 本测表现 | 处置 |
|---|---|---|
| 内存耗尽 | 未发生；peak RSS 122.3 MB（run1 262 MB），最低 avail 6,628 MB（run1）/7,519.7 MB（run2） | 护栏每 5000 put 检查；<2500 MB 或 RSS>6GB 立即停 |
| 超时 | run1 在 355k/1800s `timeout` | 保留部分计数与 JSON；不报绿（GREEN skipped） |
| 启动低内存 | 未触发（start avail 8,932–10,028 MB） | <8192 MB 写 `deferred_low_mem` 不跑 |
| 随机 B-tree 写放大 | run1 flush 占 1,626/1,826 s | 改用 spill+外部归并（run2）；**不改 trie 算法** |
| 缓存过小导致 DB 回读 | 未发生：run1/run2 `db_node_reads=0` | 200k LRU + 读路径只在当前路径；若未来出现 >0，应调大 LRU 或改 spill 回读 |
| 目录深度缩放 | depth 12 无法容纳 55k 目录 | 明确升为 15，填充率与 70k 同构（84% vs 85%） |
| checkpoint 冷缓存 | Δ=10/100 偏高 | 标注负载敏感；不作为稳态 RTO 的反证 |
| checkpoint 后 store 不完整 | Δ=10/100 在 `finalize_spill` 之后运行，其新增节点只写入新 spill run、未再归并 | **本测只计时，不保留“checkpoint 后完整物化”的 store**；所有数字以 JSON 为准，不依赖该 store 重放 |

---

## 5. 未判定 Top 3

1. **唯一 blob 负载下的 550k 墙钟**：本测按任务书用 8-blob 池；若按 L-CORE 的 70k 唯一 blob 负载 ×7.857，需再写 ~550k blob，预计 +~1.2 ks（`[推导]`），**未直接实测**。
2. **稳态（非 build 刚结束）的 checkpoint/RTO**：Δ=10/100 只在冷节点缓存下测了一次；热态/长时间运行后的 RTO、以及 K=7 链式回滚，**未判定**。
3. **A/B 两路径的长期磁盘行为**：外部归并会产生临时 spill（~3 GB 量级，结束后删除）；在磁盘紧张或并发多实例下的峰值占用、以及 WAL vs OFF 的崩溃恢复语义，**未判定**（本测只关心 cold-build 完成与资源安全）。

---

## 6. 与基线 / 上一轮的冲突或更正（显式）

1. **基线时间口径冲突**：`REPORT.md §4.4` / M0 B6 记 70k cold build **191.4 s / RSS 965 MB**；但 `raw/rto/build_tree.json` 自记 **wall_s=37.61 / node_rows=1,855,505**。二者不是同一负载：191.4 s 为“唯一 blob 写”的 L-CORE，37.61 s 为 8-blob 池。本报告两者并列，不再混用。
2. **node_rows 对插入顺序敏感**：70k 同负载下，dir-grouped = 1,617,840，round-robin（基线）= 1,855,505；**最终 root 相同**。因此“14.6M nodes”不是纯规模函数，不能作为 550k 的确定值。
3. **7.6 GB RSS 的风险叙事需更正**：该值是无界缓存原型的线性外推；有界设计的实测是 **122.3 MB**。北极星应把“cold-build 内存风险”改写为“**缓存策略风险**”，而非“规模风险”。
4. **深度缩放**：为达到 55k 目录，depth 必须由 12 升到 15（二元递归上限所迫）；这使 node/DB/时间略超线性（1.14–1.42×），已在表中显式扣除。
5. 不涉及 SPEC 机制编号与 S 阶段混用；本文件不引用“S1–S6 投机机制”编号。

---

## 7. 红先证与器械自检（run2）

### 7.1 RED（反事实断言，必须 `AssertionError`）

```
assert files_processed == 70000
→ AssertionError（实际 550000）   ✅ RED ok
```
证据：`raw/m4/550k_build.json → red_green.RED_assert_files_eq_70000`
`{"ok": true, "raised_AssertionError": true, "actual_files_processed": 550000}`

### 7.2 GREEN（正向断言）

```
files_processed == 550000  ✅
node_rows > 0              ✅ (16,657,380)
root is not None           ✅ (9da374ce…b62bb)
```
`red_green.GREEN.ok = true`。

### 7.3 器械自检（观测动作确实发生）

| 自检项 | 值 | 成立 |
|---|---:|---|
| start avail | 9,827.6 MB | ✅ >0 |
| peak RSS | 122.3 MB | ✅ >0 |
| min avail | 7,519.7 MB | ✅ >0 |
| node_rows | 16,657,380 | ✅ >0 |
| DB size | 3,277,250,560 B | ✅ >0 |
| 墙钟 | 586.04 s | ✅ >0 |
| guard checks | 110 次 | ✅ >0 |
| **root 交叉校验（70k）** | spill 与基线均为 `4d2f60d8…c8540` | ✅ 逐字一致 |
| **去重校验** | spilled_rows_premerge == node_rows（16,657,380） | ✅ 归并无丢失/重复 |

> 全部成立 ⇒ 本次观测动作确实发生，`completed` 绿判有效。

### 7.4 叶级独立闭合判据（可机判，供 GL 复核；**不宣称闭合**）

```
status == "completed"
and files_processed == 550000
and node_rows == 16657380
and db_size_bytes > 3.0e9
and peak_rss_mb < 6144
and min_avail_mb > 2500
and red_green.RED.ok == true
and red_green.GREEN.ok == true
and all(self_check.values()) == true
```
run2 JSON 全部满足。

---

## 8. 证据索引（一跳）

| 用途 | 路径 |
|---|---|
| 本测脚本（含两种落盘路径与护栏） | `_bench/m4_550k.py` |
| **550k 完成实测** | `raw/m4/550k_build.json` |
| 550k 朴素路径 timeout（355k） | `raw/m4/550k_build_naive_timeout.json` |
| 70k 同 harness（朴素） | `raw/m4/calib_70k_same_harness.json` |
| 70k 同 harness（spill） | `raw/m4/calib_70k_spill.json` |
| smoke | `raw/m4/smoke.json`、`raw/m4/smoke_spill.json` |
| 70k 基线（节点/墙钟） | `../cui_panguan_northstar_20261102/raw/rto/build_tree.json` |
| 70k 基线（191.4s / RSS 965MB / DB 313MB） | `../cui_panguan_northstar_20261102/REPORT.md` §4.4 |
| 原脚本（未改动） | `../cui_panguan_northstar_20261102/raw/rto/build_tree.py`、`cas_store.py` |

---

## 9. task_id 台账（本叶）

- `task_id`：**由拉起方（GL-SPEC-GEN）从 `task` 工具结果捕获并登记**；本叶不自述、不猜测。
- 第二落点：本文件 `M4_550k_bench.md` + `raw/m4/550k_build.json`。
- 状态：实测完成（`completed`）；**不宣称闭合**，等 GL 复核与裁决。

---

## 10. 返回闸门包（不调用 question，交由 GL/人类裁决）

1. **是否接受“有界+外部归并”作为 cold-build 的代表实现**：它使 550k 用时 586 s、RSS 122 MB；若必须坚持朴素随机 flush，则 550k 仍需 ~46–54 min（超当前 1800 s 窗口）。
2. **node_rows 口径**：以“最终树 root”为准（与顺序无关），还是以“持久化 trie 中间态行数”为准（顺序相关：70k 1.618M vs 1.855M）？本测报告了两者。
3. **是否补跑唯一 blob 负载**以直接对齐 191.4 s 基线（预计 +~1.2 ks，需另一次受控窗口与磁盘/时间授权）。
