# Disk / quiet-window 独立复核（WP-03 Gate Stage 2 · quiet2）

- 角色：GL-B/WP-03 独立核验叶（不采信 Leaf-2 自述）。
- 性质：**只做复核，不作 PASS/FAIL 判定，不改门，不并入历史判集**。
- 日期：2026-11-15。
- 输入：Leaf-2 `impl/wp03/artifacts/gate_stage2_quiet2_runs.json`、`impl/wp03/evidence/*_quiet2_r*/**`、`_harness/heavy_case_last_run.json`。
- 独立工具：`impl/wp03/verify/disk_probe.py` → `disk_probe_result.json`（磁盘）/ `disk_probe_build_result.json`（构建，持锁 `GL-B-WP03-quiet2`，仅补充）。

---

## 1. 独立磁盘测量（NVMe，本机）

硬件：`KINGSTON OM8SEP41024Q-A0`，`MediaType=SSD`，`BusType=NVMe`（`Get-PhysicalDisk`）。

| 测量 | 值 |
|---|---|
| 顺序写 256MB ×3（无其他写者，process==system） | **405.28 / 540.07 / 590.05 MB/s**；median **540.07 MB/s** |
| 同一窗口（构建探针开始前）再测 | 513.55 / 566.65 / 523.48；median **523.48 MB/s** |
| 4KB + `fsync` ×100 | median **1.415 / 1.368 ms**（≈707–731 4K sync IOPS），p90 1.53–1.59ms |
| 顺序写期间 `psutil` process vs system 写字节 | 256.0MB vs 256.1–256.8MB ⇒ **计数干净**（无他进程混入） |

**阈值对照**：`3.6GB / 35s = 102.86 MB/s`。实测原始顺序写 **523–540 MB/s**（≈5× 阈值）⇒ **按磁盘带宽，35s 不是“不可达”**。

## 2. 构建写量（独立、per-process）

持锁跑 1 次 1e6（`S=8`，`--build`，`owner=GL-B-WP03-quiet2`；仅补充、不并入判集）：

| 指标 | 值 |
|---|---|
| build（wall） | **39.41 s**（该窗 CPU pre 35.6%；锁记录 43.2s） |
| **process 写字节** | **1,140.2 MB**（读 388.1 MB） |
| system 写字节（同窗） | 1,568.9 MB（差 428.7MB = 他进程） |
| 写放大（process 写 / D2 293.23MB） | **3.9×**（不是 12×） |
| 有效写速率 | process **28.93 MB/s**；system 39.81 MB/s |
| 按原始顺序写速率预测 build | 1,140.2 / 523.48 ≈ **2.2 s**（带宽非瓶颈） |
| 35s 所需有效速率（同写量） | 1,140.2 / 35 = **32.58 MB/s**（观测 28.93，差 11%） |
| 该跑 Gate 存储（本叶独立计算） | D1 **207.39**、D2 **293.23**、per-shard **26.00**、**G-9 diff 0.0%**（27/27，无 absent/extra） |

> 结论：1e6 构建的**真实写量约 1.14GB**，不是 3.6GB；写放大 3.9×。1.14GB 在 523MB/s 的盘上只需 ~2.2s，**磁盘带宽不是 35s 的原因**。

## 3. 8 跑复核（Leaf-2 quiet2）

### 3.1 CPU / build / disk（逐跑）

| # | CPU pre → post | build_s（progress 日志） | build_s（artifact） | mixed median |
|---:|---|---:|---:|---:|
| 1 | 17.3 → 24.7 | 52.69 | 52.81 | 5.748 |
| 2 | 16.8 → 16.4 | 59.79 | 59.91 | 7.312 |
| 3 | 19.0 → 12.0 | 53.44 | 53.56 | 5.368 |
| 4 | 15.8 → 9.2 | 55.48 | 55.60 | 5.426 |
| 5 | 13.9 → 15.7 | 63.65 | 63.76 | 6.701 |
| 6 | 12.5 → 11.1 | 54.60 | 54.71 | 5.253 |
| 7 | 16.0 → 12.5 | 60.07 | 60.18 | 5.914 |
| 8 | 15.8 → 18.5 | 68.67 | 68.78 | 7.062 |

- **build 独立复算**：用 adapter `progress.txt` 的 `build_start`→`build_done` 时间戳重算，8/8 与 artifact 差 **0.12s**（= `start`→`build_start` 开销）⇒ build 数值可信。
- **quiet_valid**：8/8 build >35s ⇒ **0 个 quiet_valid**，`verdict=BLOCKED(load_window)` 成立。
- **CPU**：pre 12.5–19.0%，post 9.2–24.7% —— CPU 确实不高，但 build 仍 52.8–68.8s。
- **disk**：8 跑只保留了 **r8** 的锁记录：`write 3,807,043,584 B / 74.057 s ≈ 51.4 MB/s`（system-wide、**整案**，含 read 2.60GB）。r1–r7 的锁记录已被覆盖，**没有逐跑 disk 数据**。

### 3.2 mixed median 复算

用 runs json 的 `delta_mixed_samples` 重算 nearest-rank median：8/8 与自报 median 差 ≤**0.003ms**（2 位小数舍入）⇒ median 可信。**median-of-medians = 5.832**；8/8 median >5；全样本 min **4.10**、max **8.33**。

> **p90 口径不一致（artifact 级，非门项）**：用 stored samples 重算 nearest-rank p90 与自报 p90 不符（有的等于 max，如 #1 6.31 vs 报 6.804、#3 6.18 vs 7.267；#6 5.71 vs 6.42 —— 既非 max 也非 nearest-rank）。疑为不同 p90 定义/未舍入样本集。**不影响 median 门**，但 artifact 的 p90 字段不可由存档样本复算。

### 3.3 D1 / D2 / per-shard / raw / cold / G-9 复算

8 跑该组数值**完全一致**（确定性构建）：D1 **207.211**、D2 **289.98**、per-shard **25.992**、raw hot **206.60–207.54**、cold **48.77–49.72**、**G-9 diff 0.0%（8/8 pass，absent=[]）**。

独立交叉验证（本叶自己的 1e6 构建，见 §2）：D1 **207.39**、D2 **293.23**、per-shard **26.00**、G-9 **0.0%** —— 与 Leaf-2 同量级（D2 差 **3.25MB / 1.1%**，源于 fixture path 长度不同：本叶 `scopes/a/%07d.md` 比 Leaf-2 `p/%04d/%07d.md` 长）。两者均远在门内。**存储门数据互相印证，不是单方自述。**

## 4. `build<35s` 在本机是否可达？

**可达（有独立历史实测）**。本叶历史上 S=8 · 1e6 的 build 实测：

`25.50, 26.07, 26.61, 27.00, 27.19, 27.19, 28.54, 28.98, 29.42, 29.84, 30.21, 30.42, 30.43, 30.88, 32.22, 32.90, 34.75` s（17 条 <35s；仅 41.35s@CPU41.6% 例外）。其中 16MB cache 的 S=8 跑为 **29.42–34.75s**（更快的 25.5–28.9s 样本来自 8MB/其它 cache 配置，构建代码路径相同）。

- 本叶构建探针该窗 **39.41s / process CPU 33.86s（含 sys）**；CPU 时间接近 35s ⇒ **35s 门贴着该负载下的构建底噪**。
- 因此：**安静窗口可达（25.5–34.75s），但在共享主机上任何争用都会把它推过 35s**——这是“窗口要求”，不是“磁盘不可能”。

## 5. 四值 / 归因（复核结论，非门判定）

| 项 | 复核结论 |
|---|---|
| `BLOCKED(load_window)` | **成立**：0/8 quiet_valid（build 全部 >35s） |
| Leaf-2 归因「磁盘受限（3.6GB/74s≈49MB/s）」 | **不成立/不可归因**：<br>① 原始 NVMe 顺序写 **523–540MB/s**，远高于 103MB/s 阈值；<br>② 3.8GB 是 **system-wide、整案 74s** 计数（含他进程；同窗 system 比 process 多 428MB），**不是 build 写量**；本进程 1e6 构建写量 **1.14GB**（放大 3.9×）；<br>③ 1.14GB 在 523MB/s 上只需 ~2.2s ⇒ **带宽非瓶颈** |
| 真实约束 | **CPU / 争用窗口**：构建 process CPU ≈33.9s（含 sys），35s 门 = 底噪+3%；历史安静窗 25.5–34.75s |
| `gate-calibration` | **有风险但不是“磁盘速度门”**：35s 判定贴着构建 CPU 底噪，quiet2 的 52–68s 属争用窗（pre CPU 12–19% 之外仍有他进程/内核态开销）；若把 35s 解释成“磁盘能力门”则是**误读** |

## 6. 写面自证

**新增（全部 `impl/wp03/verify/**`）**：`disk_probe.py`、`disk_probe_result.json`、`disk_probe_build_result.json`、本文件。

**零写**：产品、探针、`public/**`、`.anchors/**`、`.eureka/**`、CUI、桥、`.trae/**`、`landing/GL_B/WP03/**`、根 `AGENTS.md`、`current-note.md`。**未改门、未判 PASS/FAIL、未把补充跑并入历史判集、未跑 1e7。**
