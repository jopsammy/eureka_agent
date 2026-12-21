# LEAF2 — WP-07 锁 · 通道 A 探针叶报告

> 角色：GL-C / WP-07 通道 A 探针叶（Leaf-2）。范围仅 `landing/GL_C/WP07/impl/lock/probe/**` 的探针/worker/证据/报告 + `heavy_case_last_run` 快照复制；**不改产品 / tests / public / .trae / .anchors / .eureka / cherry / 根 AGENTS / current-note**。
> 本报告**不宣称整体闭合**，不做独立核验、不写收口结论。自建数字均附可复算命令与证据路径。

---

## 0. 必读输入的可得性（先声明）

| 必读 | 状态（Test-Path / glob 核实） |
|---|---|
| `landing/GL_C/WP07/GL_C_WP07_LOCK_ADDENDUM.md` | **缺失**（`landing/GL_C/WP07/` 下仅有 `impl/lock/`） |
| `.trae/documents/20261115_模块14_WP07_单写者锁.md` | **存在**（已读全 55 行） |
| `gn004/WP07/GN004_WP07_REVIEW.md`（O-1/O-2/O-4/O-6/O-7） | **缺失**（`gn004/` 不存在） |
| `landing/GL_C/WP07/impl/lock/LEAF1_REPORT.md` | 存在（已读） |
| 产品 `cui/adapters/sqlite/storage.py`、`u0_anchor_index.py` | 存在，锁实现已落地（`_WriterFileLock` / `CUI-E-206` / `IDX-E-BUSY`；已核行号） |
| `test_reports/_harness/README.md` | 存在（已读；F40 + §8 全局重活锁） |

=> 因 addendum 与 GN-004 原文缺失，本叶的 O 项对账**只以任务正文 + 变更档 + 产品代码为准**，**不冒充对原始 GN-004 条文的逐条核对**（见 §5 U-1）。

---

## 1. 探针与命令

新增文件（均在本叶写面内）：

- `probe/probe_wp07_lock.py`（主探针：7 case，`--case <name>`；两跑制 + 器械自检 + 代码级时间墙）
- `probe/worker_lock_holder.py`（跨进程崩溃释放 case 的子进程：取锁 → 写 READY → sleep；仅 `CREATE_NO_WINDOW` + 文件重定向，无 PIPE）

代码级墙：`CASE_WALL_S=120`、`READY_WALL_S=30`、`EXIT_WALL_S=20`、`POLL_S=0.05`；每 temp 目录 `finally` 删除；子进程 `creationflags=0x08000000`。

F40 唯一入口命令（快批 6 case）：

```
python test_reports/_harness/test_entry_adapter.py ^
  --script landing\GL_C\WP07\impl\lock\probe\probe_wp07_lock.py --script-arg=--case --script-arg=busy_storage ^
  --script ... --script-arg=--case --script-arg=busy_index ^
  --script ... --script-arg=--case --script-arg=readonly ^
  --script ... --script-arg=--case --script-arg=crash_release ^
  --script ... --script-arg=--case --script-arg=order_union ^
  --script ... --script-arg=--case --script-arg=cad15 ^
  --case-id busy_storage --case-id busy_index --case-id readonly ^
  --case-id crash_release --case-id order_union --case-id cad15 ^
  --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun ^
  --approval-ref "GL_C_WP07_LOCK_CONTRACT_sec5" ^
  --evidence-dir <abs>\evidence\fast_run --cwd D:\eureka_agent
```

1e4（经全局重活锁）：

```
python test_reports/_harness/heavy_case_lock.py run --owner GL-C-WP07-LOCK --timeout 300 -- ^
  python test_reports/_harness/test_entry_adapter.py ^
  --script ...\probe_wp07_lock.py --script-arg=--case --script-arg=full_1e4 --case-id full_1e4 ^
  --case-timeout-s 120 --whole-timeout-s 300 --approved-overrun ^
  --approval-ref "GL_C_WP07_LOCK_CONTRACT_sec5" ^
  --evidence-dir <abs>\evidence\full_1e4_run --cwd D:\eureka_agent
```

---

## 2. 逐案 RED / GREEN + 实测数字 + 器械自检

> 坐标：`shards=8`（`SHARD_COUNT_DEFAULT`），`tmp` 为每案新建临时目录。

### 2.1 第二写者 busy — storage（`busy_storage`）

| 侧 | 断言 | 结果 |
|---|---|---|
| RED-1（裸 sqlite 对照） | 两条裸 `sqlite3.connect`，第二条 `INSERT` 成功，`count==1` | **成立**（无锁时第二写者确实能写） |
| RED-2（真实构造路径，锁禁用 + legacy） | `SqliteStorage._acquire_writer_lock` monkeypatch 为 Noop，两实例 `open` 均成功、`w2.read_only is False` | **成立** |
| GREEN（真锁，durable 默认） | `w1.open` 持锁 → `w2.open` → **`CUI-E-206`**；`w1.close()` 后 `w2.open` 成功 | **PASS** |

器械自检：`w1._writer_lock is not None`（真持句柄）+ `<tmp>/cui.db.writer.lock` 存在（观测动作确实发生）→ 通过。RED 两跑均成功 ⇒ 判据非恒真。

### 2.2 第二写者 busy — index（`busy_index`）

| 侧 | 断言 | 结果 |
|---|---|---|
| RED（锁禁用） | monkeypatch `idx._WriterFileLock=Noop`，两个 `ShardedIndex(tmp, shards=8)` **均构造成功** | **成立** |
| GREEN（真锁） | 第二个 `ShardedIndex` → **`IDX-E-BUSY`**；`a.close()` 后重开成功并 `upsert/get_anchor` 正常 | **PASS** |

器械自检：`a._writer_lock is not None` + `<tmp>/.writer.lock` 存在 → 通过。

### 2.3 只读不锁（`readonly`）

- 同一持锁状态：第二**写者** `open` → `CUI-E-206`（区分力对照）；
- **`open(tmp, read_only=True)` 成功**，`ro.read_only is True`，`ro.replay_journal()==[]`（真读到）。
- 器械自检：`ro._writer_lock is None`（未取写锁）+ 上述写者拒绝 ⇒ 只读路径确实绕开写锁而非恒真。**PASS**。

### 2.4 跨进程崩溃释放（`crash_release`）

子进程取锁 → 写 `READY`（含自身 PID）→ 父等待 READY（≤30s）→ 父 open 得 busy → `terminate()`（无 clean release）→ 父重开成功。

| 面 | 子 PID | READY | 父 busy | kill→可重开 |
|---|---|---|---|---|
| storage | 4052 | ✓ `pid=4052` | `CUI-E-206` | **0.008s** |
| index | 31640 | ✓ `pid=31640` | `IDX-E-BUSY` | **0.171s** |

器械自检：READY 文件含真实 PID、父 busy 命中、`child.poll() is not None`（子确实已死）、重开成功（storage 可写 / index 可 `upsert+get_anchor`）→ 通过。OS 字节锁在进程死亡后自动释放，无 stale 接管逻辑。

### 2.5 顺序 A→B 并集（W-VERIFY-1，`order_union`）

- A 写 20 锚点 → `close()`；B 同 `data_dir` 写 20 锚点 → `close()`；重开读回。
- 实测：空库 **`mmr_state.leaf_count` 合计 = 0**；重开 **live rows = 40**（40 个 id 全部 `get_anchor != None`，**无静默丢写**）；**`leaf_count` 合计 = 40**。
- 独立逐 shard 期望（按 `anchor_id` 哈希）与实测完全一致：
  `{shard_0:8, shard_1:6, shard_2:2, shard_3:3, shard_4:4, shard_5:8, shard_6:6, shard_7:3}` = 40。
- root 一致性（单实例同序 replay：`apply(A)` 后 `apply(B)`）：**`root_equal_replay = True`**（`root` 逐字一致）。
- RED：断言 `leaf_sum == 39` **必红**（已 `AssertionError`）⇒ 判据有区分力。
- **口径冲突**：任务原文括注「（空库 41）」在本代码上**不可复现**——空库为 0、并集为 40（见 §5 U-2）。

### 2.6 C-AD-15 非恒真判据（`cad15`）

- 作用域声明：**`ShardedIndex.apply_changes` 四计数**；storage journal 幂等为**单列独立检查**（下方）。
- 场景：先 seed 1 行（`rv0=0`），再对同一 `anchor_id` 连续 `apply_changes` **N=10** 次（第 5 次**重复 payload**）；独立读回 storage 真值（非返回字典）：

| 量 | 值 |
|---|---|
| `applied_total`（累加返回 `applied`） | **10** |
| `gen0 → gen1`（manifest 分片 generation） | 2 → **12**，`gen_delta = 10` |
| `rv0 → rv1`（`anchors.row_version`） | 0 → **10**，`rv_delta = 10` |
| GREEN 断言 | `gen_delta == applied_total` ✓、`rv_delta == applied_total` ✓、`rv1 == applied_total` ✓ |
| RED（反事实） | `gen_delta == applied_total-1`、`rv_delta == applied_total-1` **均必红**（已 `AssertionError`） |
| storage journal 幂等单列 | 同 `idempotency_key` 二次 append → `idempotent=True`、同 `seq`、`COUNT(*)=1` |

=> 判据可失败（非构造恒真）。**注意口径**：`generation` 绝对值为 `12` 而非 `10`（初始化=1 + seed flush 计 1），故有意义的独立真值是**增量** `gen_delta`；`row_version` 绝对值恰为 10（见 §5 U-3）。

### 2.7 1e4（`full_1e4`）

- 单写者 `apply_changes` 生成器写入 10,000 行：`accepted = applied = 10,000`，`explicitly_rejected = idempotent_duplicates = 0`。
- 独立真值：`rows()`=**10000**、raw `COUNT(deleted=0)`=**10000**、`mmr_state.leaf_count` 合计=**10000**。
- RED：`applied == 9999` **必红**。
- 实测 apply 耗时 **0.203s**（整案 `wall_actual=1.042s`）→ 远低于 30s；仍经全局重活锁跑以产出 O-7 快照（见 §4）。

---

## 3. F40 六值状态与证据

| 运行 | case | PASS | FAIL | BLOCKED | UNDECIDABLE | STALL | TIMEOUT | exit | 证据 |
|---|---|---|---|---|---|---|---|---|---|
| fast_run | 6 | **6** | 0 | 0 | 0 | 0 | 0 | 0 | `probe/evidence/fast_run/summary.json` + 6 case 目录 |
| full_1e4_run（重活锁内） | 1 | **1** | 0 | 0 | 0 | 0 | 0 | 0 | `probe/evidence/full_1e4_run/summary.json` |

- 合计 **7/7 PASS**；`wall_actual`：busy_storage 0.535 / busy_index 1.052 / readonly 0.532 / crash_release 1.063 / order_union 1.063 / cad15 0.542 / full_1e4 1.042（秒）。
- 每 case 证据契约齐备（`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`）；`orphans=[]`。
- 审批：`approved_overrun=true`，`approval_ref="GL_C_WP07_LOCK_CONTRACT_sec5"`，`human_approved=false`（未请求 >300s）。

---

## 4. 重活锁快照（O-7）

- 命令：`heavy_case_lock.py run --owner GL-C-WP07-LOCK --timeout 300 -- python ...adapter...`。
- `heavy_case_last_run.json`：`status=PASS`、`owner=GL-C-WP07-LOCK`、`elapsed_s=1.729`、`timed_out=false`、`exit_code=0`、`avail_mb_before=10680 / after=10654.9`。
- **快照（不引用可变单例）**：`probe/heavy_case_last_run.snapshot.json`（由 `test_reports/_harness/heavy_case_last_run.json` 复制）。

---

## 5. 不可判定 / 口径待确认（如实登记，不伪报）

- **U-1（对账范围）**：`GL_C_WP07_LOCK_ADDENDUM.md` 与 `GN004_WP07_REVIEW.md` 缺失 ⇒ O-1/O-2/O-4/O-6/O-7 的逐条对账**当前不可判定**；本叶仅按任务正文与变更档验证行为面。
- **U-2（「空库 41」字面）**：本代码 `shards=8`、空库 `leaf_count=0`、A20+B20 并集=40，**无法复现 41**。已按代码实测断言「并集=40 + 独立逐 shard 期望一致 + root 一致」，**未把 41 写成通过**。需上游确认该字面是否另有 shards/场景前提。
- **U-3（`final_generation` 口径）**：manifest `generation` 绝对值 = 12（初值 1 + seed 1 + 10），**不等于** `applied_total=10`；有意义的非恒真真值是**增量** `gen_delta=10`。`row_version` 绝对值 = 10 = `applied_total`。若上游坚持「绝对 generation == applied_total」，该断言在本实现下会红——属口径分歧，非产品回归。
- **U-4（平台边界）**：锁语义仅在本机 NTFS + `msvcrt` 实证；SMB/NFS 未测（承接 Leaf-1 R-3）。

---

## 6. 实际写过的路径

- `landing/GL_C/WP07/impl/lock/probe/probe_wp07_lock.py`（新建）
- `landing/GL_C/WP07/impl/lock/probe/worker_lock_holder.py`（新建）
- `landing/GL_C/WP07/impl/lock/probe/evidence/fast_run/**`（F40 产出：summary + 6 case 证据）
- `landing/GL_C/WP07/impl/lock/probe/evidence/full_1e4_run/**`（F40 产出：summary + case 证据）
- `landing/GL_C/WP07/impl/lock/probe/heavy_case_last_run.snapshot.json`（复制快照）
- `landing/GL_C/WP07/impl/lock/probe/LEAF2_REPORT.md`（本报告）
- 工作区外临时校准脚本：`C:\Users\jopsa\AppData\Local\Temp\opencode\calib_wp07.py`（仅标定，未入仓）

**未写**：产品 / `tests/**` / `public/**` / `.trae/**` / `.anchors/**` / `.eureka/**` / cherry / 根 `AGENTS.md` / `current-note.md`。

---

## 7. 残留（Residual）

- **R-1**：必读两份文档缺失，O 项逐条对账不可判定（U-1）；建议补齐原文后复对。
- **R-2**：按指令**未跑** 1e6 / dev / live，未重启核/桥，未 `pip`，未弹窗；仅经 F40 适配器跑本轮 7 case + 重活锁。
- **R-3**：`order_union` 的逐 shard 分布取决于 `anchor_id` 哈希（本环境实测 40）；root 一致性仅在「A 先于 B、单实例同序」下验证通过。
- **R-4**：`cad15` 的 generation 用**增量**真值（U-3）；`row_version` 绝对/增量均等于 10。
- **R-5**：`heavy_case_lock.py run` 本身在终端无 stdout 输出；结论以 `heavy_case_last_run.json`（exit/timed_out/elapsed）与 F40 证据为准，非「无输出=无结果」。
- **R-6**：本报告为通道 A 探针叶自述，**其数字需独立方复算**；本叶自审不算独立验证；未做通道 B / 人类活测；不宣称整体闭合。

---

## 8. 复算命令

```
python test_reports/_harness/test_entry_adapter.py --script landing\GL_C\WP07\impl\lock\probe\probe_wp07_lock.py --script-arg=--case --script-arg=all --case-id all --case-timeout-s 120 --whole-timeout-s 120 --evidence-dir landing\GL_C\WP07\impl\lock\probe\evidence\recompute --cwd D:\eureka_agent
python test_reports/_harness/heavy_case_lock.py status
```
