# WP-03 Δ100 口径诊断：sampled vs contiguous（D-T1 器械缺陷）

- 日期：2026-11-15（D3+R1 复验轮）
- 角色：GL-B（组级 lead）
- 脚本：`locality_diag.py`（同目录；持全局重活锁运行）
- 背景：D3+R1 后，**探针** F40 的 `perf_1e6` 报 mixed Δ ≈ 7.46–9.98ms（FAIL），而**独立核验脚本**报 mixed ≈ 3.3–4.7ms（PASS）。两者在同一产品、同一机器、同一锁下，结论相反。

## 诊断方法

在**同一个**新建 1e6 索引上（probe `build_sharded`，`wal_checkpoint(TRUNCATE)`，warm=2，runs=8，batch 计时外）：

| 口径 | 池 | 结果 median | 样本 |
|---|---|---:|---|
| 探针 `measure_delta(kind="mixed")` | **sampled**：`AD-0000000, AD-0000500, …`（散布全库） | **8.252 ms** | 13.41 / 8.00 / 8.50 / 7.79 / 7.61 / 7.58 / 8.87 / 67.56 |
| 独立核验 `measure_delta("mixed_gap")` | **contiguous**：`AD-0003000..AD-0005999`（连续） | **3.299 ms** | 3.303 / 3.344 / 3.286 / 3.295 / 3.563 / 3.145 / 3.215 / 4.263 |

## 结论

**差异来源 = fixture 局部性（D-T1 判据/夹具缺陷），不是产品差异。**

- 连续 id 让 `_existing` / `anchors` UPDATE / `path_router` 访问落在**相邻页**，SQLite page cache 命中高 → 3.3ms（乐观）。
- 散布 id 让 100 次变更落到**随机页**（1e6 行、每片 125k、8MB page cache 装不下）→ 8.25ms（真实散列变更）。
- 真实世界变更（GAP 语料：从 1e4 文档中确定性抽样）是**散布**的；连续池不代表真实负载。

## 影响

1. **独立核验脚本的 mixed_gap 池是乐观的**（D-T1）：其 3.3–4.7ms PASS 不能作为 Δ 门的闭合证据。
2. **探针的 sampled 池是诚实的**：1e6 mixed Δ ≈ 7.5–10ms **> 5ms** → **Δ 门仍红**。
3. RSS 门（D3+R1）不受影响：1e6 产品相 127–132MB **<200MB**（已解）。
4. 1e5 两者一致（~4.2ms）：1e5 库小、随机页基本命中 page cache；红只在 1e6 显现。

## 处置

- 本诊断登记为 **D-T1（夹具局部性）**；后续独立核验的 mixed 池必须改为**散布**（或同时报告 sampled/contiguous 两口径）。
- **不得**用 contiguous 池的 PASS 声明 WP-03 闭合。
- Δ 门的剩余杠杆（需裁决，GL-B 不自行放宽）：
  - **L1（API）**：`apply_changes` 接收按 op 分型的批次（adds / updates / deletes），跳过 `_existing` 的 80 次随机点查与不必要的行读 → 预计 −2–3ms。
  - **L2（PRAGMA）**：`cache_size` 8→16/32MB（RSS 余量 200−127=73MB；Leaf-1 实测 16MB 在重载轮 −42%）。
  - **L3（分片）**：S=8→4 或 single-shard（减少 WAL 提交；但削弱跨片证据）。
  - **L4（接受红）**：WP-03 不闭合，阻塞 WP-07 正式验收。

## 复算

```powershell
python test_reports/_harness/heavy_case_lock.py acquire --owner GL-B-WP03 --timeout 30
python test_reports/f37/drift/anchor-discovery/impl/wp03/verify/locality_diag.py
python test_reports/_harness/heavy_case_lock.py release --owner GL-B-WP03
```
