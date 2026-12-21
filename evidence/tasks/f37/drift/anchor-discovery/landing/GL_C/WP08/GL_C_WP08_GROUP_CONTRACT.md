# GL-C · WP-08（对账 / 边界）组级契约 / 基线（冻结 v1）

- 日期：2026-11-15
- 角色：GL-C 组级 lead（一致性与边界；WP-07 已交主线程，W-VERIFY-1 转本组首发）
- 四锚：`.trae/specs/f37-anchor-discovery/{tasks.md §2 WP-08, topology.md §1.1/§3/§10.6, checklist.md C-AD-14/16/18}`
- 上游基线：`landing/GL_B/WP03/**`（WP-03 闭合）；`landing/GL_C/WP07/**`（WP-07 C-AD-15 + W-VERIFY-1）
- 变更档：`.trae/documents/20261115_模块14_WP08_对账边界.md`
- 组包：`landing/GL_C/WP08/**`
- 依赖：**WP-08 全量依赖 WP-06（进行中，GL-A）**；本轮先做 **W-VERIFY-1 / G-7 / F-2**（任务显式允许），其余边界项按可做面推进，WP-06 返回后整合。
- 规模：**1e4 / 1e5；不跑 1e6；不跑 dev/live**；>30s 重活持 `heavy_case_lock.py`。

---

## 1. 组级判据（不可改）

| 判据 | 内容 |
|---|---|
| **W-VERIFY-1（WP-07 转来，首发）** | 两写者并发后**持久化 MMR 叶数 == 两写者叶数并集**；root 承诺一致；红先证（不复用实例覆盖 → 必红）；独立核验。**未解前不得宣称「多写者下 root/MMR 承诺安全」** |
| **G-7 / C-AD-18** | `ROOT↔journal/checkpoint digest` 不一致 ⇒ **非 ready / 显式 stale**；组合注入（registry 缺失 + ROOT 篡改）⇒ fail-closed；注入 + 观察 + 反事实（消融） |
| **F-2** | `compat.verify` 消费 `runtime.verify()` 的 `missing_content`（或显式标注「仓内无生产消费者」） |
| **rename** | 一等语义（`content_oid`+size 配对 / 跨卷非原子 / case-only）；D2 层已有 path-only rename（id/generation/body_hash 不变）；tree 层缺口按 spec §13.8 显式登记，不越权改 tree.py |
| **>4KB** | 读取层阈值 + 运行层降级（`oversize_blind` + DEGRADED）；不得当「无锚点」 |
| **crc32c** | journal 帧 crc32c 校验；损坏帧显式 `CUI-E-301`（或分类 `torn_tail/corrupt`），不得静默 |
| **fs 退役** | 退役/开关；若必须改 `runtime/tree`（GL-A）→ **回闸门包**，不自行改 |
| **C-AD-14** | 让路四项同时成立（preempt p95≤50ms / 注入 ratio≤2.0 / slice≤20s / RSS<1GB）；依赖对账器 + WP-06 |
| **C-AD-16** | 8 态全覆盖（含 INITIALIZING/DRAINING）+ healthz O(1) |
| **对账/水位** | `last_cui_seq/root` 双投影可对账；依赖 WP-06 `ShardManifest.input_watermark` |

---

## 2. 机制裁定 / 本轮范围（留痕）

| 项 | 本轮做 | 机制 | 依赖 |
|---|---|---|---|
| W-VERIFY-1 | ✅ 首发 | `u0_anchor_index.ShardedIndex`：每个 shard 写事务（`BEGIN IMMEDIATE`）内，**append 前从 `mmr_state` 重载 peaks+leaf_count**，使本事务追加到「已提交尾部」而非本实例陈旧链；persist 后 leaf_count=并集 | 无（WP-07 已落立即事务） |
| G-7 | ✅ | `storage.py`：`write_root` 原子写 `root_binding(seq, checkpoint_root, digest)` 选行；`read_root()` 交叉校验 ROOT vs 已知 checkpoint digest / `root_binding`；不一致 → 抛 `CUI-E-213`（`_health_gates_ok` 捕获 ⇒ 非 ready）。**不改 runtime.py** | 无 |
| F-2 | ✅ | `cui/compat.py` `TrackARuntime.verify` 读 `report["missing_content"]`，逐路径 `ok=False` + `reason="missing_content"`；顶层透出 | 无 |
| rename | 验证 | D2 `_MemoryIndex.rename`（path-only，id 不变） | WP-04 既有 |
| >4KB | 验证 | `u0_anchor_d2.PROBE_BYTES=4096` + `oversize_blind` + DEGRADED | WP-04 既有 |
| crc32c | 验证 | `storage.replay_journal` crc32c 校验 → `CUI-E-301` | WP-02 既有 |
| fs 退役 | 调查/裁决 | 若需改 runtime/tree → 闸门包 | GL-A 令牌 |
| 对账/水位、C-AD-14 | 评估 | 依赖 WP-06 | WP-06 |
| C-AD-16 | 探针 | healthz O(1) + 状态表观察 | 部分依赖 WP-05/06 |

**范围诚实声明**：本轮不能宣称 WP-08 整体闭合；WP-06 未返回前，对账/水位、C-AD-14、fs 退役的「全量整合」均标 **pending WP-06 / gate**。

---

## 3. 写面

**允许写**：
- `modules/模块0_核适配层/u0_anchor_index.py`（**仅** W-VERIFY-1：MMR 重载/持久化；不改 `ROW_FIELDS`/软删/`apply_changes` 语义）
- `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py`（**仅** G-7：root_binding + `read_root` 交叉校验；不改 WAL/NORMAL/batch/`BEGIN IMMEDIATE`）
- `modules/模块14_崔判官系统/cui/compat.py`（**仅** F-2：`verify` 消费 `missing_content`）
- `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/**`
- `.trae/documents/20261115_模块14_WP08_对账边界.md`

**禁止写**：
- `cui/core/runtime.py`、`cui/root/tree.py`、`cui/root/nodes.py`、`cui/cbor.py`（GL-A）
- `cui/core/checkpoint.py`、`cui/api.py`（核心/组合根；如需改动 → 先回报主线程取令牌）
- `public/**`、`.anchors/**`、`.eureka/**`、cherry、`.trae/rules/**`、`.trae/specs/**`、根 `AGENTS.md`、`current-note.md`

---

## 4. 红先证 / 独立核验

- **W-VERIFY-1**：RED = 旧「per-instance 覆盖」复刻（或断言 `leaf_count==单写者叶数`）必红；GREEN = 并集叶数 + root 一致 + 独立 raw-sqlite/peaks 真值。
- **G-7**：RED = 未加交叉校验时「registry 缺失 + ROOT 篡改」仍 ready（或断言 mismatch 不触发）必红；GREEN = `CUI-E-213`/非 ready + 消融。
- **F-2**：RED = 删 blob 后 `compat.verify` 仍报 `ok=True`（旧行为）必红；GREEN = `missing_content` 使 `ok=False` + 写回复原。
- 每案两跑制 + 器械自检（观测动作确实发生）；独立核验用**独立 harness**（不复用实现叶断言）。

---

## 5. 时间墙 / 资源 / 纪律

- 单案 ≤120s；whole ≤300s；stall 30s；RSS<1GB；avail≥6144MB；1e5 用于迭代。
- >30s 重活持 `test_reports/_harness/heavy_case_lock.py`（`run` + finally release）。
- 正式执行经 **F40 唯一入口**；不弹窗（`CREATE_NO_WINDOW`）；不 pip；不跑 1e6/dev/live。

---

## 6. 委派 / 台账（task_id 由拉起方逐字回填）

| 节点 | 角色 | 契约 | task_id | 第二落点 | 状态 |
|---|---|---|---|---|---|
| GL-C | 组级 lead | 契约/整合/验收 | —（主线程已派） | 本文件 | 进行中 |
| Leaf-1 | W-VERIFY-1 实现叶 | u0_anchor_index MMR 重载 + 红先证 + 冒烟 | `ses_e20493941ffe8cefY5i493fXBT`（GL-C 逐字捕获） | `impl/wverify1/LEAF1_REPORT.md` | 已完成（叶级；RED 21 / GREEN 41 / 无回归） |
| Leaf-2 | G-7 + F-2 实现叶 | storage root_binding 交叉校验 + compat.verify missing_content + 回归 | `ses_e204912c7ffedr0b4aCOf3xQ4C`（GL-C 逐字捕获；本轮续接同 ID） | `impl/g7_f2/LEAF2_REPORT.md` | 已完成（叶级；G-7 限 registry 空；storage 32 tests 绿；F-2 绿） |
| Leaf-3 | 通道 A 探针叶 | W-VERIFY-1/G-7/F-2/rename/>4KB/crc32c/C-AD-16 + 1e5 + F40 | `ses_e20424d45ffeSUaiqfdBA0C7QK`（GL-C 逐字捕获） | `impl/probe/LEAF3_REPORT.md` | 已完成（F40 8/8 PASS；W-VERIFY 41；1e5 2.126s） |
| Leaf-4 | 独立核验叶 | 独立 harness 复跑 + 代码事实 | `ses_e203ba6a6ffePSLPSCgWOH41ta`（GL-C 逐字捕获） | `impl/verify/VERIFY_WP08.md` | 已完成（独立；W-VERIFY-1/G-7/F-2 PASS；C-AD-14 BLOCKED；8 态 PARTIAL） |

**依赖**：Leaf-1/Leaf-2（不同文件，可并行）→ Leaf-3 → Leaf-4。

---

## 7. 残差 / 待整合（带去向）

| ID | 残差 | 去向 |
|---|---|---|
| W-VERIFY-1 | 本轮修复 + 红先证 + 独立核验（并集 41 / 1e5 100000 / rowid 重算 root 一致）；**跨片 2PC / 跨库原子性**仍属 R4 | WP-08 root 对账（门内） |
| R4 | `router.db` ↔ `shard_n.db` 非原子 | WP-08 / 后续 |
| WP08-G7-STALE | G-7 已达成**非 ready**（`state=degraded` + `CUI-E-213`），但 `root_pointer.stale` 字段实测为 `null`（reason=`attach_gates_failed`）；如需该字段显式 stale 需 runtime 接线（GL-A 令牌） | 可选增强 / 主线程裁决 |
| WP08-WM | `last_cui_seq/root` 双投影对账 | **旧表述引文：依赖 WP-06（未做）** → 现行 **已落地 + 独立核验**（见文末同步） |
| WP08-FS | fs 退役开关 | **旧表述引文：未改/需令牌** → 现行 **已做（`CUI-E-506` + `FS_RETIRED`）**（见文末同步） |
| WP08-CAD14 | 对账让路四指标 | **旧表述引文：`BLOCKED(pending_WP06)`（历史）** → 现行 **PASS（产品 I/O；CPU-spin 2.06–2.64 残差）**（见文末 2026-11-16 同步） |
| WP08-CAD16 | healthz O(1) PASS（ratio 1.023）；8 态仅 FRESH/STALE/DEGRADED/UNKNOWN 有 producer，其余 4 态无来源 | PARTIAL；待 WP-05/06 来源 |

> **2026-11-16 同步（不覆盖本文历史口径）**：
> - 上表 `WP08-WM` / `WP08-CAD14` / `WP08-FS` 的 **pending/未做已由后续接线轮解除**：WM 双投影一致（`WM_CAD14_ROUND.md §1/§2`）；C-AD-14 = **PASS（产品 I/O，人类 2026-11-15 裁决；CPU-spin 2.06–2.64 残差）**；fs 退役 = `CUI-E-506` + `FS_RETIRED`（`WP08_GC_RETENTION_FS.md §3`）。
> - 仍保留：`WP08-G7-STALE`（`root_pointer.stale` 仍 `null`）、`WP08-CAD16` **PARTIAL（4/8 producer）**、GC keep-roots 待人类接受、`R4` 跨片 2PC。
> - §3 写面的 `runtime.py` / `tree.py` / `nodes.py` / `cui/adapters/fs/**` 已由**后续令牌轮**写入（`GL_C_WP08_WIRING_ADDENDUM.md` §1 / `B_HOM_01_WIRING.md` / `P0_THREE_RED.md`）；本节禁止清单仅为**首轮基线**。
