# GN-004 独立审查 · WP-07 C-AD-19 R3（顺序两实例 + 锁关闭反事实）

- 日期：2026-11-16
- 审查角色：GN-004 独立审查（无知之幕；非实现者、非探针作者、非组 lead）
- 触发类型：关键检查点 / 交付前重审（T3 口径：对照计划基线 + C-AD-19 证据终检；延续 R1/R2 观察项）
- 仪器判定（O1）：审查对象 = **C-AD-19 的执行产物与证据链**（WP-07 组包 + cad19 测试叶/独立核验叶 + 变更档）；四锚（spec/topology/tasks/checklist）仅作**基线**读取，不属「审查 eureka spec 规划本身」→ **不加载** `G3-gn004-eurekaspec-review`（与 R2 同口径）。
- 写面：仅 `test_reports/f37/drift/anchor-discovery/gn004/WP07_R3/**`；**未修改产品、`tests/**`、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`**（产品哈希前后一致，见 §2.2）。
- 价值方向（P0/SC-1）：人类裁决 = 「C-AD-19 = **顺序两实例 + 锁关闭反事实**；空库 40 / seed 41；关锁旧覆盖 21 RED；开锁 reload 40/41；第二写者 busy；**不承诺真实并发多写者**」。审查全程以此作方向罗盘——**未见方向漂移**，亦未见以低成本最低合规替代真实变化。

---

## 0. 结论（先行）

**警示放行（CAUTION-PASS）／HARD = 0／SOFT_BLOCK = 0。**

- **证据链技术面可采信（限 C-AD-19 定义范围）**：数值矩阵、root/行真值、busy、F40 六值、独立核验一致、产品未改，均有实体证据；我方另用 F40 唯一入口对当前产品复跑 GREEN_EMPTY/RED_OLD 两案，**40 / 21（rows 41）与 root 逐字复现**。
- **判据非恒真是真的**：同构造仅 reload 开关不同 → 21 vs 41；root 由 peaks 右折叠而来（非 leaf_count 派生），因此 root 相等不是与叶数恒等的同义反复。
- **但 C-AD-19 不得据此判「已闭合」**：四锚注册**不齐**（spec §13.5 / topology §10.5-§10.6 **无 C-AD-19**），而 checklist 行已写「PASS」且无 GN-004/人类限定；注册文本存在**悬空证据名**与**缺 RED 前置**两处不可直接执行点。→ O-R3-1..O-R3-6。
- **未发现假闭合、未发现自审替代**：测试叶明确「PASS=适配器用例状态、≠产品验收」；独立核验叶 `product_pass_fail=NOT_JUDGED_BY_LEAF_V`；GL-C **未自扮 GN-004**；我方另写 line-level 代码核对 + 复跑，与执行者主结论一致。

> 一句话可复述：**数字、root、busy、F40、独立一致都可采信；C-AD-19 作为判据已站得住，但注册文本与四锚传播未收口（悬空证据名 / 缺 both-open 前置 / spec-topology 未补 / checklist 提前 PASS），因此只能警示放行，不能写闭合。**

---

## 1. 审查对象与读取实体

### 1.1 审查对象

- C-AD-19（WP-07/08 · W-VERIFY-1）的**验证结果 + 注册建议 + 台账 + 证据**：
  `landing/GL_C/WP07/{C_AD_19_RESULT.md, C_AD_19_REGISTRATION.md, ledger.json, LOCK_ROUND.md}` + `impl/wp07/cad19/**`
- 配套组包（基线/一致性）：`landing/GL_C/WP07/{RESULTS.md, GL_C_WP07_CLOSEOUT.md, WP07_OBSERVATIONS_DISPOSITION.md, GL_C_WP07_LOCK_ADDENDUM.md, GL_C_WP07_GROUP_CONTRACT.md}`
- 变更档：`.trae/documents/20261115_模块14_CAD19_验证与注册.md`
- 四锚（基线）：`.trae/specs/f37-anchor-discovery/{checklist.md, tasks.md, spec.md §13.5, topology.md §10.5/§10.6, note.md}`
- 产品只读：`modules/模块0_核适配层/u0_anchor_index.py`、`modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py`

### 1.2 独立读取实体（原文，非摘要；文件 → 读取内容）

| 文件 | 读取内容 |
|---|---|
| `C_AD_19_RESULT.md` | 全 57 行 |
| `C_AD_19_REGISTRATION.md` | 全 37 行 |
| `ledger.json` | 全 104 行 |
| `LOCK_ROUND.md` | 全 55 行 |
| `RESULTS.md` / `GL_C_WP07_CLOSEOUT.md` / `WP07_OBSERVATIONS_DISPOSITION.md` / `GL_C_WP07_LOCK_ADDENDUM.md` / `GL_C_WP07_GROUP_CONTRACT.md` | 全 74 / 96 / 24 / 42 / 133 行 |
| `.trae/documents/20261115_模块14_CAD19_验证与注册.md` | 全 57 行（frontmatter `status: 已完成`） |
| `impl/wp07/cad19/probe_cad19.py` | 全 945 行（逐 case + red_first + 自检 + 墙 + main） |
| `impl/wp07/cad19/LEAF_T_REPORT.md` / `verify/VERIFY_CAD19.md` | 全 133 / 171 行 |
| `impl/wp07/cad19/verify/independent_cad19.py` | L285–624（GREEN / RED / CONTROL / BUSY 构造）+ 结构 grep（import/def/端点） |
| `impl/wp07/cad19/results_{GREEN_EMPTY,GREEN_SEED,RED_OLD,CONTROL_RELOAD,BUSY,SCALE_1E4}.json` | 全量 |
| `impl/wp07/cad19/verify/independent_result.json` | 全量（含 roots / codefacts / dt3 / 产品哈希） |
| `impl/wp07/cad19/evidence_f40/run_all_final/{summary.json,adapter.log}`；`GREEN_EMPTY/RED_OLD/SCALE_1E4` 的 `result.json`/`time_wall.json`/`orphans.json` | 全量 |
| `impl/wp07/cad19/verify/evidence/matrix/summary.json` | 全量（PASS=6） |
| `gn004/WP07/GN004_WP07_REVIEW.md`（R1，经 R2/处置文件引用核对）与 `gn004/WP07_R2/GN004_WP07_R2_REVIEW.md` | R2 全 296 行（前轮基线；本次承其 O-R2-1..7） |
| 四锚 | `checklist.md` L1–104（含 C-AD-15 L46 / C-AD-19 L49 / §0 规则）；`tasks.md` L45–89、L120–254（WP-07 L62、§2.10–§2.14）；`spec.md` §13.5 L470–488；`note.md` L300–336；`topology.md` C-AD 段（grep 全库 `C-AD-19`） |
| 产品代码 | `u0_anchor_index.py`：L90–169（`_WriterFileLock`）、L393–522（`IncrementalMMR`/`_fold_peaks`）、L578–587（`_global_root`）、L919–1147（构造取锁/`_write_txn`/`_open_shard` 载入 peaks/`close`）、L1270–1320（`_reload_mmr`/`_persist_peaks`）、L1517–1636（`_flush_shard`/`delete`/`apply_changes` 头）、L1805–1822（`rows`/`root_hash`）；`storage.py`：L53/L84–87（`_DEFAULT_DURABLE_MODE="durable"`）、L143–198（`_WriterFileLock`）、L290–412（取锁/`open`/`close`）、L438–479（`_begin` BEGIN IMMEDIATE） |

### 1.3 我方独立复跑（新增证据，非采信执行者）

- 探针副本：`gn004/WP07_R3/probe_copy/probe_cad19_gn004r3.py`（逐字复制；**仅副本运行，未写 `impl/`**）
- 入口：唯一入口 `test_reports/_harness/test_entry_adapter.py`（`--approved-overrun --approval-ref "GN004-WP07-R3-review"`；`no_window=true`）
- 运行：`run_id=20261116T043821Z_26600`，`counts={PASS:2,FAIL:0,BLOCKED:0,UNDECIDABLE:0,STALL:0,TIMEOUT:0}`，`exit=0`，`wall_actual_total=1.092s`，`avail_mb=11878.5`，`orphans=[]`
- 证据：`gn004/WP07_R3/evidence_recheck/**`（九件套）
- 结果：`GREEN_EMPTY leaf=40 / rows=40 / root=sha256:2cc93339…f02900`；`RED_OLD leaf=21 / rows=41 / tail_delta=20 / root 不适用`。**与执行者数字、root 逐字相同。**
- 另观测：同一适配器在**未带 `--approved-overrun`** 时直接 `BLOCKED(approval_required)` 且 **0 spawn**（`run_id=20261116T043812Z_25408`）——入口审批门确实生效，不是纸面。

---

## 2. 核心证据（逐项对 13 条件）

### 2.1 数值矩阵（HC-1 目的闭合 / EC-3 独立评测）

| case | 期望 | 执行者 `results_*.json` | Leaf-V `independent_result.json` | 我方复跑 | 判定 |
|---|---|---|---|---|---|
| GREEN_EMPTY | 40 / rows 40 | 40 / 40 / api 40 | 40 / 40 / api 40 | **40 / 40 / root f02900** | 一致 |
| GREEN_SEED | 41 / rows 41 | 41 / 41 / api 41 | 41 / 41 / api 41 | 未复跑（数值与独立核验一致） | 一致 |
| RED_OLD | 21 / rows 41 | 21 / 41 / delta 20 | 21 / 41 / api 41 / delta 20 | **21 / 41 / delta 20** | 一致 |
| CONTROL_RELOAD | 41 | 41 / 41 / delta 40 | 41 / 41 / api 41 / delta 40 | 未复跑 | 一致 |
| BUSY | `IDX-E-BUSY` / `CUI-E-206` | 同 | 同 | 未复跑（代码+证据核对，见 §2.4） | 一致 |
| SCALE_1E4 | 10000 / 10001 | 10000 / 10001（8 片逐片叶=行） | 10000 / 10001（逐片叶=行） | 未复跑 | 一致 |

- **真值取法成立**：`raw_leaf_sum` / `raw_live_rows` 直接 `sqlite3.connect` 读 `mmr_state.leaf_count` 与 `COUNT(*) FROM anchors WHERE deleted=0`，**不经 Index API**（`probe_cad19.py:213-248`；独立叶 `independent_cad19.py:205-239` 同法但独立实现）。
- **不是自述复述**：测试叶与独立核验叶为不同会话（`ses_e1d824984ffefLzAYhh6wK6cgI` / `ses_e1d7ce633ffeLEaLJmVz2fBqCC`），独立 harness **不 import** `probe_cad19.py`（文件头声明 + 结构 grep 无 import + 自有 helper/断言）；Leaf-V 首次 CODEFACTS 器械假红（误命中 `MemoryIndex.delete`）已保留证据并另存 `meta2` 修正（`VERIFY_CAD19.md:131-135`）。

### 2.2 root / 行真值 / 产品未改（HC-1 / EC-3）

- **root 不是 leaf_count 的同义反复**：`IncrementalMMR.root()` = 对 peaks 的 RFC6962 右折叠（`u0_anchor_index.py:496-518`），`ShardedIndex.root_hash()` 取 `_global_root(peaks roots)`（L1816-1818、L580-586）；`_open_shard` 打开时从 `mmr_state(leaf_count, peaks)` 恢复（L1104-1130）。⇒ GREEN 的「持久重开 root == 单实例同序 replay」检验的是 **peaks 合并结构**；若第二实例以陈旧 peaks 覆盖，root 必不等。执行者与独立叶两处 root 均 `sha256:2cc93339…f02900` / `sha256:8c0e97d2…b9253c`，逐字相同。
- **行真值三层**：GREEN raw `deleted=0` 计数 == `rows()` == 期望（40 / 41）；RED 叶 21 与行 41 的**分歧本身**就是「旧覆盖、行不丢」的直接证据（`results_RED_OLD.json`）。
- **产品未被本变更修改**：我方现读 `u0_anchor_index.py` sha256 `01EB97F8…1AC257` / 80493B、`storage.py` sha256 `A6E82162…903C04` / 47472B，与 `independent_result.product_unchanged`（before==now，mtime_ns 一致）**逐字相同**。
- **代码事实独立核对**（非采信 `CODEFACTS`）：`_WriterFileLock` index:125 / storage:143；`_acquire_writer_lock` index:975 / storage:296；`IDX_E_BUSY` :96；`CUI-E-206` 字面 :297/:304/:330/:449/:472；`_reload_mmr` :1275；`_flush_shard` 内调用 :1544；`delete` 内调用 :1606；storage `BEGIN IMMEDIATE` :445。**与独立叶 codefacts 全同。**

### 2.3 判据非恒真（P4 闭合信号预定义 / HC-1）

- RED 与 CONTROL **共用同一 helper** `_seeded_then_two_open(..., reload_off=…)`（`probe_cad19.py:472-547`；独立叶 `_seed_then_lockoff_two_open(..., reload_on=…)`），同 seed、同 A20/B20、同「A/B 先 open 后写」、同 lock-off，**唯一差异 = reload 开关** → **21 vs 41**。这是「非恒真」的承重证据，不是对观察值的无效自证。
- 各 case 另有「故意断错必抛 `AssertionError`」的红先证（`red_first` 全命中；`_expect_assertion_error` :152-158）。
- **关键构造前提在代码里成立**：B 在 A 写之前 open（`a = open_index(...); b = open_index(...)` 后才 `a.apply_changes` / `b.apply_changes`，:511-519）；RED 的 A/B `_writer_lock` 均为 `_NoopLock` 且 `reload_off=true`，CONTROL 的 `_reload_mmr is saved_reload`（:507-510）。
- **语义精度提示（O-R3-4）**：锁开启时 B 在 A close 后才 open，`_open_shard` 已载入 A 的 committed tail（L1104-1130），故 GREEN 40/41 **即使没有 `_reload_mmr` 也会成立**；真正钉住 WP-08 reload 修复的是 **RED↔CONTROL 对照**。结论文本若只写「开锁 + reload ⇒ 40/41」会把承重归因给 GREEN。

### 2.4 busy + legacy 反事实隔离（HC-1 / EC-2 / EC-3 / EC-5）

- index：构造即取 `<data_dir>/.writer.lock` 排他 OS 锁（`u0_anchor_index.py:937-940`、`975-982`），第二实例 `IDX-E-BUSY`；证据 `results_BUSY.json` 精确码命中，且释放后重开成功（未 wedge）。
- storage：可写 open 先取 `<db>.writer.lock`（`storage.py:331-332`），第二可写 open `CUI-E-206`；`read_only=True` 不取锁（:336-338）。**默认 durable 下锁在 connect/BEGIN IMMEDIATE 之前取**（:332 先于 :339-390），所以第二写者同样是锁导致的 `CUI-E-206`；`DT3` 实验仅证明「把锁打 Noop 后，durable 的长 BEGIN IMMEDIATE 会以 DB 级 busy 污染反事实」，故用 `legacy` 隔离——**方法正确且如实登记**（`independent_result.dt3`：`durable_second_open_polluted=true / legacy_second_open_ok=true`）。
- 边界：advisory OS 锁只约束协作写者；裸 sqlite 客户端不受约束（设计边界，R2 已登记）。

### 2.5 F40 六值 / 墙 / 清理（EC-2 / EC-3）

- `run_all_final/summary.json`：`run_id=20261116T035833Z_13116`，`PASS=6 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`，`exit_code=0`，`wall_actual_total=4.232s`；每案 `wall_violation=false`，`orphans=[]`，`no_window=true`，`avail≥16.6GB`，child RSS ≤57.8MB。
- 九件套齐全（`result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans`）；路径为**绝对且存在**（`result.json.argv` 指向 `test_reports/.../impl/wp07/cad19/probe_cad19.py`，已核存在）——R2 O-R2-6 的根 `landing` 漂移在 **cad19 证据**中未复现。
- 代码级墙：探针 `Abort`（120s + 30s stall + 线程 watchdog，:86-130）；适配器外层 120/300/30/30。
- **证据目录复用**：`evidence_f40/{CASE}` 为固定目录，`BUSY/` 首次失败 trace 已被覆盖；`run_all_final/**` 为最终权威，且 Leaf-V 独立目录保留首败（`meta`）。属流程残差，已如实登记（`LEAF_T_REPORT.md:110-113`；`VERIFY_CAD19.md:96-99`）。

### 2.6 是否假闭合 / 自审替代（SC-3 / EC-3 / EC-5）

- Leaf-T：`PASS = F40 适配器用例状态 ≠ 产品验收 ≠ C-AD-19 闭合`（`LEAF_T_REPORT.md §0`）；`§8` 明示不承诺真实并发多写者、R4 残差、未做独立盲复算。
- Leaf-V：`product_pass_fail = NOT_JUDGED_BY_LEAF_V`；只写「数字可复现 / 一致 / RED 非恒真 / UNDECIDABLE」；主动保留自身首次器械假红证据。
- GL-C：`C_AD_19_RESULT.md` 性质为测试/证据；`CLOSEOUT §0/§3` 与 `ledger.verdict` 明示「不宣称整体闭合，待主线程/GN-004/人类」，未自扮 GN-004。
- **未发现伪造/掩盖**；发现的是**注册与状态传播缺陷**（§3 观察项），不是证据缺失。

### 2.7 范围边界与不承诺（EC-5 / SC-3）

- 「不承诺真实并发多写者」在 `C_AD_19_RESULT §5`、`C_AD_19_REGISTRATION §5`、checklist C-AD-19 行、`ledger.cad19_round.criterion` 均有明文。
- R4（`router.db`↔`shard_n.db` 无跨库 2PC）在结果/注册/ledger 均登记为残差。
- 1e4 用 `shards=8`；1e6/production 未跑（明示）。

---

## 3. 观察项（须修正，不打断；附条件映射）

| ID | 观察项 | 条件 | 实体证据 | 须做 |
|---|---|---|---|---|
| **O-R3-1** | **注册/checklist 证据指针悬空**：`C_AD_19_REGISTRATION §1/§3` 写证据 `two_instance_40_41.json`，`impl/wp07/cad19/two_instance_40_41.json`；全 `test_reports/f37` **不存在**该文件（glob=0）。checklist C-AD-19 的「独立证据」列只写「WP-07/08 两实例+锁关闭」，不是可解析路径。 | EC-3，HC-1，SC-3 | `C_AD_19_REGISTRATION.md:15/25`；`Get-ChildItem -Recurse -Filter *two_instance*` 空；实际证据 = `impl/wp07/cad19/results_*.json` + `evidence_f40/run_all_final/**` + `verify/**` | 注册前改为**真实存在**的绝对/可解析路径；checklist 证据列补路径 |
| **O-R3-2** | **RED 构造前置未进注册文本**：注册只写「锁关闭 + reload 关闭（seed 1）⇒ 21」，**未写「A/B 均先 open 后再写」**。代码事实：`_open_shard` 打开即载入 committed tail（`u0_anchor_index.py:1104-1130`）；若 B 在 A 写后才 open，即使 reload off 也会是 41。照注册文本字面重实现，可能复现不出 21。 | HC-2，SC-2，SC-3 | `C_AD_19_REGISTRATION.md:12`；变更档 §二（写了 both-open，但四锚未写）；`probe_cad19.py:511-519`；产品 L1104-1130 | 把「A/B 先 open 后写」「seed=1」「空库=40」写入判据正文与 checklist 行 |
| **O-R3-3** | **四锚注册不齐 + checklist 提前 PASS**：checklist L49 已写「**PASS（…）**」（主线程 12:29 写入，本 R3 之前），**无 GN-004/人类限定**；同一时刻 tasks L62 写「GN-004 R3 待审/人类 [V]」、note L327 写「待 GN-004 R3/人类」。`spec.md §13.5` **无 C-AD-19 行**；`topology.md §10.5/§10.6` **无 C-AD-19**。checklist §0.1「不得预填 PASS」、spec §488「本四锚本身不产生任何 PASS」。 | HC-3，SC-3，EC-6 | `checklist.md:49`、`tasks.md:62`、`note.md:327`；`spec.md:470-488`（止于 C-AD-18）；`topology.md` grep `C-AD-19` = 0；文件 mtime checklist/tasks/note = 11-16 12:29，spec/topology = 11-13 未动 | 主线程补 spec §13.5 + topology §10.5/§10.6；checklist 状态改为「证据 PASS；GN-004 R3 + 人类 [V] 待」；**未补齐前不得写 C-AD-19/WP-07 已闭合** |
| **O-R3-4** | **GREEN 承重语义需澄清**：锁开启 + 顺序 open 时，B 在 open 已载入 A 的 tail；GREEN 40/41 不依赖 `_reload_mmr`。WP-08 修复的承重证据是 **RED↔CONTROL（仅 reload 开关）**。现文本「开锁 + reload ⇒ 40/41」易把承重归给 GREEN。 | HC-1，P4 | §2.3；`u0_anchor_index.py:1104-1130`、`:1544`；`RESULTS/C_AD_19_RESULT §1` 表 | 文本写明：GREEN 证明「顺序 open + committed-tail 读取」；RED/CONTROL 证明「reload merge」；不得以 GREEN 单独宣称 reload 已验 |
| **O-R3-5** | **组包状态文档仍互相矛盾**：`ledger.json` 的 `verdict` 仍「限 C-AD-15 范围」、`residuals` 仍列 `W-VERIFY-1 open`（旧文「WP-08 前不得宣称」）；`RESULTS.md §4` 仍无条件「无静默丢写 ✅」；`CLOSEOUT §0` 仍「限 C-AD-15」。与新增 `cad19_round`（reload 已验证、C-AD-19 证据已落）并存。 | HC-3，SC-3，EC-6 | `ledger.json:32/76`；`RESULTS.md:59`；`CLOSEOUT.md:13`；`ledger.json:7-19` | 给上述位置加「C-AD-19 轮 / WP-08 单片修复」限定；`W-VERIFY-1` 改为「单片已修；多写者全局 root 不承诺」；不得保留两套说法 |
| **O-R3-6** | **读侧/顺序前提未写**（R2 O-R2-4 承继）：`ShardedIndex.__init__` 即取写锁（:937-940），**第二个 ShardedIndex（含只读用途）也 `IDX-E-BUSY`**。C-AD-19「顺序两实例」实质要求 **A close 后 B 才 open**；`LOCK_ADDENDUM §1` 读侧只写「—（MemoryIndex 不锁）」。 | EC-2，HC-3 | `u0_anchor_index.py:937-940`；`GL_C_WP07_LOCK_ADDENDUM.md:13`；`results_BUSY.json` | 判据/契约明示：A 必须 close 后 B 才可 open；并发 index 读者不承诺（或被写锁排除） |

> 附 R2 遗留（非本轮对象，但影响注册一致性）：`spec.md §13.5` C-AD-15 仍是「`accepted==applied+explicitly_rejected`」旧恒真式；`LOCK_ADDENDUM:21`（绝对值）与 `LOCK_ROUND:45`（增量）对 `generation` 的「独立真值」表述未统一（O-R2-1/O-R2-3/O-R2-5 未全收）。

---

## 4. 结论等级

**警示放行（CAUTION-PASS）。**

- **HARD 阻断 = 0**：强制结构（结果/注册/台账/证据/独立核验）存在且实体可读；无确认的假闭合；未绕过预定义闭合信号（raw sqlite 真值 + F40 + 独立 harness 均使用）。
- **SOFT_BLOCK = 0**：
  - SB-A 方向偏离：**未触发**——始终在「顺序两实例 + 锁关闭反事实 + 不承诺多写者」轨道；
  - SB-B 假闭合证据：**未触发**——声称的实体文件存在且非空，测试输出与声明一致；悬空证据名是**注册文本缺陷**，承重证据本身存在（O-R3-1）；
  - SB-C 批量模板化：**未触发**——无 `[V]` 模板化确认记录。
- 三值：**证据层 = 已闭合（限 C-AD-19 定义范围）；注册/状态传递 = 未闭合；真实并发多写者 / 1e6 / delete 路径 = 未覆盖（不可判定，且已明示不承诺）**。

---

## 5. 未独立验证项（不得伪装为已证伪）

1. **产品两文件未逐行通读**：`u0_anchor_index.py` 220–899、1148–1274、1320–1516、1637–1804、1823–1975 与 `storage.py` 215–289、480–1180 未逐行读；结论仅覆盖锁 / 事务 / MMR / root / open-close 区段。
2. **六案未全部由我方重跑**：仅复跑 GREEN_EMPTY / RED_OLD（复现 40 / 21 与 f02900）。GREEN_SEED/CONTROL/BUSY/SCALE 的数字来自执行者与 Leaf-V 的结构化证据（已逐文件核对），未由我重新执行。
3. **我方复跑复用执行者探针副本**：属**可复现性**验证，不是独立 oracle；独立 oracle 面由 Leaf-V 另写 harness + 我方 line-level 代码阅读承担。
4. **root 仅验证「与单实例同序 replay 等价」**：replay 由同一产品 `IncrementalMMR` 计算；若 `_fold_peaks`/`_global_root` 有系统性错误，两侧会同错。未用外部 Merkle/RFC6962 参考实现对拍。
5. **delete / 软删 / 多片 root 的两实例路径未覆盖**：C-AD-19 仅 insert-only、canonical `shards=1`（1e4 用 8 片但只断言叶=行，不断言 root）；`delete` 内 `_reload_mmr`（:1606）未被两实例 case 覆盖。
6. **真实并发多写者 / 跨进程 / 跨库 2PC（R4）**：未测，且判据明确不承诺（不可判定，不是「绿」）。
7. **1e5 / 1e6 / production**：未跑（执行者与我都未跑）。
8. **SMB/NFS 网络盘锁语义**：未测（承 R2）。
9. **`BUSY/` 首次失败 trace 已被覆盖**：无法独立回看该次失败；仅能以 `run_all_final` + Leaf-V 的 `meta`（首败保留）互证。
10. **前轮 WP-07 实施/锁轮报告（LEAF1/LEAF2/VERIFY_WP07/VERIFY_LOCK）**：本轮未重审其内部断言；以 R2 结论 + 本次 spot-check 为基线。

---

## 6. 后续动作

**对 GL-C（文本修正，不改产品）**

1. **O-R3-1**：把注册/checklist 的证据名改为真实存在的路径（`impl/wp07/cad19/results_*.json`、`evidence_f40/run_all_final/**`、`verify/independent_result.json`）。
2. **O-R3-2**：在判据正文补「seed=1；空库=40；RED = 锁关 + reload 关 + **A/B 均先 open 后写**」。
3. **O-R3-4**：写明 GREEN 与 RED/CONTROL 各自的承重面（GREEN ≠ reload 单独验证）。
4. **O-R3-5**：统一 ledger / RESULTS / CLOSEOUT 的状态（W-VERIFY-1 = 单片已修；多写者全局 root 不承诺；C-AD-19 ≠ WP-07 整体闭合）。
5. **O-R3-6**：在 addendum/注册文本明示「A close 后 B 才 open；并发 `ShardedIndex` 读者被 `IDX-E-BUSY` 排除」。

**对主线程**

6. **O-R3-3（必须）**：补 `spec.md §13.5` 与 `topology.md §10.5/§10.6` 的 C-AD-19 条目；把 checklist L49 的状态改为「证据 PASS；GN-004 R3 已完成（CAUTION-PASS）+ 人类 [V] 待」；**在四锚同步与人类 [V] 之前，不得写 C-AD-19 / WP-07 已闭合**。
7. 更正 `checklist.md §0.1` 与实际「PASS 行」的口径（或给 PASS 加「证据级」限定），避免下一读者按字面判定闭合。

**对人类（价值判断 / 验收）**

8. 可采信：**C-AD-19 的数值矩阵（空库 40 / seed 41 / RED 21 / CONTROL 41 / busy / 1e4 10000-10001）、root 等价、行真值、F40 6/6、独立一致、产品未改**。
9. 不可据此宣称：**真实并发多写者下的 root/MMR 安全**、**跨片 2PC（R4）**、**C-AD-19 已闭合**（四锚尚未收口）。
10. 需裁决：C-AD-19 的注册口径是否接受为「顺序两实例 + 锁关闭反事实」这一范围（与单写者裁决一致）；接受后仍需人类 [V]。

**复审**：完成 O-R3-1..O-R3-6 的**文本/注册**修正后，仅需对注册文本与四锚补行做一次窄复审（无需重跑全部证据）；若产品有任何改动，则须按本文件 §1.3 重新取证。

---

## 7. 条件映射汇总

| 条件 | 本次对应 |
|---|---|
| HC-1 目的闭合 | 40/41/21/10000/10001 + busy 均与判据对上；但 GREEN 承重语义需澄清（O-R3-4）；注册证据名悬空（O-R3-1） |
| HC-2 检查点分解 | 六 case 分解正确（绿色/红色/对照/忙/规模）；RED 前置未进注册（O-R3-2）；spec/topology 未分解进判据（O-R3-3） |
| HC-3 状态传递 | checklist PASS 与 tasks/note「待 R3/人类」不一致；spec/topology 缺行；ledger/RESULTS/CLOSEOUT 旧态（O-R3-3/O-R3-5/O-R3-6） |
| SC-1 价值闭合 | 方向未漂移；与人类裁决一致 |
| SC-2 顺序约束 | lock→reload 的依赖关系正确；RED 的 both-open 顺序是复现前提（O-R3-2） |
| SC-3 未闭合标记 | 多写者/R4/1e6 显式未承诺；但 checklist 的 PASS 未带限定（O-R3-3） |
| EC-1 恢复回滚 | 纯测试/证据，删除探针即可回滚；无产品回退 |
| EC-2 隔离边界 | 锁只约束协作写者；`ShardedIndex` 读者也被排除（O-R3-6）；R4 已登记 |
| EC-3 独立评测 | 独立叶另写 harness + raw sqlite 真值 + 我方复跑；但证据指针悬空（O-R3-1） |
| EC-4 指令遵循补偿 | 未改 WAL/NORMAL/public schema；测试内 monkeypatch 仅反事实且 finally 恢复（我方 verify 自检 `monkeypatch_restored=true`） |
| EC-5 能力缺失升级 | 未跑项（真实多写者/1e6/delete）均明示；未把 R4 写成已解 |
| EC-6 机向人解释 | 结果文档可读；但注册/状态文档互相矛盾（O-R3-3/O-R3-5） |
| EC-7 机向人请示 | GL-C 不写 `.trae/specs`，交主线程；未自裁注册范围，正确 |

---

## 8. task_id（不伪造；逐字）

- 本审查会话自身的 `task_id`：**由拉起方从 `task` 工具返回结果逐字捕获**（GN-004 会话内不可自报；不伪造；本条按 `rules-7-a` 处理）。
- C-AD-19 被审查叶（由 GL-C 逐字登记，本次原文核对一致）：
  - 测试叶 Leaf-T：`ses_e1d824984ffefLzAYhh6wK6cgI`
  - 独立核验 Leaf-V：`ses_e1d7ce633ffeLEaLJmVz2fBqCC`
- 我方复跑：`run_id=20261116T043821Z_26600`（`gn004/WP07_R3/evidence_recheck/**`）；审批门反例：`run_id=20261116T043812Z_25408`（BLOCKED，0 spawn）。

---

## 9. 我方复算命令

```text
python D:\eureka_agent\test_reports\_harness\test_entry_adapter.py ^
  --script D:\eureka_agent\test_reports\f37\drift\anchor-discovery\gn004\WP07_R3\probe_copy\probe_cad19_gn004r3.py --script-arg=--case --script-arg=GREEN_EMPTY ^
  --script D:\eureka_agent\test_reports\f37\drift\anchor-discovery\gn004\WP07_R3\probe_copy\probe_cad19_gn004r3.py --script-arg=--case --script-arg=RED_OLD ^
  --case-id GREEN_EMPTY --case-id RED_OLD ^
  --case-timeout-s 120 --whole-timeout-s 300 ^
  --approved-overrun --approval-ref "GN004-WP07-R3-review" ^
  --cwd D:\eureka_agent ^
  --evidence-dir D:\eureka_agent\test_reports\f37\drift\anchor-discovery\gn004\WP07_R3\evidence_recheck
```

预期：`counts={PASS:2,...}`，GREEN_EMPTY `leaf=40/rows=40/root=sha256:2cc93339…f02900`；RED_OLD `leaf=21/rows=41`。
