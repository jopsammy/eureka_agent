# C-AD-14 产品接线后测量（reconcile_walk）

- 日期：2026-11-15
- 性质：**产品接线后的测量记录**；不判 PASS/FAIL、不改门、不选代理；交主线程/人类裁。
- 实现：`cui/core/runtime.py::reconcile_walk`（C-AD-14 区段）+ `cui/adapters/sqlite/storage.py::iter_oids_interruptible`（chunk 级可中断）。
- 证据：`impl/wp08/probe/**`（通道 A）、`impl/wp08/verify2/**`（独立）。
- 口径：`C_AD_14_METRIC_ALIGNMENT.md`（preempt p95≤50ms / ratio=during÷idle≤2.0 / slice=单片预算·硬墙≤20s / RSS<1GB）。

---

## 1. 四项指标（1e4；产品 `reconcile_walk`）

### 1.1 preempt latency（触发→停在抢占点；ms，N=20）

| 源 | p50 | p95 | max | 说明 |
|---|---:|---:|---:|---|
| 通道 A（Leaf-3）GREEN | 0.411 | **0.621** | 0.670 | 20/20 提前停；walk 基线中位 22.55ms |
| 独立（Leaf-4）GREEN | 0.396 | **0.685** | 0.701 | 20/20 提前停 |
| 通道 A RED（参考 end-only 控制） | — | 12.486 | 14.390 | 对照，非产品 |
| 独立 RED（参考 end-only 控制） | 6.981 | 13.202 | 15.193 | 同上 |

> **产品 end-only 不可达**：`iter_oids_interruptible` 自带 chunk-256 cancel，即使把 runtime 阈值调到极大，飞行中 cancel 也会在下一 chunk 停（独立实测 `files=4864`）。故 RED 仅为参考控制；GREEN 为产品实测。

### 1.2 slice budget（单片预算；不是单次调用墙）

| 配置 | 通道 A（Leaf-3） | 独立（Leaf-4） |
|---|---|---|
| gate（files≤20k / bytes≤64MiB / 硬墙20s） | 1 片；files **10000**；bytes **20,560,000**；wall **27.61ms** | 1 片；10000；20,560,000 B；wall **24.50ms** |
| sensitivity（files=1000） | 10 片 ×1000 | 10 片 |
| nobudget 对照 | 1 片 ×10000 | 1 片 |

### 1.3 ratio = `injection_p95_during / injection_p95_idle`（bounded/full × proxy/real）

> 本轮 during = **单次在飞产品 walk**（sqlite I/O，释放 GIL）。

| 工作负载 | 通道 A（Leaf-3） | 独立 run1/run2（Leaf-4） | 标注 |
|---|---:|---:|---|
| proxy_bounded（`range_query(scope=…)`） | 0.882 | 0.854 / 0.786 | **PROXY** |
| proxy_full（`range_query()` 1e4） | 0.848 | 1.119 / 1.094 | **PROXY** |
| real_bounded（`build_segment` ids=100） | 1.040 | 0.893 / 0.981 | **REAL** |
| real_full（`build_segment` ids=10000, max_items=500） | 1.069 | 0.928 / 0.926 | **REAL** |
| 对照：无后台 | ≈1（0.996/0.986/1.383/1.080） | ≈1 | — |
| 对照：CPU-spin 高负载 | proxy_full 2.944 / real_full 2.930 | proxy_full 3.088/3.843；real_full 2.061/2.639 | 可 >2 |

### 1.4 RSS

| 通道 A | 独立 |
|---|---|
| peak **102.17MB**（before 26.55MB） | peak **82.3MB**（avail 11,240MB） |

---

## 2. 关键口径注记（ratio 定义敏感）

- 上一轮（无产品接线）`during` = **CPU-bound reference_loop** → `real_full` **2.13–2.24**。
- 本轮（产品接线）`during` = **单次在飞 walk（I/O-bound，释放 GIL）** → `real_full` **0.93–1.07**。
- 独立核验用 **CPU-spin 对照**复现 `real_full` **2.06–2.64** ⇒ **两组数字不可跨定义互比**；阈值 `≤2.0` 未变。
- 结论：ratio 是否 ≤2.0 **取决于 during 工作负载定义**；在固定口径（含暖机）前，**不得**以单组数字宣称稳定达标。`D-T4`（暖机/负载敏感）。

---

## 3. 红先证 / 器械自检 / 独立核验

- preempt：产品 GREEN 真实提前停（20/20）；RED 参考对照（end-only）显著更大 → 判据非恒真。器械自检：运行中触发、`t_trigger<t_stop`、迭代/样本计数。
- slice：gate/sensitivity/nobudget 三对照；切片计量可观测。
- ratio：no-bg≈1、CPU-spin>2 → 可变化、非恒真。
- 独立核验：**35/35 代码事实命中**；数字可复现；唯一差异为行号漂移（D-T5，非语义）。

## 4. UNDECIDABLE / 边界

- 探针层：`undecidable=[]`。
- **口径/规模级**：**`UNDECIDABLE(scope)`** —— 1e6 / production-scale 的 ratio/slice/RSS 未测；ratio 的 during 定义（I/O vs CPU）未冻结前不得作为稳定门判定。
- 本文件**不判 PASS/FAIL**；C-AD-14 的最终判定交主线程/人类（需先固定 during 定义与暖机）。
