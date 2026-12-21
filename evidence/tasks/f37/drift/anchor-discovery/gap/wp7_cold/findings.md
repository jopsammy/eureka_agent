# wp7_cold · 冷启动基线：后台 / 可恢复 / 不阻塞注入（刺探报告）

- WP：`wp7_cold`（GL-GAP 叶 L-G7）
- 日期：2026-11-13
- 状态：`PASS`（仅本 WP 最小可验收单元；不越级宣称整体闭合）
- 上游：`gap/_baseline/GROUP_CONTRACT.md`、`gap/_harness/{gap_common,synth}.py`、`gap/wp1_scale/result.json`、`gap/wp2_persist/result.json`、`exp3/_harness/corpus3.py`、`exp3/e3_cui/cui_impl.py`（`BASELINE_CHUNK=2000`，只引用不改）
- 下游：`report_gap`、`.trae/specs/f37-anchor-discovery/**`、人类裁决
- 性质：**只做刺探实验，不写产品代码**；所有执行经 F40 唯一入口适配器

---

## 1. 背景与问题

基线（首次/重建索引）是 Ω(N) 冷启动成本。wp1/wp2 已得到两条前提：

- 分片 sqlite 形态在 1e6 规模可把查询压到数十 µs（wp1 `shard_query_id_median_us_1e6=42.05`）；
- 现有 CUI 持久化慢、单帧 >1MB 必抛 `CUI-E-204`（wp2 `GAP-WP2-01/02`）。

本 WP 要回答的是：**基线能否后台化、能否断点续跑、构建期是否阻塞注入**。这三件事决定冷启动是不是「必须先关机等它跑完」的硬门。

CUI 现状（只读证据）：

- `exp3/e3_cui/cui_impl.py:233-313` `build_baseline()` 是单线程同步循环；
- `:256-265` 每 `BASELINE_CHUNK` 个文件在同一 ingest 循环内同步 `checkpoint()`（`_Heartbeat` 只做心跳，不解除阻塞）；
- `:118-121` `BASELINE_CHUNK = 2000` 为硬编码文件数常量；
- 进度（`_anchors` / `ref`）只在内存，磁盘没有 per-shard/per-chunk 状态；`stats` 只在完成后 `_emit(:312)`。

---

## 2. 方法（观测面 / 参照通道 / 结构性触发）

| 相 | 做什么 | 观测面 | 参照/基线 | 结构性触发 |
|---|---|---|---|---|
| `shard1e4` | `corpus3.build(1e4)` 真实文件 → 4 片 ×2500 文件 D2 索引（只索引带 anchor 的文档），每片 `manifest` + `fsync` | 每片耗时/行数/DB 字节、总 entries、storage、RSS 峰值 | 语料 `manifest.stats.anchors`（独立真相源） | 按文件分片 + 原子 rename + manifest fsync |
| `synth1e5` | `synth.iter_rows` + `build_bulk` 10 片 ×1e4 合成行 | 每片耗时/DB 字节、吞吐、RSS | N=100000（合成长度即真相） | 固定 start/limit 切分，逐片独立 DB |
| `resume` | 子进程建 k 片后 `os._exit(7)`；另一子进程建到半片（500 行）再 `os._exit(7)`；第三子进程读 manifest 续建 | manifest `status/rows/root_hash`、最终 rows/unique/duplicates、reader `not_ready` | 期望终态 N=10000、unique=N | 真进程退出（非 mock、非 sleep 撞概率） |
| `nonblocking` | 第二进程 `reader.py` 在 shard 1..9 构建期查询已完成 shard 0 并格式化注入段 k=10 | idle vs 构建期同代码路径的 p50/p95、max query gap、not_ready | idle 采样在 gate 之前（结构性保证无构建负载） | `ack`→`gate`→`stop` 文件排序；构建前先完成 shard 0 |

**器械自检（观测确实发生）**：`manifest_read_back`（回读 status 列表）、`real_entries_observed`（entries>0 且对账）、`anchor_header_consistency`（抽样 20 个文件重解析 header id 与 manifest 一致）、`resume_started_from=3>0`、`final_count_observed`、`reader_queries=3487>0`、`reader_ack_observed`、`reader_overlapped_build`（span 1.30s ≈ build 1.32s）。

**先红两跑制**：每条判据 RED=反事实断言（期望 `AssertionError`）+ GREEN=正向断言，两项同时成立才计入非恒真（见 §4）。

---

## 3. 实测数字

### 3.1 A · 1e4 真实文件分片基线（4 片 × 2500 文件）

- 语料构建：`corpus3.build(10000)` = **6.49s**（10000 文件，5013 anchors + 4987 plain；同会话跨次波动 6.5–7.9s）
- 分片索引（只索引 anchor 文档）：**总 0.044s**，每片 `[0.0086, 0.0122, 0.0105, 0.0128]s`
  （每片约 ~1253 anchors；文件数均衡 2500/片）
- entries 对账：**entries=5013 == corpus anchors=5013**（R4 绿）
- 分片覆盖：`sum(shard.rows)=5013 == entries`（R5 绿）
- storage：**1,148,451 B ≈ 1.10 MB**
- RSS 峰值：**34.39 MB**
- 吞吐：113,673 rows/s（索引段）
- 注：总冷启动 ≈ 语料物化 6.5s + 索引 0.04s；**索引本身不是瓶颈，枚举/读文件才是**（与 wp1 结论一致）。

### 3.2 B · 1e5 合成分片基线（10 片 × 1e4）

- 总构建：**1.192s**（吞吐 **83,907 rows/s**；wp1 单片 flat 1e5 为 0.88s，分片 + 每片 ANALYZE 略慢）
- 每片耗时：`[0.1088, 0.1192, 0.1059, 0.1252, 0.1041, 0.1202, 0.1357, 0.1288, 0.1328, 0.1111]s`
- 每片 DB 字节：**2,101,248 B ×10**（合计 **21,015,849 B ≈ 20.04 MB**，≈210 B/行）
- RSS 峰值：**34.95 MB**
- 对账：`sum(rows)=100000 == N`（R5 绿）
- 外推（以实测为基）：1e6 ≈ **8.76s / ~200MB**；1e8 ≈ **876s / ~20GB**（线性外推，未实测）。

### 3.3 C · 断点续跑（N=10000，10 片 ×1000）

- 中断①（shard 边界）：子进程完成 shard 0/1/2 后 `os._exit(7)`；manifest 回读 `completed=[0,1,2]`，**resume_started_from=3**
- 中断②（shard 中途）：续跑至 shard 5 第 **500** 行提交后 `os._exit(7)`；manifest `status=partial, rows=500`，**最终 DB 文件不存在**（只有 `.tmp`，原子替换未发生）
- reader：对 shard 5 返回 `not_ready`（`reason=manifest_status=partial`）
- 续跑完成：**final_rows=10000、unique=10000、duplicates=0**，10 片全部 `complete`
- 半片不会冒充完成：它既没有 final DB，manifest 也不是 `complete`（R2 绿）

### 3.4 D · 不阻塞注入（构建 shard 1..9 时 reader 查 shard 0，段 k=10）

- 构建 9 片：**1.32s**（分片构建 0.92s）
- idle（无构建，同代码路径）：p50 **0.319ms** / p95 **0.477ms**
- 构建期：p50 **0.330ms** / p95 **0.525ms**
- **p95 比 = 1.10×**（判据 <5×；R3 绿；红线「>10×」反事实断言失败）
- reader 查询 **3487** 次，span **1.30s**（覆盖整个构建窗）；最长单次间隔 **10.2ms**（无全局锁/长时间 0 进展）
- not_ready：查询构建中的 shard 4 → `manifest_status=pending`，显式跳过（不返回空当真）

### 3.5 E · 资源峰值

- 进程 RSS 峰值：**35.2 MB**（四相均 <40MB，远低于 1024MB 门）
- 系统 avail 最小：**11,381.3 MB**（>6144MB 门）
- 无子进程/浏览器泄漏；finally 清理自有 tmp；子进程 `CREATE_NO_WINDOW`。

---

## 4. 先红 / 非恒真证据（result.json `red_first`）

| 判据 | RED（反事实断言 → 必须失败） | GREEN（正向 → 必须通过） |
|---|---|---|
| R1 续跑不重复 | `final_rows > N` → `AssertionError: counterfactual: final_rows > N (duplicate resume)` | `final_rows==N and unique==N and duplicates==0` |
| R2 半片不冒充完成 | `mid_status == "complete"` → `AssertionError: counterfactual: partial shard marked complete` | `status in (partial,failed) and reader.not_ready` |
| R3 不阻塞注入 | `ratio > 10×` → `AssertionError: counterfactual: build-time injection latency > 10x idle` | `ratio < 5×`（实测 1.10×） |
| R4 基线对账 | `entries != anchors` → `AssertionError: counterfactual: entries != corpus anchors` | `entries == anchors`（5013==5013） |
| R5 分片覆盖 | `sum(rows) != N/entries` → `AssertionError` | `sum(rows) == N` |

全部 `non_tautological=true`（6/6）；`selfcheck_all_passed=true`（17/17）。

---

## 5. 缺口清单（探测模式：异常候选，不是结论）

### GAP-WP7-03（P0）`BASELINE_CHUNK=2000` 按文件数而非字节数，2KB 载荷必超 1MB 帧

- 证据：`exp3/e3_cui/cui_impl.py:118-121`（`BASELINE_CHUNK = 2000`，注释称按 1MB 帧分段）；`gap/wp2_persist/result.json` `frame_single_2kb_1e4_payload_bytes=20,240,013`、`frame_single_cui_1e4_payload_bytes=4,130,387`，均 → `CUI-E-204`。
- 为什么是缺口：分段粒度与载荷大小解耦；载荷变大时单段必超帧，基线无法完成，断点续跑更无从谈起。
- 修复方向：按**字节预算**分段（建议 256KB）+ 段清单原子发布；chunk 由实测 payload 推导。
- 验证：1e4/1e5 段写出无 204、`max_segment<1MB`、崩溃后按段清单续跑。

### GAP-WP7-01（P1）基线构建单线程同步，checkpoint 内联阻塞，无后台化路径

- 证据：`cui_impl.py:248-269`（逐文件 ingest 与 checkpoint 同循环）；`:256-265`（同步 checkpoint）；本 WP nonblocking 实测（分片后 1.10×）说明「解耦后可后台」。
- 修复方向：基线独立 worker，逐片 manifest 原子发布；注入侧只读已完成分片。
- 验证：构建 shard k+1 时 reader 查 shard k 的 p95 <5× 空闲；未完成片 `not_ready`。

### GAP-WP7-02（P1）无持久化分片清单，进程死即整段重来

- 证据：`cui_impl.py:233-313`（进度全在 `_anchors`/`ref` 内存）；`:291-311`（stats 无 per-shard status，完成才 `_emit(:312)`）；本 WP resume 实测 `resume_started_from=3` 与 `partial` 状态只能由 manifest 提供。
- 修复方向：每片 `manifest{shard_id,rows,max_anchor,status,root_hash}` + fsync；DB 先 `.tmp` 再原子 rename；续跑从首个非 complete 片开始。
- 验证：结构性 `os._exit` 后新进程 `final_rows==N`、`unique==N`、duplicates=0。

### GAP-WP7-04（P2）缺「分片索引 + 只读 reader」读侧契约（status / not_ready）

- 证据：`cui_impl.py:291-312`（完成才暴露统计，无逐片可用性）；本 WP `reader.not_ready_probe`（`manifest_status=partial|pending → not_ready`）。
- 修复方向：manifest 增 `status∈{pending,building,partial,complete,failed}`；reader 以 manifest 为准显式跳过。
- 验证：半片 `not_ready`；完成后同一 reader 命中 >0。

---

## 6. 未闭合 / 边界（不越级宣称）

1. **续跑实际用合成行**（N=1e4，10 片），未在真实语料上做「中断 → 续跑」；真实语料仅验证分片构建与对账。理由：真实语料物化 6.5–7.9s/次，子进程多次重跑会挤压 120s 单 case 墙。语义（manifest/原子替换/续跑起点）与数据来源无关。
2. **未实测 1e6+ 的冷启动**（外推值已在 result.json `extrapolations` 标注 `extrapolated`，非 measured）。
3. **reader 为独立进程查询已完成 shard**；未测「同一 DB 正在写入时读」的锁行为（本方案的设计前提就是分片隔离，同 DB 并发读写不在本 WP 范围）。
4. **RSS 只覆盖本进程**；未计 reader 子进程与 OS 页缓存（对 35MB 量级影响可忽略，但严格口径应并列）。
5. CUI 真实 `checkpoint` 路径未接入本分片原型（本 WP 是索引层原型，不写产品代码）；GAP-WP7-03 的修复需在 core 侧做段化。

---

## 7. 复现（F40 唯一入口）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f37/drift/anchor-discovery/gap/wp7_cold/probe.py `
  --script-arg --phase --script-arg all `
  --cwd D:\eureka_agent `
  --case-timeout-s 120 --whole-timeout-s 120 --stall-s 30 `
  --evidence-dir test_reports/f37/drift/anchor-discovery/gap/wp7_cold/runs/all
```

- 分相复跑：`--phase shard1e4|synth1e5|resume|nonblocking|aggregate`
- 证据目录：`runs/all/01_probe.py/{result,time_wall,preflight,cmd,stdout,stderr,progress,resources,orphans}.json|txt`
- 墙：单 case 120s、整轮 120s、stall 30s；代码内 `Deadline` + 心跳 + `finally` 清理；子进程无窗。
- 实测总墙：**15.75s**。
