# 3-03 后端残差（8态 / G-7 / GC / R4 · STATIC）真实当前状态 · 只读核验

> **角色**：面-E 只读核验叶（G0 元纪律已显式召回：`G0-zero-mask-meta-discipline-ritual` / 别名 Zero·lelouch·suzaku；本叶不再向下委派）。
> **性质**：只读核验。**未改任何核心代码 / 测试 / 契约**；未碰 f38 文件（`cui_contract.py`/`cui_validation.py`/`cui_sigma.py`/`wp1_*`）、`.eureka/specs/**`、`public/**`。唯一写 = 本文件。
> **环境红线**：未开核/桥/dev/electron/vite、未连端口、未采样、未长跑、未与 f38 在飞进程（24814/24815）交互。仅只读跑 4 个模块14/CUI 单测文件（单文件 ≤4s）。
> **时间**：2026-11-26。**写面归属**：`test_reports/f702/f/_recon/`（面-E 写面独立子目录，与在飞 `residual/laneA|laneB` 文件级隔离）。

---

## 一、判据来源与口径

3-03 的判据原文 = `f37-anchor-discovery/tasks.md` WP-08 残余行「8态/G-7/GC/R4」+「通道 B 全 UI 后置」：

| 来源 | 原文摘录（证据指针） |
|---|---|
| `f37-anchor-discovery/tasks.md:358` | `| WP-08 | P0 当前码 20/0/1 … | A-B07；8态/G-7/GC/R4 |` |
| `f37-anchor-discovery/tasks.md:310` | WP-08 状态列：「P0 20/0/1；MDLT PASS；BLK-9 PASS；**整体未闭合（8态 / G-7 stale / GC / R4）**」 |
| `f37-anchor-discovery/tasks.md:343`（R-10） | G-7：「registry 缺失 + ROOT 篡改时 journal 重建 head 仍 ready；journal 帧尚无 `checkpoint_digest`，ROOT↔journal 交叉校验归 WP-08；**未注入验证，不得宣称该组合 fail-closed**」 |
| `f37-anchor-discovery/tasks.md:357`（§7） | WP-07：「C-AD-19 PASS；R4 / **不承诺真实多写者 / R4 2PC**」 |
| `f37-anchor-discovery/checklist.md:49`（C-AD-16） | 「LAND：PARTIAL（**4/8 producer**）；healthz O(1) PASS；INITIALIZING/DRAINING 等无内部 producer」 |
| `f37-anchor-discovery/checklist.md:52`（C-AD-18） | 「LAND：PASS（非 ready）；**`root_pointer.stale=null` 残差**」 |
| `f37-anchor-discovery/checklist.md:51`（C-AD-19） | 「PASS（判据；GN-004 R4 CAUTION-PASS；待人类 [V]）」「**R4 跨片 2PC 残差**」 |

> **判读纪律**：本报告**不采信**上文「已修复 / P0 20/0/1 / MDLT PASS」自述，一律以「实代码 + 实单测 + 实文件存在性」复核后分档。无证据 = `当前不可判定`，不凑绿。

---

## 二、单测复跑结果（只读，实跑证据）

命令：`cd modules\模块14_崔判官系统; $env:PYTHONPATH=<模块根>; python -m pytest <file> -q`
（Python 3.13.5 / pytest 9.0.2；单文件均 ≤4s，远低于 ≤90s/≤120s 上限；无核/桥/端口）

| 单测文件 | 对应判据 | 结果 | 备注 |
|---|---|---|---|
| `tests/test_cui_freshness_lifecycle.py` | 8 态生命周期 | **46 passed in 0.20s** | 8 态转移 + tracker 全绿 |
| `tests/test_cui_sharding.py` | R4 / 分片冷启动 | **16 passed in 3.93s** | 分片读侧五值 + 发布，**无跨片 2PC 用例** |
| `tests/test_cui_root.py` | GC（mark-sweep）+ ROOT 树 | **39 passed, 16 subtests in 1.13s** | 含 `TestGC.gc_mark_sweep` 全套；CUI-E-213 用例为 Merkle proof，非 G-7 |
| `tests/test_cui_core.py` | retention 计划层 | **23 passed, 14 subtests in 0.17s** | 含 `RetentionTests`（keep_last_n_roots） |

> 附：`tests/test_cui_redteam.py`（RT-U-04 GC wrong-delete / missing-abort）、`test_cui_ursl_p1.py`/`test_cui_ursl_p0_repair.py`（retention）、`track_b/test_wp3_retention.py`（`gc_plan`）均为既有 GC/retention 覆盖（本次未复跑，体量较大；作为代码证据引用，标注「未复跑」）。

---

## 三、四判据 · 逐条四值表

### 3.1 8 态（CUI 变更源生命周期）

| 子层 | 四值 | 证据 | 还真缺什么 |
|---|---|---|---|
| **状态机 / 40 合法·16 非法迁移** | **已闭合** | `cui/core/freshness.py`：8 常量 `FRESH/STALE/DEGRADED/UNKNOWN/INITIALIZING/REBUILDING/QUARANTINED/DRAINING`（l.55-62）、`STATES`（l.66）、`TRANSITIONS` 表（l.71-78，逐态 6/6/4/6/5/6/3/4 = **40 条**）、`FreshnessTracker.transition/classify` + 各 handler；单测 `test_cui_freshness_lifecycle.py` **46 passed** | 无（状态/迁移层自洽） |
| **8 态「可观测生产覆盖」**（WP-08「8态」残差实指） | **未闭合** | `checklist.md:49` C-AD-16 = **PARTIAL（4/8 producer）**；「INITIALIZING/DRAINING 等无内部 producer」 | 缺 INITIALIZING/DRAINING/REBUILDING/QUARANTINED 的**内部 live producer**（真实运行驱动）；现仅能 annotate，UI/healthz 无法在真实路径观测全 8 态。**这是代码缺口，非测试缺口。** |

> 结论：8 态**状态机已闭合**；WP-08 的「8态」残差 = **可观测覆盖 4/8 未闭合**。

### 3.2 G-7（ROOT↔journal digest 交叉校验 / registry 缺失 + ROOT 篡改 → 非 ready）

| 子层 | 四值 | 证据 | 还真缺什么 |
|---|---|---|---|
| ROOT↔**registry/checkpoint** digest 校验 | **部分实现（已接线）** | `cui/api.py::_check_root_pointer`（l.503-538）：ROOT 不在任何 checkpoint digest 集 → `CUI-E-213`；旧代 ROOT → `_root_pointer_rollback="older_checkpoint"`（l.538） | — |
| registry+journal 双失 + ROOT 存活 → 非 ready | **部分实现（已接线）** | `_root_pointer_stale="checkpoint_registry_unresolved"`（api.py l.448/590/613/616）；`runtime._health_gates_ok`（l.899-907）读该标志或 `read_root()` 异常即降级 | 仅「双失」路径；journal 有 head 时走下一条 |
| ROOT↔**journal** digest 校验 | **未实现（fail-open 仍在）** | `_restore_publisher_from_journal`（api.py l.575-649）在 journal 有头时**直接重建 head 并 ready**，**不回校 ROOT vs journal digest**；`tasks.md:343` R-10：「journal 帧尚无 `checkpoint_digest`」 | ①journal 帧补 `checkpoint_digest`；②在 head-not-None 路径加 ROOT↔journal 校验 |
| sqlite `root_binding` 间接兜底 | **已实现但无测试** | `cui/adapters/sqlite/storage.py`：`root_binding` 表（l.218-221）、`_root_binding_digest`（l.767）、`_cross_check_root`（l.782-814，registry 空 + binding 存在时校验 ROOT，失配 → `CUI-E-213`）；默认存储 = `SqliteStorage`（`create_runtime` l.1649） | **零单测**：`grep root_binding/_root_pointer_stale/checkpoint_registry_unresolved/cross_check_root/registry-delete` 在全部 tests 中**零命中**；`test_cui_root`/`redteam` 的 CUI-E-213 均为 Merkle proof，非 G-7 |
| fs 适配器 G-7 | **未实现** | `cui/adapters/fs/storage.py` 无 `root_binding` / 无 ROOT↔digest 交叉校验（仅 32B 长度/ROOT.prev 回退） | fs 存储下 G-7 篡改仍 fail-open（若生产切 fs 则失守） |

> **判据**：**未闭合**。代码在 sqlite「ROOT↔registry」与「双失→stale」两路已接线，但 WP-08 主诉的「**registry 缺失 + ROOT 篡改 + journal 重建 head**」路径仍**无 journal 侧 digest 校验**（依赖 sqlite health-gate 间接兜底），且**全套 G-7 零单测**；文档亦明写「未注入验证，不得宣称 fail-closed」。doc 所称 `stale=null` 残差与「代码已设 stale 但仅在双失路径」存在 doc/code 漂移，需注意。

### 3.3 GC（root/retention 代际回收）

| 子层 | 四值 | 证据 | 还真缺什么 |
|---|---|---|---|
| mark-sweep（CAS 可达性）/ 保留策略 | **已闭合（STATIC 单测绿）** | `cui/root/tree.py::gc_mark_sweep`（l.2552，含 missing/decode/hash-mismatch abort）；`cui/core/retention.py`（`RetentionPolicy.keep_last_n_roots`、`RetentionScheduler`、`plan_retention`、`GitRetentionPolicy`）；单测 `test_cui_root.py`(TestGC) 39+16 绿、`test_cui_core.py`(RetentionTests) 23+14 绿；`test_cui_redteam.py` RT-U-04、`test_wp3_retention.py`/`test_wp3_cluster.py`（distributed GC）既有覆盖（未复跑） | — |
| **WP-08「代际回收」执行**（pack-chain 回收 / prev 代际回收） | **未闭合** | `cui/root/tree.py::compact_packs`（l.612，WP-08 pack-chain bounded retention）+ sharding prev 代际（`manifest.prev.json`+`shard.prev.db` 只读保留）**代码存在**，但 `grep compact_pack` 在全部 tests **零命中** | `compact_packs` 无单测；缺「旧代际实际被回收」端到端证据（现仅规划/边界层有据） |

> **判据**：保留/GC **计划与 mark-sweep 层已闭合**；WP-08「代际回收」残差 **未闭合**（pack-chain 回收无测试、无端到端证据）。

### 3.4 R4（跨片 2PC 残差）

| 子层 | 四值 | 证据 | 还真缺什么 |
|---|---|---|---|
| 顺序两实例 + 锁关闭反事实（C-AD-19） | **判据层 PASS（per doc，未复跑）** | `checklist.md:51`：「PASS（判据；GN-004 R4 CAUTION-PASS；待人类 [V]）」；`tasks.md:309` WP-07「C-AD-19 PASS；R4」 | 待人类 [V]（治理侧） |
| **跨片 2PC 协议** | **未实现（未闭合）** | `cui/core/sharding.py`：仅单分片原子发布（`shard.tmp→os.replace` → `manifest.tmp→os.replace` → 全局 manifest），`_busy` 单飞后台构建、prev 代际只读保留；`grep 2pc/two_phase/prepare/commit` **无任何跨片两阶段协议**（仅 sqlite `connection.commit()`）；单测 `test_cui_sharding.py` 16 绿但**无跨片 2PC 用例** | 跨片 2PC（prepare/commit）未实现；`tasks.md:357` 明写「**不承诺真实多写者 / R4 2PC**」 |

> **判据**：**未闭合**（跨片 2PC 未实现，明确为 scope 外残差；仅顺序两实例判据 PASS）。

---

## 四、后端 STATIC 是否可判为「已收口」

**结论：不可判为已收口。置信度：高（对「未收口」）；中（对 G-7 具体 fail-open 边界，因无测试且 fs 路径）。**

依据（按承重排序）：
1. **判据原文直判未闭合**：`tasks.md:310`/`tasks.md:358` WP-08 状态列明写「**整体未闭合（8态 / G-7 stale / GC / R4）**」；`tasks.md §3.3` 同口径。这是任务级约束锚点，非二手概括。
2. **四判据无一达到 WP-08 收口口径**：8 态（可观测 4/8）、G-7（journal 侧 digest 缺 + 零单测）、GC（pack 代际回收无测试）、R4（2PC 未实现）——全部未达。
3. **收口级实证缺失**：tasks.md 引用的 `landing/GL_C/WP08/**`（P0 20/0/1 / MDLT PASS / G-7 注入的证据目录）在 `modules/模块14_崔判官系统/` **不存在**（`Test-Path landing` = False；该目录下无 `landing/`）。即「LAND PASS」在仓内**无可复算证据**，仅 checklist 自述。
4. **部分子层确已绿**（不可抹杀）：8 态状态机、GC mark-sweep/retention、C-AD-19 顺序锁——这几层 STATIC 单测/代码自洽，属「已闭合子层」，但不等于 3-03 整体收口。

> 一句话：**8 态状态机与 GC mark-sweep/retention 是「真已闭合的子层」；8 态可观测覆盖、G-7、GC 代际回收、R4 跨片 2PC 是「真未闭合」；整体 STATIC 不能算收口。**

---

## 五、「全 UI(RB) 组」落点

**未定。** 资料仅称「**全 UI 组后置**」/「全 UI 后置」，**未给任何目录/载体落点**：
- `tasks.md:354`（WP-04）：「U1 stub/SSE 静态；全 UI 后置」；
- `tasks.md:360` / `note.md:360`：「通道 B | 最小 MDLT PASS | 全 UI 组后置」。

同族 `O1_3-03_semantic_recon.md` 亦标：「「全 UI 组」未定义（三次检索仅见『全 UI 组后置』，未给目录）」。建议把「通道 B 全 UI」与「8态/G-7/GC/R4 后端 STATIC」**拆成两个原子**分别收口（后端 STATIC 可纯后端收口，全 UI 需另定 UI 载体）。

---

## 六、若需改代码才能闭 → 清单（只列，不擅改）

> 一切改动需走 §4.5 变更流程（先写 `.trae/documents/` 变更档）+ 落在 `cui/core/**` 授权写面；涉及 `public/**`/`.eureka/**`/判据变更需 s0601 或人类裁决。本叶**未动**。

1. **G-7**：给 journal 帧补 `checkpoint_digest`；在 `api._restore_publisher_from_journal` 的 head-not-None 路径加 ROOT↔journal digest 校验；为 fs 适配器补 ROOT↔digest 兜底；补 G-7 单测（删 registry + 篡改 ROOT + journal 有头 → 期望非 ready/`CUI-E-213`/stale）。
2. **8 态**：为 INITIALIZING/DRAINING/REBUILDING/QUARANTINED 补内部 live producer（否则应走判据变更把 C-AD-16 明确降级为 annotate-only——那是判据变更，需人类裁定，不擅改）。
3. **GC**：为 `root/tree.py::compact_packs` 补单测 + 「旧代际被回收」端到端证据。
4. **R4**：实现跨片 2PC，或显式将「R4 跨片 2PC」定为 scope 外并通过人类裁决（不得静默当作闭合）。

---

## 七、诚实边界

- 本报告为 **STATIC（代码 + 单测复跑 + 文件存在性）** 结论；**未做 live/MDLT/注入验证**，故对 G-7 的「注入达非 ready」、R4 的真实并发、8 态的真实运行可观测性——**只能到「代码/单测口径」**，不能替代通道 B。
- 4 个复跑单测文件全绿仅证明**对应子层**，不能外推为 WP-08 整体通过。
- `test_cui_redteam.py` / `test_cui_ursl_*` / `track_b/test_wp3_*` 等 GC/retention 覆盖**未复跑**（体量较大），仅作代码证据引用并已标注。
- 无证据处一律记 `未闭合` / `当前不可判定`，**未凑绿**；`landing/` 目录缺失为事实，非推断。
