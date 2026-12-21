# L-CORE：最小 CAS + 持久树原型与 70k 实测

> 叶：L-CORE（snapshot 单次算法核心 + CAS/持久树原型实测）
> 日期：2026-11-02
> 产出性质：算法原型 + 实测数据。**未主张闭合**，不含产品路线建议。
> 写面：本文件 + `raw/core/*`（代码/原始 JSON）；临时被测树仅 `_bench/core/`，已按 §0.4 记录并删除。

---

## §0 实测环境与器械自检

### 0.1 环境

| 项 | 值 |
|---|---|
| OS | Windows 11 (10.0.26200) |
| CPU | AMD Ryzen 7 7840HS，16 logical cores |
| RAM | 28,357 MB total / ~13.4 GB free at start |
| 盘 | D: NTFS，Fixed，SSD NVMe，free ~45–48 GB |
| Python | 3.13.5 (`D:\miniconda3\python.exe`)，仅标准库（原型）；psutil 仅用于测量内存 |
| SQLite | 3.45.3 |

**关键环境事实（影响所有 blob 写数字）**：本机 D: 上小文件顺序创建/替换的**单次延迟极高**——
`open+write+rename`（无 fsync）实测 **≈28.9 ms/文件**（顺序 1000 次）；同一批用 16 线程并发降到
**≈2.25 ms/文件**（12.8×）；单个 100 MB 大文件写入仅 0.14 s。即瓶颈是**每文件元数据/安全扫描延迟**，
不是吞吐。因此原型的 blob 写采用 16 线程并行两阶段写；checkpoint 的 Δ=100 仍受此口径约束。
（该微基准在 `_bench/core` 内跑完即删，未落盘。）

### 0.2 测量方法

- 每个 checkpoint 场景 **3 次**；每次使用**新开的 `Store`**（节点缓存为空，树节点从 sqlite 读），
  blob 写 `fsync=True`，sqlite `synchronous=FULL`；因此是**偏保守**（冷节点缓存）口径。
- cold build 使用批量并行 blob 写 + 单事务 bulk 载入节点（`synchronous=NORMAL` + 结束后
  `wal_checkpoint(TRUNCATE)` 恢复 `FULL`）；计时**含 blob 写、树构建、节点落盘、root 落盘**，
  不含最后的 WAL 压缩（单独记为 `compact_s`，实测 0.0 s）。
- 中位数 = 3 次排序取中；逐次原始值全部保留在 `raw/core/*.json`。

### 0.3 器械自检（观测动作确实发生）

| 自检项 | 证据 | 结果 |
|---|---|---|
| 规模核对 | `scale_check.files_expected == files_processed == 70000`；`blob_writes+dedup_hits == 70000` | 3 次 cold 均通过 |
| 物理规模核对 | 节点行数 **1,855,505**；blob 文件 **69,979**（21 次同内容去重，含空文件）；DB **312,705,024 B** | 通过 |
| root 确定性 | 3 次独立 cold 的 root 相同：`b728e939820bdcac…` | 通过 |
| 冷启动持久性 | 新进程打开 70k 树：first50 内容 **50/50** 匹配；mid20 oid→sha **20/20**；`ROOT` 文件 **32 B**；tmp 残留 **0** | 通过（`verify_main.json`） |
| 红先证 | 8 个判据全部「反事实断言 → AssertionError，正向断言 → 通过」 | 通过（§6） |
| 崩溃点状态机 | 4 个崩溃点构造式复现，均按预期保留旧 root / 产生孤儿 | 通过（§5） |

### 0.4 落盘与清理

- cold build 峰值落盘 ≈ **767 MB**（blobs ~145 MB + DB 312.7 MB + WAL ~309 MB），< 900 MB。
- 结束前 `_bench/core` 实测 **457,865,126 B（436.7 MiB）**；随后精确删除（`rd /s /q`），
  仅保留 `raw/core/*` 与本文件。

---

## §1 原型设计

代码：`raw/core/cas_store.py`（原型）、`bench_core.py`（测量）、`test_red.py`（红先证+正确性）、
`crash_sim.py`、`verify_main.py`。

### 1.1 Blob 存储（内容寻址）

- `oid = sha256(content)`；路径 `blobs/<hex[:2]>/<hex>`（256 个一级分片，lazily 创建）。
- **两阶段原子写**：写 `tmp/<uuid>` → `flush` → `os.fsync(fd)` → `os.replace(tmp, final)`。
  `os.replace` 在 Windows 上是 `MoveFileExW(..., MOVEFILE_REPLACE_EXISTING)`，同一卷内原子。
- **同内容去重**：final 已存在则直接返回 oid（不重写）。
- 并发安全：不同内容写不同 tmp；同内容并发写最终落到同一路径，`replace` 原子，结果幂等。

### 1.2 持久树（路径→oid）

- 每个目录是一棵**持久 16 叉 radix trie**，key = `sha256(entry-name)`（64 nibble）。
  - 叶子 = `{name → (kind, target_oid)}`（小 bucket，天然容忍 sha256 碰撞）；
  - 分支 = `{nibble → child_node_oid}`，≤16 子。
- **node-id = sha256(节点序列化)**，因此节点本身也是 CAS 内容；节点数据存 sqlite
  `nodes(oid BLOB PRIMARY KEY, data BLOB)`（manifest 索引），blob 内容存文件系统。
- **root** = 根目录 trie 节点的 oid（32 B）。每次 checkpoint 产生新 root；未变的子树因
  node-id 相同而被**结构共享**。
- 更新一个条目只重建「路径分量 × 目录内 trie 深度」个节点；目录内 trie 由 hash nibble 分叉，
  扇出 ≤16，故深度 O(log16(width))，不随总文件数 F 增长。
- diff 利用 node-id 相等剪枝：相同的子树直接跳过；只对变化的目录展开。

### 1.3 Journal

- `journal.jsonl`，append-only，每行
  `{seq, path, before_oid, after_oid, ts}`；每条 checkpoint 追加后 `flush + fsync`。

### 1.4 checkpoint(seq) 顺序

1. **并行**写 Δ 个内容 blob（16 线程，两阶段 + fsync）；
2. **串行**沿路径更新持久树（生成新节点）；
3. 新节点单事务写入 sqlite 并 commit；
4. 追加 journal 并 fsync；
5. **root 原子提交**：写 `ROOT.tmp`（32 B）→ fsync → `os.replace(ROOT.tmp, ROOT)`。

root 的 `replace` 是**唯一提交点**：root 落盘前的一切新节点/新 blob 都是可丢弃的孤儿；
root 落盘后 journal 必已先落盘（步骤 4 在 5 前）。

---

## §2 实测表（70k 文件，D=7,000，路径深度 9–13，文件 0–4 KB）

### 2.1 首次建树（cold build，含 blob+树+节点+root）

| run | wall (ms) | blob (ms) | tree (ms) | 峰值 RSS (MB) | 节点行 | blob 文件 | DB (B) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 192,539.3 | 142,553.1 | 25,120.9 | 965.1 | 1,855,505 | 69,979 | 312,705,024 |
| 2 | 191,424.7 | 143,609.9 | 26,031.4 | 965.9 | 同上 | 同上 | 同上 |
| 3 | 187,554.5 | 136,861.7 | 24,705.4 | 965.4 | 同上 | 同上 | 同上 |
| **中位** | **191,424.7** | **142,553.1** | **25,120.9** | **965.4** | | | |

- 每文件：wall ≈ 2.73 ms（blob 2.04 ms + tree 0.36 ms + 节点落盘/其他 0.33 ms）。
- 结论性事实：cold build 的绝对耗时由**每文件 blob 写延迟**主导（~74%），树构建仅 ~13%。

### 2.2 checkpoint（70k 树；含 blob/树/节点/journal/root）

| 场景 | 逐次 (ms) | 中位 (ms) |
|---|---|---:|
| 空转（Δ=0） | 6.39 / 8.05 / 5.06 | **6.39** |
| Δ=1 | 21.10 / 18.56 / 18.21 | **18.56** |
| Δ=3 | 27.03 / 18.01 / 21.63 | **21.63** |
| Δ=10 | 35.95 / 37.86 / 59.20 | **37.86** |
| Δ=100 | 230.21 / 267.31 / 253.74 | **253.74** |

**分量（最后一次 run，ms）**

| 场景 | blob | tree | flush_nodes | journal | root(save) | total |
|---|---:|---:|---:|---:|---:|---:|
| Δ=1 | 5.20 | 0.09 | 5.06 | 2.45 | 4.88 | 18.21 |
| Δ=100 | 184.34 | 8.86 | 48.07 | 3.79 | 5.59 | 253.74 |

- Δ=100 分量占比：blob **72.6%**、节点落盘 **18.9%**、tree 3.5%、journal 1.5%、root 2.2%。
- **不随 F 增长的证据**（同机同口径，2k 树 vs 70k 树）：

| 场景 | 2k 树中位 (ms) | 70k 树中位 (ms) |
|---|---:|---:|
| 空转 | 5.14 | 6.39 |
| Δ=1 | 19.32 | 18.56 |
| Δ=3 | 21.89 | 21.63 |
| Δ=10 | 35.10 | 37.86 |
| Δ=100 | 204.87 | 253.74 |

（2k：`ckpt_small.json`；70k：`ckpt_70k.json`。Δ=100 的 70k 略高，与更大 DB 的节点页读取/缓存有关。）

### 2.3 两个 root 的 diff

| Δ | 逐次 (ms) | 中位 (ms) | 变更路径数 |
|---|---|---:|---:|
| 1 | 0.33 / 0.65 / 0.54 | **0.54** | 1 |
| 10 | 0.91 / 1.41 / 1.02 | **1.02** | 10 |
| 100 | 7.97 / 9.15 / 8.35 | **8.35** | 100 |

### 2.4 单文件 restore（200 KB；清空节点缓存后：树查找 + blob 读 + 写回 + fsync）

| 逐次 (ms) | 中位 (ms) | 字节 |
|---|---:|---:|
| 6.08 / 3.58 / 3.39 | **3.58** | 204,800 |

### 2.5 100 个连续 checkpoint（Δ=3，每次改 3 个 200 KB 文件）磁盘放大

| 基数 N | CAS 增量 (B) | 每版全量 (B) | 放大倍数 | 理论 Δ/N |
|---:|---:|---:|---:|---:|
| 50 | 65,924,472 | 1,024,000,000 | **0.0644** | 0.060 |
| 200 | 65,853,472 | 4,096,000,000 | **0.0161** | 0.015 |

- N=50 三次运行字节完全一致（65,924,472），仅计时波动；N=200 单次。
- 增量中约 61.44 MB 为新 200 KB 内容 blob，其余 ~4.5 MB 为树节点/journal 元数据。
- 放大倍数本质 ≈ `Δ / N`（+少量元数据）；随基数 N 增大而下降。

### 2.6 同一 200 KB 文件连续 100 次小改（每次 1 行）：全 blob vs CDC

| 指标 | 全 blob（sha256 CAS） | CDC（gear rolling hash，4–64 KB） |
|---|---:|---:|
| 版本数 | 101（1 基线 + 100 改） | 101 |
| 每版大小 (B) | 204,800 | 204,800 |
| 实写字节 (B) | 20,684,800 | **2,261,516** |
| 写放大 | **1.0000** | **0.1093** |
| 唯一块 | 101 个整文件 | 119 个块（总块 1668） |
| 块大小（非末块） | — | min 4,325 / avg 12,935.9 / max 38,432；末块 4,101 |
| CPU（101 版合计） | **18.2 ms**（中位：21.1/18.2/17.9） | **6,938.3 ms**（中位：6,938.3/6,644.7/7,017.1） |
| CPU / 版 | ≈0.18 ms | ≈68.7 ms |

- CDC 用 **9.15× 更少写**，付出 **≈381× 的 CPU**（Python 逐字节 rolling hash，约 2.98 MB/s）。
- 注：**纯周期文本会让 gear CDC 退化**（实测 2048 行全相同 `x` 时，边界从不触发，全部 64 KB 块，
  CDC 写放大升到 0.32）。上表用随机行文本。这是 CDC 的内容依赖特性，不是实现错误。

---

## §3 复杂度与正确性论证

### 3.1 为什么 checkpoint 不随 F 增长

- **树更新**：`put(path)` 只沿该路径的目录链重建节点。每层目录是一棵 16 叉 hash trie，
  扇出 ≤16，目录内深度 O(log₁₆ width)；故单条更新代价
  `O(路径分量数 × (1 + log₁₆ 目录宽度))`，与总文件数 F 无关。
  实测节点数 / 文件 ≈ 26.5 是**冷插入**（含创建中间目录）口径；稳态单文件更新只触碰路径链。
- **manifest 落盘**：节点按内容寻址；未变节点 oid 不变、不重写。一次 checkpoint 只写
  `O(Δ × 路径分量数)` 个新节点，**不是 O(F)**。
- **blob 写**：`O(Δ × size)`；内容相同去重。
- **journal**：`O(Δ)` 条 append。
- **root**：固定 32 B，O(1)。
- 实测支持：2k → 70k（35×）时，Δ=1/3/10 的 checkpoint 中位几乎不变（§2.2）；Δ=100 仅
  204.9 → 253.7 ms（更大 DB 的页读取/缓存效应），没有出现 ~35× 增长。

严格说，若某个**单目录内条目数极大**，目录内 trie 深度会增长（≤64 nibble 上限）；
16 叉分叉保证每层 ≤16 次子查找，不会退化为 O(目录条目数) 的线性重写。

### 3.2 root 持久化为什么是 O(1)

- root 只有 32 B；写 `ROOT.tmp` → `fsync(tmp fd)` → `os.replace(tmp, ROOT)`。
- `os.replace` → Win32 `MoveFileExW(MOVEFILE_REPLACE_EXISTING)`：同卷内原子替换目录项；
  读方要么看到旧 root，要么看到新 root，不会看到半写内容。
- `fsync` 保证 tmp 文件内容在替换前已落盘。
- **Windows 语义边界**：`FlushFileBuffers` 作用于**文件句柄**，不保证父目录项本身已持久化。
  严格掉电语义需额外对目录句柄（`FILE_FLAG_BACKUP_SEMANTICS` + `FlushFileBuffers`）或
  `ReplaceFileW` 做刷写；本原型只做到「文件内容 fsync + 原子替换」，**目录项掉电持久性未验证**
  （见 §7）。

### 3.3 正确性要点

- node-id = 内容 hash：相同子树 → 相同 id → diff 可安全剪枝；不同内容 → 不同 id（sha256 假设）。
- 叶子 bucket 保存 name，可容忍 sha256 碰撞（碰撞时同一 key 下多条目）。
- 路径终止符不需要：叶子存完整 name，分支按 hash nibble 分叉；不同 name 若 hash 相同则落入同一 bucket。
- 写入顺序保证：blob → 节点 → journal → root；root 是提交点。
- 已验证：put/get（含前缀相似名）、更新单叶不影响兄弟、diff 精确列出增/删/改、跨进程持久化、
  journal 的 `before_oid/after_oid`、CDC 分块可无损重组。

---

## §4 崩溃一致性（构造式复现，非掉电实验）

`crash_sim.py` 用「构造中间状态 + 重开」复现四个崩溃点（未 kill 任何进程）：

| 崩溃点 | 盘上状态 | 恢复 | 是否需要 GC |
|---|---|---|---|
| blob tmp 写一半 | `tmp/*` 半文件；final 不可见 | 启动删除 `tmp/*` | 否 |
| blob 已 rename、未写 journal/root | 孤儿 blob；旧 root 有效；树不引用 | 旧 root 直接可用 | **是**（按 root 可达性 mark/sweep） |
| 节点已 flush、未写 root | 旧 root 有效；新节点不可达；journal 可能已有未提交记录 | 以 root 为提交点；截断/忽略 seq > 已提交 root 的 journal；旧 root 可用 | **是**（不可达节点） |
| 写 `ROOT.tmp` 一半 / 未 replace | 旧 `ROOT` 完整；`ROOT.tmp` 残留 | 旧 root 有效；删除 `ROOT.tmp` | 否 |
| `os.replace` 之后 | 新 root（原子） | 新 root 可用 | 视是否保留历史版本 |

实测（`crash_sim.json`）：
- A：`root_unchanged=true`，`a_still_v1=true`，孤儿 blob 在盘上但 `orphan_referenced_by_tree=false`；
- B：tmp 残留 1 个，非 blob；
- C：`persisted_root_is_r1=true`，`r2_not_persisted=true`，`d_not_in_tree=true`，新增 2 个不可达节点，
  journal 中确有 seq=2 的未提交记录；
- D：`root_still_r1=true`，`ROOT.tmp` 残留。

**GC 策略（论证）**：以当前 root（以及需要保留的历史 root）为根做 mark；未被任何保留 root
可达的 blob/节点可回收。也可对 blob 做引用计数（每次 checkpoint 的增量引用 ±），但需要与历史
root 保留策略绑定。孤儿来源：崩溃前已写但未提交的 blob/节点；删除/覆盖后的旧内容（若不留历史版本）。

**未验证**：真实掉电/断电、NTFS 目录项持久性、杀进程中途（本叶禁止 kill 进程，故用构造状态）。

---

## §5 多写者并发（方案论证，未实现多写者）

### 5.1 单写者串行

- 单进程内 checkpoint 串行执行；无需锁；代价即 §2.2。

### 5.2 多写者可行方案

- **blob 层天然并发安全**：内容寻址 + 两阶段 rename + 幂等去重，多写者无需协调。
- **目标级锁**：按路径前缀（目录）加锁，降低树写冲突；但 root 是全局资源，最终提交必须串行化。
- **root 版本 CAS（核心）**：
  1. 写者读当前 `(root, version)`；
  2. 在本地基于该 root 构建新子树（持久树不可变，构建无副作用）；
  3. 提交时做原子 CAS：`UPDATE meta SET root=?, version=version+1 WHERE version=?`（sqlite
     `BEGIN IMMEDIATE` 事务）或文件锁 + 比较 `ROOT`；
  4. CAS 成功 = 提交；失败 = 重新读 root，**rebase**（把自己的 Δ 重新 `tree_put` 到新 root），重试。
- **冲突处理**：
  - 不同路径：rebase 后自然合并（持久树结构共享，代价 O(Δ·depth)）。
  - 同路径：按 seq/时间戳 last-writer-wins；或提交前做路径级锁 + 显式冲突返回。
  - journal：每条记录带全局 seq（sqlite 自增/原子计数）；可交错，但 checkpoint 提交记录
    `(seq, root)` 界定边界；未提交记录在恢复时丢弃。
- **崩溃**：CAS 未成功者不产生可见 root；其 blob/节点成为孤儿，由 §4 的 GC 回收；
  其他写者不受影响。
- **风险**：跨进程文件锁在 Windows 上的语义（`msvcrt.locking` / lock file）需单独验证；
  本叶未实现/未测多写者，故以上为设计论证，不是实测结论。

---

## §6 红先证记录

规则：每个判据先做**反事实断言**（期望 `AssertionError`），再做正向断言；两者同时成立才判绿。
`test_red.py` 输出 `OVERALL PASS n=8`（`test_red_result.json`）。

| # | 判据 | 反事实（必须 AssertionError） | 正向 | 结果 |
|---|---|---|---|---|
| 1 | blob 去重 | `assert o1 != o2`（同内容） | `o1==o2==sha256` | PASS |
| 2 | 树 put/get（含前缀相似名） | `get("a/b") == sha("a/bc")` | 6 路径全部命中 | PASS |
| 3 | 更新单叶 | `assert new_root == old_root` | root 变、兄弟不变、新值命中 | PASS |
| 4 | diff | `assert changes == ["a/b"]`（漏项） | 精确 3 项增/改/删 | PASS |
| 5 | 跨进程持久化 | `get("a/b") == 旧值` | 新旧值均正确 | PASS |
| 6 | journal | `assert len(lines)==2` | 3 条，seq/before/after 正确 | PASS |
| 7 | CDC 分块 | `assert rebuilt != data` | 无损重组 + 非末块 4–64 KB | PASS |
| 8 | 器械自检（物理计数） | `assert blob_files == 0` | blobs=10、nodes=42、tmp=0 | PASS |

崩溃点判据另有反事实（`crash_sim.json` 的 `*_red_ok` 全为 true）：
`root != r1`、`tree 引用孤儿`、`root == r2`、`tmp 不存在` 均成功触发 `AssertionError`。

**未做红先证的判据**：磁盘放大/CDC 写放大是**算术聚合**（非通过/失败判据），未构造反事实；
其输入（写入字节）由 `count_store` 物理统计，属观测值而非判据。

---

## §7 不可判定项（明确登记）

1. **550k 窄根**：未构建/未实测。cold build 70k 已 ~191 s；550k 线性外推 ~25 min，
   超过单次 ≤5 min 纪律，未执行。故「550k 下 p50 ≤300 ms」**当前不可判定**；仅能说
   70k 上 checkpoint 对 F 近似平坦（§2.2），不能替代 550k 实测。
2. **真实掉电/断电**：未做 power-cut；Windows 目录项持久性未验证（§3.2）。因此
   「root 原子提交在掉电下严格成立」**当前不可判定**。
3. **多写者**：仅设计论证，未实现、未测冲突/锁/回滚。多写者数据**当前不可判定**。
4. **CDC CPU 的语言下界**：测得的是 Python 逐字节开销（~3 MB/s）；C/Rust 下界未测，
   不能把 68.7 ms/版当作 CDC 的固有成本。
5. **小文件延迟归因**：28.9 ms/文件是「AV 扫描 vs NTFS 元数据 vs 磁盘」的哪一项主导，未隔离；
   换机口径可能显著不同（任务给的 git 基线也标注了「不同机器口径」）。
6. **p50 定义**：本报告给出「每个 Δ 的 3 次中位」与「全部 15 个 checkpoint 样本的中位」两种；
   若按生产 Δ 分布加权，数值会不同。

---

## §8 结论（只给数据结论）

### 8.1 直接回答

- **70k 下 checkpoint p50 是否 ≤300 ms？** —— **是**，在 Δ=0/1/3/10/100 全部实测场景内，
  最差 p50 为 **253.74 ms**（Δ=100）。
- **≤100 ms 差多少？**
  - Δ=0/1/3/10：p50 = **6.39 / 18.56 / 21.63 / 37.86 ms**，**满足 ≤100 ms**（最差差值为负，
    即余量 62.1 ms）。
  - Δ=100：p50 = **253.74 ms**，**超出 100 ms 目标 153.74 ms**；但仍满足 ≤300 ms。
  - 全部 15 个 checkpoint 样本合并 p50 = **21.63 ms**（剔除空转后 12 样本 p50 = 31.49 ms）。
- **瓶颈（Δ=100）**：blob 写 **184.3 ms（72.6%）** > 节点落盘 48.1 ms（18.9%）>
  树更新 8.9 ms（3.5%）> root 5.6 ms ≈ journal 3.8 ms。
  Δ=1 的固定底噪主要是 root 提交 fsync（~4.9 ms）+ 节点 commit（~5.1 ms）。
- **下界推算（仅推算，未实测）**：
  - blob 写受本机每文件 ~1.8–2.0 ms（16 线程 + fsync）约束；Δ=100 的下界 ≈ 180 ms。
    若改为批量 group-commit（每批一次 fsync）或更快存储，理论上可降到 ~30–100 ms 量级。
  - 节点落盘 48 ms / ~2,200 节点 ≈ 22 µs/节点（Python+sqlite）；C/Rust + 嵌入式 KV
    （LMDB/redb）量级 ~1–5 µs/节点 → ~2–10 ms。
  - 树更新 8.9 ms / ~2,200 节点 ≈ 4 µs/节点；C/Rust ~0.5 µs → ~1 ms。
  - 因此 Δ=100 在「换语言 + group-commit + 更快 KV」下的组合下界约 **50–150 ms**；
    是否 ≤100 ms 取决于存储 fsync 与批提交策略，**本机未实测，不判定**。
  - Δ≤10 在 70k 上已 ≤38 ms；550k 的 checkpoint 因 O(Δ+depth) 预期同样平坦，但**未实测**。

### 8.2 关键数字总表

| 指标 | 70k 实测（中位） |
|---|---:|
| cold build wall | 191,424.7 ms (191.4 s) |
| cold build 峰值 RSS | 965.4 MB |
| cold build 节点/DB | 1,855,505 节点 / 312,705,024 B |
| checkpoint Δ=0 | 6.39 ms |
| checkpoint Δ=1 | 18.56 ms |
| checkpoint Δ=3 | 21.63 ms |
| checkpoint Δ=10 | 37.86 ms |
| checkpoint Δ=100 | 253.74 ms |
| diff Δ=1/10/100 | 0.54 / 1.02 / 8.35 ms |
| restore 1×200 KB | 3.58 ms |
| disk amp（Δ=3×100，N=50） | 0.0644（≈Δ/N） |
| disk amp（Δ=3×100，N=200） | 0.0161（≈Δ/N） |
| CDC 写放大（100 次 1 行改） | 0.1093 vs 全 blob 1.0000 |
| CDC CPU（Python） | 68.7 ms/版（≈3 MB/s），全 blob 0.18 ms/版 |

### 8.3 证据文件

- `raw/core/cold_run1.json` / `cold_run2.json` / `cold_run3.json`
- `raw/core/ckpt_70k.json`、`raw/core/ckpt_small.json`
- `raw/core/diff.json`、`raw/core/restore.json`
- `raw/core/diskamp_n50_r1..r3.json`、`raw/core/diskamp_n200.json`
- `raw/core/cdc_r1..r3.json`
- `raw/core/test_red_result.json`、`raw/core/crash_sim.json`、`raw/core/verify_main.json`
- 原型与脚本：`raw/core/cas_store.py`、`bench_core.py`、`test_red.py`、`crash_sim.py`、`verify_main.py`
