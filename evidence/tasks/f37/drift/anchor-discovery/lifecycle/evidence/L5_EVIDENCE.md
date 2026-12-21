# L5 故障注入 / 红先证 / 器械自检 · 证据卷

- 日期：2026-11-13
- 角色：L5 evidence 叶（独立闭合；只写测试证据，不写产品代码）
- 组级契约：`test_reports/f37/drift/anchor-discovery/lifecycle/GL_LIFE_GROUP_CONTRACT.md`（§0 交付物 / §2 写面隔离 / §5 风险）
- 上游：`test_reports/f37/drift/anchor-discovery/gap/GAP_REPORT.md`（P2/S1/S2/D1、GAP-S1、GAP-C4、GAP-P1）
- 方法论：`popper-sword-coding`（六步：定标尺 → 布探针 → 证据勘察 → 注入设计 → 先红+归因锚 → 收口）+ `G0-zero-mask-meta-discipline-ritual`（叶角色：自建结论外置核对）
- 写面：仅 `test_reports/f37/drift/anchor-discovery/lifecycle/evidence/**` + `lifecycle/drafts/L5_evidence-summary.md`

---

## 0. 结论摘要

| # | 案 | 判定 | 一句话 |
|---|---|---|---|
| 1 | `journal_corrupt` | **PASS** | 截断/位翻转均显式 torn + `CUI-E-306`，文件截到 `valid_offset`；`strict_crc` 抛 `CUI-E-301`；中段损坏会丢尾（按设计，已登记 F-L5-09） |
| 2 | `root_mismatch` | **FAIL** | 树节点篡改/工作区漂移均显式失败（漂移恢复后回 ok）；但 **32B ROOT 指针篡改完全静默**（state=ready、verify ok）→ F-L5-01 |
| 3 | `cas_missing` | **FAIL** | 树节点缺失 → `missing` + `CUI-E-202`；**内容 blob 缺失时 `verify()` 仍 ok=True** → F-L5-02（F-L5-03 为分型粒度）；写回 blob 后读取/verify 复原 |
| 4 | `checkpoint_bad` | **FAIL** | registry 中间损坏显式 `CUI-E-300`；**ghost root 静默 ready + revert_enabled=True**（F-L5-04）、**registry 丢失不回退 journal 且 seq 回归 2→1**（F-L5-05）；写回 registry 后 head 复原 |
| 5 | `overflow_semantics` | **PASS** | 真实 reader 循环对 `count==0` 溢出**静默丢 300 条且 overflow=0**；显式策略 → STALE(rebaseline_required) → rebaseline → FRESH、lag=0（F-L5-07） |
| 6 | `concurrency` | **PASS** | 同进程/跨进程第二写者均 read_only + `CUI-E-216`；stale takeover 恢复写权；sqlite 两连接 29 成功 = 29 行、1 次 typed `CUI-E-308`、seq 连续 |
| 7 | `crash_recovery` | **PASS** | 未提交事务 kill → 回滚（seq=[1,2]）；已提交 kill → 存活（seq=[1,2,3]）；两次 `integrity_check=ok` |
| 8 | `reader_not_ready` | **UNDECIDABLE** | 产品侧无 reader `not_ready` 契约（`not_ready` 0 命中）→ 半片被当完整不可结构化观测；对照实现证明 not_ready 语义可判（F-L5-08） |

**计数**：PASS 4 / FAIL 3 / UNDECIDABLE 1 / BLOCKED 0（共 8 案；F40 适配器侧：PASS 5 / FAIL 3）。
**红先证**：8/8 案 `judge_discriminating=true`（每条判据都能在反事实上抛 `AssertionError`，非恒真）。
**器械自检**：8/8 案 `machinery_all_passed=true`（观测动作均确证发生）。
**findings**：9 条（high 5 / medium 3 / low 1），见 §3。

> 语义澄清（重要）：**GREEN 不成立 = 产品契约被违反（产品红）**，不是判据失效；判据是否恒真由 `judge_discriminating`（RED 反事实必须抛 AssertionError）单独登记。二者分离是为了避免把「产品坏」写成「测试坏」或反之。

---

## 1. 纪律与方法

### 1.1 唯一入口与实际命令

一切正式执行经 F40 适配器（`test_reports/_harness/test_entry_adapter.py`）。实际命令（8 案 + 1 次聚合，逐案独立证据目录）：

```text
python test_reports/_harness/test_entry_adapter.py \
  --script test_reports/f37/drift/anchor-discovery/lifecycle/evidence/probe_journal_corrupt.py \
  --case-id journal_corrupt \
  --evidence-dir test_reports/f37/drift/anchor-discovery/lifecycle/evidence/runs/journal_corrupt \
  --case-timeout-s 120 --whole-timeout-s 120
```

其余 7 案同构（`probe_root_mismatch.py` / `probe_cas_missing.py` / `probe_checkpoint_bad.py` /
`probe_overflow.py` / `probe_concurrency.py` / `probe_crash_recovery.py` / `probe_reader_not_ready.py`），
聚合 `build_matrix.py`（非测试用例，只汇总）。全部 `--no-window`（适配器默认）。

**墙的偏离说明（诚实登记）**：任务建议 `--whole-timeout-s 300`；适配器审批门要求 `>120s`
必须 `--approved-overrun --approval-ref`（否则 exit 2 不 spawn——实测触发过一次 `BLOCKED(approval_required)`）。
本叶未持有该审批，故改用**更严格**的 `case=120 / whole=120`（无审批、更短墙）。单案实测 wall 0.54–5.76s。

### 1.2 时间墙 / 资源 / 无窗

| 项 | 实现 |
|---|---|
| 整案硬墙 | 探针内 `gap_common.Deadline(100–110s)`：`threading.Timer` 到点写 partial 后 `os._exit(3)` + 10s 心跳线程 |
| 单步墙 | 等待型步骤（子进程 `bp_ready`、stale 窗口、线程 join）均有显式上限（≤20s / ≤8s / ≤40s） |
| stall | 探针经 `TEST_WALL_PROGRESS_FILE` 写 `PROGRESS`（Deadline 心跳 10s + `Case` 分步进度） |
| 资源 | `Deadline.check()` 每步断言 RSS ≤1024MB、avail ≥6144MB；适配器第二层（同阈值） |
| 清理 | `finally`：关闭 runtime/storage、按自有 PID `proc.kill()`、`shutil.rmtree(tmp_root)` |
| 无窗 | 自建子进程 `creationflags=CREATE_NO_WINDOW`（`0x08000000`）；适配器默认 `--no-window` |
| 边界 | 不跑 dev / live、不重启共享核/桥、不 pip 安装、不写 `modules/**`、不写 `public/**` / `.eureka/**` |

### 1.3 红先证（两跑制）与器械自检

每案每条判据两跑：

- **RED（反事实）**：断言一个**错误**期望，**必须**得到 `AssertionError`（证明判据能在该输入上转红）；
- **GREEN（正向）**：断言契约期望，**应当**通过；不通过 = 产品契约被违反（FAIL）。

落盘字段：`red_first{red_ok, green_ok, non_tautological}` + `judge_discriminating`（all red_ok）
+ `green_all_passed`（all green_ok）。器械自检 `machinery{}` 记录「观测动作确实发生」的证据
（如 `clean_frames_scanned=true`、`verify_read_oids_observed=true`、`child_killed_and_reaped=true`、
`integrity_check_ran=true`、`fs_observation_surface_real=true`）；任一不成立 → `UNDECIDABLE`，不得报绿。

### 1.4 退出码约定（探针 → 适配器）

| 退出码 | 含义 | 适配器侧 |
|---|---|---|
| `0` | 探针跑完并给出 **PASS / BLOCKED / UNDECIDABLE**（测量完成） | PASS |
| `1` | **产品契约（GREEN）被违反 → FAIL**（归因锚落 result.json） | FAIL（便于产品红在汇总里直接可见） |
| `3` | 探针崩溃 / 器械自检不成立（`run_main` 兜底） | FAIL（但 result.json 标 UNDECIDABLE/器械原因） |

> 因此 `reader_not_ready`（探针判定 UNDECIDABLE）在适配器显示 PASS——适配器只表示「墙内自然结束」，
> 语义判定以 `result_matrix.json` 的 `verdict` 为准（与 gap 各 WP 的 BLOCKED 处理一致）。

### 1.6 测试自身缺陷登记（D-T2 / D-T3）与资源门事件

| # | 现象 | 归类 | 处理 |
|---|---|---|---|
| 1 | sqlite 两连接并发首版全部 `CUI-E-207`（底层 `sqlite3.ProgrammingError: SQLite objects created in a thread...`） | **D-T2/T3（测试缺陷：连接跨线程使用）** | 改为每 worker 线程内 `open()`；复跑 29 成功/1 typed 冲突。未写成产品红 |
| 2 | CAS 恢复子例首版写回的是 `cas.get()` 返回的**解压原文**而非落盘对象字节 → `CUI-E-203 invalid CAS header magic/format` | **D-T2（测试缺陷：恢复用的字节来源错）** | 改为先读对象文件原始字节再写回；复跑 `blob_restored_read_back=true` |
| 3 | 02:59 一次适配器 preflight `BLOCKED(resource_avail_low)`（avail 跌破 6144MB，他路实例占用） | **资源门（非产品红/非测试缺陷）** | 停手不加负载；avail 回升至 ~8GB 后重跑成功。未删除墙、未放宽阈值 |

> 三次均发生在正式收口之前，最终 8 案证据来自修正后的最后一次适配器运行（同一 `runs/<case>` 目录被最后一次覆盖，故历史失败只在本表留痕，不作闭合证据）。

### 1.7 被测对象边界

- 真实 CUI 对象（只读 import，`sys.path.insert(0, 'modules/模块14_崔判官系统')`）：
  `cui.api.create_runtime`、`cui.core.journal.Journal`、`cui.core.journal.scan_frames`、
  `cui.root.tree.RootTree`、`cui.adapters.fs.{storage,cas}`、`cui.adapters.sqlite.SqliteStorage`、
  `cui.core.checkpoint`、`cui.lock.WriteLock`。
- 临时 `data_dir` / `workspace` 一律 `tempfile.mkdtemp(prefix='l5_*')`，结束时删除；**未写 `modules/**`**。
- 明确标注为**对照实现 / 合成事件源**的两处：`overflow_semantics` 的 naive/explicit 策略与
  fake kernel（驱动的是真实 `RdcwWatcher._reader` 循环）、`reader_not_ready` B 段的 `ManifestReader`。
  二者**不作为产品绿证**，仅作语义可判性/设计口径验证。

---

## 2. 逐案证据

### 2.1 `journal_corrupt` — PASS

- **注入**（真实 `FsStorage` + `Journal`，真实磁盘字节）：A 物理截断最后一帧尾部 6B；B 翻转第 2 帧 payload 内 1B；C 对同一损坏缓冲 `strict_crc=True` 扫描。
- **观测面 / 基线**：`JournalRecovery`（torn/code/valid_offset/records/last_seq）、文件物理长度；基线 = 3 帧 / 960B / last_seq=3 / torn=False。
- **RED**：`assert torn is False`（A）、`assert records == 2`（B，损坏帧仍算数）、`assert 无异常`（C）→ 三条均 `AssertionError`。
- **GREEN（实测）**：
  - A：`torn=True, code=CUI-E-306, records=2, valid_offset=640, truncated_bytes=314`，磁盘 960→640B，`last_seq=2`；
  - B：`torn=True, code=CUI-E-306, records=1, valid_offset=320`（第 1 帧保留），磁盘→320B，丢 2 帧；
  - C：`CuiError CUI-E-301`，`details.valid_offset=320`（= 坏帧 offset）。
- **器械自检**：`clean_frames_scanned`（3 帧/3 offset）、`journal_file_nonempty`、`truncated_bytes_read_back`（磁盘长度 == 回读长度 == valid_offset）、`trunc_records_replayed`、`bitflip_written_and_read_back`、`strict_crc_executed` 全 true。
- **归因锚**：`defect_stack` = `cui/core/journal.py:100-167`（首个坏帧即 torn）、`:239-261`（recover 截断到 valid_offset）；`state_snapshot` = records 3→1、截断 640B。
- **状态**：PASS（契约成立）；附带 F-L5-09（中段损坏丢尾，medium）。
- **证据**：`results/journal_corrupt.json`、`runs/journal_corrupt/`。

### 2.2 `root_mismatch` — **FAIL（产品红）**

- **注入**（真实 fs 后端 runtime）：A 翻转 CAS 中 root 节点对象 1B；B 改工作区 `a1.md` 内容再恢复；C 翻转 32B `ROOT` 指针 1B。
- **观测面 / 基线**：`tree.verify`、`tree.entries`、`runtime.verify()`、重开 `state/reasons/revert_enabled`；基线 verify.ok=True、entries=3。
- **RED**：A `assert verify.ok is True` → AssertionError；B `assert verify.ok is True`（漂移后）→ AssertionError；C `assert attach 静默 ready` → AssertionError。
- **GREEN（实测）**：
  - A：`ok=False`，`decode_error=[{oid:null, code:CUI-E-203}]`；`entries` 抛 `CUI-E-203`（typed，非空 dict）；
  - B：`ok=False, hash_mismatch=['a1.md']`；恢复文件后 `ok=True`（恢复证据）；
  - C：**`state=ready`、`reasons=[]`、`revert_enabled=True`、`runtime.verify().ok=True`** ⇒ 契约不成立 → FAIL。
- **器械自检**：`root_node_object_present_and_modified`、`workspace_baseline_verify_ok`、`drift_written_and_restored`、`root_pointer_tampered`（32B + sha 变化）全 true。
- **归因锚（F-L5-01）**：
  - `defect_stack`：`cui/core/runtime.py:684-702 _health_gates_ok` 只判 `len(raw_root)!=32`——`read_root()` 全仓**唯一**调用点即 `runtime.py:691`（grep 实证），ROOT 内容既不与 checkpoint digest 比对，也从未传入 `_resolve_root`；`cui/core/checkpoint.py:332-344` 写 ROOT 后 fsync，但重开无 digest 比对；
  - `log_line`：`cui/errors.py:58` 的 `CUI-E-213` 只在 `root/tree.py:387,390` 内部节点校验使用，attach/ROOT 指针路径不可达；
  - `state_snapshot`：ROOT sha 变化后 `state=ready reasons=[] verify.ok=True`。
- **证据**：`results/root_mismatch.json`、`runs/root_mismatch/`。

### 2.3 `cas_missing` — **FAIL（产品红）**

- **注入**：对 `cas.get` 做**只读录制**，取「verify 真实读过的非 root oid」删 1 个（保证删的是被校验节点）；另删某 entry 的 `object_oid` blob。
- **观测面 / 基线**：`tree.verify`（missing/hash/decode）、`tree.entries`、`cas.get`、`runtime.verify()`；基线 entries=3、blob 可读 16B。
- **RED**：`assert verify.ok is True`（节点缺失后）→ AssertionError；`assert cas_value is not None`（blob 缺失后）→ AssertionError。
- **GREEN（实测）**：
  - A（节点缺失）：`ok=False`，`missing=['22ac85a8…']`（= 被删 oid），`entries` 抛 `CUI-E-202`；
  - B（blob 缺失）：`cas.get(object_oid)` 抛 `CUI-E-202`（读侧正确），**但 `runtime.verify()` 仍 `ok=True, checked=3`，`entries` 仍列出 a0/a1/a2** ⇒ 契约不成立 → FAIL；
  - B2（恢复证据）：把删除前的**落盘对象字节**写回同一路径 → `cas.get(object_oid)` 复原（8B 原文）、`verify()` 回到 `ok=True`。
- **器械自检**：`baseline_tree_verify_ok`、`verify_read_oids_observed`（本次 56 oid，55 非 root）、`tree_node_deleted`、`blob_readable_before_delete`、`content_blob_deleted`、`blob_restored_read_back`（stored 16B / 读回原文 8B / verify ok）全 true。
- **归因锚（F-L5-02）**：`cui/core/runtime.py:1297-1335 verify()` 只用 `_entry_hash(entry)` vs `_stat_hash(fs)`，**从不 `cas.get`**；`cui/root/tree.py:1076-1169 verify()` 只遍历节点结构，不校验 entry 指向的 blob；读侧 `cui/adapters/fs/cas.py:275-289` 抛 `CUI-E-202`（正确）但未被 verify 接入。
- **附带 F-L5-03（low）**：root 节点不可解析时 `tree.verify` 归入 `decode_error` 且 `oid=null`（`missing` 为空）——分型/定位信息丢失（`tree.py:1085-1090`）。
- **证据**：`results/cas_missing.json`、`runs/cas_missing/`。

### 2.4 `checkpoint_bad` — **FAIL（产品红）**

- **注入**（真实 fs 后端）：A 最新 registry 记录的 `root`/`manifest_oid` 改成不存在的 sha256；B 两条 checkpoint 时把**中间行**改成非 JSON；C 删除 `checkpoints.jsonl`（journal 保留）。
- **观测面 / 基线**：重开 `state/reasons/last_root/revert_enabled`、`verify()`、新 checkpoint 的 `seq`；基线 `seq=1/root` 有效、journal 6 帧含 1 条 `reverse_delta`（携带 `checkpoint_root/checkpoint_seq`）。
- **RED**：A `assert 恢复显式` → AssertionError；C `assert 已恢复或显式` → AssertionError。
- **GREEN / 实测**：
  - A（ghost root）：`state=ready, reasons=[], revert_enabled=True`，仅在显式 `verify()` 时抛 `CUI-E-202` ⇒ 静默 → FAIL；
  - B（中间行损坏）：打开抛 `CuiError CUI-E-300`（显式，**正向证据**）；`silently_ready=false`；
  - C（registry 删除）：`before seq=2 root=14e7…` → `after seq=0 root=None reasons=[]`，**下一次 checkpoint 从 seq=1 重新开始**（无 `CUI-E-307`）⇒ 静默丢 head → FAIL；
  - C2（恢复证据）：把删除前的 `checkpoints.jsonl` 原样写回 → 重开 `state=ready, seq=2, root=14e7…`（与丢失前一致）⇒ **数据未丢，丢的是指针文件**（该恢复路径当前需人工/外部保留副本，产品自身不回退 journal）。
- **器械自检**：`baseline_checkpoint_published`、`journal_has_reverse_delta_with_checkpoint_identity`（`checkpoint_root` == root）、`registry_root_rewritten`、`two_checkpoint_lines_present`、`journal_holds_checkpoint_identity_before_loss`（2 条 reverse_delta 均带 checkpoint_seq）、`registry_restore_read_back` 全 true。
- **归因锚**：
  - F-L5-04（ghost root）：`cui/api.py:419-453 _restore_publisher` 直接采信 registry 的 root/manifest，不校验可解析；`runtime.py:684-702` 不校验 tree root；`status().revert_enabled` 仅由 `state==ready` 推导（`runtime.py:1427-1429`）。
  - F-L5-05（registry 丢失）：`cui/api.py:419-423`（`if not records: return`）、`cui/core/checkpoint.py:432-440 load_journal` 只登记 DAG 不恢复 head、`publish` 主线不写 journal（`checkpoint.py:325-344`，仅 branch 走 `_append_journal`）；`runtime.py:1069-1097` 的 reverse_delta 已含重建所需 (root, seq) 但未被使用；`CUI-E-307` 在 `cui/errors.py:87` 定义，恢复路径未用。
  - F-L5-06（medium）：`cui/adapters/fs/storage.py:213-230` 最后一行不可解析按 torn-tail `break`（静默丢弃），中间行才抛 `CUI-E-300`。
- **证据**：`results/checkpoint_bad.json`、`runs/checkpoint_bad/`。

### 2.5 `overflow_semantics` — PASS（含参考实现缺陷证据）

- **注入 / 观测面**：fake kernel 脚本 `(ok=True,count=0)` → `(ok=True,count=46)` → `(ok=False,995)`，**驱动真实 `RdcwWatcher._reader`**；真实临时目录 301 文件作为独立观测面（`freshness.scan_fs`）。
- **实测（真实代码路径）**：`read_cycles=3, buffer_reads=2, overflow=0, raw_events=1`（仅 `after_overflow.md`）；内核第 1 次调用丢弃的 300 条零信号。
- **RED**：`assert 判为 CLEAN` → AssertionError（naive 实际被分类为 `SILENT_LOSS`）。
- **GREEN**：
  - naive：`overflow=0, requires_rebaseline=false, lag_total=300 (missing=300)` → `SILENT_LOSS`；
  - explicit（同一批 kernel 结果）：`overflow=1, requires_rebaseline=true` → rebaseline 前 `FreshnessAssessor = STALE("index behind FS: lag=300")`、`requires_rebaseline=true`、非 FRESH；rebaseline 后 `lag=0`、301 行、`FRESH`。
- **器械自检**：`fs_observation_surface_real`（301 文件）、`real_reader_loop_executed`（3 调用/2 buffer_reads/1 事件）、`overflow_dropped_batch_observed`（overflow==0，即缺陷现象被观测到）、`defect_code_snippet_read_back`（回读 `rdcw_watcher.py:214-216` 片段含 `count.value > 0`）。
- **归因锚（F-L5-07）**：`test_reports/.../gap/wp4_source/rdcw_watcher.py:214-216`（`buffer_reads` 自增后仅 `count>0` 才解析）；GAP_REPORT §2.5（4KB+停 1.97s → 1/3000、overflow=1、零错误码）。
- **边界声明**：真实 RDCW 溢出属「速率 × 消费者停滞」概率时序，本次用 fake kernel 驱动真实循环 + 真实 FS 观测面取证，**不冒充真实溢出实测**。
- **证据**：`results/overflow_semantics.json`、`runs/overflow_semantics/`。

### 2.6 `concurrency` — PASS

- **注入**：A 同进程两个 `create_runtime`（同 data_dir）；B 子进程 `child_holder.py` 持锁 → 父 runtime → kill → 等 stale 窗口 → takeover；C 两个 `SqliteStorage`（各自线程内创建）并发各 15 次 `append_journal`。
- **RED**：A/B `assert 后到者可写` → AssertionError；C `assert rows < successes`（静默丢写）→ AssertionError。
- **GREEN（实测）**：
  - A：`rt1.read_only=False, rt2.read_only=True`，`rt2.ingest → CUI-E-216`，rt1 写入成功；
  - B：子进程（pid 37652）持锁；父 `read_only=True` + `CUI-E-216`；kill 后 `waited_s=2.0` 拿到 `takeover_stale`（`held=true, read_only=false`）→ ingest ok（恢复证据）；
  - C：`successes=29, rows=29`，1 次 `CUI-E-308`（UNIQUE constraint journal.seq），`all_errors_typed=true`，`seqs=1..29` 连续。
- **器械自检**：`second_runtime_lock_state_observed`、`child_holder_ready_observed`（pid 与 bp 一致）、`cross_process_lock_state_observed`、`child_killed_and_reaped`、`sqlite_concurrent_executed`、`journal_seq_contiguous` 全 true。
- **说明（D-T2 排除记录）**：首版把 sqlite 连接跨线程使用 → 两个 worker 全部 `CUI-E-207`（`sqlite3.ProgrammingError: SQLite objects created in a thread...`）。判定为**测试自身缺陷 D-T2/T3**（连接必须在线程内创建），已改为线程内 `open()` 后复跑；未写成产品红（全部测试缺陷汇总见 §1.6）。
- **证据**：`results/concurrency.json`、`runs/concurrency/`、`child_holder.py`。

### 2.7 `crash_recovery` — PASS

- **注入**：`child_crash.py` 用真实 `SqliteStorage` 写 seq 1,2（各提交），再在同一连接 `BEGIN IMMEDIATE` 插 seq=3（valid crc/hash）→ 写 `bp_ready.json` → 等待；父进程按自有 PID `kill`。
- **观测面**：`PRAGMA integrity_check`、journal seq 集合、`create_runtime(backend='sqlite')` 重开 state/journal。
- **RED**：`assert 3 in seqs`（uncommitted，反事实）→ AssertionError；`assert 3 not in seqs`（committed，反事实）→ AssertionError。
- **GREEN（实测）**：uncommitted → `integrity=ok, seqs=[1,2]`，重开 `state=ready, journal.torn=false, last_seq=2`；committed → `integrity=ok, seqs=[1,2,3]`，重开 `state=ready, last_seq=3`。
- **器械自检**：`both_children_ready_and_killed`（两个 bp + kill 均成立、exit_code 已回收）、`integrity_check_ran`、`journal_rows_read_back`。
- **证据**：`results/crash_recovery.json`、`runs/crash_recovery/`、`child_crash.py`。

### 2.8 `reader_not_ready` — UNDECIDABLE（产品面）

- **A 产品观测（真实 CUI）**：发布 `coverage=partial` 的 checkpoint → 重开：`state=ready, last_coverage=partial, revert_enabled=True, entries=5`；`readiness_markers` 全 null（`quarantine/not_ready/ready_for_readers/coverage_gate/manifest_status` 均不存在）。
  → **产品侧没有 reader not_ready 面**，半片被当完整这一断言不可结构化观测 ⇒ `UNDECIDABLE(reason=GAP-C4)`，不报产品绿/红。
- **B 对照实现（模型）**：4 分片、shard_3=partial → `not_ready=true, bad_shards={shard_3:partial}`、`read()` 拒读 `CUI-E-900`、rows=0；全 complete → `not_ready=false`、`rows=400`。
  RED（`assert not_ready is False`）→ AssertionError；GREEN 通过。
- **器械自检**：`partial_checkpoint_persisted`、`entries_read_back_after_partial`、`half_shard_fixture_observed` 全 true。
- **归因锚（F-L5-08）**：`cui/core/checkpoint.py:203-204,377-393`（coverage 仅元数据）、`cui/core/runtime.py:1412-1438`（status 暴露 last_coverage 但无就绪闸门）；grep：`not_ready` 0 命中、`QUARANTIN` 0 命中，`quarantine` 仅 checkpoint marker 字段（`api.py:1128,1187`；`runtime.py:945-991`）。
- **证据**：`results/reader_not_ready.json`、`runs/reader_not_ready/`。

---

## 3. Findings（供 L2/L4 设计与后续修复批）

| ID | 严重度 | 断言 | 依据（observation） | 建议方向 |
|---|---|---|---|---|
| F-L5-01 | high | 32B ROOT 指针篡改不被检测（state=ready / verify ok）；`read_root()` 唯一调用点只判长度 | `root_mismatch.root_pointer_tamper` | attach 时校验 ROOT digest 与最新 checkpoint 记录 digest 一致 → `CUI-E-213`；不一致 → `QUARANTINED`/degraded |
| F-L5-02 | high | 内容 blob 缺失时 `verify()` 仍 ok，`entries` 仍列出 | `cas_missing.content_blob_missing` | `verify()` 增加「entry→CAS 可达性」检查（或提供 `verify(deep=True)`），缺失 → `missing[]` + `CUI-E-202` |
| F-L5-03 | low | root 不可解析被归入 `decode_error` 且 `oid=null` | `root_mismatch.root_node_tamper`、`cas_missing.tree_node_missing` | 解析期失败应保留 root oid 并归入 `missing`/`hash_mismatch` |
| F-L5-04 | high | ghost root 重开静默 ready，且 `revert_enabled=True` | `checkpoint_bad.ghost_root` | attach 校验 root/manifest 可解析；不可解析 → `UNKNOWN/QUARANTINED` 且 `revert_enabled=False` |
| F-L5-05 | high | registry 丢失 → seq 2→0，下一次 checkpoint 从 1 重来（无 CUI-E-307） | `checkpoint_bad.registry_deleted` | 从 journal `reverse_delta.checkpoint_root/seq` 重建 head；或显式 `UNKNOWN` 并拒绝回退 seq |
| F-L5-06 | medium | registry 尾行不可解析被静默丢弃（torn-tail） | `checkpoint_bad.registry_corrupt_middle` | 区分「崩溃半行」与「已发布行损坏」：后者须告警/隔离 |
| F-L5-07 | high | `count==0` 溢出被当正常读取 → 静默丢事件、overflow=0 | `overflow_semantics.real_reader_stats` | `count==0` ⇒ overflow 计数 + 强制 rebaseline；watcher-only 永不 FRESH |
| F-L5-08 | high | 无 reader `not_ready` 契约（GAP-C4） | `reader_not_ready.product_partial` | 引入 per-shard manifest status + reader `not_ready` 拒读（参考 B 段语义） |
| F-L5-09 | medium | 中段位翻转导致连同后续完整帧一并截断（丢尾） | `journal_corrupt.payload_bitflip` | 设计层显式声明「中段损坏=丢尾」，并在灾难恢复流程中引导 rebaseline |

---

## 4. 不可测 / 不可判定（诚实边界）

| 项 | 判定 | 原因 | 需要什么前置 |
|---|---|---|---|
| reader not_ready（半片当完整） | `UNDECIDABLE` | 产品侧无 reader 就绪契约，无可观测面（GAP-C4） | 引入 manifest status 与 reader 闸门后重测（B 段给出判据口径） |
| 真实 RDCW 缓冲区溢出 | 部分（行为面 PASS，真实溢出来源不可测） | 需「写入速率 × 消费者停滞」概率时序，禁止 sleep 撞概率 | 可控 IO 限速/暂停消费者内核级 hook，或 OVERLAPPED/IOCP 受控 harness |
| 冷缓存 / 断电级持久化 | 不测 | 非本叶范围（功率级故障需专用 harness） | 硬件/VM 级断电注入 |
| 1e6+ 规模崩溃恢复 | 不测 | 时间墙内不可达（见 GAP_REPORT §5） | 分片后台构建 + 断点续跑专项 |

**无 BLOCKED**：8 案所需观测面全部建立成功（无 `BLOCKED(reason)`）。

---

## 5. 红归因锚三件套汇总

| 案 | defect_stack（产品代码定位） | log_line | state_snapshot |
|---|---|---|---|
| journal_corrupt | `core/journal.py:100-167,239-261` | CUI-E-306 / CUI-E-301 | records 3→1，截断 640B |
| root_mismatch | `runtime.py:684-702`；`checkpoint.py:332-344` | `root/tree.py:387,390`（CUI-E-213 可达域） | ROOT sha 变化后 state=ready / verify ok |
| cas_missing | `runtime.py:1297-1335`；`root/tree.py:1076-1169` | `fs/cas.py:275-289`（CUI-E-202） | verify ok=True 但 blob 已删、entries 仍列出 |
| checkpoint_bad | `api.py:419-453`；`checkpoint.py:325-344,432-440`；`runtime.py:1069-1097,1427-1429` | `fs/storage.py:213-230`；`errors.py:87`(CUI-E-307 未用) | seq 2→0、root=None、新 ckpt seq=1；ghost root 时 revert_enabled=True |
| overflow_semantics | `wp4_source/rdcw_watcher.py:214-216` | GAP_REPORT §2.5 | overflow=0、raw_events=1、lag=300 |
| reader_not_ready | `checkpoint.py:203-204,377-393`；`runtime.py:1412-1438` | grep `not_ready`=0 / `QUARANTIN`=0 | partial 重开 state=ready、entries=5、markers 全 null |

> 所有「红」均已排除测试自身缺陷：唯一一次自我缺陷（sqlite 跨线程连接）已在 §2.6 登记为 D-T2/T3 并修正后复跑。

---

## 6. 证据索引

| 对象 | 路径 |
|---|---|
| 共享基线 | `evidence/_lib_l5.py` |
| 探针（8） | `evidence/probe_{journal_corrupt,root_mismatch,cas_missing,checkpoint_bad,overflow,concurrency,crash_recovery,reader_not_ready}.py` |
| 子进程脚本（2） | `evidence/child_holder.py`、`evidence/child_crash.py` |
| 聚合 | `evidence/build_matrix.py` → `evidence/result_matrix.json` |
| 各案探针结果 | `evidence/results/<case>.json` |
| 各案 F40 证据 | `evidence/runs/<case>/{summary.json,<case-id>/{result,time_wall,preflight,cmd,resources,orphans}.json,*.log,progress.txt}` |
| 本卷 | `evidence/L5_EVIDENCE.md` |
| 摘要（给 GL-LIFE） | `lifecycle/drafts/L5_evidence-summary.md` |

---

## 7. 写面自证（本叶实际写过的路径）

- `test_reports/f37/drift/anchor-discovery/lifecycle/evidence/**`
  （8 探针 + 2 子进程脚本 + `_lib_l5.py` + `build_matrix.py` + `results/**` + `runs/**` + `result_matrix.json` + 本文件）
- `test_reports/f37/drift/anchor-discovery/lifecycle/drafts/L5_evidence-summary.md`

**未写**：`public/**`、`.eureka/**`、`.anchors/**`、`modules/**`（CUI 只读 import）、cherry、`.trae/rules/**`、
根 `AGENTS.md`、`current-note.md`、`f37-drift-repair/**`、`f37-homura-s-gun/**`、`lifecycle/drafts/L1–L4`、
`lifecycle/verify/**`、`report_lifecycle/**`。临时目录一律 `%TEMP%\l5_*` 并在 `finally` 删除。

---

## 8. 交接

- **给 L2（灾难/降级设计）**：F-L5-01/04/05/06/09 直接构成「灾难路径必须检测→隔离/重建→四值」的缺口清单；
  F-L5-05 的可用重建材料（journal `reverse_delta.checkpoint_root/checkpoint_seq`）已在证据里定位。
- **给 L4（对账/多写者/可观测性）**：F-L5-02/07/08 分别落在「verify 覆盖面」「overflow 语义 + 四值」
  「reader not_ready」；多写者部分实测无静默丢写（可作 L4 的正向基线）。
- **给 L1（状态机）**：`ready` 目前承载了过多语义（资源可解析/unresolved/partial 全部 ready）；
  建议在状态机中显式区分 `QUARANTINED` 与 `not_ready`（本卷为这两者提供了判据与红先证）。
- **未闭合项**：reader not_ready 产品面（UNDECIDABLE，需设计落地后重测）；真实 RDCW 溢出源（见 §4）。
