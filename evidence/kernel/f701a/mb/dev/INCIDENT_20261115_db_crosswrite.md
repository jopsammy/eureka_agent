# INCIDENT 2026-11-15 · seed 装置跨实例写（MB-1-live）

> 类型：**D-T3 器械/环境缺陷（跨实例写）**  
> 责任：F701-a-MB（薄测量基线）  
> 状态：装置已修 + 反事实红先证已跑；dev-52 目标库已由 IS 从其 backup bit-exact 还原（8430 行，sha `6b9d96…`）

## 1. 现象

- IS 支线在 **dev-53** 复用 `test_reports/f701a/mb/n_scan/live/seed_sessions.py` 做 N 档 seeding；
- 调用方给了自己的实例上下文，但装置**没有读取该上下文**，把 `DELETE FROM sessions` + 10 行 seed 写进了 **dev-52 的私有库**（`test_reports/instances/dev-52/userData/Data/agents.db`），
- dev-52 库从 **8430 行** 变为 **10 行**（`seed_rows=10`），dev-53 库未被写。

## 2. 根因（file:line，修复前）

`test_reports/f701a/mb/n_scan/live/seed_sessions.py`：

| 行 | 内容 | 问题 |
|---|---|---|
| L47 | `DB_PATH = os.path.join(REPO, "test_reports", "instances", "dev-52", "userData", "Data", "agents.db")` | **绝对写死 dev-52**；不随 `--runtime-ports` / `EUREKA_SPECTRUM_OFFSET` / 调用方实例变化 |
| L48–L49 | `BACKUP_PATH = .../agents_db_backup_dev52.db`、`BACKUP_META_PATH = .../agents_db_backup_dev52.meta.json` | 备份文件名同样写死：即便 DB 修好，**其他实例的 backup 也会互相覆盖**（第二处同类缺陷） |
| `do_seed()` L256 | `sqlite3.connect(DB_PATH)` | 直接对写死路径执行 `DELETE FROM sessions` / `executemany(INSERT…)`，**无任何归属校验** |
| `main()` | 无 `--own-offset` / `--db-path` / `--runtime-ports` | 调用方无法表达「我是哪个实例」，装置也无法拒绝越界 |

**缺陷本质**：装置把「目标库」当成常量，而不是**从实例身份解析**；写操作前缺少 fail-closed 的归属门。

## 3. 影响

- dev-52 私有库被清空为 10 行 → 若未还原，dev-52 的 live N 扫描基线（rendered/DB 行数）与 IS 的证据链全部失效；
- 同类风险：任何其他支线复用该装置都可能再次跨实例写；
- 未影响人类 Cherry 23333（不同 profile），未影响共享核/桥（只读 attach）；
- **发现与还原**：IS 从其 backup 以 sqlite backup API bit-exact 还原（sha `6b9d96…`），现 **8430 行 / seed_rows=0**（本轮 lead 复核：8430/0）。

## 4. 修复（已落）

`seed_sessions.py`：

1. 删除写死常量；新增 `resolve_targets(own_offset, db_path, runtime_ports)`：
   - 目标库 **只允许** `<REPO>/test_reports/instances/dev-<own offset>/userData/Data/agents.db`；
   - `--runtime-ports` 必须 `instanceTag == dev-<own offset>`、`spectrumOffset == own offset`、`ports.vite == 5173+offset`；
   - `--db-path` 必须与实例推导路径 **逐字（normcase）相等**，否则拒绝；
   - 路径含 `cherrystudio` / `appdata` → 拒绝（人类 profile 防护）；
   - `offset <= 0` → 拒绝（基线/共享槽不得用于测量 seeding）；
   - 缺失 offset（无 `--own-offset` 且无 `EUREKA_SPECTRUM_OFFSET`）→ 拒绝。
2. 拒绝时抛 `AssertionError("refuse_cross_instance_db: …")`（非零退出，不写任何字节）。
3. 备份/元数据文件改为按实例命名：`agents_db_backup_<tag>.db` / `.meta.json`（消除第二处跨实例覆盖）。
4. 每次运行先打印 `SEED_TARGET {…}`（own_offset / instance_tag / expected_db / runtime_ports 三源），供证据链复核。
5. 文档头与错误信息去除 dev-52 硬编码措辞。

## 5. 反事实红先证（实际两跑）

装置：`test_reports/f701a/mb/redfirst/live/rf_cross_instance.py`（RED/GREEN 同一判据路径 `resolve_targets`）。

| 用例 | 输入 | 实测 |
|---|---|---|
| RED-1 `foreign_db_path` | `--own-offset 54 --db-path <dev-52 DB>` | exit **1**；`AssertionError: refuse_cross_instance_db: --db-path … is not this instance's DB (…dev-54…); cross-instance write refused` |
| RED-2 `foreign_runtime_ports` | `--own-offset 54 --runtime-ports runtime_ports_dev-52.json` | exit **1**；`AssertionError: refuse_cross_instance_db: runtime_ports tag='dev-52' != own tag='dev-54' (…runtime_ports_dev-52.json)` |
| GREEN | `--own-offset 54 --runtime-ports runtime_ports_dev-54.json status` | exit **0**；`SEED_TARGET {"own_offset":54,"instance_tag":"dev-54",…}`、`SEED_STATUS OK` |

- RED 两跑均为**真实非零退出 + stderr 末异常 `AssertionError`**（非 SyntaxError/ImportError 假红）；
- GREEN 为**只读 `status`**，不写库；
- 证据：`test_reports/f701a/mb/runs/<utc>_rf_cross_red|green/`（九件套齐）。

## 6. 复发防护

1. **归属门 fail-closed**：任何写库前必须解析出 `dev-<offset>` 并与 runtime_ports 三源交叉；不匹配即拒；
2. **禁写人类 profile**：路径含 `cherrystudio`/`appdata` 直接拒；
3. **备份按实例命名**：避免 backup 互踩；
4. **调用模板固定**：`seed … --own-offset <N> --runtime-ports test_reports/runtime_ports_dev-<N>.json`（写进 `subs/F701-a-MB/tasks.md` 与 `report_probe.md`）；
5. **复用时先跑 `--mode green` 自检**（只读 status），再做写操作；
6. 事故档 + 红先证路径与本文件同处 `test_reports/f701a/mb/dev/`，由后续复用者先读。

## 7. 本轮并行发现的相邻缺陷（非本次跨写根因，但同属 D-T3）

| id | 现象 | 处置 |
|---|---|---|
| **D-T3-2** | MB 资源门把「整棵 launcher 进程树」与「Electron 多进程总量」当作 1GB 门；dev 实例稳态 electron 总量 1.2–1.9GB、挂载时单进程可达 1.3GB → 门在正常 dev 栈上几乎必拦 | 已把门改为 **spec 语义**：`avail≥6144`、**最大单实例进程 <1024MB**、整树 ≤4096（含 node 工具链，硬安全线）；`electron_total` 仅报告。**未放宽 spec 的 1GB 判据** |
| **D-T3-3** | 上一版 `env_manifest_live54.json.resource_gate` 仍留 `dut_electron_total_limit_mb=1536`，与 D-T3-2 更正不一致（文档漂移，读者会再踩旧门） | 本轮**不改已产出的 env_id=3bbf8de4**（会打断证据链）；在 `checklist.md` 与本文件登记漂移，下一轮重生成 env 时移除该字段 |
| **D-T3-4** | seed 的 `DELETE FROM sessions` 曾触发一次性 kernel-mirror 回填（7930→7985 行 / visible_roots=2694 / ~130s / 主进程 RSS 390→790MB）；本轮复测 **未复现**（seed 10 行 / visible_roots=1 / quiet 4.06s）→ 非确定性、与时机相关 | 采样器已内置 `seed_polluted_mirror_heal` 标注；每次 reload 前记录 `visible_roots`，被污染档如实标注、不伪造 N |

## 8. 残余

- 本次跨写事故的**产品侧/跨支线**影响由 IS 的证据与本档共同承担；MB 侧修复与红先证已闭合（装置面），但**事故不复现证明**（跨实例写不再发生）只能由「归属门 + 红先证 + 后续使用记录」持续担保。
- 本轮 probe 计数采样因 `electron_max` 在挂载期达 **1316MB > 1024MB（spec 判据）** 而 `BLOCKED(resource)`，未注入、未伪造（详见 `n_scan/live/probe/report_probe.md`）。
