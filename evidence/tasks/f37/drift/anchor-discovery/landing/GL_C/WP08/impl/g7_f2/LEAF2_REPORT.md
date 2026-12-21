# Leaf-2 报告 · G-7 + F-2 实现与冒烟

> 本轮（续接）：按 GL-C 集成裁决**收敛 G-7 交叉校验范围**，以同时满足 C-AD-18 与既有 `StoragePort` 契约测试。改动仅限 `_cross_check_root`；`write_root` binding 逻辑保留。

- 日期：2026-11-15
- 角色：GL-C / WP-08 · G-7 + F-2 实现叶（Leaf-2；未独立核验、未写收口结论）
- 组契约：`GL_C_WP08_GROUP_CONTRACT.md`
- 变更档：`.trae/documents/20261115_模块14_WP08_对账边界.md`
- 四锚：`spec.md §13.4 D1/D3、§13.6 G-7/F-2、§13.8`；`checklist.md C-AD-18`
- 写面遵守：只改 `cui/adapters/sqlite/storage.py`(G-7) + `cui/compat.py`(F-2) + `impl/g7_f2/**`。未触 `u0_anchor_index.py` / `runtime.py` / `tree.py` / `nodes.py` / `cbor.py` / `checkpoint.py` / `api.py` / `public/**` / `.trae/**`。

---

## 1. 改动清单（file:line）

### G-7 `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py`

| 位置 | 改动 |
|---|---|
| L61 `_digest_bytes()` | 新增模块级归一函数：bytes / bare hex / `sha256:<hex>` → 32B；不可解析返回 None（不伪造期望）。 |
| L142 `_SCHEMA` | 新增幂等内部表 `root_binding(id=1, seq, checkpoint_root TEXT, digest BLOB)`。 |
| L650 `read_root()` | 保留 32B 长度校验后调用 `_cross_check_root(raw)`；返回类型/长度不变。 |
| L660 `_root_binding_digest()` | 读 binding；旧库只读打开无该表时按“无 binding”处理（不报 schema 错）。 |
| L675 `_cross_check_root()` | **本轮收敛**：仅在 `checkpoints` 表为空（无任何行）且 `root_binding` 存在时做内容交叉校验——registry 空 + binding 匹配 ⇒ 返回；registry 空 + binding 不匹配 ⇒ 抛 `CUI-E-213`；registry 空 + 无 binding（legacy/fresh）⇒ 返回原值（G-2/UNKNOWN 路径不变）；**registry 非空 ⇒ 直接返回原值**（不在 storage 层校验；ROOT↔checkpoint 篡改检测由 `cui/api.py::_check_root_pointer`(PRE-F1) 承担，G-1 旧代 fallback 不受影响）。 |
| L660 `_root_binding_digest()` | 读 binding；旧库只读打开无该表时按“无 binding”处理（不报 schema 错）。 |
| L710 `_latest_checkpoint_digest()` | 取最新 checkpoint `(seq, digest)` 供 binding。 |
| L723 `write_root()` | 同一事务/连接内写 `root`；仅当 `digest32 == 最新 checkpoint digest` 时 `INSERT ... ON CONFLICT(id) DO UPDATE` 写 `root_binding`。不匹配不伪造/不更新 binding。durable（长事务）与 legacy（单 `with conn:` + 单 commit）均原子。**未改** WAL/NORMAL/`wal_autocheckpoint`/batch/`BEGIN IMMEDIATE`。 |

### F-2 `modules/模块14_崔判官系统/cui/compat.py`

| 位置 | 改动 |
|---|---|
| L177 `TrackARuntime.verify()` | 读取 `report["missing_content"]`；`reason` 优先级 `hash_mismatch > missing > missing_content`；`ok = (reason is None)`；每条 additive 透出 `missing_content: bool`。返回仍为 `list[dict]`（向后兼容；未改 `runtime.verify`）。 |

> 说明：`verify` 返回的是列表而非对象，故“顶层透出”落为**逐条 additive 字段**以保持既有列表契约不破。

---

## 2. G-7 红先证 + GREEN（`impl/g7_f2/G7_PROBE.py` → `G7_RESULT.json`）

真实 sqlite 工作区 → checkpoint（ROOT=32B checkpoint record digest）→ 注入：清空 `checkpoints` 表 + 翻转 ROOT 1 字节 → 重开。

- **正向**：`checkpoint published`、`state=ready`、`read_root` 32B、`root_binding == ROOT`、`verify ok` — 全 true。
- **注入确认（器械自检）**：`registry_emptied=true`（checkpoints=0）、`journal_survives=true`、`root_flipped=true`、`binding_unchanged=true`（binding 仍为原始 digest）。
- **RED（消融）**：将 `SqliteStorage.read_root` 临时替换为**修复前实现**（仅长度校验），同注入下 `state=ready` ⇒ `RED_old_behavior_ready=true`。证明判据有区分力（旧行为 ready / 新行为非 ready）。
- **GREEN**：真实 `read_root` 交叉校验下 `state != ready`（`degraded`）、`root_pointer.stale or degraded`、直接调用 `read_root` 抛 **`CUI-E-213`** — 全 true。
- **恢复**：写回正确 ROOT → `ready`、`read_root==原文`、`verify ok`。
- **G-1 回归**：两代 checkpoint，把 ROOT 指回**旧代** digest → `ready`、`read_root==旧代`、`root_pointer.rollback=="older_checkpoint"`（老代 fallback 仍 ready，未被新校验误杀）。
- **PRE-F1 分层回归**（本轮新增）：registry **非空** + ROOT 翻 1 字节 → storage 直接返回原值、由 `cui/api.py::_check_root_pointer` 在 open 时抛 **`CUI-E-213`**（`pref1_explicit_213=true`、`pref1_not_ready=true`）。证明收敛未削弱 PRE-F1——两场景按层分工：registry 在 ⇒ api 显式错误；registry 缺 + binding ⇒ storage `CUI-E-213` → 非 ready。

结果：**PASS**（green_all_passed=true / red_counterfactual_passed=true）。时间墙：内置 `threading.Timer(120s)` watchdog + `os._exit(2)`；`finally` 清理 temp；无子进程、无窗口。

---

## 3. F-2 红先证 + GREEN（`impl/g7_f2/F2_PROBE.py` → `F2_RESULT.json`）

真实 sqlite 工作区 → checkpoint（含 `a0.md`+`a1.md`）→ 用 tree entry 的 `object_oid` 删除 `a0.md` 的 CAS blob → `compat.TrackARuntime.verify([path])`。

- **正向**：`baseline ok=true`（reason=None）、`ready`。
- **注入确认**：`blob_deleted=true`；`runtime_report_ok_false=true`、`runtime_report_missing_content==["a0.md"]`。
- **RED（消融）**：复刻修复前 compat 逻辑（只读 `hash_mismatch`/`missing`）在同一 report 上 `ok=True`、`reason=None` ⇒ 证明 F-2 有区分力。
- **GREEN**：真实 `compat.verify(["a0.md"])` ⇒ `ok=false`、`reason=="missing_content"`、逐条 `missing_content=True`。
- **无过度上报**：未受影响的 `a1.md` 仍 `ok=true`。
- **恢复**：写回该 CAS 行 → `ok=true`、`reason=None`。

结果：**PASS**（green_all_passed=true / red_counterfactual_passed=true）。同样的 120s watchdog + finally 清理。

---

## 4. 回归

命令：在 `modules/模块14_崔判官系统/` 目录逐个 `python test_wp*.py`（工作目录无关，测试自插 sys.path）。

| 组 | 文件 | 结果 |
|---|---|---|
| StoragePort 契约 | `tests/test_cui_storage_native.py`（`PYTHONDONTWRITEBYTECODE=1 python tests/test_cui_storage_native.py`） | **32 tests OK**；`test_common_storage_contract` **memory/fs/sqlite 三后端全过**（本轮收敛后转绿） |
| WP2 | `test_wp2_checkpoint_rollback.py` / `test_wp2_evidence.py` / `test_wp2_journal_cas.py` / `test_wp2_scope_coexist.py` | **全绿**（exit 0；如 9/7/9 tests OK，redgreen 15/15） |
| WP3 | `test_wp3_cluster.py` / `test_wp3_settings.py` / `test_wp3_djct.py` / `test_wp3_oid_cas.py` / `test_wp3_tree_journal.py` / `test_wp3_rd.py` / `test_wp3_retention.py` | **全绿**（exit 0） |
| WP1（附跑） | `test_wp1_host.py` / `test_wp1_sigma.py` / `test_wp1_validation.py` | **全绿**（exit 0） |

未跑 dev/live、未跑 1e6、未 pip、无弹窗。

---

## 5. 未决 / 闸门项（如实登记，不宣称闭合）

1. **[已解决] `tests/test_cui_storage_native.py::test_common_storage_contract`（原 sqlite 臂红）**：上轮 storage 在 registry 非空时也交叉校验，导致该 StoragePort 契约用例红。按 GL-C 裁决收敛后（registry 非空 ⇒ 直接返回原值），该文件 **32 tests 全 OK，三后端全过**，无需改测试。**已转绿，非残留。**
2. **分层职责（设计口径，非缺陷）**：G-7 = **registry 缺失 + ROOT 篡改** ⇒ storage `_cross_check_root` 抛 `CUI-E-213` → 非 ready；**registry 非空 + ROOT 篡改** ⇒ 由 `cui/api.py::_check_root_pointer`(PRE-F1) 抛 `CUI-E-213`。两场景均 fail-closed；探针已分别验证（GREEN / PRE-F1 分层回归）。
3. **G-7 的 journal 帧本身仍无 `checkpoint_digest` 字段**：registry 缺失时由 `root_binding` 承担期望来源；与 `spec §13.6 G-7` 的“journal 帧尚无 checkpoint_digest”口径一致，属**已登记设计边界**，未越权改 journal 帧格式。
4. **仅 sqlite 适配器生效**：默认后端 `fs` 的 `FsStorage.read_root` 未改（超出本叶写面）；fs 侧的 ROOT↔checkpoint 篡改仍由 api 层 PRE-F1 承担。
5. **未做独立核验 / 未跑 F40 唯一入口适配器**：本叶仅实现 + 自建探针冒烟（两跑制：RED 消融 + GREEN）；正式闭合证据须由 Leaf-3（通道 A/F40）与 Leaf-4（独立 harness 复跑）产出，本报告不构成 PASS 结论。

---

## 6. 是否需要 runtime/api 令牌

**否**。G-7 通过 `storage.read_root` 抛异常被既有 `_health_gates_ok` / `_restore_publisher_from_journal` 的 `try/except` 捕获即实现 fail-closed，未改 `runtime.py` / `api.py`。F-2 仅消费既有 `runtime.verify()["missing_content"]`。

---

## 7. 实际写过路径

- `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py`（G-7）
- `modules/模块14_崔判官系统/cui/compat.py`（F-2）
- `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/impl/g7_f2/G7_PROBE.py`
- `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/impl/g7_f2/F2_PROBE.py`
- `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/impl/g7_f2/G7_RESULT.json`
- `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/impl/g7_f2/F2_RESULT.json`
- `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP08/impl/g7_f2/LEAF2_REPORT.md`（本文件）
- 临时目录（`tempfile.mkdtemp`）在 `finally` 内 `shutil.rmtree` 清除。
