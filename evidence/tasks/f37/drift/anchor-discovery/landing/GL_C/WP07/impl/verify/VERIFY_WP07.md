# GL-C · WP-07 · Leaf-3 独立核验报告（不采信实现叶/探针叶自述）

- 日期：2026-11-15
- 角色：Leaf-3（独立核验叶）；**不实现、不写产品、不收口**，只做独立复跑 + 代码事实核对
- 组契约：`test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/GL_C_WP07_GROUP_CONTRACT.md`
- 四锚：`.trae/specs/f37-anchor-discovery/{tasks.md §2 WP-07, topology.md §10.5, checklist.md C-AD-15}`
- 独立 harness：`impl/verify/independent_wp07.py`（不使用 probe 的断言/worker，纯自写：线程+Barrier、raw-sqlite 真值读、独立逐次计数）
- 写面（本叶只写）：`impl/verify/**`

---

## 0. 结论先行

- **C-AD-15 = PASS（独立判定）**。依据（均为非恒真判据）：
  - 两写者 **各 20/20**（`applied_1=20, applied_2=20`）。
  - **独立 DB 真值**（raw sqlite 直读，不经 index API）：`final_generation=40` 且 **`final_row_version=40`**，`applied_total=40` ⇒ **零静默丢写**。
  - **naive RMW 红先证复现成功**：plain sqlite 两写者各读到 base=0、均报成功后 `final=1`（丢写）；product `apply_changes` 不带 `expected_versions` 时两方 applied=2、`final_generation=2`（丢写）——证明判据有区分力。
  - 每成功调用的返回计数满足 `accepted==applied`（`explicitly_rejected==0`）。
- **代码事实与 Leaf-1/Leaf-2 自述一致，无事实矛盾**（详见 §2/§5）。
- **发现一个新残余 `W-VERIFY-1`（不在 C-AD-15 计数判据内）**：两写者并发时，持久化 MMR 被按实例覆盖——persisted `leaf_count=21` vs 期望 `41`（1 insert + 40 applied 版本叶）。行数据（generation / row_version）正确，故 C-AD-15 不受影响；但持久化 MMR/root 承诺在并发写者下**静默缺失另一写者的叶**，建议转入 WP-08/后续。见 §6。
- **F40 六值**：7 案全 `PASS`（`counts={'PASS':7,...}`，`exit_code=0`，`wall_actual_total=5.383s`）。见 §7。
- 建议（只给建议，不收口）：GL-C 可在登记 `W-VERIFY-1` 后交主线程 / 向 WP-08 推进；**不得**据此宣称「多写者下 root/MMR 承诺安全」。

---

## 1. 方法与武器自检纪律

- **两跑制**：每案 RED（反事实断言，必须 `AssertionError`）+ GREEN（正向断言），两者同时成立才记 `non_tautological=true`。
- **器械自检**：每案先落「观测动作确实发生」证据（两写者真实起跑、独立真值读取成功、争用确被观测、kill 前 child ready、独立 raw count 读到等）。
- **代码级时间墙**：harness 内置 `Deadline(100s)`（< F40 单案 120s），`STEP_LIMIT_S=30s`；`finally` 清理自有 temp/子进程；子进程 `CREATE_NO_WINDOW`、`PYTHONDONTWRITEBYTECODE=1`；本进程 `sys.dont_write_bytecode=True`（本次运行未向产品树新增 `.pyc`：产品 `.pyc` 最新 mtime 早于本次运行）。
- **未跑**：1e6 / 1e7 / dev / live / 重启核/桥 / pip / 弹窗。1e4 单案墙内。
- **重活锁**：本次整轮 5.383s < 30s，**不属重活**，未取 `heavy_case_lock`（运行时刻该锁正被他路 `GL-A-WP09` 持有，按 §4.15 默认并行、未抢未绕）。
- **正式执行**：经 F40 唯一入口 `test_reports/_harness/test_entry_adapter.py`；7 个 per-check case。

---

## 2. 代码事实核对（只读产品原文）

### 2.1 `modules/模块14_崔判官系统/cui/adapters/sqlite/storage.py`

| 断言 | 事实 | file:line | 结论 |
|---|---|---|---|
| durable 连接有 timeout / busy_timeout | `sqlite3.connect(db_path, timeout=ms/1000)`；`PRAGMA busy_timeout=<ms>`（env `CUI_SQLITE_BUSY_TIMEOUT_MS`，默认 5000，非法/负值回默认） | `_read_busy_timeout_ms` L77-91；connect L209；busy_timeout L220；legacy 同 L222/L225 | ✅ |
| `_begin()` 是 `BEGIN IMMEDIATE` | `conn.execute("BEGIN IMMEDIATE")` | L309 | ✅ |
| busy → `CUI-E-206` | `_begin` 捕获 locked/busy → `CuiError("CUI-E-206")`；`_commit_pending` COMMIT busy 同样 → 206（先 ROLLBACK） | L312-313；L335-336 | ✅ |
| WAL/NORMAL/wal_autocheckpoint/batch 未改 | `journal_mode=WAL` L211/223；`synchronous=NORMAL` L212；`wal_autocheckpoint=0` L217；batch 默认 500 L54 + L66-74 未动 | 同左 | ✅ |
| 幂等重复单列 | 同 `idem` 键 + 同 fingerprint → 返回 `idempotent=True`，不插入第二行 | L480-495 | ✅ |

### 2.2 `modules/模块0_核适配层/u0_anchor_index.py`（`ShardedIndex`）

| 断言 | 事实 | file:line | 结论 |
|---|---|---|---|
| `_connect` timeout / autocommit / busy_timeout | `connect(..., timeout=ms/1000, isolation_level=None)`；`PRAGMA busy_timeout` | L911-924（L917-919、L923） | ✅ |
| 存在 `_write_txn` 且**所有写块**用它 | 定义 L926-967（`BEGIN IMMEDIATE` L936）；写点 = L899（router 建表）、L972（`_open_shard` 建表/迁移）、L1033（legacy MMR 重建）、L1143（`_flush_router`）、L1423（`_flush_shard`）、L1484（`delete`）。**grep `with conn:` / `with self._router:` 仅命中 L914 注释**，无漏改写块 | 同左 | ✅ |
| busy → `IDX-E-BUSY` | `_write_txn` begin L938-939 / commit L959-960 | L938-939、L959-960 | ✅ |
| `row_version` 迁移 | CREATE TABLE 含 `row_version INTEGER NOT NULL DEFAULT 0`；`PRAGMA table_info` + 幂等 `ALTER TABLE ... ADD COLUMN` | L978-979、L988-993 | ✅ |
| 每次行写 +1 | light `_UPDATE_LIGHT_SQL` +1；full UPDATE +1；soft-delete UPDATE +1；insert 默认 0 | L811-814、L1269、L1361 | ✅ |
| `_existing` 读版本 | SELECT 追加 `row_version`，返回 6 元组（末位版本） | L1178-1191 | ✅ |
| `expected_versions` 写前 CAS（`IDX-E-CONFLICT`） | `_check_expected_versions` 写前 fail-closed（版本不符 → `IDX-E-CONFLICT`）；在 `_flush_shard` 写事务内、写前调用；`upsert`/`apply_changes` 均下传 | L1379-1405（raise L1401-1405）、L1431-1436、L1457-1476、L1504-1512 | ✅ |
| 返回 dict 追加四计数 | `accepted/applied/explicitly_rejected/idempotent_duplicates`（既有 processed/delta/validated 不变）；成功路径 `accepted=applied=processed`、`explicitly_rejected=0`、`idempotent_duplicates=0` | L1608-1617 | ✅ |
| 写事务内刷新 `_seq` | `_flush_shard` 内 `SELECT seq ... ORDER BY rowid DESC LIMIT 1` 刷新本片 `_seq`；`delete` 同 | L1427-1430、L1486-1489 | ✅ |
| `ROW_FIELDS` 未改 | 10 字段，**不含 `row_version`** | L136-147 | ✅ |
| `MemoryIndex` 未改 | `MemoryIndex.apply_changes` 签名无 `expected_versions`；无 row_version 逻辑 | L551-796（签名 L650-656） | ✅ |

**代码事实小结**：两文件改动与组契约 §2/§4 的 API delta 一致；未发现漏改写块、未发现 `ROW_FIELDS`/公开读语义/`MemoryIndex` 变更。

---

## 3. 独立复跑数字（F40 run `20261115T141957Z_31368`）

| check | 结果 | 关键数字（独立读） | RED/GREEN |
|---|---|---|---|
| `naive` | PASS | plain: base₁=base₂=0，final=1（丢写）；product(无 CAS): applied=2，final_generation=2（丢写） | red_ok/green_ok=true |
| `twowriter` | PASS | applied₁=20，applied₂=20；conflict=15，busy=0，attempts=55；**final_generation=40、final_row_version=40**，applied_total=40 | red_ok/green_ok=true |
| `busy` | PASS | index：争用→`IDX-E-BUSY`、无争用→`OK`；storage：争用→`CUI-E-206`、无争用→`OK`；`silent_success=false` | red_ok/green_ok=true |
| `kill` | PASS | `integrity_check=ok`；before=ORIG、after=ORIG；`uncommitted_visible=false`；`corrupt_db_detected=true` | red_ok/green_ok=true |
| `idem` | PASS | durable；first_seq=second_seq=1；second `idempotent=true`；`journal_rows_for_key=1` | red_ok/green_ok=true |
| `scale1e4` | PASS | n=10000；accepted=applied=10000；rejected=0；**独立 raw live count=10000**；elapsed=0.171s | red_ok/green_ok=true |
| `wp03` | PASS | 公开投影键集==`ROW_FIELDS`（无 row_version）；insert/hard-delete/soft-delete 的 root 在 peaks 重载后不变；soft root==hard root | red_ok/green_ok=true |

> 说明：`twowriter` 的 conflict 数为每轮实际观测（本次 15，smoke 一次为 2）；无论冲突多少，判据为「**独立真值 final_gen 与 final_row_version 均 == applied_total**」，故与冲突次数无关、非负载敏感。

---

## 4. 反 D-T1 / D-T4 审计（Leaf-2 探针）

### 4.1 D-T1（判据恒真 / 结构性）
**发现（部分成立）**：
1. **R2 `accepted_total(=calls)==applied+rejected` 是结构性恒真**：`worker_wp07.mode_cas_increment` 每次尝试先 `calls+=1`，随后要么成功 `applied+=1` 要么冲突/忙 `rejected+=1`——两边按构造互斥覆盖全部尝试，等式永远成立，**测不到产品的计数行为**。
2. **产品成功路径结构性**：`apply_changes` 返回 `accepted=applied=processed`、`explicitly_rejected=0`（契约规定），故 R6 的 `accepted==applied` 与 R2 的逐调用 `accepted==applied==1 && rejected==0` 也是结构真。
3. **R2 `applied_1==20`**：由重试循环控制流保证（仅成功才 `break`），本身不独立。

**是否影响 C-AD-15**：**不影响**。真正的非恒真判据是独立真值等式：
- 探针侧 `final_gen == applied_total`（raw sqlite 读）；
- 本叶侧 **`final_row_version == applied_total`**（产品内部 CAS 计数器，独立于调用方 generation）与 **1e4 独立 raw live count==n**。
两者均通过，故 C-AD-15 成立；但 Leaf-2 报告里「43==40+3 ✅」的**等式表述具有结构性**，不应被当作强独立证据。

### 4.2 D-T4（flake / 负载敏感 / 并发是否真的发生）
**发现（低风险）**：
1. **R2 的 `go` 文件握手不强制重叠**：探针先 spawn 两个 worker、等 `opened_1/2` 再 `touch go`；某写者可能在另一写者首次读之前完成全部 20 轮 ⇒ **可能在没有真实争用的情况下 PASS**（PASS 不要求冲突>0）。
2. 竞态用固定 `sleep(0.001)` 加宽；重试预算 2000，正确性不易 flake。
**是否影响 C-AD-15**：**低**。Leaf-2 实测 `rejected=3`、本叶实测 `conflict_total=15`，说明两轮都**确实发生重叠争用**；本叶判据是独立真值相等，不依赖冲突次数。

### 4.3 D-T2 / D-T3 / D-T5
未发现实质问题：每案独立 temp；`_corruption_is_detected` 证明 `integrity_check` 判据可红；列名/表头与产品 schema 一致。

---

## 5. 与 Leaf-1 / Leaf-2 自述的矛盾处

- **与 Leaf-1：无矛盾**。其 `file:line` 事实（写块全部换 `_write_txn`、`row_version` 不入 `ROW_FIELDS`、`_existing` 6 元组、`MemoryIndex` 未动、幂等 `idempotent_duplicates` 恒 0 属预期）均被本叶代码核对证实。
- **与 Leaf-2：无事实矛盾**。R1/R3/R4/R5/R6 与 20/20 零丢写均被独立复现；差异仅为运行期冲突计数（其 rejected=3、本叶 conflict=15，最终均 final=40）。
- **需澄清（非矛盾）**：Leaf-2 「`accepted == applied + rejected` 守恒」的**等式**属结构性（§4.1 D-T1）；其**结论（零静默丢写）成立**，但支撑力来自 `final==applied`，不来自该等式。
- **覆盖缺口（非矛盾）**：Leaf-2 未覆盖「多写者下 MMR/root 承诺」，本叶补测并发现 `W-VERIFY-1`（§6）。

---

## 6. 残余

| ID | 级别 | 内容 | 去向 |
|---|---|---|---|
| **W-VERIFY-1** | 中（**不在 C-AD-15 计数范围**） | 两写者并发时持久化 MMR 被按实例覆盖：persisted `leaf_count=21` vs 期望 `41`（1 insert + 40 applied 版本叶）。行 `generation`/`row_version` 正确（C-AD-15 不受影响），但持久化 MMR/root 承诺静默缺失另一写者叶。根因：`_flush_shard` 在写事务内刷新 `_seq`，但**未重载/合并 MMR peaks**。 | WP-08 / 后续「多写者 root 对账」；登记后再考虑是否声明 root 多写者安全 |
| R4 / WP07-SEQ | 承接 | `router.db ↔ shard_n.db` 非原子（无 2PC） | WP-08 |
| WP07-BUSY | 运维 | busy 超时可 env 调，默认 5000ms | 运维 |
| R3-infinite-wait | 口径 | 「无限等待」路径未采样（会 stall）；以红/绿（无争用时不报 busy）证明判据有区分力 | 记录 |

---

## 7. F40 六值与证据路径

- 入口：`python test_reports/_harness/test_entry_adapter.py --script <abs verify/independent_wp07.py> --script-arg=--check --script-arg=<name> ... --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun --approval-ref "GL_C_WP07_GROUP_CONTRACT_sec6_whole_le_300" --cwd D:\eureka_agent`
- `run_id`：`20261115T141957Z_31368`
- 六值：`{'PASS': 7, 'FAIL': 0, 'BLOCKED': 0, 'UNDECIDABLE': 0, 'STALL': 0, 'TIMEOUT': 0}`，`exit_code=0`，`wall_actual_total=5.383s`
- case：`busy / idem / kill / naive / scale1e4 / twowriter / wp03` 全 `PASS`；每案九件套齐全，`orphans=[]`。
- 证据目录：`test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/impl/verify/evidence_f40/20261115T141953Z_verify/`
- 结构化结果：`impl/verify/independent_result.json`；逐案证据：`impl/verify/results/*.json`。

---

## 8. 实际写过的路径（本叶自证）

1. `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/impl/verify/independent_wp07.py`
2. `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/impl/verify/results/*.json`（F40 运行产物）
3. `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/impl/verify/evidence_f40/20261115T141953Z_verify/**`（F40 证据）
4. `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/impl/verify/independent_result.json`
5. `test_reports/f37/drift/anchor-discovery/landing/GL_C/WP07/impl/verify/VERIFY_WP07.md`（本文件）

未写：产品代码（`storage.py` / `u0_anchor_index.py`）、`impl/` 下非 verify 文件、`cui/core/runtime.py`/`tree.py`/`cbor.py`/`nodes.py`、`public/**`、`.trae/**`、`.anchors/**`、`.eureka/**`、cherry、根 `AGENTS.md`、`current-note.md`。
