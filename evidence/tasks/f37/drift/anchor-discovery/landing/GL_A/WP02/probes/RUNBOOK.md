# WP-02 · L3 探针与证据运行手册（RUNBOOK）

> 组：GL-A / WP-02（CUI 持久核）。叶：L3 探针与证据。
> 本手册给出 **F40 唯一入口** 的完整命令、证据落点、每判据 RED/GREEN 映射、窗口标定依据与已知陷阱。
> **纪律**：任何正式执行 / 复跑 / 取证**必须**经 `test_reports/_harness/test_entry_adapter.py`
> （AGENTS §4.13 F40）；**禁止直跑探针**产生闭合证据。探针自身输出只是 case 的 stdout，
> 六值状态由适配器判定。

---

## 0. 边界与前置

- 只写 `probes/**` 与独立临时目录（`tempfile.mkdtemp`，`finally` 删除）。
- 不碰：`public/**`、HTM1、共享核/桥、人类 Cherry、`.anchors/**`、`.trae/**`、`current-note.md`、产品代码。
- 每个 case：`case ≤120s`、`whole ≤300s`、`step/stall 30s`、本进程 `RSS<1GB`、`avail≥6144MB`；
  同一时刻只跑 **1 个重性能 case**（`--parallel 1`）。
- 探针不 import L1/L2 私有实现做 oracle：只用 `cui.api.create_runtime` 公开入口 + `sqlite3` 直查
  （`<data_dir>/cui.db` 的 `journal` / `checkpoints` / `root` 表）。
- 所有子进程 `creationflags=0x08000000`（无窗），stdout/stderr 一律重定向到文件（禁 `PIPE`）。

---

## 1. 文件清单

| 文件 | 作用 | 退出码语义 |
|---|---|---|
| `common.py` | 事件/语料构造、`Deadline`/`StallGuard`、`Heartbeat`、RSS/avail、JSON、sqlite 直查、reverse 分组、RED/GREEN 辅助 | — |
| `probe_baseline_readback.py` | B1：durable sqlite **1e4 单 checkpoint** + 同进程 close 后重开读回 | `0`=GREEN，`1`=RED/墙 |
| `probe_delta.py` | B2：基线后 **Δ100 change + 单 checkpoint** 延迟（中位数判定） | `0`=GREEN，`1`=RED/墙 |
| `probe_delta_persistence.py` | A2：**Δ100 双口径**（P=ingest+journal.fsync ／ F=ingest+checkpoint）；exit 0 = 测量完整且器械自检成立（P/F 数值仅记录，不改判维度） | `0`=测量完整，`1`=墙/器械不成立 |
| `probe_reverse_segment.py` | B3：reverse **256KB 分段 + 清单 + 段 digest** + `iter_reverse_segments` | `0`=GREEN，`1`=RED/墙 |
| `probe_legacy_red.py` | R1：**RED 生成器**（legacy 消融：204 / 时长 / 单帧超限 / Δ100 下界） | `0`=**RED 已建立**（不是产品绿），`1`=RED 集不完整 |
| `probe_crash_writer.py` | 被 kill 的子进程（ingest → checkpoint → 原子写 confirmed.json → 尾部写 → 等杀） | 非判定 |
| `probe_crash_verify.py` | 崩溃恢复**独立 verifier**（新进程重开读回，只报事实） | `0`=观测发生，`1`=观测失败 |
| `probe_crash_recovery.py` | B5：真 kill（TerminateProcess）+ 独立 verifier + 器械自检；`--mode red` = 消融臂 | `0`=GREEN / RED 已建立，`1`=红/器械不成立 |
| `RUNBOOK.md` | 本文件 | — |

---

## 2. F40 命令（原文；`D:\eureka_agent` 为工作根）

建议 **拆两轮**（各轮 whole ≤300s；legacy 支路 ≈96s，与其余 case 同轮会顶到 whole 墙）。

### 2.1 轮 A（B1/B2/B3 + 崩溃恢复 green/red，预计 ≈210s）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/probes/probe_baseline_readback.py" `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/probes/probe_delta.py" `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/probes/probe_reverse_segment.py" `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/probes/probe_crash_recovery.py" `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/probes/probe_crash_recovery.py" `
  --script-arg --mode --script-arg red `
  --case-id baseline_1e4 --case-id delta_100 --case-id reverse_segment_1e4 `
  --case-id crash_green --case-id crash_red `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --parallel 1 `
  --cwd "D:\eureka_agent" `
  --evidence-dir "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/evidence/runs/20261114_wp02_l3_A"
```

> `--script-arg` 绑定**最近一次** `--script`（README §4）：上例中 `--mode red` 只作用于第 5 个 case。

### 2.2 轮 B（legacy RED 生成器，预计 ≈96s）

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/probes/probe_legacy_red.py" `
  --case-id legacy_red `
  --case-timeout-s 120 --whole-timeout-s 300 --step-timeout-s 30 --stall-s 30 --parallel 1 `
  --cwd "D:\eureka_agent" `
  --evidence-dir "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/evidence/runs/20261114_wp02_l3_B"
```

主机负载高 / legacy 段接近墙时，可把轮 B 再拆两支（各自独立证据目录）：

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/probes/probe_legacy_red.py" `
  --script-arg --part --script-arg 204 `
  --case-id legacy_red_204 `
  --case-timeout-s 120 --whole-timeout-s 300 --parallel 1 `
  --cwd "D:\eureka_agent" `
  --evidence-dir "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/evidence/runs/20261114_wp02_l3_B1"
```

```powershell
python test_reports/_harness/test_entry_adapter.py `
  --script "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/probes/probe_legacy_red.py" `
  --script-arg --part --script-arg time `
  --case-id legacy_red_time `
  --case-timeout-s 120 --whole-timeout-s 300 --parallel 1 `
  --cwd "D:\eureka_agent" `
  --evidence-dir "test_reports/f37/drift/anchor-discovery/landing/GL_A/WP02/evidence/runs/20261114_wp02_l3_B2"
```

### 2.3 证据目录与九件套

适配器每 case 生成：`result.json` / `time_wall.json` / `preflight.json` / `cmd.json` /
`stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`（README §3.1）。

- 探针的**单行 JSON 摘要**在 `stdout.log` 末行；`checks` / `failed_checks` / `status` 是机判字段。
- 探针**不写**证据目录（避免自证）；如需单独留存摘要，由 GL-A 从 `stdout.log` 抽取另存，
  并在收口包里注明来源 case（不得改写数值）。
- `do not` 删除任何既有证据目录（只追加新 run 目录）。

---

## 3. 每判据 RED / GREEN 映射（机判字段）

| 判据（变更档 §4.1） | GREEN 证据（字段） | RED 证据（字段） | 器械自检 |
|---|---|---|---|
| 1e4 baseline ≤30s | `baseline_1e4.stdout` → `checks.elapsed_le_30s=true`（`elapsed_s`） | `legacy_red` → `part_b.elapsed_s > 30` 且 `checks.r_time_established=true` | baseline：`journal.event_rows>0`、`checkpoint_ref.seq>0` |
| Δ100 ≤50ms | `delta_100` → `checks.elapsed_le_50ms=true`（`measured_ms`，中位数） | `legacy_red` → `checks.r_delta_established=true`（`part_b.delta100_ablation_est_ms > 50`） | delta：`processed_eq_100`、`journal_delta_eq_100`、`samples_ms` 非空 |
| 无 `CUI-E-204` | `baseline_1e4` → `checks.no_204=true`；`reverse_segment_1e4` → `no_204=true` | `legacy_red` → `checks.r204_established=true`（`r204_attempts[].error_repr` 含 204 原文） | `r204_attempts[].journal_reverse_frames_after_failure==0` |
| 读回 N/N | `baseline_1e4` → `journal_events_eq_n` / `tree_entries_eq_n` / `reverse_records_eq_n` / `reverse_api_eq_n` 全 true；`reopen.state=ready` | 同一 204 失败源：204 后 reverse 未落盘（`journal_reverse_frames_after_failure==0`）⇒ 读回必 0/N | `reopen.tree_entries` 非 null、`reopen.opened=true` |
| 每帧 ≤1MB（契约 §3.3） | `baseline_1e4` → `checks.frame_le_1mb=true`（`journal.max_stored_frame_bytes`）；`reverse_segment_1e4` → `checks.each_frame_le_1mb=true` | `legacy_red` → `checks.r_frame_established=true`（`part_b.max_stored_frame_bytes=1,164,705B` legacy 单帧） | `journal.rows>0` |
| reverse 分段 | `reverse_segment_1e4` → `segmented_true` / `segment_count_ge_2` / `each_segment_le_segment_bytes` / `segment_digests_ok` / `manifest_*` | legacy 单帧（`reverse_single_frame=true`）+ 段 digest 篡改红先证（`digest_red_probe=true` 需恒成立） | `segment_count>0`、`max_segment_payload_bytes>0` |
| 崩溃恢复（真 kill） | `crash_green` → `status=GREEN`，K1–K10 通过（`journal.event_rows>=n`、`reverse.records_total==n`、`reopen.state=ready`、`last_seq/last_root` 匹配、`integrity_check=ok`、`tree_entries==n`） | `crash_red` → `status=RED_ESTABLISHED`（legacy + 无 checkpoint ⇒ K3/K5/K7 `AssertionError`） | `machinery` M1–M5 全 true（green/red 两臂都硬性要求） |

**RED 先证纪律**：`probe_legacy_red` 与 `probe_crash_recovery --mode red` 的 `exit 0` 只表示
「RED 集已建立」（判据可红、非恒真），**不是产品绿**；产品绿只由对应的 durable GREEN case 给出。

**诚实边界（必须写进收口包，不得静默）**：

1. sqlite 适配器当前**没有** `journal.encode_frame` 的 1MB 校验（`cui/adapters/sqlite/storage.py`
   只做 `INSERT`，实测 legacy sqlite 4000 落盘单帧 1,164,705B 而**不抛** 204）。因此
   - 「无 204」判据在 sqlite 路径上的非恒真证据 = **R-FRAME**（落盘帧 >1MB），不是 204；
   - 204 的直接反事实只在 `memory` 后端成立（`MAX_FRAME_BYTES` 校验所在层）。
   若 L1 本批未在 sqlite 侧加帧守卫，**不得**宣称「sqlite 路径 204 判据已证伪」。
2. Δ100 的 RED 是**下界外推**（legacy 逐对象 commit 的 `per_event_ms × 100`），不是同 case 实测
   Δ100；若需实测等价物，应由 GL-A 另立 legacy Δ100 case（本批不新增，登记为残余）。
3. 崩溃恢复 `K1` 采用「`journal_events >= n`（0 丢失）+ `<= n+100`（无失控尾部）」，
   而非字面 `== n`：契约 §3.2 明确「未提交缓冲**可**丢」，多存活不算丢失；
   `last_seq == confirmed.seq` 才是持久边界的强判据。

---

## 4. 窗口常量与标定依据

| 常量 | 值 | 依据 |
|---|---|---|
| 整案 `DEADLINE_S` | 110s | F40 case 墙 120s − 10s 清理/落证余量（GROUP_CONTRACT §6） |
| `STEP_S` / `STALL_S` | 30s / 30s | AGENTS §4.13 v46 默认上限 |
| `RSS_LIMIT_MB` | 1024 | AGENTS §4.16 规则 3 |
| baseline 门槛 | 30s | 变更档 §4.1（冻结验收值，非本探针自拟） |
| Δ100 门槛 | 50ms | 变更档 §4.1；原始底噪 `gap/wp2_persist/findings.md` §4「prototype Δ100 = 3.06ms」⇒ 门槛 ≈16× 安全系数；判定用**中位数**（首轮超限则追加 5 轮，取 5 轮中位数；全样本落 JSON） |
| reverse 段上限 | 262144B | 契约 §3.1 默认 `CUI_DURABLE_SEGMENT_BYTES`（clamp [4096, 1MB)） |
| 帧硬上限 | 1048576B | 契约 §3.3「每帧必须 ≤1MB」；`cui/core/journal.py:25` |
| confirmed 轮询 | ≤90s | writer 1000 条 add + 单 checkpoint（durable 实测 <5s 量级）× 9 余量，吸收冷启动/杀毒扫描 |
| verifier 墙 | ≤45s | 单进程重开 + 1000 条回读（实测 <1s）× 大余量 |
| 204 阶梯 N | 4000 → 6000 → 8000 | `gap/wp2_persist/findings.md` §5.1：1e4 真实 reverse = 4,130,387B（>1MB）⇒ 4000 外推 ≈1.65MB；本机实测 4000 必抛 204（3.81s） |

**本机标定（2026-11-14 **L1/L2 修复后**；2KB/条合成语料，`enable_write_lock=False`）**：

| 场景 | 实测 | 含义 |
|---|---|---|
| durable sqlite N=1000 单 checkpoint | **1.08s** | L1 后线性底噪 |
| durable sqlite N=3000 单 checkpoint | **3.44s** | 线性 |
| durable sqlite N=10000 单 checkpoint | **10.60s**（另一轮 13.6s） | ⇒ baseline ≤30s **预期 GREEN**（余量 ≈2.8×） |
| durable 1e4 产物 | 9 段、max segment payload ≤261,938B、manifest total_records=10000、重开 tree=reverse=10000 | reverse 分段/清单/读回机制可用（L2：清单 `paths` ≤256 + `paths_count/paths_digest`，长路径 1e4 清单帧仅 32.6KB） |
| legacy sqlite N=4000 | **91.61s**、无 204、落盘单帧 **1,164,705B**、reverse 4000 单帧（**L1 修复前 dry-run**；B2 正式轮重测） | R-TIME / R-FRAME 双红（待 B2 复核） |
| legacy memory N=4000 | **CUI-E-204**（3.81s），失败后 journal reverse 帧 = 0（L1 修复前 dry-run；B1 正式轮重测） | R-204（待 B1 复核） |

> 修复前（2026-11-14 早前 dry-run）durable N=10000 = ingest 3.08s + checkpoint 48.26s = **51.34s**
> （checkpoint 主导）；该旧值仅作对照，**不得**再用于判断窗，也不得在收口包中当作现状。
>
> 标定值随主机负载变化；F40 正式轮的数值以其自身 `stdout.log` 为准，本表只用于判断窗是否合理。

---

## 5. 已知陷阱（踩过 / 必避）

1. **env 必须先落定**：`CUI_DURABLE_*` 必须在 `import cui.api` 之前写入 `os.environ`
   （`common.set_durable_env()`）；每个探针在模块顶层调用。子进程用 `os.environ` 继承，
   writer/verifier 只 `setdefault` 不覆盖父进程模式。**每个探针必须独立进程运行**——
   同进程 import 多个探针会互相覆盖 `CUI_DURABLE_MODE`（自检时注意，F40 每 case 独立进程无此问题）。
2. **`tree.entries(root_hash)` 重开后会 `CUI-E-202 cas miss`**：重开后必须传 **RootNode oid
   （`CheckpointRef.manifest_oid`）或 `publisher.root_ref`**；`common.tree_entry_count()` 已按
   三级回退处理。此为实现接口事实，不是产品缺陷（fixture 级陷阱）。
3. **sqlite 没有 1MB 帧守卫**（见 §3 诚实边界 1）：不要用「sqlite 无 204」证明帧合规；
   用 `journal.max_stored_frame_bytes`。
4. **`segments[].bytes` 的口径**：L2 写的是 `len(canonical_json(segment_payload))`
   （≠ 落盘帧字节，后者还含 `seq/prev_hash/paths/idempotency_key`）。探针接受二者之一，
   并分别记录 `canonical_payload_bytes` / `stored_frame_bytes`。
5. **无窗**：所有 `subprocess` 必须 `creationflags=0x08000000`（`common.spawn_no_window`）；
   否则周期性装置会在桌面持续弹窗（AGENTS §4.15 人类观感红线）。
6. **不要用 `PIPE`** 读子进程输出（F40 纪律）：一律重定向文件，文件增长即 heartbeat。
7. **编码**：Windows 控制台默认 cp936；探针 stdout 用 `ensure_ascii=True` 的单行 JSON，
   子进程日志用 `errors="replace"` 读取。不要往 `os.environ` 塞非 ASCII 值。
8. **临时目录清理**：sqlite `-wal/-shm` 句柄可能短暂占用；`TempCase.cleanup()` 已带 5 次重试。
   失败也**不**回退到删他人目录。
9. **内存后端不能当作持久性证据**：`backend="memory"` 只用于 `R-204`（帧上限层）消融；
   durable 判据一律 sqlite + 文件落盘 + 新进程重开。
10. **器械自检先于结论**：`machinery`（M1–M5）不成立 ⇒ 该 case 只能记 `UNDECIDABLE`，
    不得把「锚点命中 0 / 读回空」写成产品红（AGENTS §4.13 自检纪律）。
11. **legacy 支路耗时接近墙**：4000 条 ≈92s；若同时段跑其他重 case 会触发 TIMEOUT。
    按 §2.2 拆轮或按 `--part` 拆分。
12. **`--whole-timeout-s 300` 是硬墙**：轮 A/B 分轮执行，不要把 legacy 与其余 case 塞同一轮。

---

## 6. 六值状态与退出码对照

| 适配器判定 | 触发 | 本仓解读 |
|---|---|---|
| `PASS` | case 墙内自然结束且 `exit_code==0` | GREEN case = 产品绿证据；`legacy_red`/`crash_red` = **RED 已建立**（非产品绿） |
| `FAIL` | `exit_code!=0` | GREEN 判据不成立（产品红）或 RED 集不完整（须看 `failed_checks`） |
| `TIMEOUT` / `STALL` | 墙 / 无 heartbeat | 当前不可判定：检查是否并发重 case、`TEST_WALL_PROGRESS_FILE` 是否可写 |
| `BLOCKED` | preflight 审批/资源、运行中资源断言 | 资源门（avail/RSS）触发；不得改写成产品红绿 |
| `UNDECIDABLE` | 适配器内部异常 / 证据写失败 | 当前不可判定 |

探针自身退出码：`0` = 判据通过（GREEN 或 RED 已建立）；`1` = 红 / 墙 / 器械不成立 / 未捕获异常。
探针 stdout 的 `status` 字段：`GREEN` / `RED` / `UNDECIDABLE` / `RED_ESTABLISHED` / `RED_INCOMPLETE` /
`ERROR`。

---

## 7. 收口衔接（L3 只写探针，不宣称闭合）

- 本叶产出 = 探针 + 本手册；**不产出 PASS**（落 `probes/**`，证据由 GL-A 经 F40 生成）。
- 收口包须逐 case 记录：`case_id` / 适配器六值 / `stdout.log` 摘要 `status` / `checks` /
  `failed_checks` / 关键数值（`elapsed_s`、`measured_ms`、`segment_count`、`records_total`、
  `journal_events`、`last_seq`、`integrity_check`），并附本节 §3 的两条诚实边界。
- 独立核验（L4）应**复跑** F40 并**直查 sqlite**，不采信本手册的标定表。
