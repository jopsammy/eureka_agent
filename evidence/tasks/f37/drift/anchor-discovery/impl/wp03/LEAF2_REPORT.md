# Leaf-2 报告 · WP-03 通道 A 探针 —— **Stage 2 安静窗 3 跑尝试 #2 → BLOCKED(load_window · 实为磁盘受限)**

- 角色：**叶（Leaf-2，通道 A 探针）**；中层 = GL-B；任务 = f37-anchor-discovery / WP-03（同一 task 续接）。
- 日期：2026-11-15。依据：GL-B 续接（资源已释放；跑 3 个 quiet soft-on 1e6，按 Stage 2 ≤8.0ms 判；不改配置/门、不并入历史/负载样本；不跑 1e7）。产品不改（探针无改动）。
- 前置（Stage 1，4 跑）：G-1/G-1b/G-2/G-3/G-4/G-6/G-9 全 PASS；唯 G-5 Δ100 mixed 红（负载）。

---

## 1. 安静窗门（硬，按任务）
- 每跑前 `psutil.cpu_percent` 3×1s **中位 <20% 才 spawn**；否则等待 ≤15s 重试。
- `heavy_case_lock.py run --owner GL-B-WP03-quiet2 --timeout 300 -- … perf_1e6`；soft-on；**跑后 build_s<35s 才 quiet_valid**，否则不计入；≤8 尝试 / ≤19min。

## 2. 尝试记录（8 次全部 spawn，CPU 均 quiet，但 build>35s）
| 尝试 | CPU pre% | CPU post% | build_s | quiet_valid | run_id | mixed（build>35，load-invalid，未用） |
|---|---|---|---|---|---|---|
| 1 | 17.3 | 24.7 | 52.81 | ❌ | `…T125129Z_…` | 5.748 |
| 2 | 16.8 | 16.4 | 59.91 | ❌ | `…T125241Z_…` | 7.312 |
| 3 | 19.0 | 12.0 | 53.56 | ❌ | `…T125352Z_…` | 5.368 |
| 4 | 15.8 | 9.2 | 55.60 | ❌ | `…T125456Z_…` | 5.426 |
| 5 | 13.9 | 15.7 | 63.76 | ❌ | `…T125602Z_…` | 6.701 |
| 6 | 12.5 | 11.1 | 54.71 | ❌ | `…T125717Z_…` | 5.253 |
| 7 | 16.0 | 12.5 | 60.18 | ❌ | `…T125823Z_…` | 5.914 |
| 8 | 15.8 | 18.5 | 68.78 | ❌ | `…T125934Z_…` | 7.062 |

- **CPU 全程 quiet（pre 12.5–19.0% <20%，post 9.2–24.7%；`heavy_case_last_run.cpu=8.4%`）**，但 **build_s 52.8–68.8s（>35s）** ⇒ 0 quiet_valid → 按门 **BLOCKED(load_window)**。
- 每次 `heavy_case_lock` 均 `held:false`（释放）；每案 finally 清 temp（C 盘残留 0）；orphans 0。

## 3. **机制归因：build>35s 是磁盘受限，不是 CPU 负载（关键）**
- `heavy_case_last_run.json`：`disk_write_bytes = 3630.7 MB`、`elapsed = 74.06s`、`cpu = 8.4%` ⇒ 构建 ~3.6GB 写、CPU 仅 8.4% ⇒ **磁盘受限（~49 MB/s）**。
- 旁证：Δ 的 **body median ≈ 3.5ms**（quiet-CPU 签名；前几轮负载窗 body 为 5–8ms）——说明 CPU 侧确已 quiet；慢的是磁盘写入。
- ⇒ 本机 **`build_s<35s` 的 quiet 门等价于要求磁盘 ≳100 MB/s**（3.6GB/35s）；当前磁盘 ~49 MB/s，即使 CPU 12–19% 也 **无法达成**。该门在本机**把磁盘速度当作 CPU 负载**来判，故恒判 `load_window`（D-T4，非产品 Δ 失败）。

## 4. 确定性 Gate（8 跑一致，非负载相关）
| 指标 | 值（8×一致） | 门 | 逐项 |
|---|---|---|---|
| D1 shard store | 207.211 MB | ≤215 | PASS |
| D2 total data_dir | 289.98 MB | ≤300 | PASS |
| per-shard max | 25.992 MB | ≤27 | PASS |
| raw hot RSS（不 shrink/不 gc.freeze） | 206.6–207.5 MB | ≤235 | PASS |
| cold working set（PRAGMA shrink_memory） | 48.8–49.7 MB | ≤200 | PASS |
| G-9 Σfiles≈D2 ±1% | pass=True，diff 0.0%，absent=[] | ≤1% | PASS |
| query / segment | 25.6–33.0µs / 0.37–0.64ms | ≤100µs/≤5ms | PASS |

## 5. 判定（按任务）
- **无 3 个 quiet_valid（build 均 >35s）⇒ `BLOCKED(load_window)`**；**不判 Stage 2 PASS/FAIL，不改门，不用 load-invalid 跑判门，不并入历史 6.580 / 前轮 load-invalid 6.228/6.903/6.721**。
- **不宣称 Stage 2 PASS，不宣称 WP-03 闭合。**
- **soft-off 控制**：复用之前 1e6 的 **11.948ms（注明：负载窗，build 82.95s）**，单列、**不并入**任何 3 跑判集。
- 观测（仅信息，不作判定）：8 个 quiet-CPU 跑的 mixed = 5.748/7.312/5.368/5.426/6.701/5.253/5.914/7.062（median ≈5.83），body ~3.5；**若以「CPU-quiet」为准而非 build_s，则 Stage 2 ≤8 余量充足**——但这需 GL-B 裁定门口径（见残差）。

## 6. 残差 / 需 GL-B 裁决
- **R-BLOCKED-disk**：`build_s<35s` quiet 门在本机被**磁盘速度**卡住（3.6GB 写 @ ~49MB/s → 55–68s），CPU 已 quiet（12–19%）。**选项**：(a) 认定「CPU-quiet（body~3.5）」即有效，接受本轮 8 跑的 mixed（median ~5.8 ≤8 判 Stage 2）；(b) 改在**更快磁盘/空机**重跑 3 quiet_valid；(c) 修订 quiet 门（如以 CPU-quiet + build 相对基线，或放宽 build 门）。**本叶不自行改门、不自行判 PASS。**
- G-5 未达 Stage 1（负载/磁盘窗）；Stage 1 存储/RSS/查询/segment（G-1..G-4/G-6/G-9）稳定 PASS。
- **未跑 1e7**；未跑 dev/live；未重启核/桥；未 pip；未弹窗；未并发重活。

## 7. 写面自证
仅写 `impl/wp03/{artifacts/{gate_stage2_quiet2_runs.json, perf_1e6.json}, evidence/{…quiet2_r1..r8}/**, LEAF2_REPORT.md}`。**零写**：产品（mtime 17:03:06 未变）、`public/**`、`.anchors/**`、`.eureka/**`、CUI、桥、`.trae/**`、根 `AGENTS.md`、`current-note.md`、`impl/wp04/**`、`impl/wp03/verify/**`、`landing/GL_B/WP03/**`；临时 driver 落预批准 temp（已删）；C 盘 temp 残留 0。
