# wp1_scale · 规模热路径刺探（P0）

- 日期：2026-11-13
- 角色：GL-GAP 组 · 叶 L-G1
- 性质：**刺探实验**——只产异常候选与实测数字，不产产品结论、不宣称闭合、不写产品代码
- 上游：`gap/_baseline/GROUP_CONTRACT.md`（冻结 v1）、`gap/_harness/{gap_common.py,synth.py}`（只读）
- 产物：`probe.py` / `result.json` / `findings.md` / `runs/**` / `_partials/**` / `data/**`
- 唯一执行入口：`test_reports/_harness/test_entry_adapter.py`（F40）

---

## 1. 问题与目标

用**预建合成索引（不建真实文件）**回答：1e6/1e7（可行则 1e8）规模下，锚点发现的**热路径是否随 N 线性增长**；并找出 memory 后端的**内存爆点交叉点**与 **1e7/1e8 的磁盘/分片需求**。

- 行 = `(path, anchor_id, scope, body_hash, mtime_ns, size)`，与 HTM1 `files` 表同构（`synth.row_at`）。
- N 定义 = 索引行数（anchor 记录数）。
- 热路径 = `open_existing / query_id / query_path / segment_format_dedup_concat / delta_apply`；**不含首次全量构建**。

## 2. 方法（观测面 + 参照通道 + 结构性触发）

| 后端 | 实现 | 观测面 | 参照通道 |
|---|---|---|---|
| `memory` | `synth.MemoryIndex`（两个 dict：`by_path` / `by_anchor`；无位图/ord 结构） | `build(n, guard_mb=900)` 的 built/RSS；热路径逐次计时 | 与 sqlite 同 N 对照；与线性外推对照 |
| `sqlite-flat` | `synth.build_bulk` + `synth.SqliteIndex`（WAL 打开） | 逐次点查/注入段/Δ/存储/EXPLAIN | 全扫 `segment_fullscan`（O(N) 对照）；`EXPLAIN QUERY PLAN` |
| `sqlite-sharded` | `synth.shard_paths` 8 分片，行区间路由 | 分片构建/路由查询/存储 | 与 flat 1e6 对照；1e7/1e8 分片数外推 |

**结构性触发（非 sleep 撞概率）**：
- 规模梯度本身即触发条件：N=1e4/1e5/1e6/1e7 逐级构建同一后端，观察延迟/内存随 N 的形态。
- 全扫 vs 索引：同一批 100 个候选 id（含 30 个重复）分别走 `segment`（索引）与 `segment_fullscan`（全表扫）。
- 去重：构造 100 个 id 中 70 唯一 + 30 重复，直接计数 `parts`。
- Δ：`delta(1/10/100)`，用 `con.total_changes` 前后差取**实际更新行数**（不只信返回值）。
- 索引使用：`EXPLAIN QUERY PLAN SELECT path FROM files WHERE anchor_id=?` 取计划文本。

**时间墙/资源**：每个 phase 经 F40 单 case（case/whole=120s、stall=30s）；probe 内 `gap_common.Deadline`（105s 硬定时器 + 10s heartbeat）+ `RssSampler` + `finally` 清 `_scratch`；无窗由 F40 `CREATE_NO_WINDOW` 保证。

## 3. 规模表（实测 / 外推 / 不可达）

热路径延迟为**同会话单次实测**（D-T4：跨会话可差 ~2×）。`query_id` 用 hot phase 的 1000 次逐次计时中位；R1 另用**同进程交错**测量（见 §5）控制漂移。

| N | 状态 | build | build 吞吐 | query_id 中位 | query_path 中位 | segment k=100 | Δ=100 | storage | 进程 RSS（hot） |
|---|---|---|---|---|---|---|---|---|---|
| 1e4 | 实测 | 0.113 s | 88.7k rows/s | 8.2 µs | 7.7 µs | 0.696 ms | 0.328 ms | 2.0 MB | 29.1 MB |
| 1e5 | 实测 | 0.883 s | 113.3k rows/s | 24.6 µs | 16.6 µs | 1.556 ms | 0.407 ms | 20.1 MB | 34.5 MB |
| 1e6 | 实测 | 12.01 s | 83.3k rows/s | 28.2 µs | 19.3 µs | 2.329 ms | 0.597 ms | 200.9 MB | 56.5 MB |
| 1e7 | 实测（10×1e6 chunk） | 141.3 s（fresh est；chunk 秒和 219.1 s 含一次幂等重跑 90.6 s） | 70.8k rows/s（fresh est） | 39.0 µs（warm；cold 236.5 µs） | 26.1 µs | 2.408 ms | 0.326 ms | 2049.8 MB | 98.1 MB |
| 1e8 | **外推（下界）** | ≈1412.7 s（≈23.5 min，按 1e7 fresh 吞吐 ×10） | ≈70.8k rows/s | ≈46.8 µs（B-tree 深度 +1，+20%） | — | — | — | ≈20498 MB（≈20 GB） | — |

补充：
- `open_existing`（连接 + 首次点查 + WAL 设置）：1e4 1.7 ms / 1e5 1.65 ms / 1e6 1.47 ms（warm）/ 1e7 **warm ≈2.0 ms，cold 首开 2385.5 ms**（见 §7 GAP-08）。
- `segment k=10`：0.207 / 0.255 / 0.386 / 0.385 ms（1e4→1e7）。
- Δ=1：3.97 / 5.46 / 4.69 / 0.16 ms（首次 commit 含 fsync 抖动；Δ=10/100 稳定在 0.05–0.6 ms）。
- **build 时间随 N 次线性上升**：1e6 单块 12.0 s；1e7 后段 fresh chunk 17.1–17.4 s（索引维护随行数增长）⇒ 1e8 的 1412 s 是**下界**，真实值更高。

**热路径非 O(N) 的直接证据**：N 从 1e4 到 1e7 增长 **1000×**，`query_id` 中位从 8.2 → 39.0 µs（约 **4.8×**，且含跨会话漂移），`segment k=100` 从 0.70 → 2.41 ms（约 **3.5×**）；若为 O(N)，应增长约 1000×。全扫对照见 §5 R2。

## 4. memory 后端：内存爆点交叉点

`MemoryIndex.build(n, guard_mb=900)` 实测（每点独立进程）：

| N | built | RSS peak | build | raw_size（近似） |
|---|---|---|---|---|
| 1e5 | 100,000 | 63.61 MB | 0.39 s | 15.73 MB |
| 1e6 | 1,000,000 | 483.79 MB | 4.51 s | 142.59 MB |
| 1e7 | **1,900,000（guard 900MB 提前停）** | 906.9 MB | 8.90 s | 276.79 MB |

- 最小二乘拟合（3 点）：`RSS_mb ≈ 16.27 + 0.4685/1e6 × N`，斜率 **0.4797 KB/row**。
- **1024 MB 交叉点外推 N ≈ 2.15e6**；900 MB guard 交叉点 N ≈ 1.89e6（与实测 built=1.9e6 一致）。
- 结论（异常候选）：memory 后端在 **~2e6 行**即触顶 1GB；1e7 完全不可容纳（built 仅 19%）。memory 只适合 ≤1e5~1e6 的缓存层。
- 额外结构：`MemoryIndex` 本身**无** Python-int 位图/ord dict；`raw_size` 为 `sys.getsizeof` 近似，低估字符串内容（RSS 才是真值，约 3.4× raw_size）。

## 5. 先红 / 器械自检（全部 non_tautological）

两跑制：RED = 反事实断言必须抛 `AssertionError`；GREEN = 正向断言必须通过。结果全部 `red_ok=true / green_ok=true`。

| 判据 | RED（必须失败） | GREEN（必须通过） | 实测 |
|---|---|---|---|
| **R1** 热路径非 O(N) | `t(1e6) >= 5*t(1e4)` | `t(1e6) < 3*t(1e4)` | 同进程交错 2 轮×2000：8.9 → 16.6 µs，**1.87×**；query_path 1.56× |
| **R2** 注入段 O(k) 非 O(N) | `fullscan_time <= 2*indexed_time` | `fullscan_time > 5*indexed_time` | N=1e5：indexed 0.95 ms vs fullscan 159.5 ms，**168×**（1e4 为 24×） |
| **R3** 去重生效 | `len(parts) == ids_total(100)` | `len(parts) == unique(70)` | parts=70 |
| **R4** Δ 只处理 k | `changed == N(1e6)` | `changed == k(100)` | changed=100（`total_changes` 前后差） |
| **R5** query 走索引 | plan 含 `SCAN files` | plan 含 `SEARCH ... USING INDEX` | `SEARCH files USING INDEX idx_anchor (anchor_id=?)` |

**R1 的 D-T4 控制**：hot phase 的单次中位在 1e4→1e6 出现 8.2→28.2 µs（3.44×，跨会话/冷热噪声），与 R1 的 3× 阈值打架；故新增 `--phase r1`，在**同一进程内交错**查询两个 DB（各 4000 次），把比值稳定到 **1.87×**。hot 表单值仅作同会话参考。

**器械自检**（result.json `selfcheck`，全 true）：
- `rows_count_{1e4,1e5,1e6,1e7}` == N；
- `query_hits_*` == 1000（id 与 path 均命中）；
- `query_measurement_positive_*`；
- `memory_built_positive_*`；
- `shard_rows_1e6` == 1e6、`shard_query_hits_1e6`；
- `fullscan_observed_*`；
- `red_first_red_ok`、`redgreen_non_tautological`、`partials_complete`。

## 6. 分片（1e7/1e8 需求评估）

1e6 实测（8 分片，每片 125,000 行）：

| 指标 | flat 1e6 | sharded 1e6 |
|---|---|---|
| build | 12.01 s | 10.77 s |
| storage | 200.9 MB | 201.2 MB（每片 25.1–25.2 MB） |
| query_id 中位 | 28.2 µs（hot）/ 16.6 µs（交错） | 42.1 µs（含路由） |
| query_path 中位 | 19.3 µs | 24.2 µs |

- 分片不降低总存储；查询多一层路由开销，但**单片工作集**从 200MB 降到 25MB（利于 cache）。
- **1e7 需求**：若维持每片 125k 行，1e7 需 **80 片**；若放宽到每片 1e6 行（≈200MB，仍超 sqlite 64MB cache），1e7 需 10 片、1e8 需 100 片。
- **1e8 需求**：约 20GB 存储（线性外推），必须分片 + 分批构建；单文件不可取。

## 7. 缺口清单（异常候选，非结论）

| ID | 优先级 | 断言 | 证据 | 修复方向 | 验证方式 |
|---|---|---|---|---|---|
| GAP-01 | **P0** | memory 常驻内存 O(N)：1e7 guard 900MB 仅 built=1.9e6；1024MB 交叉点 N≈2.15e6 | `_harness/synth.py:52-64`；memory_1e7 built=1900000 rss=906.9MB | 1e6+ 落盘（sqlite/MMR）；memory 仅 ≤1e5 缓存/LRU | 重跑 memory 1e7，核 built<N 与交叉点复算 |
| GAP-02 | **P0** | segment 全扫 O(N) 比索引慢 168×（1e5）；全扫线性外推 1e7 ≈16 s，而索引 k=100 仍 ~2.4 ms | `_harness/synth.py:227-234`；indexed 0.95ms / fullscan 159.5ms | 热路径只走 anchor_id/path 索引；全扫仅基线/对账窗口 | 重跑 fullscan 1e5，ratio>5 且两跑成立 |
| GAP-03 | P1 | sqlite-flat 1e7 单文件 2050MB；1e8 外推 ≈20GB，单文件 checkpoint/备份/并发写压力 | `_harness/synth.py:115-126`；1e7 db_bytes=2149359616 | 分片（`shard_paths`），每片 ≤1e6~2e6 行或按 scope/时间分区 | sharded 1e6 实测 + 1e7 分片数外推 |
| GAP-04 | P1 | 分片按行区间路由仅对合成行可反解；真实 anchor_id 需 hash 路由 + 跨片查询/聚合，未覆盖 | `probe.py:phase_shard`；shards=8 per_shard=125000 | 定义 `shard=hash(anchor_id)%S` + 范围表；补跨片查询/聚合 | 新增跨片 segment/范围诊断 case 并红先证 |
| GAP-05 | P2 | sqlite Δ=100 单次 commit 0.60ms（1e6）；高频 Δ 需批提交/异步刷盘 | `_harness/synth.py:236-245`；delta_100=0.597ms | 批提交/合并窗口/异步刷盘；WAL 常驻 | Δ=1000 压测 + 批提交前后对照 |
| GAP-06 | P2 | 1e7 open_existing warm ≈2.0ms；冷启动另计（GAP-08） | `_harness/synth.py:129-139`；open=[2.34,1.833,2.002] | 常驻连接/单例；避免每回合重开 | 冷/热 open 对照 + 并发打开压测 |
| GAP-07 | P2 | R1 的 query 延迟由 Python/sqlite 调用开销主导，B-tree 深度差异被掩盖；R1 只证明「未出现 O(N)」，不单独证明索引深度最优 | `probe.py:phase_hot`；t_1e4=8.2 t_1e6=28.2 µs | 补批量查询/范围诊断（roaring/位图）与 EXPLAIN 深度对照 | 批量 1000 条一次往返 vs 逐条对照 |
| GAP-08 | **P1** | 1e7 首次 cold open：open_existing 首值 **2385.5ms**、query_id 中位 **236.5µs**/p95 448µs；warm 复跑 39.0µs、open ~2ms ⇒ 冷启动/工作集超出 64MB cache 时 ~6× 惩罚 | `runs/hot_1e7/01_probe.py/stdout.log`（open=[2385.478,1.462,1.314]，前 68 个样本 300–780µs） | 冷启动预算单列；常驻连接 + WAL 预置 + 更大 page cache / 分片缩小工作集 | 冷/热 open 对照 + 分片后 cold query 对照 |

## 8. 外推与物理边界

| 目标 | 值 | 依据 | 性质 |
|---|---|---|---|
| 1e8 build | 1412.7 s（≈23.5 min） | 1e7 fresh chunk 中位 ×10 | 外推（**下界**：索引维护随 N 增长） |
| 1e8 storage | 20497.9 MB（≈20 GB） | 1e7 db_bytes ×10 | 外推（线性） |
| 1e8 query_id | 46.8 µs | 1e7 ×1.2 | 外推（B-tree 深度 +1） |
| memory 1024MB 交叉点 | N≈2.15e6 | 3 点最小二乘 | 外推（实测 built 1.9e6 @906.9MB 佐证） |
| memory 900MB 交叉点 | N≈1.89e6 | 同上 | 外推 |
| 1e7 分片数（125k/片） | 80 | 1e6/8 实测 | 外推 |

**物理边界**：
- 磁盘：1e7 需 2.05GB，1e8 需 ~20GB（当前 D 盘空闲 ~54.9GB，1e8 可容纳但构建/备份成本高）。
- 时间：1e7 构建 141s（fresh est），1e8 ≥1413s，均远超单 case 120s ⇒ 必须分块 + 断点续建（本实验已用 `start/limit` 验证 1e7 分块可行）。
- 内存：memory 后端 ~2e6 行触顶 1GB；sqlite 后端 RSS 与 N 基本无关（1e7 hot 仅 98MB）。

## 9. 未闭合 / 限制

- **1e8 未执行**，仅外推；且外推为下界（build 次线性增长）。
- **1e7 cold 数值**来自首跑；其 partial 被 warm 复跑覆盖，cold 的 `open_existing` 与前 68 个 query 样本保留在 `runs/hot_1e7/01_probe.py/stdout.log`，中位/p95 来自首跑 partial 的读取记录（本文件 §3/§7 已注明）。
- **分片路由**为合成行区间反解，非真实 hash 路由；跨片查询/聚合未覆盖。
- **memory 热路径**只在 1e5/1e6 测得（1e7 因 guard 提前停，built<N，不做热路径）。
- 每 N 单次运行；跨会话计时差 ~2×（D-T4），R1 已用同进程交错控制，其余表值只作同会话比较。
- sqlite 构建用 `journal_mode=OFF/synchronous=OFF`（bulk-load），与稳态增量写入的成本不同；Δ 的稳态成本见 §3/§7。
- 本 WP 只覆盖「索引/热路径规模形态」，不覆盖真实文件枚举、变更源、四值一致性（归其他 WP）。

## 10. 证据与执行

F40 evidence-dir（每 phase 一次）：

```
runs/build_1e4, runs/build_1e5, runs/build_1e6
runs/build_1e7_c00 .. c09（10×1e6 分块；c07 因 shell 超时幂等重跑）
runs/hot_1e4, runs/hot_1e5, runs/hot_1e6, runs/hot_1e7, runs/hot_1e7_rerun
runs/r1
runs/memory_1e5, runs/memory_1e6, runs/memory_1e7
runs/shard_1e6_8
runs/fullscan_1e4, runs/fullscan_1e5
runs/assemble
```

- 聚合结果：`result.json`（GROUP_CONTRACT §3 schema；含 measurements/samples/selfcheck/red_first/extrapolations/gaps/notes）。
- 中间证据：`_partials/*.json`；索引数据：`data/**`（可删重建；1e7 DB 约 2.05GB）。
- 嵌套：**未嵌套**（本叶无下级 task_id）。

**F40 时间墙口径**：全部 case 用 `--case-timeout-s 120 --whole-timeout-s 120 --stall-s 30`。任务示例的 `--whole-timeout-s 300` 在适配器里属 `(120,300]` 档，需 `--approved-overrun --approval-ref`（人类/上级审批）；本叶未自批，故取 **120s（严于契约 300s 上限）**，仍满足「单 case ≤120s」。1e7 分块后单 case 最长 90.6s（c07 幂等重跑），未触墙。
