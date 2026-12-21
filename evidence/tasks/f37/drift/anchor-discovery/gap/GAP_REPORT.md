# f37-anchor-discovery · GL-GAP 缺口报告（CUI DJCT + HTM1）

- 日期：2026-11-13
- 角色：GL-GAP（缺口刺探组中层 lead）
- 性质：**追加刺探实验 + 缺口报告 + 方案输入**；不写产品代码，不裁决开放问题，不宣称整体闭合
- 组级契约：`gap/_baseline/GROUP_CONTRACT.md`
- 原始产物：`gap/wp1_scale/**`、`gap/wp2_persist/**`、`gap/wp4_source/**`、`gap/wp5_d2/**`、`gap/wp6_multi/**`、`gap/wp7_cold/**`
- 独立核验：`gap/verify/{VERIFY_GAP.md,result.json}`（PASS 24 / MISMATCH 4 / GAP 3 / UNDECIDABLE 0；overall `VERIFIED_WITH_FINDINGS`）
- 上游：`.trae/specs/f37-anchor-discovery/{spec.md,exp3-results.md,decision.md}`

---

## 0. 结论摘要（一句话版）

**CUI DJCT 的 O(Δ) 内核成立，HTM1 的 D2 头探针/查询可用；但「1e6+ 可用的发现层」还差四块承重结构：**
1. **持久化**：CUI sqlite `synchronous=FULL` + 每对象 commit（1e4 87.4s）与反向 Δ 单帧 >1MB（`CUI-E-204`）——必须 WAL+NORMAL+批提交+分段/流式 reverse。
2. **索引规模**：memory 后端在 **N≈2.15e6 撞 1GB**；热路径必须落盘/分片，memory 只作 ≤1e5 缓存；sqlite-flat 1e8 约 20GB，必须分片。
3. **变更源一致性**：RDCW watcher 捕获 100%，但同步 API 溢出「TRUE + 0 字节」被当正常读取（4KB + 1.97s 停滞 → **静默丢 2999/3000**）；停机窗口 50 变更永久缺失；必须修溢出判定 + 周期对账 + 四值显式（watcher-only 永为 DEGRADED，不得 FRESH）。
4. **契约/所有权**：CUI 的 `change/add/unlink` 与 HTM1 的 `modify/add/delete` 词表不一致；CUI 事件不携带 anchor_id/scope；注入段格式化/去重键无归属；CUI 内容投影与 HTM1 anchor 投影无水位对账。

**规模结论**：1e4–1e6 可实测且热路径非 O(N)；1e7 可实测热路径（构建 141–219s、索引 ~2GB）；**1e8 真实文件全量基线本机不可达**（索引 ~20GB、构建 ~23.5min 下界，且真实文件语料本身 Ω(N)）。

---

## 1. 组级方法与证据

- 六个 WP 全部经 F40 唯一入口执行（`test_reports/_harness/test_entry_adapter.py`），case ≤120s、stall 30s、无窗、finally 清理；无 STALL/TIMEOUT/BLOCKED。
- 共享基线：`gap/_harness/gap_common.py`（Deadline/心跳/RSS/四值/红先证）、`gap/_harness/synth.py`（合成索引 memory/sqlite/sharded）。
- 红先证：每 WP 全部判据两跑制（RED 反事实必须 `AssertionError`，GREEN 正向通过），六 WP 均 `redfirst_all_non_tautological=true`。
- 器械自检：`rows==N`、`query_hits>0`、`events_received>0`、`reader_queries>0`、`manifest_read_back`、`integrity_check_ran` 等均落 `result.json`。
- 独立核验叶不采信实验叶自述，独立复跑关键小规模 case 并复算数字；4 项 MISMATCH 已在下文降级，不影响定性结论。

---

## 2. 规模化结论表

### 2.1 热路径 vs 基线（合成索引，sqlite-flat；同会话 median）

| N | 状态 | 构建（基线 Ω(N)） | query_id | query_path | 注入段 k=100 | Δ=100 | 索引存储 | 热路径 RSS |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1e4 | **实测** | 0.113 s | 8.2 µs | 7.7 µs | 0.696 ms | 0.328 ms | 2.0 MB | 29.1 MB |
| 1e5 | **实测** | 0.883 s | 24.6 µs | 16.6 µs | 1.556 ms | 0.407 ms | 20.1 MB | 34.5 MB |
| 1e6 | **实测** | 12.01 s | 28.2 µs | 19.3 µs | 2.329 ms | 0.597 ms | 200.9 MB | 56.5 MB |
| 1e7 | **实测（热）/分块构建** | 141.27 s（fresh est；含一次超时重跑的分块和为 219.10 s） | 39.0 µs（verify 复算 33.2–49.8） | 26.1 µs | 2.408 ms | 0.326 ms | 2049.8 MB | 98.1 MB |
| 1e8 | **外推（不可达）** | ≈1412.7 s（≈23.5 min，下界） | ≈46.8 µs | — | — | — | ≈20497.9 MB（≈20 GB） | — |

**非 O(N) 证据**：N 增长 1000×（1e4→1e7），query_id 8.2→39.0 µs（≈4.8×）、query_path 7.7→26.1 µs（≈3.4×）、segment k=100 0.696→2.408 ms（≈3.5×）、Δ100 基本持平。
**核验修正**：实验叶 R1（1e6/1e4）报 1.87×，独立核验复算 **1.26×**；R2（fullscan/indexed @1e5）报 168×，独立复算 **78.0×**。精确比值受 D-T4 跨会话/冷热影响，**定性「非 O(N)」成立，精确倍数不可复述**。

**注入段 vs 全扫（N=1e5）**：索引路径 0.95 ms vs 全表扫 159.5 ms（**78×**，核验值；叶值 168×）。全扫线性外推 1e7 ≈16 s，不可进热路径。

### 2.2 memory 后端爆点（Python dict）

| N | built | RSS 峰值 | raw Python 对象 |
|---:|---:|---:|---:|
| 1e4 | 10,000 | 29.1 MB（hot） | — |
| 1e5 | 100,000 | 63.61 MB | 15.73 MB |
| 1e6 | 1,000,000 | 483.79 MB | 142.59 MB |
| 1e7 | **1,900,000（guard 900MB 停）** | 906.9 MB | 276.79 MB |

- 拟合：`RSS_MB ≈ 16.27 + 0.4685 × N/1e6`，斜率 **0.4797 KB/row**。
- **1GB 交叉点 N ≈ 2.15e6**；900MB 交叉点 N ≈ 1.89e6（与实测 built=1.9e6 一致）。
- ⇒ memory 只能作 ≤1e5 缓存；1e6+ 必须落盘/分片。

### 2.3 CUI 持久化现状 vs 最小原型

| 方案 | 1e3 baseline | 1e4 baseline | Δ1 | Δ10 | Δ100（1e4） | 存储 |
|---|---:|---:|---:|---:|---:|---:|
| CUI sqlite（FULL+逐对象 commit） | 4.01 s | **87.43 s** | 20.5 ms | 188.7 ms | **1630.2 ms** | 45.3 MB |
| CUI fs（逐 append flush + CAS fsync） | 13.85 s | **BLOCKED(cost)**，外推 166.2 s（1204/10000 用 20s） | 3.74 ms | 4.82 ms | 19.0 ms | 2.36 MB |
| 原型 DurableStore（WAL+NORMAL+批 500+分段 256KB） | **0.269 s** | **2.217 s** | 3.77 ms* | 0.64 ms | **3.06 ms** | 43.4 MB |

\* Δ1 为单样本噪声，以 Δ100 为主判据。
**1e4 可用目标判定**：原型 baseline 2.22 s（≤30s PASS）、Δ100 3.06 ms（≤50ms PASS）；现状 CUI sqlite 87.43 s（FAIL）。**结论：目标可达，但必须把批提交/分段/流式 reverse 做进 core，不是调参。**

### 2.4 1MB 帧/分段

| 输入 | 单帧 payload | 结果 | 分段后 |
|---|---:|---|---|
| CUI 真实 reverse 1e4 | 3.94 MB | **CUI-E-204** | — |
| CUI 真实 reverse 1e5 | 39.39 MB | **CUI-E-204** | — |
| ~2KB/条 1e4 | 19.30 MB | **CUI-E-204** | 79 段、max 261 KB、读回 10000/10000 |
| ~2KB/条 1e5 | 193.02 MB | **CUI-E-204** | 782 段、max 261 KB、读回 100000/100000 |

分段开销：framed 相对输入 **+0.068%**；落盘总开销 **+0.60% / +0.47%**；流式读 RSS 增量 +0.02 MB / -0.26 MB（不随 204MB 增长）。

### 2.5 变更源 / 停机期 / 四值

| 场景 | 捕获 | missing/extra | overflow | 延迟（op-start→event p50/p95/max） |
|---|---:|---:|---:|---|
| K=1000（64KB） | 1000/1000 | 0/0 | 0 | 0.50 / 0.90 / 7.00 ms |
| K=10000（64KB） | 10000/10000 | 0/0 | 0 | 0.38 / 0.58 / 34.23 ms |
| K=10000（1MB） | 10000/10000 | 0/0 | 0 | 0.80 / 1.17 / 10.56 ms |
| 4KB + 消费者停 1.97s | **1/3000** | **2999 丢失** | **1（count==0 被当正常）** | — |

- 停机窗口 50 变更：lag=50（missing 20 + extra 10 + stale 20）；重启后零事件补发；rebaseline 后 lag=0。
- 四值：无 watcher = `UNKNOWN`；watcher-only 稳态 = `DEGRADED`（结构性，永不 FRESH）；停机/落后 = `STALE(rebaseline_required)`；持久源+对账+根哈希一致 = `FRESH`。
- USN：`CreateFileW(\\.\D:, GENERIC_READ)` → `opened=false, WinError 5`（`BLOCKED`，非管理员）。

### 2.6 D2 集成（CUI D1/D3 → HTM1 D2，1e4 真实语料）

| 项 | 值 |
|---|---:|
| 语料 | 10,000 文件 / 5,013 anchors |
| HTM1 D2 baseline | 1.87–3.69 s；entries=5013；storage 1.82 MB；probe_hits=5013 |
| CUI D1/D3 baseline（memory） | engine 11.0–19.0 s（ingest 3.7–6.6 + checkpoint 7.3–12.4；5 段） |
| Δ=1 / 10 / 100 change→injectable | **9.155 / 37.648 / 248.633 ms** |
| recall / delete | 1.0 / 删除锚点全退出注入段 |
| 注入段 | Δ1 3.8 KB / Δ10 5.0 KB / Δ100 17.9 KB |

**核验修正**：findings 的「chain = CUI + D2 + 段」会计恒等式不成立（7.346 vs headline 9.155 ms）；端到端 headline 保留，分项公式降级。

### 2.7 多写者 / 崩溃恢复

| 项 | 结果 |
|---|---|
| 两进程读多写一（N=1e5，WAL） | 未提交不脏读（OLD→NEW）；reader 查询 0.02–0.05 ms；BUSY=0 |
| 两写者（BEGIN IMMEDIATE+busy_timeout） | 20/20 成功、final=20、无丢写；争用时显式 `database is locked` |
| naive RMW 对照 | `base1=base2=0`、双方 success、**final=1（静默丢写）** |
| 崩溃恢复 | 事务中 kill → `integrity_check=ok`、C1_OLD（回滚）；提交后 kill → C2_NEW（可读） |
| CUI 写锁降级 | 后到者 `read_only=true`、`held=false`、holder_pid=先到者（不偷锁）；但 `lock_status.result=null`（原因未暴露） |

**核验修正**：wp6 首轮 `runs/all` 实为 2 PASS/2 FAIL（cuilock UNDECIDABLE + aggregate 连带）；`runs/all_rerun` 4/4 PASS。samples 仅存前 500，reported median 0.0212/0.0255/0.0228 ms 降级为「全量运行中位、落盘证据不足」；复算前 500 为 0.0516/0.0539/0.0351 ms。定性结论不变。

### 2.8 冷启动 / 分片 / 断点续跑 / 非阻塞

| 项 | 结果 |
|---|---:|
| 1e4 真实 4 分片 | 语料 6.49 s；索引 0.044 s；entries 5013==anchors；storage 1.10 MB；RSS 34.39 MB |
| 1e5 合成 10 分片 | 1.192 s；83.9k rows/s；20.04 MB；RSS 34.95 MB |
| 断点续跑（1e4，10×1000） | 边界中断 → completed=[0,1,2]、resume from 3；中途中断 → shard5 partial(500)、final DB 不存在；续跑 **final=10000 / unique=10000 / dup=0** |
| 非阻塞注入 | 构建期/空闲 p95 比 **1.08×**（核验；叶 1.102×）；reader 3487 次、最长间隔 10.2 ms |
| 1e6 外推 | **11.92 s**（核验修正；findings 8.76 s 为 stale） |
| 1e8 外推 | ≈1191.8 s（线性，I/O bound）/ ≈20 GB |

---

## 3. 缺口清单

### 3.1 P0（阻塞 1e6+ 可用性 / 会导致静默错误）

| ID | 缺口 | 证据 | 为什么是 P0 | 修复方向 | 验证方式 |
|---|---|---|---|---|---|
| **GAP-A1** | memory 后端 O(N) 内存，1GB 交叉点 ≈2.15e6 | `gap/wp1_scale/result.json` memory_1e7 built=1.9e6/RSS 906.9MB；`_harness/synth.py:52-64` | 1e6+ 直接爆内存；不可能靠扩内存解决 1e7/1e8 | 1e6+ 落盘/分片；memory 只作 ≤1e5 LRU 缓存 | 重跑 memory 1e7 核 built/crossover；分片后 RSS <200MB |
| **GAP-A2** | 注入段全扫 O(N) 混入热路径 | `gap/wp1_scale/result.json` fullscan 159.5ms vs indexed 0.95ms @1e5（78×，核验值）；`_harness/synth.py:227-234` | 1e7 全扫 ≈16s，与「每次注入不整表捞」直接冲突 | 热路径只走 anchor_id/path 索引；全扫仅基线/对账/重建 | fullscan/indexed ratio >5 两跑；EXPLAIN 断言 `SEARCH ... USING INDEX` |
| **GAP-P1** | CUI sqlite `synchronous=FULL` + 每对象 commit | `cui/adapters/sqlite/storage.py:107,181-222,326-357`；1e4 87.43s（目标 ≤30s） | 1e4 已超目标 2.9×；1e5/1e6 不可用 | WAL + `synchronous=NORMAL` + 批提交（500/事务）+ 缓存 last_seq/offset | 1e4 baseline ≤30s、Δ100 ≤50ms；崩溃恢复不丢已提交 |
| **GAP-P2** | 反向 Δ 单帧 >1MB → `CUI-E-204` | `cui/core/runtime.py:1069-1097`；`core/journal.py:25,71-73`；1e4 3.94MB / 1e5 39.39MB | 1e4 全量 add 无法持久化；基线被迫按 2000 文件分段 | reverse 拆 <1MB 段（建议 256KB）+ 段清单原子发布 + 流式 reverse/undo | 单帧必抛 204（RED）；分段读回 N/N（GREEN）；段级 replay/truncate |
| **GAP-S1** | RDCW 溢出信号 `TRUE + lpBytesReturned=0` 被当正常读取 | `gap/wp4_source/rdcw_watcher.py:214-216`；4KB+停 1.97s → 2999/3000 丢失、零错误码 | **静默丢事件**，直接破坏「发现完整」 | `count==0` 计 overflow + 强制 rebaseline；或 OVERLAPPED/IOCP 接住 122/1022/0 | 4KB+停滞 case 必须显式 overflow 且不静默；rebaseline 后追平 |
| **GAP-S2** | watcher-only 无持久账本，停机期变更永久缺失 | `gap/wp4_source/result.json` restart lag=50（20/10/20）；`spec.md:131` | 会把陈旧索引当新鲜，污染闭合判定 | 周期 O(N) 对账 / USN 回放；四值显式 DEGRADED/STALE（绝 FRESH） | 停机窗口必须报 STALE/DEGRADED + missed 证据；rebaseline 后 lag=0 |
| **GAP-D1** | CUI `change/add/unlink` 与 HTM1 `modify/add/delete` 词表不一致 | `cui/core/runtime.py:892`；`cui/root/tree.py:788-824`；`exp3/adapters/htm1.py:301-322` | 集成靠外部映射，语义漂移即静默错配 | `public/schema` 唯一 change schema（op 枚举 + 版本），s0601 MINOR | 同一 fixture 双喂等价；非法 op 双拒绝 |
| **GAP-D2** | CUI 事件不携带 anchor_id/scope；HTM1 只能按 corpus root 重读；>4KB header 静默丢；delete 无 before image | `cui/types.py:129`；`cui/core/runtime.py:97-102,929-930`；`exp3/adapters/htm1.py:206-207,322,117-134` | 事件已有 bytes 却重读盘；TOCTOU；>4KB header 永久盲区 | 事件带 anchor_id/content_oid 或 D2 直接消费事件 bytes；delete before 由内容层反查；>4KB header 显式策略 | 变更→可注入 recall=1.0；delete 消失；5KB header 按策略可见或标 DEGRADED |
| **GAP-C1** | `BASELINE_CHUNK=2000` 按文件数不按字节 → 2KB×2000≈4MB >1MB | `exp3/e3_cui/cui_impl.py:118-121`；wp2 2KB 1e4=20.24MB | 分段参数本身就会触发 CUI-E-204；基线不可恢复 | 按字节预算分段（256KB）+ 每片 manifest 原子发布 | 2KB 记录 1e4/1e5 基线无 204；读回 N/N |

### 3.2 P1（规模/正确性风险，需在落地前解决）

| ID | 缺口 | 证据 | 修复方向 |
|---|---|---|---|
| **GAP-A3** | sqlite-flat 1e7 2050MB，1e8 ≈20GB | wp1 storage_mb_1e7=2049.79；1e8 外推 20497.9 | 分片（每片 ≤1e6~2e6 行），按 scope/时间/hash 路由 |
| **GAP-A4** | 分片只做行区间路由，缺 hash 路由 + 跨片聚合 | `wp1_scale/probe.py:299`；shards=8/1e6 | `shard=hash(anchor_id)%S` + 范围表 + 跨片查询/聚合 case |
| **GAP-A5** | 1e7 cold open 2385ms / cold query 236µs（单跑，待结构化验证） | `runs/hot_1e7/.../stdout.log` | 常驻连接/WAL 预热/更大 cache/分片；冷启动预算单列 |
| **GAP-P3** | CUI fs 逐 append flush + CAS fsync → 1e4 外推 166s | `cui/adapters/fs/storage.py:126-160,327-331` | 批量 append + 延迟 fsync，或统一走 sqlite WAL |
| **GAP-P4** | sqlite 每对象 seq/offset SELECT + commit → per-object 成本超线性（4.01→8.74ms） | `cui/adapters/sqlite/storage.py:169-179,181-222` | 内存缓存 last_seq/last_offset + WAL + NORMAL |
| **GAP-S3** | 缓冲阈值由「速率 × 消费者停滞」决定，不是变更总数 | 64KB/1e4 安全 ↔ 4KB/停 1.97s 崩 | 以「速率 × 消费者停滞」定容量 + 可恢复全扫 |
| **GAP-S4** | 「写完成→事件」延迟口径无效（97.9–99.6% 负值） | `wp4_source/result.json` latency_negatives | 统一 op-start→event / 端到端，不 clamp |
| **GAP-S5** | 目录事件占 25%，类型判定依赖汇总时 `is_dir()` | raw 24001 / dir 5999；`rdcw_watcher.py:302-315` | 事件按路径类型快照标注，剔除父目录 modify |
| **GAP-D3** | CUI `tree.get` 无 anchor/scope；HTM1 独立 files 表 → 同 path 双所有者 | `cui/root/tree.py:918-921,801-822`；`htm1.py:56-67,355-375` | 定所有权：CUI=内容/版本，HTM1=anchor 元数据；`(path, content_oid)` 连接键 |
| **GAP-D4** | 注入段格式化/去重键无归属；anchor_id/path/body_hash 得到不同 unique 数 | `e3_cui/cui_impl.py:409-426`；`htm1.py:355-357` | 段契约（版本头+path 排序+anchor_id 去重+字段集），单一 formatter 模块 |
| **GAP-D5** | CUI 内容投影与 HTM1 anchor 投影无水位/对账；body_hash 与 content_oid 域不同 | `checkpoint.py:364-394`；`htm1.py:124-134`；`root/tree.py:813-821` | 双投影水位对账（HTM1 记 last_cui_seq/root）；域不同则显式映射 |
| **GAP-M1** | naive RMW 跨事务静默丢写；HTM1 `apply_changes` 纯 UPDATE 无版本 | `wp6_multi/results/concurrency.json` final=1；`htm1.py:293-352` | 统一 `BEGIN IMMEDIATE` + busy_timeout/退避，或乐观版本号 `WHERE version=?` |
| **GAP-C2** | CUI 基线单线程同步循环，checkpoint 在 ingest 循环内 | `exp3/e3_cui/cui_impl.py:248-269,256-265` | 分片后台 worker + 完成后原子发布 |
| **GAP-C3** | 无 per-shard manifest；死即整段重来 | `exp3/e3_cui/cui_impl.py:233-313,291-311` | 每片 manifest{shard_id,rows,max_anchor,status,root_hash}+fsync；`.tmp`+rename |

### 3.3 P2（工程优化/边界）

| ID | 缺口 | 证据 | 修复方向 |
|---|---|---|---|
| GAP-A6 | Δ100 单次 commit 0.60ms（1e6） | wp1 delta_100_ms_1e6=0.597 | 批提交/合并更新/异步刷盘 |
| GAP-A7 | 1e7 open warm 2ms | wp1 open_existing_ms_1e7=2.002 | 常驻 WAL/连接单例 |
| GAP-A8 | R1 由 Python/sqlite 调用开销主导，B-tree 深度差被掩盖 | wp1 probe.py:99 | 补批量/范围诊断（roaring/位图）与 EXPLAIN 对照 |
| GAP-P5 | 纯 Python crc32c ~6.3MB/s | `core/journal.py:43-49` | C 扩展 CRC-32C 或更小段（256KB） |
| GAP-S6 | USN `BLOCKED(WinError 5)` | wp4 usn opened=0/winerror=5 | 提权 worker 或 watcher-only 默认 |
| GAP-S7 | rename（4/5）未测 | `rdcw_watcher.py:51` | rename 专项（文件/目录/跨卷） |
| GAP-S8 | 1e4 顺序写 ~1512 ops/s（Python 写瓶颈） | write_phase_s=6.612 | 多线程/多进程写压测 |
| GAP-D6 | 1MB 帧迫使基线分段（协议级） | `memory/storage.py:26`；`core/journal.py:25` | 协议级分段 reverse/压缩 |
| GAP-D7 | 1e4 全链路成本由基线 11–19s 决定，非 Δ 热路径 | wp5 baseline engine | 基线后台分片 + 断点续跑 |
| GAP-D8 | rename 无 CUI/HTM1 一等语义 | `root/tree.py:791-824`；`htm1.py:300-346` | change schema 定义 rename(from,to) + anchor 迁移 |
| GAP-M2 | WAL 单写锁致写者串行 | wp6 commit median 0.0228/0.0351ms | 单写者聚合队列/批提交 |
| GAP-M3 | `lock_status()` 不暴露非 holder 原因 | `cui/lock.py:247-271,386-397` | 缓存最近一次 AcquireResult |
| GAP-C4 | 无读侧 `not_ready` 契约 | `e3_cui/cui_impl.py:291-312` | manifest status（pending/building/partial/complete/failed）+ reader 显式跳过 |

---

## 4. 独立核验与降级（必须随报告一起读）

| 项 | 核验结论 | 处理 |
|---|---|---|
| wp1 R1=1.87× / R2=168× | 独立复算 **1.26× / 78.0×**（-32.6% / -53.6%） | **精确比值降级**；非 O(N) 定性保留 |
| wp1 1e7 cold open 2385.5ms / 236.5µs | 仅单跑 stdout，无结构化 partial；无法非破坏性复现 | **降级为单跑观测**，不作 P1 强证据 |
| wp5 chain 分项和 | 7.346ms ≠ headline 9.155ms（-24.6%） | **分项公式推翻**；端到端 headline 保留 |
| wp6 query/path/commit 中位 | samples 仅前 500；复算 0.0516/0.0539/0.0351ms（+143%/+111%/+54%） | **降级为「运行中位、证据不足」**；定性不变 |
| wp7 1e6 build | findings 8.76s vs result.json 11.92s（-26.5%） | **以 11.92s 为准** |
| wp2 fs 1e4 baseline | 20.0s 为 20s budget 中断（1204/10000） | **不作 baseline**；标 BLOCKED(cost)+外推 166.2s |
| wp6 首轮 all | 2 PASS/2 FAIL（cuilock UNDECIDABLE + aggregate 连带） | 以 `runs/all_rerun` 4/4 PASS 为准，但失败留痕 |

**未发现假红**：实验器械的报错/UNDECIDABLE 均按器械/四值处理，未转写为产品红。

---

## 5. 1e8 物理边界（诚实下界）

- **索引存储**：1e7 单文件 2049.79 MB → 1e8 线性 ≈20.5 GB；本机 D: 当前空闲约 52 GB，仅索引可放，但：
- **构建时间**：1e7 fresh est 141.27 s → 1e8 ≈1412.7 s（23.5 min，下界，未计真实文件 I/O）；
- **真实文件语料**：1e8 个文件本身 Ω(N)（创建/枚举/stat/读取），本机单 case ≤120s、整轮 ≤300s 的测试纪律下**不可达**；
- **内存**：memory 后端交叉点 2.15e6，1e8 不可用；必须分片（1e7 需 80 片 ×125k 行才能保持 1e6/8 片同量级）；
- **结论**：**1e8 真实文件全量基线本机不可达**；1e8 只能作为外推/外部语料/分布式基线目标，不得写成「已实测」。

---

## 6. 证据索引

| 对象 | 路径 |
|---|---|
| 组级契约 | `gap/_baseline/GROUP_CONTRACT.md` |
| 共享基线 | `gap/_harness/{gap_common,synth}.py` |
| WP1 规模热路径 | `gap/wp1_scale/{probe.py,result.json,findings.md,runs/**,data/**}` |
| WP2 持久化+帧 | `gap/wp2_persist/{probe.py,proto.py,result.json,findings.md,runs/**}` |
| WP4 变更源 | `gap/wp4_source/{probe.py,freshness.py,rdcw_watcher.py,result.json,findings.md,runs/**}` |
| WP5 D2 集成 | `gap/wp5_d2/{probe.py,bridge.py,result.json,findings.md,runs/**}` |
| WP6 多写者 | `gap/wp6_multi/{probe.py,worker.py,result.json,findings.md,runs/**}` |
| WP7 冷启动 | `gap/wp7_cold/{probe.py,reader.py,result.json,findings.md,runs/**}` |
| 独立核验 | `gap/verify/{verify.py,result.json,VERIFY_GAP.md,runs/**}` |

---

## 7. task_id 台账（逐字）

| 阶段 | subagent_type | task_id |
|---|---|---|
| WP1 规模热路径 | general | `ses_e2da64618ffeG8jsMQJ4XqUgwq` |
| WP2 持久化+1MB帧 | general | `ses_e2da5ffcbffeNYfRnDrm9PGckw` |
| WP4 变更源四值 | general | `ses_e2da5b8a7ffeLKHdupSkD5ONbM` |
| WP5 D2 集成 | general | `ses_e2d8d3fa5ffe7M8Inuhja0pH6r` |
| WP6 多写者/恢复 | general | `ses_e2d8cfef2ffegtP5Cjuh5Bs9QE` |
| WP7 冷启动分片 | general | `ses_e2d8cc0e8ffe5G0ejnYA2P2y8I` |
| 独立核验 | general | `ses_e2d79756cffeFo7xQiXO8AgoGD` |

> 以上均由 GL-GAP 从 `task` 工具返回结果逐字捕获；各叶未再嵌套（自述 `未嵌套`）。

---

## 8. 实际写面自证（本批）

- `test_reports/f37/drift/anchor-discovery/gap/**`（含 `_baseline`、`_harness`、6 个 WP、`verify`、`GAP_REPORT.md`、`data/**`）
- 本报告 + `.trae/specs/f37-anchor-discovery/**`（spec/decision/plan）
- `test_reports/f37/drift/anchor-discovery/report_gap/**`（HTML+图表）
- 未写：`public/**`、`.eureka/**`、`.anchors/**`、`modules/**`、cherry、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`f37-drift-repair/**`、`f37-homura-s-gun/**`
- 说明：WP1 的 1e7 sqlite DB 位于 `gap/wp1_scale/data/`（约 2.05 GB，可删重建），用于独立核验 `COUNT(*)=10,000,000` 与点查；如磁盘紧张可删除，不影响 `result.json` 证据。
