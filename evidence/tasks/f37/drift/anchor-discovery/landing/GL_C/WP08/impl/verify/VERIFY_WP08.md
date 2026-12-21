# GL-C · WP-08 · Leaf-4 独立核验报告

- 日期：2026-11-15
- 角色：**Leaf-4（独立核验叶）**；不采信实现叶/探针叶自述，只用**独立 harness** 复跑 + 读原文核对代码事实，不写收口结论
- 组契约：`landing/GL_C/WP08/GL_C_WP08_GROUP_CONTRACT.md`（§1 判据、§4 红先证、§5 时间墙）
- 变更档：`.trae/documents/20261115_模块14_WP08_对账边界.md`
- 四锚已读（原文，2026-11-15 23:05–23:15，F40 执行前）：`.trae/specs/f37-anchor-discovery/tasks.md §2 WP-08`、`topology.md §10.6`、`checklist.md C-AD-14/16/18`
- 召回：已加载 `G0-zero-mask-meta-discipline-ritual`（叶角色，读 `references/leaf.md`）；本叶结论只交 GL-C，不宣称 WP-08 闭合
- 独立 harness：`impl/verify/independent_wp08.py`（+ `impl/verify/wp08_writer.py`）；**未 import 复用** `impl/probe/**`、`impl/wverify1/**`、`impl/g7_f2/**` 的断言/oracle/helper；MMR（leaf digest / peak merge / RFC6962 fold / global root）与 CRC32C 均在本 harness 内独立实现

---

## 0. 结论先行

| 项 | 独立判定 | 依据（本叶实测） |
|---|---|---|
| **W-VERIFY-1** | **PASS** | 两真子进程各写 20：raw `mmr_state.leaf_count` 合计 **41**、行 **41**、ids 并集完整；逐 shard 从 **rowid 提交序**独立重算 peaks/root，与 persisted root/重开 root/单写者同序 replay **全部逐字一致**；RED（reload 关闭）**21** 且判据必红 |
| **G-7 / C-AD-18** | **PASS（字段口径见 §4.3）** | 注入（清空 `checkpoints` + 翻 ROOT 1B）后重开：**state=degraded 非 ready**、直接 `read_root()` 抛 **`CUI-E-213`**、`reasons=["attach_gates_failed"]`；RED（旧长度校验）**ready** 且必红；写回恢复 ready；G-1 旧代仍 ready + `rollback=older_checkpoint`；**registry 非空 + ROOT 篡改仍由 api PRE-F1 抛 `CUI-E-213`** |
| **F-2** | **PASS** | 删 CAS blob → `compat.verify` **ok=False / reason=missing_content / 逐条 flag=True**；兄弟路径仍 ok；旧 compat 同 report **ok=True**（必红）；写回恢复 ok |
| **rename** | **PASS** | path 变；`anchor_id/generation/body_hash/idempotency_key` 不变；RED 必红 |
| **>4KB** | **PASS** | 5120B → `oversize_blind` + `DEGRADED` + `policy=probe_miss` + `blind_spots=1` + `is_confirmed_empty=False`；RED 必红 |
| **crc32c** | **PASS** | 独立 CRC32C 复算：原始帧匹配/篡改帧不匹配；篡改落库；`replay_journal()` 抛 **`CUI-E-301`**；RED 必红 |
| **ROW_FIELDS / CAS / 软删** | **PASS** | ROW_FIELDS 恰好 10 字段投影；stale `expected_versions` → **`IDX-E-CONFLICT`**；软删默认关→物理删；开启后行保留 `deleted=1`、读隐藏 |
| **回归** | **PASS** | 32 + 9 + 7 + 10 + 10 = **68 tests OK**（F40 五案） |
| **1e5** | **PASS** | 100000 processed、persisted leaf_count/rows = **100000**、2.14s、root 与 rowid 重算一致；持重活锁 |
| **C-AD-14** | **BLOCKED(pending_WP06)** | WP-06 未返回（landing/GL_A/WP06 仅契约，Leaf-3 独立核验未启动）；四指标未测 |
| **C-AD-16 healthz** | **PASS** | 2000 次均值 **0.012342 ms/次**；200 vs 2000 文件（10×）median **0.011167 → 0.011424 ms**，ratio **1.023**、仍 ready |
| **C-AD-16 8 态** | **PARTIAL/UNDECIDABLE** | schema 枚举 8；内部字面量 producer 仅 FRESH/STALE/DEGRADED/UNKNOWN；REBUILDING/INITIALIZING/QUARANTINED/DRAINING 无来源。不硬凑 PASS |

**F40 六值（本叶 5 轮正式执行，全部走唯一入口）**：
- 有效轮：`PASS=14 / FAIL=0 / BLOCKED=0 / UNDECIDABLE=0 / STALL=0 / TIMEOUT=0`（light 7 + 1e5 1 + reg 5 + invariants 1）
- 另披露：一次 preflight 拒绝轮（缺 `--approved-overrun`，7 × `BLOCKED`，exit 2，未 spawn 产品逻辑）；一次 `heavy_case_lock` 忙（owner `GL-A-WP06`）→ 等待后重跑，未抢锁/未绕过。

---

## 1. 独立 harness 与执行纪律

- `independent_wp08.py`：9 个 case（WVERIFY/G7/F2/RENAME/OVERSIZE/CRC/CAD16/SCALE/INVARIANTS）。
- 代码级墙：case `Deadline(116s)` + `threading.Timer(118s → os._exit(2))` + 每步 `StepDeadline(30s)`；`finally` 清 temp / 子进程；子进程 `CREATE_NO_WINDOW`、stdout/stderr 文件重定向（无 PIPE）；`PROGRESS` heartbeat。
- 子进程：`wp08_writer.py` 独立 OS 进程，文件 barrier（ready/go），`--mode red` 才 monkeypatch `_reload_mmr`（反事实专用，绝不描述产品真值）。
- 正式执行：`test_reports/_harness/test_entry_adapter.py`；1e5 经 `heavy_case_lock.py run --owner GL-C-WP08-VERIFY --timeout 300`。
- 未跑 dev/live、未跑 1e6、未 pip、未按名杀进程、未弹窗；资源实测 avail 10172–10766MB、child RSS max 102.6MB（<1GB）。

证据目录（只追加）：
- `impl/verify/evidence_f40/light_20261115T232140`（preflight 拒绝，保留）
- `impl/verify/evidence_f40/light_20261115T232146`（7/7 PASS）
- `impl/verify/evidence_f40/scale_20261115T232242`（1e5 PASS）
- `impl/verify/evidence_f40/reg_20261115T232234`（5/5 PASS）
- `impl/verify/evidence_f40/invariants_20261115T232441`（1/1 PASS）
- 逐案 `impl/verify/results/*.json`

---

## 2. 代码事实（读原文，file:line）

### 2.1 `modules/模块0_核适配层/u0_anchor_index.py`

| 事实 | 位置 |
|---|---|
| `_reload_mmr` 存在，读 `mmr_state(id=1)` 的 `(leaf_count, peaks)` 重建 `IncrementalMMR.from_peaks` | L1194；实现 L1213-1221 |
| `_flush_shard` 在 `_write_txn`（`BEGIN IMMEDIATE`）内、**任何写入前**调用 `_reload_mmr` | `_write_txn` L1452；reload **L1463**；inserts/light/upsert/delete L1470-1477；persist L1478 |
| `delete` 在 `_write_txn` 内、`_delete_batch` 前调用 `_reload_mmr` | `_write_txn` L1517；reload **L1525**；delete L1526；persist L1527 |
| `_write_txn` 确为显式 `BEGIN IMMEDIATE` / COMMIT / ROLLBACK | L926-967（BEGIN L936） |
| `ROW_FIELDS` 冻结 10 字段 | L136-147 |
| `row_version` 列 + 幂等迁移 | L979 / L990-992 |
| `expected_versions` CAS（stale → `IDX-E-CONFLICT`） | L1408-1435；写事务内调用 L1464-1469 |
| 软删默认关；开启时 `deleted=1` 且行物理保留，关闭时物理删 | L125-133；L1388-1394 / L1396-1399 |
| `mmr_state` 单行表 + 重开 restore | L1008-1012 / L1024-1050 |

**行为补充（INVARIANTS case）**：`get_row_version` 初始 0 → CAS 成功 +1；再次用旧版本 → code `IDX-E-CONFLICT`；`get_anchor` 投影恰为 ROW_FIELDS 10 键；默认物理删行、flag 开启后行保留且 `deleted=1`。⇒ **未破坏**。

### 2.2 `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py`

| 事实 | 位置 |
|---|---|
| `root_binding(id=1, seq, checkpoint_root, digest)` 内部表 | L142-147 |
| `read_root` 先 32B 长度校验，再 `_cross_check_root` | L650-658（调用 L657） |
| `_cross_check_root`：**registry 非空 → 直接返回**；registry 空 + 无 binding → 返回；registry 空 + binding 一致 → 返回；**不一致 → `CUI-E-213`** | L675-708（返回 L696-697 / L699-700 / L701-702；抛出 L703-708） |
| `write_root` 仅在 `raw == 最新 checkpoint digest` 时写 binding；durable 长事务 / legacy 单事务均原子 | L723-757（判定 L732-733；durable L747-748；legacy L750-754） |
| WAL + `synchronous=NORMAL`（durable）；legacy `FULL`；`BEGIN IMMEDIATE` | L240-241；L252-253；L338 |
| durable 长事务在 open 时开始、commit 后重开 | L278-281；L376 |

> **诚实边界**：本仓 `git log` 无任何 commit（branch `main` 无历史），**无法用 diff 证明“未改”**。上表是读代码 + 行为复跑的“当前事实”，不是版本差异证明；WAL/NORMAL/`wal_autocheckpoint`/batch/`BEGIN IMMEDIATE` 均存在且不在 WP-08 新增逻辑内。

### 2.3 `modules/模块14_崔判官系统/cui/compat.py`

`TrackARuntime.verify` L177-207：读取 `report["missing_content"]`（L183），reason 优先级 `hash_mismatch > missing > missing_content`（L186-193），`ok = reason is None`（L199），逐条 additive `missing_content`（L204）。⇒ 与自述一致。

### 2.4 与实现叶自述的一致性

- Leaf-1 行号（L1194 / L1463 / L1525）与源码**一致**；ROW_FIELDS / CAS / 软删语义未被 WP-08 触碰（行为复跑通过）。
- Leaf-2 行号（L61 / L142 / L650 / L675 / L710 / L723 / compat L177）与源码**一致**；`write_root` 的“同事务原子”成立（durable long-txn / legacy `with conn`）。
- Leaf-2 的 PRE-F1 自述（registry 非空 + ROOT 篡改 → api `CUI-E-213`）被本叶**独立复现**（§4.4）。
- 唯一自述口径偏差：Leaf-3 §6.2 的 8 态 producer 扫描少报了 `STALE/UNKNOWN`（`cui/core/freshness.py L32-37`）；结论仍是 PARTIAL，但扫描不完整。

---

## 3. W-VERIFY-1（独立复跑）

**设计**：先 1 个 `init-0000` 种子，两个**独立 OS 子进程**（`wp08_writer.py`）各 `upsert` 20 个不同 anchor；父进程只做 barrier + 等待；读取**raw SQLite** `mmr_state`，并用本 harness 的 MMR 从 `anchors ORDER BY rowid` 独立重算。

### 3.1 RED（reload 关闭，反事实）

| 观察 | 值 |
|---|---|
| 两子进程 PID / exit | `22288`, `9044` / 均 0 |
| persisted `leaf_count` 合计 | **21** |
| live rows | **41** |
| 判据 `leaf_count == 并集(41)` | **AssertionError（red_proven=true）** |

⇒ 旧“per-instance 覆盖”缺陷真实复现；判据有区分力。

### 3.2 GREEN（reload 开启，真并发）

| 观察 | shards=1 | shards=8 |
|---|---|---|
| persisted `leaf_count` 合计 | **41** | **41** |
| live rows | **41** | **41** |
| ids 并集完整 | true | true |
| `leaf_count == rows`（逐 shard） | true | true |
| 逐 shard persisted peaks fold == 从 rowid 序重算 root | true | true |
| 重开 `root_hash()` == rowid 重算 == 单写者同序 replay | true | true |
| per-shard leaf counts | — | `[5,7,4,7,7,4,4,3]` |
| root（逐字） | `sha256:91a72ce2…32c360` | `sha256:cb4782b4…ac5a5a` |

**并发 root 承诺**：insert-only 下 `rowid` 序**就是提交序**，因此无需猜测跨进程交错——逐 shard 从 rowid 重算的 MMR 根与 persisted peaks/重开 root/单写者同序 replay **逐字一致**。故本项**不需要** `UNDECIDABLE(concurrent_order)`（该判据只在“必须猜交错”时才成立；这里不猜）。

### 3.3 sequential（A 完成再 B，shards=8）

`leaf_count=41`、rows=41、root `sha256:77666ef2…126b9a`；rowid replay / persisted / 重开 root 全一致；commitment==rows=true。

> 种子约定：1 初始 + 2×20 = **41**。任务文字“空库 41”按“无其它预存 anchor、仅种子”理解；若严格空库（连种子也无）并集应为 40。

---

## 4. G-7 / C-AD-18（独立复跑）

### 4.1 正向 + 注入器检

checkpoint published、state=ready、ROOT 32B、`root_binding == ROOT`、registry 非空 → 全 true。注入自检：`checkpoints=0`、`root_flipped=true`、`binding_unchanged=true`、journal 保留。

### 4.2 RED（消融）与 GREEN

| 分支 | 实测 |
|---|---|
| **RED**（`read_root` 替换为“仅长度校验”） | state = **ready** → 断言“legacy 非 ready” **AssertionError（red_proven=true）** |
| **GREEN**（真实 `read_root` 交叉校验） | state = **degraded（非 ready）**；`root_pointer={rollback:null, stale:null}`；`reasons=["attach_gates_failed"]`；直接 `storage.read_root()` → **`CUI-E-213`** |
| 恢复（写回 ROOT） | ready；`read_root == 原文` |
| G-1 旧代 | registry 非空、ROOT 指回旧代 → **ready**；`rollback="older_checkpoint"` |

### 4.3 “显式 stale”口径（必须如实标出）

本场景 journal 头可恢复，`_root_pointer_stale` 保持 `None`；fail-closed 由 `_health_gates_ok` 捕获 `CUI-E-213` → `_degrade("attach_gates_failed")` 实现。**因此 `root_pointer.stale` 字段为 null；显式信号是 `state=degraded + reasons=[attach_gates_failed] + CUI-E-213`。** 若 C-AD-18 的“显式 `stale`”被严格读作“`root_pointer.stale != null`”，本场景**不满足该字面字段**（属口径/实现差异，不是产品静默）；本叶不把它硬写成 “stale 字段已置位”。

### 4.4 PRE-F1 分层回归（registry 非空 + ROOT 篡改）

独立构造两次 checkpoint（registry=2）后把 ROOT 翻成**不属于任何 checkpoint**的 32B：

| 层 | 实测 |
|---|---|
| storage 层 `SqliteStorage.read_root()` | **不抛 213**，返回篡改后的 raw（证明 storage 在 registry 非空时短路，未越权接管 PRE-F1） |
| api 层打开 `TrackARuntime` | 构造期抛 **`CUI-E-213`**（`pref1_api_213=true`） |

⇒ **收敛未削弱 PRE-F1**；两场景分层分工成立。

---

## 5. F-2（独立复跑）

| 阶段 | 实测 |
|---|---|
| baseline | `ok=true`, reason=None, ready |
| 注入自检 | CAS 行按 `object_oid` 删除，`COUNT=0`；raw `runtime.verify` report `ok=false` 且 `missing_content==["a0.md"]` |
| **RED**（旧 compat 只读 hash_mismatch/missing） | 同 report `ok=True` → 断言“ok=False” **AssertionError（red_proven=true）** |
| **GREEN** | `ok=false`、`reason="missing_content"`、逐条 `missing_content=true`；未受影响 `a1.md` 仍 `ok=true` |
| 恢复（写回 CAS 行） | `ok=true`, reason=None |

---

## 6. rename / >4KB / crc32c（独立复跑）

- **rename**：`AnchorD2.extract → apply_change(rename)`；旧路径消失/新路径出现；`path` 变；`anchor_id / generation / body_hash` 不变；`idempotency_key` 不变；RED（断言 id 变）必红。
- **>4KB**：5120B（首 4KB 无 header）→ `probe_bytes=(False, 4096)`；`oversize_blind`、`DEGRADED`、`policy=probe_miss`、`blind_spots=1`、`is_confirmed_empty=False`；RED（断言“确认无锚点”）必红。
- **crc32c**：本 harness **自实现 CRC32C**（Castagnoli 位运算）复算；`stored_crc == crc(original)`、`!= crc(tampered)`；篡改已落库；旧未校验读者可 `json.loads`；`replay_journal()` 抛 **`CUI-E-301`**；RED（断言篡改帧仍过 CRC）必红。

---

## 7. 回归（F40，cwd=模块14 目录）

| 文件 | tests | 结果 | F40 wall |
|---|---|---|---|
| `tests/test_cui_storage_native.py` | **32** | OK | 1.057s |
| `test_wp2_journal_cas.py` | 9 | OK | 0.537s |
| `test_wp2_scope_coexist.py` | 7 | OK | 0.548s |
| `test_wp3_tree_journal.py` | 10 | OK | 1.050s |
| `test_wp3_oid_cas.py` | 10 | OK | 0.547s |

合计 **68 tests 全 OK**；F40 `counts={PASS:5}`。

---

## 8. 1e5（持全局重活锁）

| 指标 | 实测 |
|---|---|
| 输入 | `ShardedIndex(shards=8).apply_changes(adds=100000)`（单写者） |
| processed | **100000** |
| apply 耗时 | **2.14s** |
| persisted `leaf_count` / live rows | **100000 / 100000** |
| per-shard leaf counts | `[12269,12706,12438,12559,12554,12563,12513,12398]` |
| `leaf_count == rows` / commitment == rowid 重算 | true / true |
| reopened root | `sha256:f3b67456…c7d7c`；`root_eq_recomputed=true`、`root_eq_persisted=true` |
| F40 | PASS，wall **3.623s**（探针内 3.357s） |
| 重活锁 | owner `GL-C-WP08-VERIFY`，elapsed 4.337s，exit 0，**finally release（status held=false）** |

首次尝试锁忙（owner `GL-A-WP06`，pid alive）→ 返回 `BLOCKED`，**等待后重跑**，未抢锁/未绕过。未跑 1e6。

---

## 9. C-AD-14 / C-AD-16

### 9.1 C-AD-14 = **BLOCKED(pending_WP06)**

- `tasks.md` WP-06 = **进行中（W5/GL-A）**。
- `landing/GL_A/WP06/` 仅 `GL_A_WP06_GROUP_CONTRACT.md`（23:23 更新），**无 return / `VERIFY_WP06.md`**；契约自身把 Leaf-3 独立核验标为“未启动”。
- WP-08 组契约 §2/§7 明确 C-AD-14 依赖 **WP-06 对账器 + `ShardManifest.input_watermark`**。
- 未存在 preempt p95 / 注入 ratio / slice / RSS 四项同时的验收运行；本叶 **未测四指标**，不写 PASS、不编造水位来源。
- 旁证：`cui/core/sharding.py` 已出现 `input_watermark`，但 WP-06 未向 GL-C 返回，且其契约范围不是“让路四项”验收；不足以解除 BLOCKED。

### 9.2 C-AD-16 = healthz PASS + 8 态 PARTIAL

**healthz（O(1)）**：

| 观察 | 实测 |
|---|---|
| 2000 次调用均值 | **0.012342 ms/次** |
| 200 文件（3×300 次）median | **0.011167 ms** |
| 2000 文件（3×300 次）median | **0.011424 ms** |
| 10× 数据 scaling ratio | **1.023**（阈值 floor 0.0447ms） |
| 有界 <5ms / 仍 ready | true / true |

⇒ **healthz 子项 PASS**（独立于 Leaf-3 的另一组数据，结论一致）。

**8 态（不硬凑）**：schema `source_state` 枚举 **8**（`anchor_record.schema.json` L104-113）。仓库内**字面量 producer** 只见 `FRESH / STALE / DEGRADED / UNKNOWN`（`cui/core/freshness.py L32-37`；d2 产 FRESH/DEGRADED）；`REBUILDING / INITIALIZING / QUARANTINED / DRAINING` **未发现内部来源**。静态扫描无法排除动态 pass-through，故 **PARTIAL/UNDECIDABLE**，不写 PASS；也未把 `SHARD_STATES`（reader 5 值）冒充 8 态。

---

## 10. 反 D-T 审计（Leaf-3 探针）

**结论：探针是真子进程、真注入、判据非恒真；未发现足以推翻 C-AD-18 / W-VERIFY-1 的 D-T 缺陷。**

| 维度 | 检查结果 |
|---|---|
| 真子进程 | ✅ `probe_wp08_worker.py` 独立 OS 进程；PID / returncode 记录；文件 barrier；文件重定向非 PIPE；`CREATE_NO_WINDOW` |
| 真注入 | ✅ G-7 删 `checkpoints` + 翻 ROOT（前后快照自检）；F-2 按 `object_oid` 删 CAS 行并 `COUNT=0` 自检；CRC 改 payload 并验证落库 |
| 判据非恒真 | ✅ 6 个可判别 RED 案的 `red_proven=true`（保留结果 JSON 可复算）；`_red` 捕获 `AssertionError`，非“断言产品该红” |
| D-T1（oracle） | ⚠️ G-7 GREEN 以 `state==degraded` 接受“显式 stale”（实际 `root_pointer.stale=null`）——措辞放宽，非假绿（213 + 非 ready 是硬判据）；F-2/G-7 的“旧行为”是重实现而非历史二进制（无 VCS） |
| D-T2（器械） | ⚠️ `_mmr_sum` 要求每个 shard 都有 `mmr_state` 行；本数据集每 shard 均有写入故成立，稀疏 shard 会抛异常（非本 run 缺陷）；`_entry_oid` 依赖 `publisher.root_ref` / `tree.entries` 内部面，API 漂移时脆 |
| D-T3（夹具） | ✅ 注入均自检；G7 monkeypatch 在 `finally` 恢复；每 case 独立进程 |
| D-T4（负载） | ✅ CAD16 阈值余量 ~400×，低 flake；W-VERIFY 断言与交错无关 |
| D-T5（漂移） | ⚠️ 共享工作区有 WP-06 并发（`sharding.py` 23:19、WP-06 契约 23:23）。WP-08 三文件 22:58–23:03 后未再变，且 `sharding.py` 未被 cui core import → 本叶结果不受影响；WP-06 合流后仍建议复跑 |
| 无 RED 案 | CAD16 / 1e5 属计时/规模类，无产品红绿反事实——不可当“判别力已证” |
| 自登记 TD | TD-1（G-7 RED 接线）/ TD-2（CRC durable 未提交即读）与保留的 `light_20261115T230927`（g7 FAIL / crc32c FAIL）一致，最终轮已修正 |

**对 C-AD-18 / W-VERIFY-1 判定影响**：无。RED 判别力成立、注入真实、观测动作发生（PID/行数/异常码/落库自检）；未发现器械假绿或假红。

---

## 11. 与 Leaf 自述的差异 / 矛盾

1. **Leaf-3 §6.2 扫描不全**：仅报 FRESH/DEGRADED；本叶另见 `STALE/UNKNOWN`（`freshness.py L32-37`）。8 态仍是 **PARTIAL**，但“producer 数量”结论偏窄。
2. **Leaf-3 §2 并发 root 边界**：其称“真并发只证叶数并集，root 逐字只在 sequential”。本叶证明：insert-only 下 rowid 序即提交序，**并发 persisted root 可被独立重算逐字验证**，无需 `UNDECIDABLE(concurrent_order)`。
3. **Leaf-2/Leaf-3 的 “stale or degraded” 措辞**：`root_pointer.stale` 实为 `null`；显式信号是 `degraded + attach_gates_failed + CUI-E-213`。应避免写成“stale 字段已置位”。
4. **无其它矛盾**：代码行号、RED=21、GREEN=41、G-7/F-2/rename/>4KB/crc32c、1e5 量级均被独立复现（root 十六进制因 anchor 内容不同不可跨 harness 逐字对比，只比结构等式）。
5. **WP-06 状态**：Leaf-3 记“landing/GL_A/WP06 仅有契约”；截至本叶结束仍仅契约（impl 在其外侧 `impl/wp06/**`，未返回 GL-C）——C-AD-14 仍 BLOCKED 的口径成立。

---

## 12. 残差 / 建议（只建议，不收口）

| ID | 残差 | 去向 |
|---|---|---|
| W-VERIFY-1 跨片/跨库 | 仅单片 MMR 持久化；`router.db ↔ shard_n.db` 非原子（R4） | WP-08 / 后续 |
| G-7 `stale` 字段 | 未置位；若 C-AD-18 要求字段级 `stale`，需另开改动（当前写面为 storage 层，字段在 runtime/status） | GL-C 裁决口径 |
| G-7 fs 后端 | 仅 sqlite 适配器交叉校验；fs 仍靠 api PRE-F1（写面外） | 后续 |
| C-AD-14 | BLOCKED(pending_WP06) | WP-06 返回后重开 |
| C-AD-16 8 态 | PARTIAL；4 态无 repo 来源 | WP-05/06 或改判据 |
| 共享工作区并发 | WP-06 验证与本叶同期（重活锁已让路/等待）；WP-06 合流后建议复跑本 harness | GL-C |
| 无 git 历史 | “未改”只能读码+行为验证，不能 diff | 工程事实 |

**给 GL-C 的建议**：W-VERIFY-1 / G-7 / F-2 的独立核验已具备可复算证据，可将本报告 + `independent_result.json` + F40 证据提交主线程；**是否交主线程由 GL-C 裁决**（本叶不建议自行宣称 WP-08 整体闭合；C-AD-14/8 态残差仍在）。

---

## 13. 实际写过的路径（本叶）

1. `impl/verify/independent_wp08.py`（新建，独立 harness）
2. `impl/verify/wp08_writer.py`（新建，独立子进程写者）
3. `impl/verify/results/*.json`（9 个 case 的独立结果）
4. `impl/verify/evidence_f40/**`（5 轮 F40 证据目录，只追加）
5. `impl/verify/VERIFY_WP08.md`（本文件）
6. `impl/verify/independent_result.json`（机器可读汇总）

未写：产品代码、`tests/**`、其它 `impl/` 子目录、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根 `AGENTS.md`、`current-note.md`。
